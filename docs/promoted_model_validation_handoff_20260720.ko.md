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

### 2026-07-21 재개: 4/40 중간 기록

- GPU 0, ROS domain 150부터 재개했다.
- repetition 1의 A/B/C/D를 모두 완료했다.
- 성공 4/4, 실패 0, timeout 0
- 자동 진행표: `runs/validation_20260720_short_goal_5m_abcd/progress.md`
- 부분 요약: `runs/validation_20260720_short_goal_5m_abcd/summary.md`

| 조건 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 13.300s | 0.4391m | 0.0047rad | 0.0607m | 0.1063rad/s |
| B | 13.650s | 0.4278m | 0.0033rad | 0.0687m | 0.1042rad/s |
| C | 16.000s | 0.4748m | 0.0648rad | 0.0245m | 0.0805rad/s |
| D | 16.467s | 0.4707m | 0.0897rad | 0.0279m | 0.0766rad/s |

아직 조건별 1회 결과이므로 성능 판정에는 사용하지 않는다. batch는 repetition 2부터 계속 실행 중이다.

### 8/40 중간 기록

- repetition 1~2의 A/B/C/D 완료
- 성공 8/8, 실패 0, timeout 0

2회 중앙값:

| 조건 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 13.275s | 0.4375m | 0.0050rad | 0.0618m | 0.1071rad/s |
| B | 13.650s | 0.4290m | 0.0017rad | 0.0682m | 0.1048rad/s |
| C | 16.292s | 0.4719m | 0.0642rad | 0.0276m | 0.0773rad/s |
| D | 16.292s | 0.4766m | 0.0743rad | 0.0223m | 0.0759rad/s |

2회 결과에서도 current-planner 조건 A/B가 빠르고 heading-aware C/D가 stop drift를 줄이는 경향이 보인다. 표본이 적으므로 판정은 10회 완료 후 수행한다.

### 30/40 중간 기록

- repetition 1~7 전체와 repetition 8의 A/B 완료
- 성공 30/30, 실패 0, timeout 0
- A/B 각 8회, C/D 각 7회 누적

누적 중앙값:

| 조건 | 성공 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 8/8 | 13.058s | 0.4360m | 0.0058rad | 0.0629m | 0.1082rad/s |
| B | 8/8 | 12.817s | 0.4356m | 0.0037rad | 0.0619m | 0.1102rad/s |
| C | 7/7 | 16.000s | 0.4748m | 0.0636rad | 0.0245m | 0.0755rad/s |
| D | 7/7 | 15.933s | 0.4747m | 0.0705rad | 0.0246m | 0.0780rad/s |

중간 해석:

- B vs A: 도착 시간 약 1.9% 감소, 위치 오차와 stop drift는 동등, 최종 yaw 오차는 약 36% 감소했다.
- D vs C: 도착 시간·위치 오차·stop drift는 동등하지만 최종 yaw 오차가 약 0.0069rad 증가했다.
- promoted model 자체는 short goal에서도 현재까지 뚜렷한 회귀 없이 동작한다.
- 아직 조건별 10회가 아니므로 최종 승격 판정은 보류한다.

### short_goal_5m 40/40 최종 결과

- A/B/C/D 각 10회, 총 40회
- 성공 40/40, 실패 0, timeout 0

| 조건 | 성공 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 10/10 | 12.850s | 0.4330m | 0.0062rad | 0.0664m | 0.1088rad/s |
| B | 10/10 | 12.817s | 0.4365m | 0.0037rad | 0.0615m | 0.1101rad/s |
| C | 10/10 | 16.025s | 0.4753m | 0.0653rad | 0.0240m | 0.0758rad/s |
| D | 10/10 | 15.917s | 0.4745m | 0.0693rad | 0.0251m | 0.0784rad/s |

- B vs A: 시간 -0.3%, 위치 오차 +0.8%, stop drift -7.4%, yaw 오차 약 40% 감소로 promoted model은 비열화 없이 통과했다.
- D vs C: 시간 -0.7%, 위치 오차 -0.2%, stop drift +4.6%로 동등했고 yaw 오차는 약 0.004rad 증가했다.
- short-goal 모델 비열화 gate는 통과로 판정한다.

### 복합 회전 검증 착수

- path 및 planner 흐름 문서: `docs/full_stack_path_and_complex_scenario_design.ko.md`
- `turn_goal_2x8` 좌표 정의를 실제 `(2,8)`, 목표 yaw 약 76도로 정정했다.
- normal workflow인 `task_id=0`을 사용해 ModeManager를 활성화했다.
- 첫 smoke에서 고정 mode target waypoint 버그를 발견했다.
- local planner lookahead target 수정 후 동일 smoke가 20.967초에 목표 도달했다.
- 다음 실행은 `turn_goal_2x8` A/B/C/D 각 5회다.

### turn_goal_2x8 4/20 중간 기록

- repetition 1의 A/B/C/D 완료
- 성공 4/4, 실패 0, timeout 0
- 모든 조건에서 `spin_turn → ackermann → stop` 전환 후 목표 도달

| 조건 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 19.200s | 0.4560m | 0.0095rad | 0.0888m | 0.0980rad/s |
| B | 19.317s | 0.4609m | 0.0002rad | 0.0854m | 0.0967rad/s |
| C | 22.167s | 0.5163m | 0.0054rad | 0.0337m | 0.0771rad/s |
| D | 22.183s | 0.5222m | 0.0170rad | 0.0264m | 0.0800rad/s |

조건별 1회뿐이므로 모델 승격 판정에는 사용하지 않는다. batch는 repetition 2부터 계속 실행 중이다.

### turn_goal_2x8 20/20 최종 결과

- 완료: 2026-07-21
- A/B/C/D 각 유효 5회, 목표 도달 20/20
- 최종 요약: `runs/validation_20260721_turn_goal_2x8_abcd/summary.md`
- 원시 집계: `runs/validation_20260721_turn_goal_2x8_abcd/summary.json`
- 실행 이력: `runs/validation_20260721_turn_goal_2x8_abcd/progress.md`
- 모든 유효 trial에서 `spin_turn → ackermann → stop` 전환 후 목표 도달

5회 중앙값:

| 조건 | 성공 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 5/5 | 19.200s | 0.4798m | 0.0095rad | 0.0691m | 0.0994rad/s |
| B | 5/5 | 18.667s | 0.4721m | 0.0033rad | 0.0751m | 0.1001rad/s |
| C | 5/5 | 22.167s | 0.5163m | 0.0113rad | 0.0337m | 0.0814rad/s |
| D | 5/5 | 22.183s | 0.5204m | 0.0123rad | 0.0290m | 0.0811rad/s |

해석:

- B vs A: 도착 시간 -2.8%, 위치 오차 -1.6%, yaw 오차 -65%, stop drift +8.7%다. 모델만 교체한 B는 회전 목표에서도 뚜렷한 회귀 없이 통과했다.
- D vs C: 도착 시간은 동등하고 위치 오차 +0.8%, stop drift -13.9%다. yaw 오차 차이는 약 0.0009rad로 절대값이 작다.
- D vs A: stop drift는 약 58% 감소하지만 도착 시간이 약 15.5% 늘어 heading-aware 조합은 기본값으로 승격하지 않는다.
- promoted rover model은 지금까지 대각선, short goal, `(2,8)` 회전 목표에서 모델 비열화 gate를 통과했다. 전체 승격은 `(0,8)`, 좌우 대칭, 동작 primitive와 실제 로봇 시험 전까지 보류한다.

실행 이상 및 조치:

- B repetition 4에서 Isaac Sim 시작이 약 15분 지연되어 batch 제한시간 600초를 초과했다.
- timeout 뒤 Isaac PID `4087182`가 GPU에 남았고, 같은 ROS domain의 후속 실행과 간섭할 수 있어 해당 시험은 무효 처리했다.
- 정확한 soojik 소유 process group만 종료하고 B repetition 4를 GPU 0에서 재실행했으며 정상 목표 도달했다.
- 원 timeout record와 raw run은 감사 이력으로 보존하고, 집계기는 완료된 보충 run만 유효 표본으로 사용했다.
- batch runner가 timeout 시 trial에 SIGTERM을 보내도록 하고, trial runner가 신호를 받으면 자신이 띄운 Isaac/planner/controller/profile process group을 `finally`에서 정리하도록 보강했다.

### turn_goal_0x8 A smoke

- run: `runs/20260721_085937_full_stack_turn_goal_0x8_validation_20260721_turn_goal_0x8_A_smoke`
- 조건: current model, current planner, GPU 0, ROS domain 220
- 결과: `spin_turn → ackermann → stop` 전환 및 목표 도달
- 목표 도달 sim time: 21.167초
- 정지 후 최종 위치 오차: 약 0.521m
- 정지 후 최종 yaw 오차: 약 0.0015rad
- 다음 실행: `turn_goal_0x8` A/B/C/D 각 5회, 총 20회

### turn_goal_0x8 4/20 중간 기록

- repetition 1의 A/B/C/D 완료, 성공 4/4
- 부분 요약: `runs/validation_20260721_turn_goal_0x8_abcd/summary.md`

| 조건 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 21.567s | 0.5132m | 0.0029rad | 0.0823m | 0.0957rad/s |
| B | 20.367s | 0.5160m | 0.0031rad | 0.0813m | 0.1072rad/s |
| C | 25.217s | 0.5597m | 0.0152rad | 0.0382m | 0.0790rad/s |
| D | 26.200s | 0.5638m | 0.0139rad | 0.0349m | 0.0825rad/s |

조건별 1회이므로 판정은 보류한다. repetition 2부터 계속 실행 중이다.

### turn_goal_0x8 12/20 중간 기록 및 재개 사고

- 창 종료 뒤 이전 batch가 계속 실행 중인 상태에서 새 batch를 시작해 repetition 2의 ROS domain이 중복됐다.
- repetition 2 B/C/D와 겹친 repetition 3 A를 `invalid`로 남기고 원시 run은 보존했다.
- 두 batch와 해당 trial process group, 과거 timeout의 잔류 ROS group을 정리했다.
- 동일 batch ID 파일 잠금과 Ctrl+C/예외 시 trial cleanup을 batch runner에 추가했다.
- 단일 batch로 재실행한 뒤 유효 성공 12/12, invalid 4이며 이상 path efficiency는 재발하지 않았다.

유효 3회 중앙값:

| 조건 | 성공 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 3/3 | 21.567s | 0.5132m | 0.0079rad | 0.0829m | 0.0957rad/s |
| B | 3/3 | 20.883s | 0.5160m | 0.0098rad | 0.0813m | 0.1027rad/s |
| C | 3/3 | 25.217s | 0.5607m | 0.0138rad | 0.0377m | 0.0790rad/s |
| D | 3/3 | 25.833s | 0.5562m | 0.0108rad | 0.0434m | 0.0805rad/s |

repetition 4부터 계속 실행 중이며 최종 판정은 조건별 5회 완료 후 수행한다.

### turn_goal_0x8 최종 결과

- A/B/C/D 각 정상 완료 5회, 완료 표본 20개
- 실제 목표 미도달 1회: D repetition 5 첫 실행
- 인프라 무효 5회: 중복 batch 충돌 4회, ROS domain 233 범위 오류 1회
- 최종 요약: `runs/validation_20260721_turn_goal_0x8_abcd/summary.md`
- 전체 실행 이력: `runs/validation_20260721_turn_goal_0x8_abcd/progress.md`

정상 완료 5회 중앙값:

| 조건 | 완료 | 도착 sim time | 최종 위치 오차 | 최종 yaw 오차 | stop drift | 평균 abs yaw command |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 5/5 | 21.567s | 0.5132m | 0.0079rad | 0.0829m | 0.0960rad/s |
| B | 5/5 | 20.883s | 0.5160m | 0.0098rad | 0.0813m | 0.1027rad/s |
| C | 5/5 | 25.600s | 0.5607m | 0.0119rad | 0.0377m | 0.0799rad/s |
| D | 5/5 완료, 1회 추가 실패 | 25.450s | 0.5570m | 0.0108rad | 0.0411m | 0.0825rad/s |

판정:

- B vs A: 도착 시간 -3.2%, 위치 오차 +0.5%, stop drift -1.9%로 promoted model 단독 교체는 비열화 없이 통과했다. yaw 오차는 +0.0019rad지만 절대값이 작다.
- D vs C: 완료 run의 시간 -0.6%, 위치 오차 -0.7%, yaw 오차 -9%, stop drift +9%로 중앙값은 동등하다.
- 다만 D는 첫 repetition 5에서 duration 종료 시 목표까지 0.666m 남아 tolerance 0.60m에 들어오지 못했다. 동일 조건 보충 실행은 성공했으므로 D의 실제 성공률은 5/6(83.3%)이다.
- D vs A는 stop drift를 약 50% 줄이지만 도착 시간이 약 18% 증가하고 1회 미도달까지 있어 heading-aware 조합은 기본값 승격에서 제외한다.
- promoted rover model 자체(B)는 대각선, short goal, `(2,8)`, `(0,8)` 네 시나리오에서 current planner 기준 비열화 gate를 통과했다. 다만 전체 모델 승격은 좌우 대칭·primitive·환경 변화 검증 전까지 보류한다.

추가 하네스 조치:

- CycloneDDS 기본 포트 계산을 고려해 이 batch의 domain 범위를 60–79로 변경했다.
- batch runner는 `ROS_DOMAIN_ID`가 0–232 밖이면 시작 전에 실패시킨다.
- trial runner는 profile process의 반환 코드뿐 아니라 `summary.json.reached_goal_sim_sec`를 확인해 실제 미도달을 실패로 기록한다.
- lifecycle 명령은 ROS daemon 공유 상태를 피하도록 `--no-daemon`을 사용하고 실제 node state를 재확인한다.

## 다음 실행

1. `(2,-8)`, `(0,-8)` 좌우 대칭 목표를 추가한다.
2. 직진/정지, 좌우 원호, S자, 반복 모드 전환 시나리오를 추가한다.
3. 초기 자세·마찰·질량·payload 변화를 넣어 모델 민감도를 검증한다.
4. 장애물 비용 항목을 구현한 뒤 corridor/docking 환경으로 확대한다.
5. 위 gate 통과 후 실제 rover H0~H5 단계 시험으로 넘어간다.

## 알려진 주의사항

- `full_stack_goal_profile.py`의 `summary.json`은 goal 도달을 정확히 기록한다.
- 기존 evaluator는 phase 전환 직전 row 때문에 `reached_goal=false`를 기록할 수 있다.
- 최종 batch 성공 판정은 `summary.json.reached_goal_sim_sec`를 기준으로 한다.
- 다른 사용자 `junh`의 Isaac FMS Sim PID 2960461은 건드리지 않는다.
- 이 프로젝트의 신규 검증 실행은 사용자 지정에 따라 GPU 0을 우선 사용한다.
- GPU/ROS socket 접근은 sandbox 밖 권한이 필요하다.
- 저장소에는 이번 작업 이전부터 다수의 tracked/untracked 변경이 있다. 관련 없는 파일을 함께 stage하지 않는다.
