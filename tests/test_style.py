import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import style


def test_ordinal_colors_never_repeats_up_to_a_dozen_lines():
    for n in range(1, 13):
        colors = style.ordinal_colors(n)
        assert len(colors) == n
        assert len(set(colors)) == n, f"duplicate colour among {n} lines: {colors}"


def test_ordinal_colors_within_ramp_are_the_validated_steps():
    assert style.ordinal_colors(5) == style.ORDINAL_RAMP


def test_ordinal_linestyles_are_solid_within_the_validated_ramp():
    n = len(style.ORDINAL_RAMP)
    assert style.ordinal_linestyles(n) == ["-"] * n


def test_ordinal_linestyles_vary_once_colours_start_running_out():
    n = len(style.ORDINAL_RAMP) + 3
    styles = style.ordinal_linestyles(n)
    assert len(set(styles)) > 1
