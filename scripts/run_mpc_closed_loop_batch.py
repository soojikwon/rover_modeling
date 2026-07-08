#!/usr/bin/env python3
"""Run repeated current/candidate MPC closed-loop trials."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles", nargs="+", default=["current", "candidate"])
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--duration", type=float, default=12.0)
    parser.add_argument("--scenario", choices=["simple", "refined_stage3", "straight_characterization"], default="simple")
    parser.add_argument("--sim-warmup-sec", type=float)
    parser.add_argument("--topic-wait-sec", type=float)
    parser.add_argument("--domain-base", type=int, default=100)
    parser.add_argument("--headless", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    runner = Path("/home/soojik/isaacsim/rover_test_harness/scripts/run_mpc_closed_loop_trial.py")
    trial_index = 0
    for profile in args.profiles:
        for trial in range(args.trials):
            domain_id = args.domain_base + trial_index
            trial_index += 1
            command = [
                sys.executable,
                str(runner),
                "--model-profile",
                profile,
                "--duration",
                str(args.duration),
                "--scenario",
                args.scenario,
                "--ros-domain-id",
                str(domain_id),
            ]
            if args.headless:
                command.append("--headless")
            if args.sim_warmup_sec is not None:
                command.extend(["--sim-warmup-sec", str(args.sim_warmup_sec)])
            if args.topic_wait_sec is not None:
                command.extend(["--topic-wait-sec", str(args.topic_wait_sec)])
            print(f"[batch] profile={profile} trial={trial + 1}/{args.trials} domain={domain_id}")
            result = subprocess.run(command, check=False)
            if result.returncode != 0:
                print(f"[batch] failed profile={profile} trial={trial + 1} returncode={result.returncode}")
                return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
