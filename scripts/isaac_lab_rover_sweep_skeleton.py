#!/usr/bin/env python3
"""Entry point skeleton for a future Isaac Lab parallel rover sweep.

This file intentionally does not fake a working Isaac Lab environment. It
validates the requested sweep configuration and exits with a clear message when
Isaac Lab is not installed.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError(f"expected object JSON: {path}")
    return data


def validate_config(config: dict[str, Any]) -> None:
    required = ("num_envs", "asset_usd", "scenario", "variants")
    missing = [key for key in required if key not in config]
    if missing:
        raise ValueError(f"missing required config keys: {', '.join(missing)}")
    if int(config["num_envs"]) < 1:
        raise ValueError("num_envs must be >= 1")
    if not Path(config["asset_usd"]).exists():
        raise ValueError(f"asset_usd does not exist: {config['asset_usd']}")
    if not isinstance(config["variants"], list) or not config["variants"]:
        raise ValueError("variants must be a non-empty list")


def has_isaac_lab() -> bool:
    return importlib.util.find_spec("isaaclab") is not None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true", help="Validate config without launching simulation.")
    args = parser.parse_args()

    config = load_json(args.config)
    validate_config(config)

    print(f"config: {args.config}")
    print(f"num_envs: {config['num_envs']}")
    print(f"asset_usd: {config['asset_usd']}")
    print(f"scenario: {config['scenario'].get('name', '<unnamed>')}")
    print(f"variants: {len(config['variants'])}")

    if args.dry_run:
        print("status: config validation passed")
        return 0

    if not has_isaac_lab():
        print("status: Isaac Lab is not installed/importable in this Python environment.")
        print("next: install Isaac Lab or use an interim isaacsim.core.cloner prototype.")
        return 2

    print("status: Isaac Lab detected, but the rover environment implementation is not written yet.")
    print("next: implement ManagerBasedEnv/DirectRLEnv with rover USD, direct articulation commands, and vectorized metrics.")
    return 3


if __name__ == "__main__":
    raise SystemExit(main())
