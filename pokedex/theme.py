from __future__ import annotations


def build_list_entry_label(name: str, selected_name: str) -> str:
    label = name.title()
    if label.lower() == selected_name.lower():
        return f"▶ {label}"
    return label


def resolve_list_selection_index(pokemon_list: list[dict[str, str]], selected_name: str) -> int:
    for index, pokemon in enumerate(pokemon_list):
        if pokemon["name"].lower() == selected_name.lower():
            return index
    return 0


def build_premium_status_text(data: dict[str, object]) -> str:
    name = str(data.get("name", "Unknown")).title()

    raw_types = data.get("types")
    if isinstance(raw_types, list):
        type_text = " • ".join(str(type_name).title() for type_name in raw_types)
    else:
        type_text = "Unknown"

    return f"LIVE SCAN • {name} • {type_text}"
