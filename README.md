# production-plots

Decline-curve production charts from monthly well/lease data. Configure inputs in YAML — no code changes when switching basins or file formats.

## Project layout

```text
production-plots/
├── config/                    # Workflow YAML (edit production_workflow.yaml)
├── data/
│   ├── raw/nm/                # NM .mdb / .sqlite archives
│   └── external/              # Symlink or copy large CSVs here
├── output/                    # Generated PNG charts (gitignored)
├── src/production_plots/      # Application code
├── pyproject.toml
└── uv.lock
```

## Setup (uv)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh   # if needed
cd /path/to/new_mex_software
uv sync
```

## Run

```bash
uv run production-plots
# or with a specific config:
uv run production-plots config/octane_nm.example.yaml
```

Charts are written to the path in `output.dir` (default `output/north_dakota/`).

## Configure a basin

Edit `config/production_workflow.yaml`:

| Key | Meaning |
|-----|---------|
| `input.path` | CSV/Excel path (absolute or relative to project root) |
| `input.type` | `csv` or `excel` |
| `output.dir` | e.g. `output/north_dakota` |
| `mapping` | Column names (`tabular`) or `octane_tokens` for legacy Excel |
| `filters.entity_id` | One well API/id, or `null` + `filters.limit` for batches |

See `config/production_workflow.example.yaml` for a template.

### North Dakota CSV

Point `input.path` at your file (or symlink into `data/external/`). Example columns: `API_WELLNO`, `WellName`, `ReportDate`, `Oil`, `Gas`, `Wtr`, `Days`.

### Legacy Octane Excel

Use `mapping.layout: octane_tokens` and place exports under `data/raw/nm/`. See `config/octane_nm.example.yaml`.

## NM well databases

Converted SQLite and source `.mdb` files live in `data/raw/nm/`, including `merged_basins.sqlite` (AllWells + basin tables).

## Development

```bash
uv run python -m production_plots.cli
```
