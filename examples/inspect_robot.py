"""Print and save MuJoCo joint/actuator metadata from a YAML configuration."""

from __future__ import annotations

import argparse
from pathlib import Path

from crisp_utils.config import load_config
from crisp_utils.joint_inspector import format_metadata, inspect_model, save_metadata
from crisp_utils.model_loader import load_model


def main() -> None:
    """Load a configured model, print its metadata, and write metadata.json."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="Path to a robot YAML configuration.")
    parser.add_argument("--output", help="Optional JSON destination overriding config output_dir.")
    args = parser.parse_args()
    config = load_config(args.config)
    session = load_model(config["model_path"])
    metadata = inspect_model(session.model)
    print(format_metadata(metadata))
    output = Path(args.output) if args.output else Path(config["output_dir"]) / "metadata.json"
    print(f"\nSaved metadata: {save_metadata(metadata, output)}")


if __name__ == "__main__":
    main()
