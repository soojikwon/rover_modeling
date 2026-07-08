#!/usr/bin/env python3
"""Run a configured MPC closed-loop parameter sweep."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


OVERRIDE_ARGS = {
    "steady_vx_gain": "--rover-steady-vx-gain",
    "steady_wz_gain": "--rover-steady-wz-gain",
    "wz_time_constant_sec": "--rover-wz-time-constant-sec",
    "ackermann_to_spin_delay_sec": "--rover-ackermann-to-spin-delay-sec",
    "spin_to_ackermann_delay_sec": "--rover-spin-to-ackermann-delay-sec",
}


def load_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--domain-base", type=int, default=300)
    parser.add_argument("--duration", type=float, default=12.0)
    parser.add_argument("--runs-dir", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/runs"))
    parser.add_argument("--keep-going", action="store_true", help="Continue after a failed trial.")
    parser.add_argument("--dry-run", action="store_true")
    return parser.parse_args()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    args = parse_args()
    config = load_config(args.config)
    runner = Path("/home/soojik/isaacsim/rover_test_harness/scripts/run_mpc_closed_loop_trial.py")
    scenario = config.get("scenario", "straight_characterization")
    headless = bool(config.get("headless", True))
    sim_warmup_sec = float(config.get("sim_warmup_sec", 45.0))
    topic_wait_sec = float(config.get("topic_wait_sec", 120.0))
    variants = config.get("variants", [])
    if not variants:
        raise SystemExit(f"sweep config has no variants: {args.config}")
    total_trials = len(variants) * args.trials
    max_domain_id = args.domain_base + total_trials - 1
    if max_domain_id > 200:
        raise SystemExit(
            "ROS_DOMAIN_ID range is too high for CycloneDDS: "
            f"{args.domain_base}..{max_domain_id}. "
            "Use a lower --domain-base, for example 30 for small sweeps or 40 for 80-run sweeps."
        )

    sweep_id = time.strftime("%Y%m%d_%H%M%S")
    manifest = {
        "sweep_id": sweep_id,
        "config": str(args.config),
        "scenario": scenario,
        "trials_per_variant": args.trials,
        "domain_base": args.domain_base,
        "variants": variants,
        "started_at_epoch": time.time(),
        "runs": [],
    }
    args.runs_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = args.runs_dir / f"sweep_{sweep_id}_{scenario}_manifest.json"

    trial_index = 0
    failures = 0
    for variant in variants:
        label = variant["label"]
        model_profile = variant.get("model_profile", "current")
        overrides = variant.get("overrides", {})
        for trial in range(args.trials):
            domain_id = args.domain_base + trial_index
            trial_index += 1
            command = [
                sys.executable,
                str(runner),
                "--model-profile",
                model_profile,
                "--variant-label",
                label,
                "--duration",
                str(args.duration),
                "--scenario",
                scenario,
                "--ros-domain-id",
                str(domain_id),
                "--sim-warmup-sec",
                str(sim_warmup_sec),
                "--topic-wait-sec",
                str(topic_wait_sec),
            ]
            if headless:
                command.append("--headless")
            for key, value in overrides.items():
                option = OVERRIDE_ARGS.get(key)
                if option is None:
                    raise SystemExit(f"unsupported override key: {key}")
                command.extend([option, str(value)])

            record = {
                "variant_label": label,
                "model_profile": model_profile,
                "trial_index": trial,
                "ros_domain_id": domain_id,
                "command": command,
            }
            print(f"[sweep] variant={label} trial={trial + 1}/{args.trials} domain={domain_id}")
            if args.dry_run:
                record["returncode"] = None
            else:
                result = subprocess.run(command, check=False)
                record["returncode"] = result.returncode
                if result.returncode != 0:
                    failures += 1
                    print(f"[sweep] failed variant={label} trial={trial + 1} returncode={result.returncode}")
                    if not args.keep_going:
                        manifest["runs"].append(record)
                        manifest["finished_at_epoch"] = time.time()
                        manifest["failures"] = failures
                        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
                        return result.returncode
            manifest["runs"].append(record)
            manifest["finished_at_epoch"] = time.time()
            manifest["failures"] = failures
            manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
