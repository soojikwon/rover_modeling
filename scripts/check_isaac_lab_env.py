#!/usr/bin/env python3
"""Check whether this Isaac Sim Python can import Isaac Lab modules."""

from __future__ import annotations

import importlib.util
import platform
import sys
from pathlib import Path


MODULES = (
    "isaaclab",
    "isaaclab.app",
    "isaaclab.sim",
    "isaaclab.assets",
    "isaaclab.envs",
    "omni.isaac.lab",
)


def find_module(name: str) -> str:
    try:
        spec = importlib.util.find_spec(name)
    except ModuleNotFoundError:
        return "missing"
    if spec is None:
        return "missing"
    origin = spec.origin or "namespace"
    return f"found ({origin})"


def main() -> int:
    print("python:", sys.executable)
    print("python_version:", platform.python_version())
    print("cwd:", Path.cwd())
    print("")
    missing_required = False
    for module_name in MODULES:
        status = find_module(module_name)
        print(f"{module_name}: {status}")
        if module_name.startswith("isaaclab") and status == "missing":
            missing_required = True

    print("")
    if missing_required:
        print("status: Isaac Lab is not importable from this Python environment.")
        print("next: install/clone Isaac Lab, then run this script through Isaac Sim python.sh again.")
        return 2

    print("status: Isaac Lab imports are available.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
