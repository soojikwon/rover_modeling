#!/usr/bin/env python3
"""Minimal Isaac Sim cloner check for the GOLE rover USD.

This script does not use ROS 2. It only verifies that the rover USD can be
referenced once, cloned into multiple physics replicas, stepped, and measured.
That is the smallest useful check before moving the same asset into Isaac Lab.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from isaacsim import SimulationApp


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--asset-usd",
        type=Path,
        default=Path("/home/soojik/isaacsim/assets/robots/rover/rover/configuration/rover_physics.usd"),
    )
    parser.add_argument("--num-clones", type=int, default=4)
    parser.add_argument("--spacing", type=float, default=3.0)
    parser.add_argument("--steps", type=int, default=120)
    parser.add_argument("--headless", action="store_true", default=True)
    parser.add_argument("--no-ground", action="store_true", help="Do not create a local static ground collider.")
    parser.add_argument(
        "--renderer",
        default="None",
        help="Renderer passed to SimulationApp. Use None for lightweight physics-only checks.",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/rover_cloner_spawn_check.json"),
    )
    return parser.parse_args()


def get_translation(stage: Any, prim_path: str) -> list[float] | None:
    from pxr import Gf, Usd, UsdGeom

    prim = stage.GetPrimAtPath(prim_path)
    if not prim.IsValid():
        return None
    transform = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
    translation = transform.ExtractTranslation()
    if not isinstance(translation, Gf.Vec3d):
        translation = Gf.Vec3d(translation)
    return [float(translation[0]), float(translation[1]), float(translation[2])]


def create_local_ground(stage: Any, prim_path: str = "/World/Ground") -> str:
    from pxr import Gf, UsdGeom, UsdPhysics

    cube = UsdGeom.Cube.Define(stage, prim_path)
    cube.CreateSizeAttr(1.0)
    cube.AddTranslateOp().Set(Gf.Vec3d(0.0, 0.0, -0.05))
    cube.AddScaleOp().Set(Gf.Vec3f(50.0, 50.0, 0.05))
    prim = cube.GetPrim()
    UsdPhysics.CollisionAPI.Apply(prim)
    return prim_path


def find_articulation_roots(stage: Any, rover_paths: list[str]) -> dict[str, list[str]]:
    from pxr import Usd, UsdPhysics

    result: dict[str, list[str]] = {}
    for rover_path in rover_paths:
        roots: list[str] = []
        root_prim = stage.GetPrimAtPath(rover_path)
        if root_prim.IsValid():
            for prim in Usd.PrimRange(root_prim):
                if prim.HasAPI(UsdPhysics.ArticulationRootAPI):
                    roots.append(str(prim.GetPath()))
        result[rover_path] = roots
    return result


def main() -> int:
    args = parse_args()
    if args.num_clones < 1:
        raise ValueError("--num-clones must be >= 1")
    if not args.asset_usd.exists():
        raise FileNotFoundError(args.asset_usd)

    app_config: dict[str, Any] = {"headless": args.headless}
    if args.renderer:
        app_config["renderer"] = args.renderer
    simulation_app = SimulationApp(app_config)
    try:
        import numpy as np
        from isaacsim.core.api import World
        from isaacsim.core.cloner import GridCloner
        from isaacsim.core.utils.stage import add_reference_to_stage
        from pxr import Usd

        world = World(stage_units_in_meters=1.0)
        stage = world.stage
        ground_path = None
        if not args.no_ground:
            ground_path = create_local_ground(stage)

        base_path = "/World/Rovers"
        source_path = f"{base_path}/Rover_0"
        add_reference_to_stage(usd_path=str(args.asset_usd), prim_path=source_path)

        cloner = GridCloner(spacing=args.spacing)
        rover_paths = cloner.generate_paths(f"{base_path}/Rover", args.num_clones)
        position_offsets = np.array([[0.0, 0.0, 0.15]] * args.num_clones)
        cloner.clone(
            source_prim_path=source_path,
            prim_paths=rover_paths,
            position_offsets=position_offsets,
            replicate_physics=True,
            base_env_path=base_path,
        )

        initial_positions = {
            path: get_translation(stage, f"{path}/base_link") or get_translation(stage, path)
            for path in rover_paths
        }

        world.reset()
        for _ in range(args.steps):
            world.step(render=False)

        final_positions = {
            path: get_translation(stage, f"{path}/base_link") or get_translation(stage, path)
            for path in rover_paths
        }
        articulation_roots = find_articulation_roots(stage, rover_paths)

        summary = {
            "asset_usd": str(args.asset_usd),
            "num_clones_requested": args.num_clones,
            "num_clone_paths": len(rover_paths),
            "steps": args.steps,
            "clone_paths": rover_paths,
            "ground_path": ground_path,
            "initial_positions": initial_positions,
            "final_positions": final_positions,
            "articulation_roots": articulation_roots,
            "status": "passed",
        }

        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        print(json.dumps(summary, indent=2), flush=True)
        return 0
    except Exception as exc:
        summary = {
            "asset_usd": str(args.asset_usd),
            "num_clones_requested": args.num_clones,
            "steps": args.steps,
            "status": "failed",
            "error_type": type(exc).__name__,
            "error": str(exc),
        }
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        print(json.dumps(summary, indent=2), flush=True)
        return 1
    finally:
        simulation_app.close()


if __name__ == "__main__":
    raise SystemExit(main())
