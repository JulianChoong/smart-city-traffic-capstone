"""Part 2 – Task 3: Matplotlib visualisations of traffic patterns.

create_all(features, out_dir) saves five figures and logs an INFO line with each file path.
Interpretations are in report.md / part2_report.docx and in README.md.
"""
from __future__ import annotations

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

logger = logging.getLogger(__name__)

# Validated categorical palette (fixed order) and one-hue sequential ramp
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"
INK, INK2, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
SEQ_BLUE = LinearSegmentedColormap.from_list(
    "seq_blue", ["#cde2fb", "#86b6ef", "#3987e5", "#256abf", "#184f95", "#0d366b"])
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def _style(ax, title, xlabel, ylabel):
    ax.set_title(title, loc="left", fontsize=12, color=INK, pad=10)
    ax.set_xlabel(xlabel, color=INK2)
    ax.set_ylabel(ylabel, color=INK2)
    ax.tick_params(colors=INK2)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(GRID)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_facecolor(SURFACE)


def _save(fig, path: Path) -> Path:
    fig.patch.set_facecolor(SURFACE)
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)
    repo = Path(__file__).resolve().parents[1]
    try:
        shown = path.resolve().relative_to(repo).as_posix()
    except ValueError:
        shown = path.as_posix()
    logger.info("Figure saved: %s", shown)
    return path


def fig_hourly_profile(df: pd.DataFrame, out: Path) -> Path:
    """Traffic demand by hour: working days vs weekends vs holidays (mean and interquartile band)."""
    groups = {"Working day": (df["is_weekend"] == 0) & (df["is_holiday"] == 0),
              "Weekend": (df["is_weekend"] == 1) & (df["is_holiday"] == 0),
              "Public holiday": df["is_holiday"] == 1}
    fig, ax = plt.subplots(figsize=(10, 5))
    for (name, mask), color in zip(groups.items(), (BLUE, ORANGE, AQUA)):
        g = df[mask].groupby("hour")["traffic_volume"]
        mean, q1, q3 = g.mean(), g.quantile(0.25), g.quantile(0.75)
        ax.fill_between(mean.index, q1, q3, color=color, alpha=0.15, lw=0)
        ax.plot(mean.index, mean, color=color, lw=2, label=f"{name} (n = {mask.sum():,} h)")
        peak = mean.idxmax()
        ax.annotate(f"{mean.max():,.0f} at {peak:02d}:00", (peak, mean.max()), xytext=(0, 8),
                    textcoords="offset points", ha="center", fontsize=8.5, color=INK2)
    ax.axhline(5500, color=INK2, ls=":", lw=1.2)
    ax.text(10.1, 5560, "Congestion threshold 5,500", fontsize=8.5, color=INK2)
    ax.set_xticks(range(0, 24, 2))
    ax.set_xlim(0, 23)
    _style(ax, "Working days have two commuter peaks; weekends and holidays peak lower, from midday to 16:00",
           "Hour of day", "Traffic volume (vehicles/hour)\nmean line, shaded = 25th-75th percentile")
    ax.legend(frameon=False, loc="upper left")
    return _save(fig, out / "fig1_hourly_profile_daytype.png")


def fig_distribution(df: pd.DataFrame, out: Path) -> Path:
    """Traffic distribution with the quartile thresholds that define the congestion target."""
    v = df["traffic_volume"]
    q = np.quantile(v, [0.25, 0.5, 0.75])
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.hist(v, bins=np.arange(0, 7400, 125), color=BLUE, edgecolor=SURFACE, lw=0.6)
    edges = [0, *q, v.max()]
    labels = ["Low", "Medium", "High", "Severe"]
    ymax = ax.get_ylim()[1]
    for i, (lo, hi) in enumerate(zip(edges[:-1], edges[1:])):
        if i:
            ax.axvline(lo, color=INK, lw=1.2, ls="--")
            ax.text(lo, ymax * 0.97, f" Q{i} = {lo:,.0f}", fontsize=8.5, color=INK, va="top")
        share = ((v > lo) & (v <= hi)).mean() if i else (v <= hi).mean()
        ax.text((lo + hi) / 2, ymax * 0.84, f"{labels[i]}\n{share:.0%}", ha="center", fontsize=9.5, color=INK2)
    _style(ax, "Hourly volume is multi-modal; quartiles split it into four equal-sized congestion classes",
           "Traffic volume (vehicles/hour)", "Number of hours")
    return _save(fig, out / "fig2_volume_distribution_quartiles.png")


def fig_heatmap(df: pd.DataFrame, out: Path) -> Path:
    """Congestion pattern over the week: share of hours in the Severe class (> Q3) by weekday x hour."""
    pivot = (df.assign(severe=(df["congestion_level"] == 3).astype(float))
               .pivot_table(index="day_of_week", columns="hour", values="severe", aggfunc="mean")
               .reindex(index=range(7), columns=range(24)))
    fig, ax = plt.subplots(figsize=(11, 4.4))
    im = ax.imshow(pivot.to_numpy(), aspect="auto", cmap=SEQ_BLUE, vmin=0, vmax=1)
    ax.set_yticks(range(7), DAYS)
    ax.set_xticks(range(24), [f"{h:02d}" for h in range(24)], fontsize=8)
    for (r, c), val in np.ndenumerate(pivot.to_numpy()):
        if val >= 0.5:
            ax.text(c, r, f"{val:.0%}", ha="center", va="center", fontsize=6.5, color="white")
    _style(ax, "Severe congestion (top quartile) is a weekday 06-08 h and 14-17 h phenomenon",
           "Hour of day", "Day of week")
    ax.grid(False)
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    cb.set_label("Share of hours in Severe class", color=INK2)
    cb.outline.set_visible(False)
    return _save(fig, out / "fig3_severe_congestion_heatmap.png")


def fig_weather(df: pd.DataFrame, out: Path) -> Path:
    """Weather vs traffic: raw average vs the like-for-like average within weekday daytime (06-18 h)."""
    keep = df["weather_main"].value_counts()
    keep = keep[keep >= 100].index
    d = df[df["weather_main"].isin(keep)]
    day = d[(d["is_weekend"] == 0) & (d["is_holiday"] == 0) & d["hour"].between(6, 18)]
    raw = d.groupby("weather_main")["traffic_volume"].mean()
    adj = day.groupby("weather_main")["traffic_volume"].mean()
    order = adj.sort_values().index
    y = np.arange(len(order))
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    for ax, series, color, title in ((axes[0], raw, ORANGE, "All hours (confounded by time of day)"),
                                     (axes[1], adj, BLUE, "Working days 06-18 h only (like-for-like)")):
        ax.barh(y, series.reindex(order), color=color, height=0.7)
        for yi, val in zip(y, series.reindex(order)):
            ax.text(val + 40, yi, f"{val:,.0f}", va="center", fontsize=8.5, color=INK2)
        _style(ax, title, "Average traffic volume (vehicles/hour)", "")
        ax.grid(axis="x", color=GRID, lw=0.8)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, series.max() * 1.15)
    axes[0].set_yticks(y, [f"{w} (n={(df['weather_main'] == w).sum():,})" for w in order])
    snow_gap = adj.get("Snow", np.nan) / adj.get("Clear", np.nan) - 1
    fig.suptitle(f"Like-for-like, only snow clearly reduces traffic ({snow_gap:+.0%} vs clear skies); "
                 "the raw averages mostly reflect time of day",
                 x=0.01, ha="left", fontsize=12, color=INK)
    return _save(fig, out / "fig4_weather_impact.png")


def fig_temperature(df: pd.DataFrame, out: Path) -> Path:
    """Temperature vs traffic: density of hours plus the mean volume per 2 °C band."""
    fig, ax = plt.subplots(figsize=(10, 5))
    hb = ax.hexbin(df["temp_c"], df["traffic_volume"], gridsize=60, cmap=SEQ_BLUE, mincnt=1, bins="log")
    bands = pd.cut(df["temp_c"], bins=np.arange(-32, 40, 2))
    m = df.groupby(bands, observed=True)["traffic_volume"].agg(["mean", "size"])
    m = m[m["size"] >= 30]
    centres = [b.mid for b in m.index]
    ax.plot(centres, m["mean"], color=ORANGE, lw=2.2, marker="o", ms=4, label="Mean volume per 2 °C band (n ≥ 30)")
    r = np.corrcoef(df["temp_c"], df["traffic_volume"])[0, 1]
    ax.text(0.01, 0.97, f"Pearson r = {r:.3f} (weak)", transform=ax.transAxes, va="top", fontsize=9.5, color=INK)
    _style(ax, "Temperature barely moves traffic; only the hottest hours (mostly afternoons) run higher",
           "Temperature (°C)", "Traffic volume (vehicles/hour)")
    cb = fig.colorbar(hb, ax=ax, fraction=0.03, pad=0.01)
    cb.set_label("Hours per hexagon (log scale)", color=INK2)
    cb.outline.set_visible(False)
    ax.legend(frameon=True, facecolor=SURFACE, edgecolor=GRID, loc="upper right")
    return _save(fig, out / "fig5_temperature_vs_traffic.png")


def create_all(features: pd.DataFrame, out_dir: Path) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    makers = (fig_hourly_profile, fig_distribution, fig_heatmap, fig_weather, fig_temperature)
    paths = []
    for make in makers:
        try:
            paths.append(make(features, out_dir))
        except (KeyError, ValueError, OSError):
            logger.error("Figure %s could not be created; continuing with the others", make.__name__, exc_info=True)
    return paths
