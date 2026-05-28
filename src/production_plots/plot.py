"""Matplotlib decline-curve chart generation."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt

from production_plots.schema import WellSeries


def safe_name(text: str) -> str:
    keep = []
    for char in text:
        if char.isalnum() or char in ("-", "_"):
            keep.append(char)
        elif char.isspace():
            keep.append("_")
    return "".join(keep).strip("_")[:60] or "well"


def plot_new_production(well: WellSeries, output_dir: Path, use_log: bool) -> Path:
    x = [p.month_label for p in well.points]
    oil = [max(1.0, p.oil) if use_log else p.oil for p in well.points]
    gas = [max(1.0, p.gas) if use_log else p.gas for p in well.points]
    water = [max(1.0, p.water) if use_log else p.water for p in well.points]

    fig, ax = plt.subplots(figsize=(13, 7))
    ax.plot(x, oil, marker="^", linewidth=1.2, color="#2E8B57", label="Oil")
    ax.plot(x, gas, marker="^", linewidth=1.2, color="#B22222", label="Gas")
    ax.plot(x, water, marker="^", linewidth=1.2, color="#1E90FF", label="Water")
    ax.set_xlabel("Time (Month-Year)")
    ax.set_ylabel("Production: Oil(BBLS), Gas(MCF), Water(BBLS)")
    ax.set_title(
        f"Oil & Gas Production {'Logarithmic' if use_log else 'Linear'} Curve\nWell: {well.name}",
        fontsize=13,
    )
    if use_log:
        ax.set_yscale("log")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    stats = (
        f"Total Production\n"
        f"Oil: {well.total_oil:,.0f}\n"
        f"Gas: {well.total_gas:,.0f}\n"
        f"Water: {well.total_water:,.0f}\n"
        f"Days Produced: {well.total_days:,.0f}"
    )
    ax.text(1.01, 0.95, stats, transform=ax.transAxes, va="top", fontsize=10)
    if use_log:
        ax.text(
            0.01,
            0.01,
            "Zero values are shown as 1 for logarithmic continuity.",
            transform=ax.transAxes,
            fontsize=9,
            color="#444444",
        )
    fig.autofmt_xdate(rotation=45, ha="right")
    fig.tight_layout()

    kind = "new_log" if use_log else "new_linear"
    out_path = output_dir / f"{safe_name(well.entity_id or well.name)}_{kind}.png"
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def plot_cumulative_production(well: WellSeries, output_dir: Path, use_log: bool) -> Path:
    x = [p.month_label for p in well.points]
    cum_oil = [max(1.0, p.cum_oil) if use_log else p.cum_oil for p in well.points]
    cum_gas = [max(1.0, p.cum_gas) if use_log else p.cum_gas for p in well.points]

    fig, ax = plt.subplots(figsize=(13, 7))
    ax.plot(x, cum_oil, marker="^", linewidth=1.2, color="#800080", label="Cum. Oil")
    ax.plot(x, cum_gas, marker="^", linewidth=1.2, color="#708090", label="Cum. Gas")
    ax.set_xlabel("Time (Month-Year)")
    ax.set_ylabel("Cumulative Production")
    ax.set_title(
        f"Cum. Oil & Gas Production {'Logarithmic' if use_log else 'Linear'} Curve\nWell: {well.name}",
        fontsize=13,
    )
    if use_log:
        ax.set_yscale("log")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper left")
    stats = (
        f"Total Production\n"
        f"Oil: {well.total_oil:,.0f}\n"
        f"Gas: {well.total_gas:,.0f}\n"
        f"Water: {well.total_water:,.0f}\n"
        f"Days Produced: {well.total_days:,.0f}"
    )
    ax.text(1.01, 0.95, stats, transform=ax.transAxes, va="top", fontsize=10)
    if use_log:
        ax.text(
            0.01,
            0.01,
            "Zero values are shown as 1 for logarithmic continuity.",
            transform=ax.transAxes,
            fontsize=9,
            color="#444444",
        )
    fig.autofmt_xdate(rotation=45, ha="right")
    fig.tight_layout()

    kind = "cum_log" if use_log else "cum_linear"
    out_path = output_dir / f"{safe_name(well.entity_id or well.name)}_{kind}.png"
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def plot_wells(wells: list[WellSeries], output_dir: Path, flags: dict[str, bool]) -> list[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    if not wells:
        raise ValueError("No wells matched filters in config.")

    generated: list[Path] = []
    for well in wells:
        if flags.get("monthly_log", True):
            generated.append(plot_new_production(well, output_dir, use_log=True))
        if flags.get("cumulative_log", True):
            generated.append(plot_cumulative_production(well, output_dir, use_log=True))
        if flags.get("monthly_linear", True):
            generated.append(plot_new_production(well, output_dir, use_log=False))
        if flags.get("cumulative_linear", True):
            generated.append(plot_cumulative_production(well, output_dir, use_log=False))
    return generated
