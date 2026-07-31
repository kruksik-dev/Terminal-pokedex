from __future__ import annotations

from typing import Any

import httpx


class PokedexService:
    """Small service layer for fetching Pokémon data from PokéAPI."""

    BASE_URL = "https://pokeapi.co/api/v2"

    async def fetch_pokemon_index(self, limit: int = 151) -> list[dict[str, str]]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(f"{self.BASE_URL}/pokemon?limit={limit}")
            response.raise_for_status()
            payload = response.json()

        return [{"name": item["name"], "url": item["url"]} for item in payload.get("results", [])]

    async def fetch_pokemon_details(self, name: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=20.0) as client:
            pokemon_response = await client.get(f"{self.BASE_URL}/pokemon/{name.lower()}")
            species_response = await client.get(f"{self.BASE_URL}/pokemon-species/{name.lower()}")
            pokemon_payload = pokemon_response.json()
            species_payload = species_response.json()

        flavor_text = next(
            (
                entry["flavor_text"].replace("\n", " ").replace("\f", " ")
                for entry in species_payload.get("flavor_text_entries", [])
                if entry.get("language", {}).get("name") == "en"
            ),
            "No description available.",
        )

        types = ", ".join(
            type_info["type"]["name"].title() for type_info in pokemon_payload.get("types", [])
        )
        stats_rows = [
            (stat["stat"]["name"].replace("-", " ").title(), stat["base_stat"])
            for stat in pokemon_payload.get("stats", [])
        ]

        sprite_url = pokemon_payload.get("sprites", {}).get("front_default")

        return {
            "name": pokemon_payload["name"].title(),
            "id": pokemon_payload["id"],
            "height": pokemon_payload["height"] / 10,
            "weight": pokemon_payload["weight"] / 10,
            "types": types,
            "flavor_text": flavor_text,
            "stats": stats_rows,
            "sprite_url": sprite_url,
        }
