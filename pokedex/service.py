from __future__ import annotations

import asyncio
from typing import Any

import httpx


class PokedexService:
    """Service layer for fetching Pokédex data from PokéAPI."""

    BASE_URL = "https://pokeapi.co/api/v2"
    SPRITE_REPO = "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon"
    MAX_MOVES = 4

    async def fetch_pokemon_index(self, limit: int = 251) -> list[dict[str, str]]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(f"{self.BASE_URL}/pokemon?limit={limit}")
            response.raise_for_status()
            payload = response.json()

        return [{"name": item["name"], "url": item["url"]} for item in payload.get("results", [])]

    async def fetch_pokemon_details(self, name: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            pokemon_resp, species_resp = await asyncio.gather(
                client.get(f"{self.BASE_URL}/pokemon/{name.lower()}"),
                client.get(f"{self.BASE_URL}/pokemon-species/{name.lower()}"),
            )
            pokemon_resp.raise_for_status()
            species_resp.raise_for_status()

            pokemon_payload = pokemon_resp.json()
            species_payload = species_resp.json()

            evolution_url = species_payload.get("evolution_chain", {}).get("url")
            evolution_chain_payload: dict[str, Any] = {}
            if evolution_url:
                evo_resp = await client.get(evolution_url)
                evo_resp.raise_for_status()
                evolution_chain_payload = evo_resp.json()

            moves = await self._fetch_top_moves(client, pokemon_payload.get("moves", []))

        flavor_text = next(
            (
                entry["flavor_text"].replace("\n", " ").replace("\f", " ")
                for entry in species_payload.get("flavor_text_entries", [])
                if entry.get("language", {}).get("name") == "en"
            ),
            "No description available.",
        )

        types = [
            type_info["type"]["name"].title() for type_info in pokemon_payload.get("types", [])
        ]
        stats_rows = [
            (stat["stat"]["name"].replace("-", " ").title(), stat["base_stat"])
            for stat in pokemon_payload.get("stats", [])
        ]
        abilities = [
            ability["ability"]["name"].title() for ability in pokemon_payload.get("abilities", [])
        ]

        sprites = pokemon_payload.get("sprites", {})
        artwork = sprites.get("other", {}).get("official-artwork", {})

        sprite_url = artwork.get("front_default") or sprites.get("front_default")
        shiny_sprite_url = artwork.get("front_shiny") or sprites.get("front_shiny") or sprite_url

        evolution = self._parse_evolution_chain(evolution_chain_payload, pokemon_payload["name"])

        return {
            "name": pokemon_payload["name"].title(),
            "id": pokemon_payload["id"],
            "height": pokemon_payload["height"] / 10,
            "weight": pokemon_payload["weight"] / 10,
            "base_experience": pokemon_payload.get("base_experience", 0),
            "abilities": abilities,
            "types": types,
            "flavor_text": flavor_text,
            "stats": stats_rows,
            "sprite_url": sprite_url,
            "shiny_sprite_url": shiny_sprite_url,
            "evolution": evolution,
            "moves": moves,
        }

    @staticmethod
    def format_quick_facts(
        height: float, weight: float, base_experience: int, abilities: list[str]
    ) -> str:
        ability_text = ", ".join(abilities[:3]) if abilities else "—"
        return (
            f"Height {height:.1f} m • Weight {weight:.1f} kg\n"
            f"Base XP {base_experience} • Abilities {ability_text}"
        )

    @staticmethod
    def format_compare_summary(left: dict[str, Any], right: dict[str, Any]) -> str:
        left_stats = dict(left.get("stats", []))
        right_stats = dict(right.get("stats", []))
        shared_keys = sorted(set(left_stats) | set(right_stats))
        lines = [
            f"{left['name']} vs {right['name']}",
            f"Types: {', '.join(left.get('types', []))} | {', '.join(right.get('types', []))}",
        ]
        for key in shared_keys:
            left_value = left_stats.get(key, "—")
            right_value = right_stats.get(key, "—")
            lines.append(f"{key}: {left_value} | {right_value}")
        return "\n".join(lines)

    def _parse_evolution_chain(
        self, payload: dict[str, Any], current_name: str
    ) -> list[dict[str, Any]]:
        chain_node = payload.get("chain")
        if not chain_node:
            return []

        stages: list[dict[str, Any]] = []
        node = chain_node

        while node:
            species = node.get("species", {})
            species_url = species.get("url", "")
            pokemon_id = self._id_from_url(species_url)

            stages.append(
                {
                    "name": species.get("name", "?").title(),
                    "id": pokemon_id,
                    "sprite_url": f"{self.SPRITE_REPO}/{pokemon_id}.png" if pokemon_id else None,
                    "is_current": species.get("name", "").lower() == current_name.lower(),
                }
            )

            evolves_to = node.get("evolves_to") or []
            node = evolves_to[0] if evolves_to else None

        return stages[:3]

    async def _fetch_top_moves(
        self, client: httpx.AsyncClient, moves_payload: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        level_up: dict[str, int] = {}

        for move_entry in moves_payload:
            move_name = move_entry["move"]["name"]
            for detail in move_entry.get("version_group_details", []):
                if detail.get("move_learn_method", {}).get("name") != "level-up":
                    continue
                level = detail.get("level_learned_at", 0)
                if level <= 0:
                    continue
                if move_name not in level_up or level < level_up[move_name]:
                    level_up[move_name] = level

        chosen = sorted(level_up.items(), key=lambda pair: pair[1])[: self.MAX_MOVES]
        if not chosen:
            return []

        move_lookup = {entry["move"]["name"]: entry["move"]["url"] for entry in moves_payload}

        responses = await asyncio.gather(
            *(client.get(move_lookup[name]) for name, _level in chosen),
            return_exceptions=True,
        )

        moves: list[dict[str, Any]] = []
        for (name, level), response in zip(chosen, responses):
            if isinstance(response, BaseException):
                continue
            response.raise_for_status()
            data = response.json()
            moves.append(
                {
                    "name": name.replace("-", " ").title(),
                    "level": level,
                    "power": data.get("power"),
                    "accuracy": data.get("accuracy"),
                    "pp": data.get("pp"),
                    "type": data.get("type", {}).get("name", "normal").title(),
                }
            )

        return moves

    async def fetch_image_bytes(self, url: str) -> bytes:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content

    @staticmethod
    def _id_from_url(url: str) -> int | None:
        parts = [p for p in url.rstrip("/").split("/") if p]
        if not parts:
            return None
        try:
            return int(parts[-1])
        except ValueError:
            return None
