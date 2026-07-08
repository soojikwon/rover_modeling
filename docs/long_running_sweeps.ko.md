# Long Running Sweeps

작성일: 2026-07-08

## 목적

수십~수백 회 반복 테스트는 Codex 세션에서 직접 지켜보며 실행하지 않는다. 대신
백그라운드 sweep job으로 실행하고, 완료 후 요약 결과만 분석한다.

## 기본 sweep

설정 파일:

```text
/home/soojik/isaacsim/rover_test_harness/config/straight_vx_gain_sweep.json
```

기본 variant:

| label | model profile | override |
| --- | --- | --- |
| `current` | `current` | 없음 |
| `vx_gain_098` | `candidate_v2` | `steady_vx_gain=0.98` |
| `vx_gain_097` | `candidate_v2` | `steady_vx_gain=0.97` |
| `vx_gain_095` | `candidate_v2` | `steady_vx_gain=0.95` |

## 백그라운드 실행

예: variant 4개를 각각 20회씩, 총 80회 실행:

```bash
cd /home/soojik/isaacsim/rover_test_harness
./scripts/start_detached_sweep.sh ./config/straight_vx_gain_sweep.json 20 40
```

출력으로 `pid`와 `log` 경로가 나온다. 이후 Codex가 붙어 있지 않아도 job은 계속 돈다.

## 진행 확인

```bash
tail -f /home/soojik/isaacsim/rover_test_harness/runs/detached_sweep_<timestamp>.log
```

또는:

```bash
ps -p <pid>
```

## 완료 후 집계

`runs/` 아래에 생성된 sweep manifest를 사용한다.

```bash
cd /home/soojik/isaacsim/rover_test_harness
python3 ./scripts/summarize_mpc_closed_loop_sweep.py \
  --sweep-manifest ./runs/sweep_<timestamp>_straight_characterization_manifest.json \
  --min-valid 10
```

생성되는 파일:

```text
runs/sweep_<timestamp>_current.md/json
runs/sweep_<timestamp>_vx_gain_098.md/json
runs/sweep_<timestamp>_vx_gain_098_vs_current.md/json
...
runs/sweep_<timestamp>_summary.json
```

## ROS_DOMAIN_ID 주의

CycloneDDS는 너무 큰 `ROS_DOMAIN_ID`에서 discovery port가 범위를 초과할 수 있다.
`300`처럼 큰 값은 사용하지 않는다.

권장:

| 실행 규모 | 권장 domain base |
| --- | ---: |
| 4 variants x 3 trials = 12 runs | `30` |
| 4 variants x 20 trials = 80 runs | `40` |

하네스는 sweep 시작 전에 domain 범위를 검사하며, 마지막 domain이 `200`을 넘으면
실행하지 않는다.

## 판단 기준

`steady_vx_gain` 단독 후보를 승격하려면 최소한 아래 조건을 만족해야 한다.

| 기준 | 의미 |
| --- | --- |
| `mean_abs_vx_error_mps`가 current보다 작음 | 직진 속도 오차 개선 |
| `final_delta_radius_m`이 current와 비슷하거나 작음 | 반복성 유지 또는 개선 |
| `total_stop_drift_m`이 current 대비 5% 이상 악화되지 않음 | 정지 안정성 유지 |
| `max_stop_drift_m`이 current 대비 5% 이상 악화되지 않음 | 최악 정지 밀림 방지 |

이 기준을 통과하는 후보가 없으면 `steady_vx_gain` 단독 튜닝은 폐기하고
longitudinal controller tuning으로 이동한다.
