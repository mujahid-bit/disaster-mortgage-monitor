"""Link-preview picture (1200x630) for the live monitor page, redrawn by the daily update.

Shows the disaster with the newest FEMA applications, the one the live page opens on.
Writes briefs/monitor-preview.png from the published aggregate files only.
"""
import json
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

from .config import BRIEFS, RAW, SOURCES

FONTS = Path(__file__).parent / "fonts"
PICTURE = "monitor-preview.png"
PAPER, INK, SOFT, ACCENT, ACCENT_DEEP = "#F5F6F3", "#14212E", "#3B4C5C", "#B0611B", "#8A4B14"
# Same fixed bands as the map on the live page.
BANDS = [(250, "#0B3D5C"), (100, "#1A6C9C"), (50, "#5795BB"), (10, "#9AC0D8"), (1, "#D3E4EE"), (0, "#E6E9E4")]


def band_color(n):
    return next(c for low, c in BANDS if n >= low)


def pick():
    """Folder and summary of the single-state disaster with the newest applications, or None."""
    found = []
    for path in sorted(BRIEFS.glob("*/recovery_summary.json")):
        if not re.search(r"-dr-\d+-[a-z]{2}$", path.parent.name):
            continue
        s = json.loads(path.read_text())
        if s["totals"].get("owners_stranded", 0) > 0 and s["totals"].get("latest_application"):
            found.append((s["totals"]["latest_application"], path.parent, s))
    return max(found, key=lambda f: f[0])[1:] if found else None


def draw(folder, summary, out):
    import geopandas as gpd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    from matplotlib.patches import Rectangle

    state = folder.name[-2:].upper()
    c = pd.read_csv(folder / "recovery_counties.csv", dtype={"fips": str})
    stranded = dict(zip(c["fips"].str.zfill(5), c["owners_stranded"]))
    g = gpd.read_file(RAW / SOURCES["county_shapes"]["file"])
    g = g[g["STUSPS"] == state]
    if g.empty:
        raise ValueError(f"no county outlines for {state}")
    g = g.to_crs(3338 if state == "AK" else g.estimate_utm_crs())
    g["n"] = g["GEOID"].map(stranded).fillna(0)
    state_name = g["STATE_NAME"].iloc[0]

    fig = plt.figure(figsize=(12, 6.3), dpi=100, facecolor=PAPER)
    renderer = fig.canvas.get_renderer()
    fig.add_artist(Rectangle((0, 1 - 12 / 630), 1, 12 / 630, color=ACCENT, lw=0))

    def text(y, s, font, px, color, max_px=590):
        """Text with its baseline y pixels from the top, shrunk if wider than max_px."""
        t = fig.text(64 / 1200, 1 - y / 630, s, color=color, va="baseline",
                     fontproperties=FontProperties(fname=str(FONTS / font)), fontsize=px * 0.72)
        width = t.get_window_extent(renderer).width
        if width > max_px:
            t.set_fontsize(px * 0.72 * max_px / width)

    serif, sans, mono = "IBMPlexSerif-SemiBold.ttf", "IBMPlexSans-Variable.ttf", "IBMPlexMono-Medium.ttf"
    when = datetime.fromisoformat(summary["generated_utc"].replace("Z", "+00:00"))
    name = re.sub(r"\s*\(DR-.*\)$", "", summary["name"])
    text(100, "Disaster Mortgage", serif, 46, INK)
    text(152, "Impact Monitor", serif, 46, INK)
    text(325, f"{int(summary['totals']['owners_stranded']):,}", serif, 168, INK)
    text(384, "stranded homeowners", serif, 35, INK)
    text(430, "Damaged home, no insurance for it,", sans, 24, SOFT)
    text(462, "no FEMA repair money.", sans, 24, SOFT)
    text(495, f"{name}, {state_name} · as of {when:%B} {when.day}, {when.year}", sans, 24, SOFT)
    text(586, "mujahidmerchant.com/monitor · updated daily", mono, 22, ACCENT_DEEP)

    ax = fig.add_axes([660 / 1200, 60 / 630, 492 / 1200, 506 / 630])
    g.sort_values("n").plot(ax=ax, color=[band_color(n) for n in g["n"].sort_values()], edgecolor="white", linewidth=0.8)
    ax.set_axis_off()
    ax.set_aspect("equal")
    ax.set_anchor("N")
    tmp = out.with_suffix(".tmp")
    fig.savefig(tmp, format="png", facecolor=PAPER, metadata={"Software": None})
    plt.close(fig)
    tmp.replace(out)


def make_picture():
    """Redraw the picture; returns its path, or None when there is nothing to show."""
    chosen = pick()
    if chosen is None:
        return None
    out = BRIEFS / PICTURE
    draw(*chosen, out)
    return out
