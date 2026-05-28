"""Basin-agnostic monthly production time-series model."""

from __future__ import annotations

from dataclasses import dataclass, field

MONTH_ABBR = ("", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


@dataclass
class WellPoint:
    month_label: str
    month_number: int
    year: int
    oil: float
    gas: float
    water: float
    days: float
    cum_oil: float = 0.0
    cum_gas: float = 0.0


@dataclass
class WellSeries:
    name: str
    points: list[WellPoint] = field(default_factory=list)
    entity_id: str = ""
    total_oil: float = 0.0
    total_gas: float = 0.0
    total_water: float = 0.0
    total_days: float = 0.0


def month_label(year: int, month: int) -> str:
    if 1 <= month <= 12:
        return f"{MONTH_ABBR[month]}-{year}"
    return f"{year}-{month:02d}"


def finalize_series(series: WellSeries) -> WellSeries:
    series.points.sort(key=lambda p: (p.year, p.month_number))
    cum_oil = 0.0
    cum_gas = 0.0
    for point in series.points:
        cum_oil += point.oil
        cum_gas += point.gas
        point.cum_oil = cum_oil
        point.cum_gas = cum_gas
    series.total_oil = sum(p.oil for p in series.points)
    series.total_gas = sum(p.gas for p in series.points)
    series.total_water = sum(p.water for p in series.points)
    series.total_days = sum(p.days for p in series.points)
    return series
