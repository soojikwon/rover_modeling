# Promoted model full-stack 검증 인수인계

- 기준일: 2026-07-20
- branch: `feature/rover_kinematic_model`
- harness: `/home/soojik/isaacsim/rover_test_harness`
- promoted profile: `straight_stop_ackermann_spin_transition_characterized`
- project management policy: `docs/rover_kinematic_model_project_policy.ko.md`

## 완료한 작업

### 대각선 2×2 반복 검증

`diagonal_goal_10m`에서 아래 네 조건을 각 10회 실행했다.

| 조건 | rover model | local planner |
| --- | --- | --- |
| A | current | `predict_time=2.0`, `heading_cost_gain=0.0` |
| B | promoted | `predict_time=2.0`, `heading_cost_gain=0.0` |
| C | current | `predict_time=3.0`, `heading_cost_gain=2.0` |
| D | promoted | `predict_time=3.0`, `heading_cost_gain=2.0` |

- 총 40회 중 40회 목표 도달
- 실패 0, timeout 0
- batch ID: `validation_20260720_diagonal_abcd`
- 진행표: `runs/validation_20260720_diagonal_abcd/progress.md`
- 최종 요약: `runs/validation_20260720_diagonal_abcd/summary.md`
- 원시 집계: `runs/validation_20260720_diagonal_abcd/summary.json`

10회 중앙값:

| 조건 | 성공 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | final stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 10/10 | 24.492s | 0.6317m | 0.0050rad | 0.1148m | 0.0756rad/s |
| B | 10/10 | 24.592s | 0.6301m | 0.0067rad | 0.1175m | 0.0755rad/s |
| C | 10/10 | 26.442s | 0.6998m | 0.0155rad | 0.0489m | 0.0632rad/s |
| D | 10/10 | 26.417s | 0.6995m | 0.0101rad | 0.0495m | 0.0628rad/s |

해석:

- B vs A: 모델만 바꾼 경우 도착 시간 +0.4%, 위치 오차 -0.3%, stop drift +2.4%로 사실상 동등했다.
- D vs C: heading-aware 조건에서 promoted model이 최종 yaw 오차를 약 35% 줄였고 다른 지표는 거의 동일했다.
- D vs A: stop drift는 약 56.9% 감소했지만 도착 시간은 약 7.9%, 위치 오차는 약 10.7% 증가했다.
- 따라서 promoted model 자체는 대각선에서 비열화 없이 동작했지만, `promoted + heading-aware` 조합은 아직 최종 기본값 승격 기준을 통과하지 못했다.

## 하네스 보강

- 재시작 가능한 batch runner 추가
  - `scripts/run_full_stack_validation_batch.py`
- full-stack 결과 집계기 추가
  - `scripts/summarize_full_stack_validation.py`
- 대각선/short-goal batch config 추가
- `short_goal_5m` full-stack profile 추가
- evaluator에 `(5,5)`, `(2,8)`, `(0,8)` goal과 tolerance 추가
- 모든 full-stack goal 시나리오에서 evaluator가 자동 실행되도록 변경

### 프로세스 정리 수정

기존 runner는 `python.sh` 부모만 종료해 실제 Isaac Kit 자식이 GPU에 남았다. 완료 trial마다 GPU 메모리가 약 3.3GB 누적되는 현상이 있었다.

수정 후 sim, local planner, motion controller, profile을 각각 새 process group으로 시작하고, 종료 시 group 전체에 SIGINT→SIGTERM→SIGKILL을 보낸다. 수정 후 이전 trial Kit 프로세스가 남지 않는 것을 `nvidia-smi`로 확인했다.

## short_goal_5m 상태

A 조건 smoke run은 성공했다.

- run: `runs/20260720_083430_full_stack_short_goal_5m_validation_20260720_short5_A_smoke`
- 도착 sim time: 13.517초
- 최종 위치 오차: 약 0.431m
- final stop drift: 0.0648m
- 최종 yaw 오차: 약 0.0031rad

40회 batch는 사용자 요청으로 중단됐으며 완료된 trial은 없다. 관련 프로세스가 남아 있지 않고 progress 파일도 생성되지 않았다.

## 다음 실행

```bash
cd /home/soojik/isaacsim/rover_test_harness
env CUDA_VISIBLE_DEVICES=2 python3 scripts/run_full_stack_validation_batch.py \
  --config config/full_stack_short_goal_5m_abcd_repeat_20260720.json \
  --timeout-sec 600
```

완료 후:

```bash
python3 scripts/summarize_full_stack_validation.py \
  --progress runs/validation_20260720_short_goal_5m_abcd/progress.json \
  --out-json runs/validation_20260720_short_goal_5m_abcd/summary.json \
  --out-md runs/validation_20260720_short_goal_5m_abcd/summary.md
```

그 다음 순서:

1. short_goal 결과의 B vs A, D vs C 비교
2. `turn_goal_2x8` batch config 작성 및 반복
3. `turn_goal_0x8` batch config 작성 및 반복
4. 좌우 대칭 목표 추가
5. 직진/정지, 좌우 원호, S자, 모드 전환 시나리오 추가
6. corridor/docking/payload 환경으로 확대

## 알려진 주의사항

- `full_stack_goal_profile.py`의 `summary.json`은 goal 도달을 정확히 기록한다.
- 기존 evaluator는 phase 전환 직전 row 때문에 `reached_goal=false`를 기록할 수 있다.
- 최종 batch 성공 판정은 `summary.json.reached_goal_sim_sec`를 기준으로 한다.
- 다른 사용자 `junh`의 Isaac FMS Sim PID 2960461은 건드리지 않는다.
- GPU/ROS socket 접근은 sandbox 밖 권한이 필요하다.
- 저장소에는 이번 작업 이전부터 다수의 tracked/untracked 변경이 있다. 관련 없는 파일을 함께 stage하지 않는다.
