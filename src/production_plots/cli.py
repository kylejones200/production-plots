"""CLI entry point for production plotting workflow."""

from __future__ import annotations

import argparse
from pathlib import Path

from production_plots.plot import plot_wells
from production_plots.workflow import default_config_path, load_wells_from_config, plot_flags


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate decline-curve plots from config/production_workflow.yaml",
    )
    parser.add_argument(
        "config",
        nargs="?",
        type=Path,
        default=None,
        help="Workflow YAML path (default: config/production_workflow.yaml)",
    )
    args = parser.parse_args()

    config_path = args.config or default_config_path()
    wells, output_dir, config = load_wells_from_config(config_path)
    flags = plot_flags(config)
    generated = plot_wells(wells, output_dir, flags)

    name = config.get("workflow", {}).get("name", "workflow")
    print(f"[{name}] Plotted {len(wells)} well(s), {len(generated)} chart(s) -> {output_dir}")
    for path in generated:
        print(f"  {path}")


if __name__ == "__main__":
    main()
