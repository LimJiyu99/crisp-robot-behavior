"""Small YAML configuration helpers used by the public examples."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_config(path: str | Path) -> dict[str, Any]:
    """Read a YAML mapping and resolve path-like top-level values relative to it."""

    config_path = Path(path)
    if not config_path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    if not isinstance(config, dict):
        raise ValueError(f"Configuration must be a YAML mapping: {config_path}")

    for key in ("model_path", "output_dir"):
        value = config.get(key)
        if isinstance(value, str):
            config[key] = config_path.parent / value
    return config


def require_mapping(config: dict[str, Any], key: str) -> dict[str, Any]:
    """Return a named mapping or raise a compact, actionable error."""

    value = config.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"Configuration key '{key}' must be a mapping.")
    return value
