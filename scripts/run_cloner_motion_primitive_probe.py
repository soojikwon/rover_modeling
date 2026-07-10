#!/usr/bin/env python3
"""Run a tiny multi-rover motion primitive probe with Isaac Sim GridCloner.

This is an interim step before Isaac Lab. It avoids ROS 2 and directly writes
USD drive targets on each cloned rover so that different open-loop primitives
can be tested in one Isaac Sim process.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from isaacsim import SimulationApp


WHEEL_JOINTS = (
    "front_left_wheel_joint",
    "front_right_wheel_joint",
    "middle_left_wheel_joint",
    "middle_right_wheel_joint",
    "rear_left_wheel_joint",
    "rear_right_wheel_joint",
)

STEER_JOINTS = (
    "front_left_steer_joint",
    "front_right_steer_joint",
    "rear_left_steer_joint",
    "rear_right_steer_joint",
)

PRIMITIVES = {
    "straight": {
        "steer_deg": (0.0, 0.0, 0.0, 0.0),
        "wheel_deg_per_sec": (180.0, 180.0, 180.0, 180.0, 180.0, 180.0),
    },
    "left_curve": {
        "steer_deg": (20.0, 20.0, -20.0, -20.0),
        "wheel_deg_per_sec": (160.0, 160.0, 160.0, 160.0, 160.0, 160.0),
    },
    "right_curve": {
        "steer_deg": (-20.0, -20.0, 20.0, 20.0),
        "wheel_deg_per_sec": (160.0, 160.0, 160.0, 160.0, 160.0, 160.0),
    },
    "spin_left": {
        "steer_deg": (45.0, -45.0, -45.0, 45.0),
        "wheel_deg_per_sec": (-120.0, 120.0, -120.0, 120.0, -120.0, 120.0),
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--asset-usd",
        type=Path,
        default=Path("/home/soojik/isaacsim/assets/robots/rover/rover/configuration/rover_physics.usd"),
    )
    parser.add_argument("--steps", type=int, default=240)
    parser.add_argument("--spacing", type=float, default=3.0)
    parser.add_argument("--settle-steps", type=int, default=60)
    parser.add_argument("--renderer", default="None")
    parser.add_argument("--headless", action="store_true", default=True)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/cloner_motion_primitive_probe.json"),
    )
    return parser.parse_args()


def create_local_ground(stage: Any, prim_path: str = "/World/Ground") -> str:
    from pxr import Gf, UsdGeom, UsdPhysics

    cube = UsdGeom.Cube.Define(stage, prim_path)
    cube.CreateSizeAttr(1.0)
    cube.AddTranslateOp().Set(Gf.Vec3d(0.0, 0.0, -0.05))
    cube.AddScaleOp().Set(Gf.Vec3f(50.0, 50.0, 0.05))
    UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
    return prim_path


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


def set_attr(stage: Any, prim_path: str, attr_name: str, value: float) -> bool:
    prim = stage.GetPrimAtPath(prim_path)
    if not prim.IsValid():
        return False
    attr = prim.GetAttribute(attr_name)
    if not attr:
        return False
    attr.Set(float(value))
    return True


def apply_primitive(stage: Any, rover_path: str, primitive: dict[str, tuple[float, ...]]) -> dict[str, int]:
    counts = {"steer_targets": 0, "wheel_targets": 0}
    for joint_name, target_position in zip(STEER_JOINTS, primitive["steer_deg"]):
        joint_path = f"{rover_path}/joints/{joint_name}"
        if set_attr(stage, joint_path, "drive:angular:physics:targetPosition", target_position):
            counts["steer_targets"] += 1
    for joint_name, target_velocity in zip(WHEEL_JOINTS, primitive["wheel_deg_per_sec"]):
        joint_path = f"{rover_path}/joints/{joint_name}"
        if set_attr(stage, joint_path, "drive:angular:physics:targetVelocity", target_velocity):
            counts["wheel_targets"] += 1
    return counts


def distance_xy(a: list[float] | None, b: list[float] | None) -> float | None:
    if a is None or b is None:
        return None
    return math.hypot(b[0] - a[0], b[1] - a[1])


def main() -> int:
    args = parse_args()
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

        world = World(stage_units_in_meters=1.0)
        stage = world.stage
        ground_path = create_local_ground(stage)

        primitive_names = list(PRIMITIVES)
        base_path = "/World/Rovers"
        source_path = f"{base_path}/Rover_0"
        add_reference_to_stage(usd_path=str(args.asset_usd), prim_path=source_path)

        cloner = GridCloner(spacing=args.spacing)
        rover_paths = cloner.generate_paths(f"{base_path}/Rover", len(primitive_names))
        cloner.clone(
            source_prim_path=source_path,
            prim_paths=rover_paths,
            position_offsets=np.array([[0.0, 0.0, 0.15]] * len(primitive_names)),
            replicate_physics=True,
            base_env_path=base_path,
        )

        world.reset()
        for _ in range(args.settle_steps):
            world.step(render=False)

        start_positions = {
            primitive_name: get_translation(stage, f"{rover_path}/base_link")
            for primitive_name, rover_path in zip(primitive_names, rover_paths)
        }

        applied_targets = {
            primitive_name: apply_primitive(stage, rover_path, PRIMITIVES[primitive_name])
            for primitive_name, rover_path in zip(primitive_names, rover_paths)
        }

        for _ in range(args.steps):
            for primitive_name, rover_path in zip(primitive_names, rover_paths):
                apply_primitive(stage, rover_path, PRIMITIVES[primitive_name])
            world.step(render=False)

        final_positions = {
            primitive_name: get_translation(stage, f"{rover_path}/base_link")
            for primitive_name, rover_path in zip(primitive_names, rover_paths)
        }

        results = {}
        for primitive_name in primitive_names:
            results[primitive_name] = {
                "rover_path": rover_paths[primitive_names.index(primitive_name)],
                "start_position": start_positions[primitive_name],
                "final_position": final_positions[primitive_name],
                "xy_displacement_m": distance_xy(start_positions[primitive_name], final_positions[primitive_name]),
                "applied_targets": applied_targets[primitive_name],
            }

        summary = {
            "asset_usd": str(args.asset_usd),
            "ground_path": ground_path,
            "settle_steps": args.settle_steps,
            "drive_steps": args.steps,
            "primitives": PRIMITIVES,
            "results": results,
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
