"""Portfolio-ready Textual Pokédex package."""

from .app import PokedexApp, main
from .service import PokedexService
from .theme import (
    build_list_entry_label,
    build_premium_status_text,
    resolve_list_selection_index,
)

__all__ = [
    "PokedexApp",
    "PokedexService",
    "build_list_entry_label",
    "build_premium_status_text",
    "main",
    "resolve_list_selection_index",
]
