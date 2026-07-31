from __future__ import annotations

from rich import box
from rich.console import Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer, Header, Input, OptionList, Static

from pokedex_service import PokedexService


class PokedexApp(App):
    """A premium-inspired Pokémon Pokédex built with Textual."""

    CSS_PATH = "pokedex.tcss"

    BINDINGS = [("q", "quit", "Quit"), ("r", "refresh", "Refresh")]

    def __init__(self) -> None:
        super().__init__()
        self.service = PokedexService()
        self._all_pokemon: list[dict[str, str]] = []
        self._visible_pokemon: list[dict[str, str]] = []
        self._details_cache: dict[str, dict[str, object]] = {}

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Horizontal(id="main-layout"):
            with Vertical(id="sidebar"):
                yield Static("◉ POKÉDEX ◉", classes="brand")
                yield Static("Nintendo-inspired terminal interface", classes="subtitle")
                yield Static("[ A ] SEARCH", classes="button-label")
                yield Input(placeholder="Search Pokémon...", id="search")
                yield Static("[ B ] POKÉMON LIST", classes="button-label")
                yield OptionList(id="pokemon-list")
                yield Static("[ START ] VIEW • [ SELECT ] REFRESH", classes="button-label")
            with Vertical(id="detail-panel"):
                yield Static("◈ DATA SCREEN ◈", classes="screen-title")
                yield Static("Loading Pokémon data...", id="detail-content")
                yield Static("↑ ↓ navigate • ENTER inspect • r refresh", classes="footer-hint")
        yield Footer()

    async def on_mount(self) -> None:
        await self.load_pokemon()

    async def action_refresh(self) -> None:
        await self.load_pokemon()

    async def load_pokemon(self) -> None:
        detail_panel = self.query_one("#detail-content", Static)
        detail_panel.update("Fetching Pokémon data from PokéAPI...")

        try:
            self._all_pokemon = await self.service.fetch_pokemon_index(limit=251)
            self._visible_pokemon = list(self._all_pokemon)
            self._populate_list()

            if self._visible_pokemon:
                await self.show_pokemon_details(self._visible_pokemon[0]["name"])
            else:
                detail_panel.update("No Pokémon found.")
        except Exception as exc:  # pragma: no cover - defensive UI path
            detail_panel.update(f"Unable to load Pokémon data.\n{exc}")

    def _populate_list(self) -> None:
        option_list = self.query_one("#pokemon-list", OptionList)
        option_list.clear_options()

        if not self._visible_pokemon:
            option_list.add_option("No Pokémon found")
            return

        for entry in self._visible_pokemon:
            option_list.add_option(entry["name"].title())

    async def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "search":
            return

        query = event.value.strip().lower()
        if not query:
            self._visible_pokemon = list(self._all_pokemon)
        else:
            self._visible_pokemon = [
                entry for entry in self._all_pokemon if query in entry["name"].lower()
            ]

        self._populate_list()
        if self._visible_pokemon:
            await self.show_pokemon_details(self._visible_pokemon[0]["name"])

    async def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if not self._visible_pokemon:
            return
        index = event.option_index
        if 0 <= index < len(self._visible_pokemon):
            await self.show_pokemon_details(self._visible_pokemon[index]["name"])

    async def show_pokemon_details(self, name: str) -> None:
        detail_panel = self.query_one("#detail-content", Static)
        detail_panel.update("Loading Pokémon details...")

        if name in self._details_cache:
            detail_panel.update(self._build_panel(self._details_cache[name]))
            return

        try:
            detail_data = await self.service.fetch_pokemon_details(name)
            self._details_cache[name] = detail_data
            detail_panel.update(self._build_panel(detail_data))
        except Exception as exc:  # pragma: no cover - defensive UI path
            detail_panel.update(f"Unable to load details for {name.title()}.\n{exc}")

    def _build_panel(self, detail_data: dict[str, object]) -> Panel:
        stats_table = Table(title="Base Stats", box=box.SIMPLE_HEAVY, show_header=True)
        stats_table.add_column("Stat")
        stats_table.add_column("Value")

        for stat_name, stat_value in detail_data["stats"]:
            stats_table.add_row(stat_name, str(stat_value))

        header = Group(
            Text(f"{detail_data['name']}", style="bold #67e8f9"),
            Text(
                f"# {detail_data['id']} • Height: {detail_data['height']} m • Weight: {detail_data['weight']} kg",
                style="#cbd5e1",
            ),
            Text(f"Types: {detail_data['types']}", style="bold #f472b6"),
        )

        summary = Group(
            Text("[ DATA CORE ]", style="bold #38bdf8"),
            Text(str(detail_data["flavor_text"]), style="#f8fafc"),
        )

        sprite_link = Text("[ IMAGE ]", style="bold #f59e0b")
        if detail_data.get("sprite_url"):
            sprite_link = Text.from_markup(
                f"[link={detail_data['sprite_url']}]◉ VIEW IMAGE ◉[/link]"
            )

        content = Group(
            header,
            Text("", style="white"),
            Text("[ STATUS ]", style="bold #f59e0b"),
            summary,
            Text("", style="white"),
            sprite_link,
            Text("", style="white"),
            stats_table,
        )

        return Panel.fit(
            content,
            title="◉ POKÉMON DATA ◉",
            border_style="#38bdf8",
            padding=(1, 2),
        )


def main() -> None:
    PokedexApp().run()


if __name__ == "__main__":
    main()
