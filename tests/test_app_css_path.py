from pathlib import Path

from pokedex.app import PokedexApp


def test_css_path_points_to_existing_stylesheet() -> None:
    app = PokedexApp()
    css_paths = app.css_path if isinstance(app.css_path, list) else [app.css_path]

    assert any(
        Path(css_path).exists() for css_path in css_paths
    ), f"Expected stylesheet at one of {css_paths}"
