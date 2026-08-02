from pokedex.app import _build_resize_sequence


def test_build_resize_sequence_uses_xterm_resize_sequence() -> None:
    assert _build_resize_sequence(140, 45) == "\x1b[8;45;140t"
