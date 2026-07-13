"""Matplotlib styling: a fixed light-gray chart surface with a single-hue
green accent and minimal chrome, so a static chart reads cleanly whether
it's embedded on a light or dark page rather than showing up as a jarring
white or black box.

Every colour below clears a contrast check against SURFACE.
"""
import matplotlib as mpl
from matplotlib.ticker import MaxNLocator

SURFACE = "#dddddd"       # chart background
INK_PRIMARY = "#0b0b0b"   # 14.5:1 vs SURFACE
INK_SECONDARY = "#52514e"  # 5.8:1 vs SURFACE
INK_MUTED = "#676561"      # 4.3:1 vs SURFACE (tick labels)
GRIDLINE = "#a6a59c"       # 1.8:1 vs SURFACE, deliberately subtle but non-zero
BASELINE = "#7f7e77"       # 3.0:1 vs SURFACE (spine + instability line)

ACCENT = "#4a7837"  # single-series green, 3.8:1 vs SURFACE

# One-hue ordinal ramp (light -> dark green) for ordered overlays (c, or a
# swept parameter). Validated against SURFACE: monotone lightness, adjacent
# steps >= 0.06 apart, light end clears 2:1 contrast (2.8:1 here).
ORDINAL_RAMP = ["#5a9142", "#4a7837", "#3a5e2b", "#2a441f", "#1e3016"]

VAR_LABEL = {
    "lambda": "alert arrival rate, λ (alerts/hr)",
    "mu": "per-analyst disposition rate, μ (alerts/hr)",
    "c": "number of triage analysts, c",
    "t": "time threshold, t (hours)",
}


def apply():
    mpl.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
        "svg.fonttype": "none",  # keep text as real <text> in SVG output: selectable, smaller
        "text.color": INK_PRIMARY,
        "axes.edgecolor": BASELINE,
        "axes.labelcolor": INK_SECONDARY,
        "axes.titlesize": 11,
        "axes.grid": False,
        "grid.color": GRIDLINE,
        "grid.linewidth": 0.6,
        "axes.axisbelow": True,
        "xtick.color": INK_MUTED,
        "ytick.color": INK_MUTED,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "xtick.major.size": 3,
        "ytick.major.size": 0,
        "axes.labelsize": 10,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "legend.handlelength": 1.6,
        "lines.linewidth": 2,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
    })


TITLE_X = 0.03  # shared figure-fraction left margin for title, subtitle, and axes


def titled(fig, ax, title, subtitle=None):
    """Headline + smaller context line, both anchored to the same figure-space
    left margin (TITLE_X) so they align with each other regardless of how
    much room the y-axis labels take up inside the axes."""
    fig.text(TITLE_X, 0.96, title, ha="left", va="top",
              fontsize=12, color=INK_PRIMARY, fontweight="bold")
    if subtitle:
        fig.text(TITLE_X, 0.885, subtitle, ha="left", va="top",
                  fontsize=9.5, color=INK_SECONDARY)
    fig.subplots_adjust(top=0.80 if subtitle else 0.86)


def clean(ax):
    """Minimalist chrome shared by every chart: y-axis gridlines only, thin
    and recessive, no x gridlines, and a small fixed number of y-ticks so the
    chart doesn't fill up with ruled lines."""
    ax.grid(False, axis="x")
    ax.grid(True, axis="y", color=GRIDLINE, linewidth=0.6)
    ax.yaxis.set_major_locator(MaxNLocator(5))


def legend_outside(ax, **kwargs):
    """Legend placed clear of the axes (right margin), never over the data,
    always in the same place regardless of which way the lines trend."""
    ax.legend(loc="upper left", bbox_to_anchor=(1.02, 1.0),
              frameon=False, borderaxespad=0, handlelength=1.4, **kwargs)
    ax.figure.subplots_adjust(right=0.78)


def ordinal_colors(n):
    """n colours, monotone light -> dark, one hue (green).

    Up to len(ORDINAL_RAMP), these are the discrete validated steps. Beyond
    that, colours interpolate continuously across the same light-to-dark
    span instead of repeating; a repeat would make two different lines look
    identical. Colour alone gets harder to distinguish as n grows past the
    ramp, which is why ordinal_linestyles exists as a secondary cue.
    """
    ramp = ORDINAL_RAMP
    if n <= 1:
        return [ramp[len(ramp) // 2]]
    if n <= len(ramp):
        idx = [round(i * (len(ramp) - 1) / (n - 1)) for i in range(n)]
        return [ramp[i] for i in idx]
    return [_interp_hex(ramp[0], ramp[-1], i / (n - 1)) for i in range(n)]


def _interp_hex(hex_a, hex_b, t):
    a = tuple(int(hex_a[i:i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(hex_b[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def ordinal_linestyles(n):
    """Solid for n within the validated ramp; cycle dash patterns once colours
    alone stop reliably distinguishing lines (n beyond len(ORDINAL_RAMP))."""
    styles = ["-", "--", "-.", ":"]
    if n <= len(ORDINAL_RAMP):
        return ["-"] * n
    return [styles[(i // len(ORDINAL_RAMP)) % len(styles)] for i in range(n)]
