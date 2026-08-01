from __future__ import annotations

from io import BytesIO

from PIL import Image
from rich_pixels import Pixels

from textual import work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import (
    Footer,
    Header,
    Input,
    OptionList,
    Static,
    TabbedContent,
    TabPane,
)

from pokedex_service import PokedexService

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


class PokedexApp(App):
    CSS_PATH = "pokedex.tcss"

    BINDINGS = [
        ("q", "quit", "Quit"),
        ("r", "refresh", "Refresh"),
        ("s", "toggle_shiny", "Shiny"),
    ]

    def __init__(self) -> None:
        super().__init__()

        self.service = PokedexService()

        self._all_pokemon: list[dict[str, str]] = []
        self._visible_pokemon: list[dict[str, str]] = []
        self._details_cache: dict[str, dict] = {}

        self._current_data: dict | None = None
        self._shiny = False

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)

        with Vertical(id="pokedex-body"):
            with Horizontal(id="pokedex-screen"):
                with Vertical(id="left-screen"):
                    yield Static("POKÉDEX", id="device-title")
                    yield Static("Loading sprite...", id="sprite-display")
                    yield Static("", id="pokemon-name")
                    yield Static("", id="description")

                with Vertical(id="right-screen"):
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
                            yield Input(placeholder="Search Pokémon...", id="search")
                            yield OptionList(id="pokemon-list")

            yield Static("↑ ↓ Navigate   ENTER Select   R Refresh   S Shiny", id="controls")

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

    async def load_pokemon(self) -> None:
        try:
            self._all_pokemon = await self.service.fetch_pokemon_index(limit=251)
            self._visible_pokemon = list(self._all_pokemon)
            self._populate_list()

            if self._visible_pokemon:
                await self.show_pokemon_details(self._visible_pokemon[0]["name"])

        except Exception as exc:
            self.query_one("#description", Static).update(f"Error loading Pokédex: {exc}")

    def _populate_list(self) -> None:
        option = self.query_one("#pokemon-list", OptionList)
        option.clear_options()
        for pokemon in self._visible_pokemon:
            option.add_option(pokemon["name"].title())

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

    async def show_pokemon_details(self, name: str) -> None:
        self._shiny = False
        self.query_one("#sprite-display", Static).update("Loading sprite...")

        if name in self._details_cache:
            data = self._details_cache[name]
        else:
            try:
                data = await self.service.fetch_pokemon_details(name)
            except Exception as exc:
                self.query_one("#description", Static).update(f"Error: {exc}")
                return
            self._details_cache[name] = data

        self._current_data = data
        self._render_details(data)
        self._render_sprite(data)
        self._render_evolution(data)

    def _render_details(self, data: dict) -> None:
        self.query_one("#pokemon-name", Static).update(f"{data['name']}   NO.{data['id']:03}")
        self.query_one("#description", Static).update(data["flavor_text"])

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

    def _render_evolution(self, data: dict) -> None:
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

    @work(exclusive=False)
    async def _load_evo_sprite(self, url: str, target_id: str) -> None:
        pixels = await self._image_to_pixels(url, width=12)
        try:
            self.query_one(target_id, Static).update(pixels)
        except Exception:
            pass

    def _render_sprite(self, data: dict) -> None:
        url = data["shiny_sprite_url"] if self._shiny else data["sprite_url"]
        if not url:
            self.query_one("#sprite-display", Static).update("NO SPRITE")
            return
        self._load_main_sprite(url)

    @work(exclusive=True)
    async def _load_main_sprite(self, url: str) -> None:
        pixels = await self._image_to_pixels(url, width=SPRITE_WIDTH)
        try:
            self.query_one("#sprite-display", Static).update(pixels)
        except Exception:
            pass

    async def _image_to_pixels(self, url: str, width: int) -> Pixels | str:
        try:
            raw = await self.service.fetch_image_bytes(url)
            image = Image.open(BytesIO(raw)).convert("RGBA")

            ratio = image.height / image.width
            height = max(1, int(width * ratio * 0.5))
            image = image.resize((width, height))

            return Pixels.from_image(image)
        except Exception:
            return "NO SPRITE"


def main() -> None:
    PokedexApp().run()


if __name__ == "__main__":
    main()
