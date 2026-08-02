from __future__ import annotations

import logging
import os
import random
import sys
from io import BytesIO
from pathlib import Path
from typing import Any, ClassVar, cast

import httpx
from PIL import Image, UnidentifiedImageError
from rich_pixels import Pixels
from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.reactive import reactive
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    OptionList,
    Static,
    TabbedContent,
    TabPane,
)

from .service import PokedexService
from .theme import (
    build_list_entry_label,
    build_premium_status_text,
    resolve_list_selection_index,
)

TYPE_COLORS = {
    "Normal": "#A8A878",
    "Fire": "#F08030",
    "Water": "#6890F0",
    "Electric": "#F8D030",
    "Grass": "#78C850",
    "Ice": "#98D8D8",
    "Fighting": "#C03028",
    "Poison": "#A040A0",
    "Ground": "#E0C068",
    "Flying": "#A890F0",
    "Psychic": "#F85888",
    "Bug": "#A8B820",
    "Rock": "#B8A038",
    "Ghost": "#705898",
    "Dragon": "#7038F8",
    "Dark": "#705848",
    "Steel": "#B8B8D0",
    "Fairy": "#EE99AC",
}

SPRITE_WIDTH = 30

logger = logging.getLogger(__name__)


class PokedexApp(App[None]):
    CSS_PATH = str(Path(__file__).resolve().parent.parent / "assets/styles/pokedex.tcss")

    BINDINGS: ClassVar[list[Binding | tuple[str, str] | tuple[str, str, str]]] = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh", "Refresh"),
        Binding("s", "toggle_shiny", "Shiny"),
        Binding("n", "random_pokemon", "Random"),
        Binding("f", "toggle_favorite", "Favorite"),
        Binding("c", "toggle_comparison", "Compare"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.service = PokedexService()
        self._all_pokemon: list[dict[str, str]] = []
        self._visible_pokemon: list[dict[str, str]] = []
        self._details_cache: dict[str, dict[str, Any]] = {}
        self._favorites: set[str] = set()
        self._current_name = ""
        self._current_data: dict[str, Any] | None = None
        self._shiny = False
        self._transition_state = reactive("idle")
        self._comparison_pair: list[dict[str, Any]] = []
        self._selected_pokemon_name = ""

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="pokedex-body"):
            yield Static("Pokédex • Explore the world of Pokémon", id="app-banner")
            with Horizontal(id="pokedex-screen"):
                with Vertical(id="left-screen"):
                    yield Static("POKÉDEX", id="device-title")
                    yield Static("Loading sprite...", id="sprite-display")
                    yield Static("", id="pokemon-name")
                    yield Static("", id="quick-facts")
                    yield Static("", id="description")

                with Vertical(id="right-screen"):
                    yield Static(
                        "Explorer mode • ready to scan your next encounter", id="status-pill"
                    )
                    with Horizontal(id="toolbar"):
                        yield Button("🔀 Random", id="random-btn", classes="action-btn")
                        yield Button("☆ Favorite", id="favorite-btn", classes="action-btn")
                    with TabbedContent(id="right-tabs"):
                        with TabPane("Details", id="details-tab"):
                            with Horizontal(id="stats-types-row"):
                                with Vertical(id="stats-box"):
                                    yield Static("BASE STATS", classes="section-title")
                                    yield Static("", id="stats")
                                with Vertical(id="types-box"):
                                    yield Static("TYPE", classes="section-title")
                                    yield Static("", id="types")

                            yield Static("EVOLUTION", classes="section-title")
                            with Horizontal(id="evolution-row"):
                                for i in range(3):
                                    with Vertical(classes="evo-slot", id=f"evo-slot-{i}"):
                                        yield Static(f"{'I' * (i + 1)}", classes="evo-index")
                                        yield Static("", id=f"evo-sprite-{i}", classes="evo-sprite")
                                        yield Static("", id=f"evo-name-{i}", classes="evo-name")

                            yield Static("MOVES", classes="section-title")
                            yield Static("", id="moves")

                        with TabPane("Pokémon List", id="list-tab"):
                            yield Static("Search & browse your collection", classes="section-title")
                            yield Input(placeholder="Search Pokémon...", id="search")
                            yield Static("Favorites: none", id="favorites-summary")
                            yield Static("", id="comparison-summary")
                            yield OptionList(id="pokemon-list")

            yield Static(
                "↑ ↓ Navigate   ENTER Select   R Refresh   S Shiny   N Random   F Favorite",
                id="controls",
            )

        yield Footer()

    async def on_mount(self) -> None:
        await self.load_pokemon()

    async def action_refresh(self) -> None:
        self._details_cache.clear()
        await self.load_pokemon()

    def action_toggle_shiny(self) -> None:
        if not self._current_data:
            return
        self._shiny = not self._shiny
        self._render_sprite(self._current_data)

    async def action_random_pokemon(self) -> None:
        if not self._visible_pokemon:
            return
        choice = random.choice(self._visible_pokemon)
        await self.show_pokemon_details(choice["name"])

    def action_toggle_favorite(self) -> None:
        if not self._current_data:
            return
        current_name = self._current_data["name"]
        if current_name in self._favorites:
            self._favorites.remove(current_name)
        else:
            self._favorites.add(current_name)
        self._update_favorite_button()
        self._render_favorites_summary()

    def action_toggle_comparison(self) -> None:
        if not self._current_data:
            return
        current_entry = {
            "name": self._current_data["name"],
            "types": self._current_data["types"],
            "stats": self._current_data["stats"],
        }
        if len(self._comparison_pair) < 2:
            self._comparison_pair.append(current_entry)
        else:
            self._comparison_pair = [self._comparison_pair[1], current_entry]
        self._render_comparison_summary()

    async def load_pokemon(self) -> None:
        try:
            self._all_pokemon = await self.service.fetch_pokemon_index(limit=251)
            self._visible_pokemon = list(self._all_pokemon)
            self._populate_list()

            if self._visible_pokemon:
                await self.show_pokemon_details(self._visible_pokemon[0]["name"])
        except httpx.HTTPError as exc:
            self.query_one("#description", Static).update(f"Error loading Pokédex: {exc}")

    def _populate_list(self) -> None:
        option = self.query_one("#pokemon-list", OptionList)
        option.clear_options()
        for pokemon in self._visible_pokemon:
            option.add_option(build_list_entry_label(pokemon["name"], self._selected_pokemon_name))

        if self._visible_pokemon:
            selected_index = resolve_list_selection_index(
                self._visible_pokemon, self._selected_pokemon_name
            )
            option.highlighted = selected_index

    async def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "search":
            return

        text = event.value.lower().strip()
        if text:
            self._visible_pokemon = [p for p in self._all_pokemon if text in p["name"]]
        else:
            self._visible_pokemon = list(self._all_pokemon)

        self._populate_list()

    async def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        pokemon = self._visible_pokemon[event.option_index]
        await self.show_pokemon_details(pokemon["name"])

    async def on_option_list_highlighted(self, event: OptionList.OptionHighlighted) -> None:
        if not self._visible_pokemon:
            return
        if event.option_index >= 0 and event.option_index < len(self._visible_pokemon):
            self._selected_pokemon_name = self._visible_pokemon[event.option_index]["name"]
            self._populate_list()

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "random-btn":
            await self.action_random_pokemon()
        elif event.button.id == "favorite-btn":
            self.action_toggle_favorite()

    async def show_pokemon_details(self, name: str) -> None:
        self._shiny = False
        self.query_one("#sprite-display", Static).update("Loading sprite...")

        if name in self._details_cache:
            data = self._details_cache[name]
        else:
            try:
                data = await self.service.fetch_pokemon_details(name)
            except httpx.HTTPError as exc:
                self.query_one("#description", Static).update(f"Network error: {exc}")
                return

            self._details_cache[name] = data

        self._current_data = data
        self._current_name = data["name"]
        self._selected_pokemon_name = data["name"]
        self._render_details(data)
        self._render_sprite(data)
        self._render_evolution(data)
        self._update_favorite_button()
        self._render_favorites_summary()
        self._render_comparison_summary()
        self._populate_list()
        self._play_scan_pulse()
        self._play_entry_transition()
        self._trigger_entry_animation()

    def _render_details(self, data: dict[str, Any]) -> None:
        self.query_one("#pokemon-name", Static).update(f"{data['name']}   NO.{data['id']:03}")
        self.query_one("#description", Static).update(data["flavor_text"])
        self.query_one("#quick-facts", Static).update(
            self.service.format_quick_facts(
                height=data["height"],
                weight=data["weight"],
                base_experience=data["base_experience"],
                abilities=data["abilities"],
            )
        )
        self.query_one("#status-pill", Static).update(build_premium_status_text(data))

        max_stat = 180
        stat_lines = []
        for stat_name, value in data["stats"]:
            bar_len = max(1, round((value / max_stat) * 14))
            bar = "█" * bar_len + "░" * (14 - bar_len)
            stat_lines.append(f"{stat_name:<16}{bar} {value:>3}")
        self.query_one("#stats", Static).update("\n".join(stat_lines))

        type_lines = []
        for type_name in data["types"]:
            color = TYPE_COLORS.get(type_name, "#777777")
            type_lines.append(f"[on {color}] {type_name.upper():^10} [/]")
        self.query_one("#types", Static).update("\n".join(type_lines))

        if data["moves"]:
            move_lines = []
            for move in data["moves"]:
                power = move["power"] if move["power"] is not None else "-"
                accuracy = move["accuracy"] if move["accuracy"] is not None else "-"
                pp = move["pp"] if move["pp"] is not None else "-"
                move_lines.append(
                    f"Lv.{move['level']:<3} {move['name']:<16} "
                    f"PWR {power:<4} ACC {accuracy:<4} PP {pp}"
                )
            self.query_one("#moves", Static).update("\n".join(move_lines))
        else:
            self.query_one("#moves", Static).update("No level-up moves found.")

    def _render_evolution(self, data: dict[str, Any]) -> None:
        evolution = data.get("evolution") or []
        for i in range(3):
            sprite_widget = self.query_one(f"#evo-sprite-{i}", Static)
            name_widget = self.query_one(f"#evo-name-{i}", Static)
            slot = self.query_one(f"#evo-slot-{i}", Vertical)

            if i < len(evolution):
                stage = evolution[i]
                name_widget.update(stage["name"])
                slot.set_class(stage["is_current"], "current-evo")
                if stage["sprite_url"]:
                    self._load_evo_sprite(stage["sprite_url"], f"#evo-sprite-{i}")
                else:
                    sprite_widget.update("?")
            else:
                name_widget.update("")
                sprite_widget.update("")
                slot.set_class(False, "current-evo")

    def _update_favorite_button(self) -> None:
        favorite_btn = self.query_one("#favorite-btn", Button)
        if self._current_name and self._current_name in self._favorites:
            favorite_btn.label = "★ Favorite"
        else:
            favorite_btn.label = "☆ Favorite"

    def _render_favorites_summary(self) -> None:
        summary_widget = self.query_one("#favorites-summary", Static)
        if not self._favorites:
            summary_widget.update("Favorites: none")
            return

        ordered = list(self._favorites)[:5]
        summary_widget.update(f"Favorites: {', '.join(ordered)}")

    def _render_comparison_summary(self) -> None:
        summary_widget = self.query_one("#comparison-summary", Static)
        if len(self._comparison_pair) < 2:
            summary_widget.update("Comparison: select two Pokémon with C")
            return

        summary_widget.update(
            self.service.format_compare_summary(self._comparison_pair[0], self._comparison_pair[1])
        )

    def _play_entry_transition(self) -> None:
        left_screen = self.query_one("#left-screen", Vertical)
        sprite = self.query_one("#sprite-display", Static)

        # startowy stan skanowania
        left_screen.styles.opacity = 0.55
        sprite.styles.opacity = 0.0

        def screen_reveal() -> None:
            left_screen.styles.animate(
                "opacity",
                1.0,
                duration=0.25,
            )

        def sprite_reveal() -> None:
            sprite.styles.animate(
                "opacity",
                1.0,
                duration=0.35,
            )

        self.set_timer(0.04, screen_reveal)
        self.set_timer(0.12, sprite_reveal)

    def _trigger_entry_animation(self) -> None:
        name = self.query_one("#pokemon-name", Static)
        facts = self.query_one("#quick-facts", Static)
        description = self.query_one("#description", Static)
        status = self.query_one("#status-pill", Static)

        widgets = [
            (name, 0.05),
            (status, 0.10),
            (facts, 0.16),
            (description, 0.22),
        ]

        for widget, delay in widgets:
            widget.styles.opacity = 0.0

            def reveal(target: Any = widget) -> None:
                target.styles.animate(
                    "opacity",
                    1.0,
                    duration=0.22,
                )

            self.set_timer(delay, reveal)

    def _play_scan_pulse(self) -> None:
        screen = self.query_one("#left-screen", Vertical)

        screen.styles.animate(
            "opacity",
            0.75,
            duration=0.08,
        )

        def restore() -> None:
            screen.styles.animate(
                "opacity",
                1.0,
                duration=0.22,
            )

        self.set_timer(0.08, restore)

    @work(exclusive=False)
    async def _load_evo_sprite(self, url: str, target_id: str) -> None:
        pixels = await self._image_to_pixels(url, width=12)
        self.query_one(target_id, Static).update(pixels)

    def _render_sprite(self, data: dict[str, Any]) -> None:
        url = data["shiny_sprite_url"] if self._shiny else data["sprite_url"]
        if not url:
            self.query_one("#sprite-display", Static).update("NO SPRITE")
            return
        self._load_main_sprite(url)

    @work(exclusive=True)
    async def _load_main_sprite(self, url: str) -> None:
        pixels = await self._image_to_pixels(url, width=SPRITE_WIDTH)
        self.query_one("#sprite-display", Static).update(pixels)

    async def _image_to_pixels(self, url: str, width: int) -> Pixels | str:
        try:
            raw = await self.service.fetch_image_bytes(url)
            image = Image.open(BytesIO(raw)).convert("RGBA")

            ratio = image.height / image.width
            height = max(1, int(width * ratio * 0.5))
            image = image.resize((width, height))

            return cast(Pixels, Pixels.from_image(image))

        except (httpx.HTTPError, UnidentifiedImageError, ValueError):
            return "NO SPRITE"


def _build_resize_sequence(width: int, height: int) -> str:
    return f"\x1b[8;{height};{width}t"


def _try_resize_terminal(width: int, height: int) -> None:
    if os.environ.get("TERM") and sys.stdout.isatty():
        try:
            sys.stdout.write(_build_resize_sequence(width, height))
            sys.stdout.flush()
        except OSError as exc:
            logger.debug("Unable to resize terminal: %s", exc)


def main() -> None:
    _try_resize_terminal(200, 80)
    PokedexApp().run(size=(200, 80))
