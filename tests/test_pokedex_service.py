from pokedex.service import PokedexService
from pokedex.theme import (
    build_list_entry_label,
    build_premium_status_text,
    resolve_list_selection_index,
)


def test_format_quick_facts_includes_metrics_and_abilities() -> None:
    summary = PokedexService.format_quick_facts(
        height=1.7,
        weight=60.5,
        base_experience=64,
        abilities=["Overgrow", "Chlorophyll"],
    )

    assert "1.7 m" in summary
    assert "60.5 kg" in summary
    assert "Base XP 64" in summary
    assert "Overgrow" in summary
    assert "Chlorophyll" in summary


def test_format_compare_summary_includes_stat_values() -> None:
    summary = PokedexService.format_compare_summary(
        left={"name": "Bulbasaur", "types": ["Grass", "Poison"], "stats": [("HP", 45)]},
        right={"name": "Charmander", "types": ["Fire"], "stats": [("HP", 39)]},
    )

    assert "Bulbasaur" in summary
    assert "Charmander" in summary
    assert "HP" in summary
    assert "45" in summary
    assert "39" in summary


def test_build_premium_status_text_formats_a_premium_scan_banner() -> None:
    banner = build_premium_status_text({"name": "pikachu", "types": ["Electric"]})

    assert banner == "LIVE SCAN • Pikachu • Electric"


def test_build_list_entry_label_marks_the_current_selection() -> None:
    label = build_list_entry_label("pikachu", "pikachu")

    assert label == "▶ Pikachu"


def test_resolve_list_selection_index_keeps_the_current_selection_visible() -> None:
    index = resolve_list_selection_index(
        [{"name": "bulbasaur"}, {"name": "pikachu"}, {"name": "charmander"}],
        "pikachu",
    )

    assert index == 1
