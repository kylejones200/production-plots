"""Load production data from a YAML workflow config."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from production_plots.paths import find_project_root, resolve_project_path
from production_plots.schema import WellPoint, WellSeries, finalize_series, month_label

OCTANE_MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def load_config(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Config must be a YAML mapping: {path}")
    return data


def default_config_path() -> Path:
    root = find_project_root()
    return root / "config" / "production_workflow.yaml"


def load_wells_from_config(config_path: Path) -> tuple[list[WellSeries], Path, dict[str, Any]]:
    config = load_config(config_path)
    project_root = find_project_root(config_path)

    inp = config.get("input", {})
    out = config.get("output", {})
    mapping = config.get("mapping", {})
    filters = config.get("filters", {})

    input_path = resolve_project_path(project_root, inp["path"])
    output_dir = resolve_project_path(project_root, out.get("dir", "output"))
    layout = mapping.get("layout", "tabular")

    if layout == "octane_tokens":
        wells = _load_octane(input_path, inp, filters)
    elif layout == "tabular":
        wells = _load_tabular(input_path, mapping, inp, filters)
    else:
        raise ValueError(f"Unknown mapping.layout: {layout!r} (use tabular or octane_tokens)")

    return wells, output_dir, config


def _as_text(value: Any) -> str:
    if pd.isna(value):
        return ""
    text = str(value).strip()
    return "" if text.lower() == "nan" else text


def _as_number(value: Any) -> float:
    if pd.isna(value):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).replace(",", "").strip()
    if not text:
        return 0.0
    try:
        return float(text)
    except ValueError:
        return 0.0


def _load_octane(
    input_path: Path,
    inp: dict[str, Any],
    filters: dict[str, Any],
) -> list[WellSeries]:
    sheet = inp.get("sheet", 0)
    df = pd.read_excel(input_path, header=None, sheet_name=sheet)
    wells: list[WellSeries] = []
    current: WellSeries | None = None
    current_year: int | None = None
    entity_filter = filters.get("entity_id")
    limit = filters.get("limit")
    min_months = int(filters.get("min_months", 2))

    for _, row in df.iterrows():
        token = _as_text(row.iloc[0])
        entry = _as_text(row.iloc[1] if len(row) > 1 else "")
        prefix = token[:5]

        if prefix == "Well_":
            if current is not None and current.points:
                wells.append(finalize_series(current))
            current = WellSeries(name=entry or "Unnamed Well", points=[])
            current_year = None
            continue

        if current is None:
            continue

        if prefix == "Total":
            current.total_oil += _as_number(row.iloc[1] if len(row) > 1 else 0)
            current.total_gas += _as_number(row.iloc[2] if len(row) > 2 else 0)
            current.total_water += _as_number(row.iloc[3] if len(row) > 3 else 0)
            current.total_days += _as_number(row.iloc[4] if len(row) > 4 else 0)
            continue

        if prefix == "Year:":
            if entry:
                try:
                    current_year = int(float(entry))
                except ValueError:
                    current_year = None
            continue

        if prefix == "Month":
            continue

        month_number = OCTANE_MONTHS.get(token[:3].lower())
        if month_number is None or current_year is None:
            continue

        current.points.append(
            WellPoint(
                month_label=month_label(current_year, month_number),
                month_number=month_number,
                year=current_year,
                oil=_as_number(row.iloc[1] if len(row) > 1 else 0),
                gas=_as_number(row.iloc[2] if len(row) > 2 else 0),
                water=_as_number(row.iloc[3] if len(row) > 3 else 0),
                days=_as_number(row.iloc[4] if len(row) > 4 else 0),
            )
        )

    if current is not None and current.points:
        wells.append(finalize_series(current))

    return _apply_filters(wells, entity_filter, limit, min_months)


def _load_tabular(
    input_path: Path,
    mapping: dict[str, Any],
    inp: dict[str, Any],
    filters: dict[str, Any],
) -> list[WellSeries]:
    required = ["entity_id", "entity_name", "oil", "gas", "water"]
    for key in required:
        if key not in mapping:
            raise ValueError(f"mapping.{key} is required for tabular layout")

    has_date = "date" in mapping
    has_ym = "year" in mapping and "month" in mapping
    if not has_date and not has_ym:
        raise ValueError("tabular layout needs mapping.date or mapping.year + mapping.month")

    entity_id_col = mapping["entity_id"]
    entity_name_col = mapping["entity_name"]
    oil_col = mapping["oil"]
    gas_col = mapping["gas"]
    water_col = mapping["water"]
    days_col = mapping.get("days")
    date_col = mapping.get("date")
    year_col = mapping.get("year")
    month_col = mapping.get("month")

    usecols = list(
        dict.fromkeys(
            c
            for c in [
                entity_id_col,
                entity_name_col,
                oil_col,
                gas_col,
                water_col,
                days_col,
                date_col,
                year_col,
                month_col,
            ]
            if c
        )
    )

    entity_filter = filters.get("entity_id")
    limit = filters.get("limit")
    min_months = int(filters.get("min_months", 2))
    chunk_rows = int(inp.get("chunk_rows", 250_000))
    input_type = inp.get("type", "csv").lower()

    chunks: list[pd.DataFrame] = []
    if input_type == "csv":
        reader = pd.read_csv(input_path, usecols=usecols, chunksize=chunk_rows, low_memory=False)
        for chunk in reader:
            chunk = _prepare_tabular_chunk(
                chunk, entity_id_col, date_col, year_col, month_col, entity_filter
            )
            if not chunk.empty:
                chunks.append(chunk)
    elif input_type in ("excel", "xlsx", "xls"):
        df = pd.read_excel(input_path, usecols=usecols)
        df = _prepare_tabular_chunk(df, entity_id_col, date_col, year_col, month_col, entity_filter)
        if not df.empty:
            chunks.append(df)
    else:
        raise ValueError(f"Unsupported input.type: {input_type!r}")

    if not chunks:
        return []

    df = pd.concat(chunks, ignore_index=True)
    df[entity_id_col] = df[entity_id_col].astype(str).str.strip()

    agg_spec: dict[str, str] = {
        oil_col: "sum",
        gas_col: "sum",
        water_col: "sum",
        entity_name_col: "first",
    }
    if days_col:
        agg_spec[days_col] = "sum"

    group_cols = [entity_id_col, "year", "month"]
    monthly = df.groupby(group_cols, as_index=False).agg(agg_spec)

    wells: list[WellSeries] = []
    for api_key, group in monthly.groupby(entity_id_col, sort=False):
        group = group.sort_values(["year", "month"])
        if len(group) < min_months:
            continue
        well_name = str(group[entity_name_col].iloc[0]).strip() or api_key
        points: list[WellPoint] = []
        for _, row in group.iterrows():
            yr = int(row["year"])
            mo = int(row["month"])
            points.append(
                WellPoint(
                    month_label=month_label(yr, mo),
                    month_number=mo,
                    year=yr,
                    oil=float(row[oil_col] or 0),
                    gas=float(row[gas_col] or 0),
                    water=float(row[water_col] or 0),
                    days=float(row[days_col] or 0) if days_col else 0.0,
                )
            )
        wells.append(finalize_series(WellSeries(name=well_name, entity_id=api_key, points=points)))
        if limit is not None and len(wells) >= int(limit):
            break

    return wells


def _prepare_tabular_chunk(
    chunk: pd.DataFrame,
    entity_id_col: str,
    date_col: str | None,
    year_col: str | None,
    month_col: str | None,
    entity_filter: Any,
) -> pd.DataFrame:
    if date_col:
        chunk[date_col] = pd.to_datetime(chunk[date_col], errors="coerce")
        chunk = chunk.dropna(subset=[date_col, entity_id_col])
        chunk["year"] = chunk[date_col].dt.year
        chunk["month"] = chunk[date_col].dt.month
    else:
        chunk = chunk.dropna(subset=[year_col, month_col, entity_id_col])
        chunk["year"] = chunk[year_col].astype(int)
        chunk["month"] = chunk[month_col].astype(int)

    if entity_filter is not None:
        filt = str(entity_filter).strip()
        chunk = chunk[chunk[entity_id_col].astype(str).str.strip() == filt]
    return chunk


def _apply_filters(
    wells: list[WellSeries],
    entity_filter: Any,
    limit: Any,
    min_months: int,
) -> list[WellSeries]:
    out: list[WellSeries] = []
    filt = str(entity_filter).strip() if entity_filter is not None else None
    for well in wells:
        if filt and well.entity_id != filt and well.name != filt:
            continue
        if len(well.points) < min_months:
            continue
        out.append(well)
        if limit is not None and len(out) >= int(limit):
            break
    return out


def plot_flags(config: dict[str, Any]) -> dict[str, bool]:
    plots = config.get("plots", {})
    return {
        "monthly_log": plots.get("monthly_log", True),
        "monthly_linear": plots.get("monthly_linear", True),
        "cumulative_log": plots.get("cumulative_log", True),
        "cumulative_linear": plots.get("cumulative_linear", True),
    }
