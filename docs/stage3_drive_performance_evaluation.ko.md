# 3단계 Drive Performance Evaluation 정리

작성일: 2026-07-06

## 먼저 결론

2단계는 지금 상태에서 추가 반복이 꼭 필요하지 않습니다.

이유는 2단계가 Isaac Sim을 새로 돌리는 테스트가 아니라, 1단계에서 확보한 clean
run 5개의 `telemetry.csv`를 다시 읽어서 모델 예측을 비교하는 offline 검증이기
때문입니다. 같은 데이터를 다시 넣으면 같은 결과가 나옵니다.

2단계를 다시 해야 하는 경우는 아래입니다.

- 새로운 trial 데이터를 더 모았을 때
- candidate 모델을 C++ `rover_modeling`에 연결한 뒤 새로 주행 데이터를 얻었을 때
- Stage 1 scenario 자체를 수정했을 때

따라서 지금은 3단계로 넘어가는 것이 맞습니다.

## 3단계의 목적

3단계의 목적은 "모델이 예측을 잘했는가"가 아니라 "실제 주행 결과가 좋아졌는가"를
정량적으로 말할 수 있게 만드는 것입니다.

2단계에서 말할 수 있는 것:

```text
candidate 모델이 기존 모델보다 odom 경로를 더 잘 예측했다.
```

3단계에서 말하고 싶은 것:

```text
candidate 모델을 실제 planner/MPC prediction에 넣었더니
정지 후 밀림, 회전 오차, 반복 주행 편차, 경로 추종 오차가 얼마만큼 줄었다.
```

보고에는 3단계 지표가 더 중요합니다. 사용자님이 말씀하신 것처럼, "모델 예측이
1.4 m에서 1.2 m로 줄었다"보다 "실제 주행에서 정지 후 밀림이 몇 % 줄었다"가 훨씬
설득력이 있습니다.

## 이번에 추가한 평가 script

실행 script:

```text
/home/soojik/isaacsim/rover_test_harness/scripts/evaluate_drive_performance.py
```

결과 파일:

```text
/home/soojik/isaacsim/rover_test_harness/runs/stage3_drive_performance_current.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_drive_performance_current.json
```

실행 명령:

```bash
cd /home/soojik/isaacsim
python3 ./rover_test_harness/scripts/evaluate_drive_performance.py
```

이번 실행에서는 1단계에서 accepted 처리된 clean run 5개를 사용했습니다.

variant 이름:

```text
current_open_loop_flat_grid
```

여기서 `current`는 "현재 저장되어 있는 주행 데이터 기준선"입니다. 아직 candidate
모델을 C++ 주행 코드에 넣고 다시 돌린 결과는 아닙니다.

비교 script:

```text
/home/soojik/isaacsim/rover_test_harness/scripts/compare_drive_performance.py
```

candidate 결과가 생긴 뒤에는 아래처럼 current/candidate를 비교합니다.

```bash
cd /home/soojik/isaacsim
python3 ./rover_test_harness/scripts/compare_drive_performance.py \
  --before-json ./rover_test_harness/runs/stage3_drive_performance_current.json \
  --after-json ./rover_test_harness/runs/stage3_drive_performance_candidate.json
```

## 계산한 지표

| 지표 | 의미 |
| --- | --- |
| `final_displacement_m` | 시작점에서 최종적으로 얼마나 떨어진 곳에 끝났는가 |
| `path_length_m` | 실제로 이동한 총 거리 |
| `median_vx_gain` | 직진 속도 명령 대비 실제 직진 속도 비율 |
| `median_wz_gain` | 회전 속도 명령 대비 실제 회전 속도 비율 |
| `mean_abs_vx_error_mps` | 직진 속도 명령과 실제 속도의 평균 차이 |
| `mean_abs_wz_error_radps` | 회전 속도 명령과 실제 회전 속도의 평균 차이 |
| `total_stop_drift_m` | 정지 명령 구간들에서 밀린 거리의 합 |
| `max_stop_drift_m` | 한 번의 정지 구간에서 가장 많이 밀린 거리 |
| `max_stop_yaw_drift_rad` | 정지 명령 후 가장 많이 돌아간 각도 |
| `final_stop_tail_abs_vx_mps` | 마지막 정지 구간 끝에서 남아 있는 직진 속도 |
| `final_stop_tail_abs_wz_radps` | 마지막 정지 구간 끝에서 남아 있는 회전 속도 |
| `final_delta_radius_m` | 같은 시나리오를 반복했을 때 최종 이동 위치가 얼마나 퍼지는가 |

쉽게 말하면 아래를 보는 것입니다.

- 명령한 만큼 실제로 갔는가
- 명령한 만큼 실제로 돌았는가
- 멈추라고 했을 때 얼마나 더 밀렸는가
- 반복했을 때 비슷한 결과가 나오는가

## 현재 기준선 결과

5회 clean run 기준 median 값입니다.

| 지표 | median |
| --- | ---: |
| 최종 이동 거리 | `1.082 m` |
| 실제 이동 총 거리 | `1.150 m` |
| 직진 속도 gain | `0.934` |
| 회전 속도 gain | `0.624` |
| 직진 속도 평균 오차 | `0.019 m/s` |
| 회전 속도 평균 오차 | `0.113 rad/s` |
| 정지 구간 전체 밀림 | `0.369 m` |
| 정지 구간 1회 최대 밀림 | `0.200 m` |
| 정지 후 최대 yaw drift | `0.178 rad` |
| 최종 이동 위치 반복 편차 median radius | `0.051 m` |
| 최종 이동 위치 반복 편차 max radius | `0.255 m` |

해석:

- 직진 속도는 명령의 약 `93%` 정도까지 나옵니다.
- 회전 속도는 명령의 약 `62%` 정도만 나옵니다.
- 정지 명령 후에도 한 stop phase에서 최대 약 `20 cm` 정도 더 움직입니다.
- 최종 정지 상태의 잔류 속도는 거의 0에 가깝습니다.
- 반복 주행의 중심 편차는 보통 약 `5 cm` 수준이지만, 가장 큰 경우는 약 `25 cm`
  까지 벌어졌습니다.

## 이 결과의 의미

이번 3단계 실행은 "현재 데이터 기준선"을 만든 것입니다.

아직 아래 결론을 말하면 안 됩니다.

```text
candidate 모델을 넣었더니 실제 주행 성능이 좋아졌다.
```

아직 candidate 모델을 실제 C++ 주행 코드에 넣고 같은 scenario를 다시 돌린 것이
아니기 때문입니다.

지금 말할 수 있는 결론은 아래입니다.

```text
current 기준 실제 주행 성능을 비교 가능한 숫자로 정리했다.
이제 candidate 적용 후 같은 숫자를 다시 뽑으면 실제 주행 개선량을 말할 수 있다.
```

## candidate 적용 후 비교 기준

candidate 모델을 `rover_modeling`에 provisional 형태로 연결한 뒤 같은 scenario를
다시 5회 실행합니다. 그 다음 아래 지표를 current 기준선과 비교합니다.

우선순위 높은 보고 지표:

| 지표 | 좋아졌다고 판단하는 방향 |
| --- | --- |
| `total_stop_drift_m` | 작아져야 함 |
| `max_stop_drift_m` | 작아져야 함 |
| `max_stop_yaw_drift_rad` | 작아져야 함 |
| `mean_abs_wz_error_radps` | 작아져야 함 |
| `final_delta_radius_m` | 작아져야 함 |
| `median_wz_gain` | 1.0에 가까워져야 함 |
| `median_vx_gain` | 1.0에 가까워져야 함 |

예시 보고 문장:

```text
candidate 모델 적용 후 flat-grid repeated drive test에서
정지 구간 최대 밀림이 0.200 m에서 0.120 m로 40% 감소했고,
회전 속도 평균 오차가 0.113 rad/s에서 0.070 rad/s로 38% 감소했다.
```

이런 형태가 사용자님이 원하신 "실제 주행에서 어떤 부분이 얼마나 좋아졌는지"에
해당합니다.

## 다음 작업

다음 순서는 아래가 좋습니다.

1. `rover_modeling`에 candidate 파라미터를 provisional 옵션으로 연결합니다.
2. current/candidate를 launch 또는 parameter로 선택할 수 있게 합니다.
3. 같은 `flat_grid_characterization` scenario를 candidate 모델로 5회 반복합니다.
4. `evaluate_drive_performance.py`로 candidate 결과를 계산합니다.
5. current 기준선과 candidate 결과를 비교해서 실제 주행 개선량을 정리합니다.

candidate 결과 계산 예시:

```bash
cd /home/soojik/isaacsim
python3 ./rover_test_harness/scripts/evaluate_drive_performance.py \
  --telemetry <candidate_run_1>/telemetry.csv <candidate_run_2>/telemetry.csv <candidate_run_3>/telemetry.csv <candidate_run_4>/telemetry.csv <candidate_run_5>/telemetry.csv \
  --variant candidate_flat_grid \
  --out-json ./rover_test_harness/runs/stage3_drive_performance_candidate.json \
  --out-md ./rover_test_harness/runs/stage3_drive_performance_candidate.md
```

4단계의 벽/통로 환경은 이 다음입니다. 먼저 flat grid에서 실제 주행 지표가 좋아지는지
확인해야, 벽과 장애물이 있는 환경에서 문제가 생겼을 때 원인을 분리하기 쉽습니다.

## Closed-loop MPC 실행 결과

추가 작성일: 2026-07-08

위의 `current_open_loop_flat_grid` 기준선은 `/cmd_vel`을 직접 publish한 open-loop
결과입니다. 이 방식은 rover 물리 응답을 보기에는 좋지만, `rover_modeling`과 MPC를
거치지 않습니다.

따라서 candidate 모델을 실제 `rover_modeling`/MPC 쪽에 연결한 뒤에는 별도의
closed-loop 테스트를 추가했습니다.

추가한 script:

```text
/home/soojik/isaacsim/rover_test_harness/scripts/mpc_closed_loop_profile.py
/home/soojik/isaacsim/rover_test_harness/scripts/run_mpc_closed_loop_trial.py
/home/soojik/isaacsim/rover_test_harness/scripts/run_mpc_closed_loop_batch.py
```

테스트 방식:

- Isaac Sim `flat_grid` 실행
- `motion_controller_node` 단독 실행
- lifecycle `configure` / `activate`
- `/motor_driver_node/odom`을 `/odom`으로 relay
- `/task_manager_node/robot_info`에 `run` 상태 publish
- `/local_path_planner_node/trajectory`에 `pallet_docking` trajectory publish
- motion_controller/MPC가 만든 `/cmd_vel`로 rover 주행
- telemetry 저장 후 current/candidate 비교

사용한 결과 파일:

```text
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_closed_loop_current_clean5.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_closed_loop_current_clean5.json
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_closed_loop_candidate_clean5.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_closed_loop_candidate_clean5.json
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_closed_loop_clean5_comparison.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_closed_loop_clean5_comparison.json
```

유효 run:

| profile | run 수 | 비고 |
| --- | ---: | --- |
| `current_mpc_closed_loop_flat_grid_clean5` | 5 | odom 유효 run 5개 |
| `candidate_mpc_closed_loop_flat_grid_clean5` | 5 | warmup/topic wait를 늘려 odom 유효 run 5개 확보 |

비교 요약:

| 지표 | current median | candidate median | 해석 |
| --- | ---: | ---: | --- |
| 최종 이동 거리 | `0.592 m` | `0.694 m` | candidate가 더 멀리 진행 |
| path length | `0.592 m` | `0.694 m` | candidate가 더 멀리 진행 |
| 직진 속도 gain | `1.010` | `0.978` | candidate가 1.0보다 약간 낮음 |
| 직진 속도 평균 오차 | `0.004 m/s` | `0.006 m/s` | candidate가 약간 나쁨 |
| 회전 속도 평균 오차 | `0.127 rad/s` | `0.063 rad/s` | candidate가 좋아짐. 단, 유효 count 1 |
| 회전 속도 gain | `4.861` | `2.700` | candidate가 1.0에 가까워짐. 단, 유효 count 1 |
| 최종 이동 위치 반복 편차 | `0.044 m` | `0.045 m` | 거의 동일 |

현재 해석:

```text
candidate provisional 모델은 closed-loop MPC에서 rover를 더 멀리 진행시키고,
일부 회전 관련 지표는 좋아지는 방향을 보였다.
하지만 직진 속도 오차는 약간 나빠졌고, 회전 지표는 유효 sample 수가 부족하다.
따라서 "최종 개선 확정"이 아니라 "candidate가 closed-loop에서 동작함을 확인했고,
추가 시나리오/지표 보강이 필요하다"가 현재 결론이다.
```

주의할 점:

- 이번 closed-loop scenario는 `pallet_docking` trajectory로 MPC 경로를 강제로 태운
  단순 flat-grid 테스트입니다.
- 정지 phase가 따로 없어 stop drift 지표는 의미 있게 측정되지 않았습니다.
- 회전 명령이 충분히 긴 독립 phase로 분리되어 있지 않아 `wz_gain`/`wz_error`는
  유효 count가 낮습니다.
- 처음 candidate 5회는 warmup이 부족해 odom이 비어 있는 run이 섞였고, warmup과
  topic wait를 늘린 뒤 clean run을 다시 확보했습니다.

## Refined closed-loop MPC 실행 결과

추가 작성일: 2026-07-08

위 simple closed-loop 테스트는 MPC를 실제로 태운 첫 확인에는 충분했지만, 어떤 구간이
좋아졌는지 말하기에는 부족했습니다. 그래서 scenario를 아래처럼 분리했습니다.

```text
정지 대기 -> 직진 추종 -> 정지 -> 좌회전 곡선 추종 -> 정지 -> 우회전 곡선 추종 -> 최종 정지
```

추가/수정한 script:

```text
/home/soojik/isaacsim/rover_test_harness/scripts/mpc_closed_loop_profile.py
/home/soojik/isaacsim/rover_test_harness/scripts/run_mpc_closed_loop_trial.py
/home/soojik/isaacsim/rover_test_harness/scripts/run_mpc_closed_loop_batch.py
/home/soojik/isaacsim/rover_test_harness/scripts/evaluate_drive_performance.py
```

사용한 결과 파일:

```text
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_current_clean5.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_current_clean5.json
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_candidate_clean5.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_candidate_clean5.json
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_clean5_comparison.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_clean5_comparison.json
```

유효 run:

| profile | run 수 | 사용 domain |
| --- | ---: | --- |
| `current_refined_stage3_clean5` | 5 | `150`, `151`, `152`, `153`, `154` |
| `candidate_refined_stage3_clean5` | 5 | `155`, `156`, `157`, `158`, `160` |

제외한 run:

| profile | domain | 제외 이유 |
| --- | ---: | --- |
| `candidate` | `159` | odom이 기록되지 않아 실제 주행 지표 계산 불가 |

비교 요약:

| 지표 | current median | candidate median | 변화 | 해석 |
| --- | ---: | ---: | ---: | --- |
| 직진 속도 평균 오차 | `0.023 m/s` | `0.016 m/s` | `31.8%` 개선 | candidate가 명령 속도 크기를 더 잘 맞춤 |
| 직진 속도 gain | `1.081` | `1.069` | `14.1%` 개선 | 1.0에 더 가까워짐 |
| 정지 구간 전체 밀림 | `0.219 m` | `0.215 m` | `1.8%` 개선 | 거의 동일하지만 candidate가 약간 작음 |
| 최종 위치 반복 편차 | `0.226 m` | `0.137 m` | `39.1%` 개선 | candidate가 반복성은 더 좋음 |
| 정지 구간 최대 밀림 | `0.096 m` | `0.096 m` | `0.1%` 악화 | 사실상 동일 |
| 정지 후 최대 yaw drift | `0.006 rad` | `0.014 rad` | `156.0%` 악화 | candidate가 멈춘 뒤 방향 흔들림이 커짐 |
| 회전 속도 평균 오차 | `0.019 rad/s` | `0.040 rad/s` | `114.6%` 악화 | 회전 예측/명령 쪽은 아직 부정확 |

phase별 핵심 변화:

| phase | current | candidate | 해석 |
| --- | ---: | ---: | --- |
| `straight_tracking` vx gain | `1.140` | `1.089` | candidate가 1.0에 가까워짐 |
| `curve_left` vx gain | `1.067` | `1.041` | candidate가 1.0에 가까워짐 |
| `curve_right` vx gain | `1.081` | `1.053` | candidate가 1.0에 가까워짐 |
| `stop_after_curve_left` drift | `0.061 m` | `0.073 m` | candidate가 더 밀림 |
| `stop_final` drift | `0.065 m` | `0.060 m` | candidate가 약간 덜 밀림 |

현재 결론:

```text
candidate provisional 모델은 직진/곡선 구간의 vx 크기 예측과 반복성은 좋아졌다.
하지만 회전 방향 응답과 정지 후 yaw drift는 악화 신호가 있다.
따라서 이 candidate는 최종 채택 모델이 아니라, 다음 candidate를 만들기 위한 중간 후보로 본다.
```

보고할 수 있는 말:

```text
MPC closed-loop flat-grid refined test 5회 비교에서 candidate는
직진 속도 평균 오차를 0.023 m/s에서 0.016 m/s로 약 32% 줄였고,
최종 위치 반복 편차를 0.226 m에서 0.137 m로 약 39% 줄였다.
다만 회전 속도 오차와 정지 후 yaw drift는 악화되어,
다음 후보에서는 yaw/curvature 관련 파라미터를 별도로 보정해야 한다.
```

## 다음 candidate 개선 방향

이번 결과에서 더 좋은 candidate를 만들려면, vx와 wz를 한꺼번에 하나의 모델로
맞추려고 하지 말고 분리해서 봐야 합니다.

1. `vx` 쪽은 candidate 방향을 유지합니다.
   - 근거: `median_vx_gain`이 1.0에 가까워졌고, `mean_abs_vx_error_mps`가 줄었습니다.
   - 유지 후보: `steady_vx_gain`, `vx_time_constant_sec`

2. `wz` 쪽은 현재 candidate를 그대로 신뢰하지 않습니다.
   - 근거: `mean_abs_wz_error_radps`, `median_wz_gain`, `max_stop_yaw_drift_rad`가 악화됐습니다.
   - 다음 작업: 좌회전/우회전 독립 spin 또는 곡률 유지 scenario를 추가해 `wz_gain`, `wz_time_constant_sec`, `yaw damping` 후보를 따로 추정합니다.

3. 정지 후 drift는 별도 braking 모델 후보로 분리합니다.
   - 근거: 전체 stop drift는 거의 비슷하지만 yaw drift가 커졌습니다.
   - 다음 작업: `straight_to_stop`, `curve_to_stop`을 따로 반복해서 감속 지연과 잔류 회전량을 분리 측정합니다.

4. 다음 Stage 3 반복은 "candidate_v2"로 실행합니다.
   - vx candidate는 유지
   - wz candidate는 보수적으로 current에 가깝게 되돌림
   - stop/yaw drift 보정은 별도 파라미터로 추가

이 다음 candidate가 좋아졌다고 판단하려면 최소 기준은 아래입니다.

| 기준 | 통과 조건 |
| --- | --- |
| `mean_abs_vx_error_mps` | current보다 작음 |
| `median_vx_gain` | current보다 1.0에 가까움 |
| `total_stop_drift_m` | current보다 작거나 비슷함 |
| `max_stop_yaw_drift_rad` | current보다 작거나 비슷함 |
| `mean_abs_wz_error_radps` | current보다 작음 |
| `final_delta_radius_m` | current보다 작음 |

즉, 다음 candidate는 "직진은 이미 좋아진 방향을 유지하고, 회전과 정지 yaw drift를
악화시키지 않는 것"이 목표입니다.

## candidate_v2 실행 결과

추가 작성일: 2026-07-08

위 결론을 바탕으로 `candidate_v2`를 추가했습니다.

`candidate_v2`의 의도:

```text
candidate에서 좋아졌던 vx gain 보정은 유지한다.
하지만 candidate에서 악화됐던 wz gain, wz time constant, Ackermann -> spin 지연 변경은 보수적으로 current 쪽으로 되돌린다.
```

코드 변경:

```text
/home/soojik/gole_ws/src/gole_rover/rover_modeling/include/rover_modeling/rover_kinematic_model.hpp
/home/soojik/gole_ws/src/gole_plant/motion_controller/src/motion_controller.cpp
/home/soojik/gole_ws/src/gole_plant/motion_controller/config/motion_controller_params.yaml
/home/soojik/isaacsim/rover_test_harness/scripts/run_mpc_closed_loop_trial.py
```

빌드:

```bash
cd /home/soojik/gole_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select rover_modeling motion_controller
```

빌드는 성공했습니다. 기존 warning만 있고 compile error는 없었습니다.

사용한 결과 파일:

```text
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_candidate_v2_clean5.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_candidate_v2_clean5.json
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_candidate_v2_vs_current.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_candidate_v2_vs_current.json
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_candidate_v2_vs_candidate.md
/home/soojik/isaacsim/rover_test_harness/runs/stage3_mpc_refined_candidate_v2_vs_candidate.json
```

유효 run:

| profile | run 수 | 사용 domain |
| --- | ---: | --- |
| `candidate_v2_refined_stage3_clean5` | 5 | `170`, `171`, `172`, `173`, `174` |

current 대비 candidate_v2 비교:

| 지표 | current median | candidate_v2 median | 변화 | 해석 |
| --- | ---: | ---: | ---: | --- |
| 직진 속도 평균 오차 | `0.023 m/s` | `0.022 m/s` | `5.5%` 개선 | 아주 약하게 개선 |
| 직진 속도 gain | `1.081` | `1.092` | `14.4%` 악화 | 1.0에서 더 멀어짐 |
| 정지 구간 전체 밀림 | `0.219 m` | `0.219 m` | `0.2%` 개선 | 사실상 동일 |
| 정지 구간 최대 밀림 | `0.096 m` | `0.093 m` | `3.0%` 개선 | 약간 개선 |
| 정지 후 최대 yaw drift | `0.006 rad` | `0.010 rad` | `86.7%` 악화 | current보다 아직 나쁨 |
| 회전 속도 평균 오차 | `0.019 rad/s` | `0.030 rad/s` | `64.0%` 악화 | current보다 아직 나쁨 |
| 최종 위치 반복 편차 | `0.226 m` | `0.022 m` | `90.4%` 개선 | 반복성은 크게 좋아짐 |

candidate 대비 candidate_v2 비교:

| 지표 | candidate median | candidate_v2 median | 변화 | 해석 |
| --- | ---: | ---: | ---: | --- |
| 정지 후 최대 yaw drift | `0.014 rad` | `0.010 rad` | `27.0%` 개선 | candidate보다 나아짐 |
| 회전 속도 평균 오차 | `0.040 rad/s` | `0.030 rad/s` | `23.6%` 개선 | candidate보다 나아짐 |
| 최종 위치 반복 편차 | `0.137 m` | `0.022 m` | `84.3%` 개선 | candidate보다 훨씬 안정적 |
| 직진 속도 평균 오차 | `0.016 m/s` | `0.022 m/s` | `38.6%` 악화 | candidate보다 vx는 나빠짐 |
| 정지 구간 전체 밀림 | `0.215 m` | `0.219 m` | `1.7%` 악화 | 거의 비슷하지만 v2가 약간 나쁨 |

현재 결론:

```text
candidate_v2는 candidate에서 보였던 yaw/회전 악화를 일부 줄였다.
특히 반복성은 current와 candidate보다 크게 좋아졌다.
하지만 current와 비교하면 회전 속도 오차와 정지 후 yaw drift는 아직 나쁘다.
따라서 candidate_v2도 최종 채택 후보는 아니며, 다음 단계는 candidate_v3를 바로 만드는 것보다
wz/yaw 전용 데이터를 더 모아 회전 모델을 따로 추정하는 것이 맞다.
```

쉽게 말하면:

```text
candidate는 직진은 꽤 좋아졌지만 회전이 나빠졌다.
candidate_v2는 회전 악화를 조금 줄였지만, 직진 개선도 일부 잃었다.
그래서 이제는 직진과 회전을 한 번에 맞추려고 하지 말고, 회전만 따로 보는 테스트가 필요하다.
```

## 다음 작업: 회전 전용 characterization

다음에는 `candidate_v3`를 바로 찍지 말고, 먼저 회전 전용 데이터를 만들어야 합니다.

필요한 scenario:

| scenario | 목적 |
| --- | --- |
| `spin_left` | 제자리 좌회전 명령 대비 실제 yaw 응답 측정 |
| `spin_right` | 제자리 우회전 명령 대비 실제 yaw 응답 측정 |
| `constant_curve_left` | 주행 중 좌회전 곡률 유지 성능 측정 |
| `constant_curve_right` | 주행 중 우회전 곡률 유지 성능 측정 |
| `curve_to_stop` | 곡선 주행 후 정지했을 때 yaw drift 측정 |

얻어야 하는 값:

| 값 | 의미 |
| --- | --- |
| `steady_wz_gain_left` | 좌회전 명령 대비 실제 회전 속도 비율 |
| `steady_wz_gain_right` | 우회전 명령 대비 실제 회전 속도 비율 |
| `wz_time_constant_sec` | 회전 명령을 넣고 실제 회전이 따라오기까지의 느림 |
| `curve_to_stop_yaw_drift` | 곡선 후 정지할 때 남는 회전량 |
| `wz_deadband` | 너무 작은 회전 명령이 실제로는 거의 움직이지 않는 구간 |

candidate_v3의 최소 목표:

| 기준 | 목표 |
| --- | --- |
| `mean_abs_vx_error_mps` | current 이하 |
| `mean_abs_wz_error_radps` | current 이하 |
| `max_stop_yaw_drift_rad` | current 이하 |
| `final_delta_radius_m` | current보다 작음 |
| `total_stop_drift_m` | current와 비슷하거나 작음 |

즉, 다음 단계는 "candidate_v2를 조금 더 튜닝"이 아니라
"회전 전용 테스트 하네스를 추가해서 wz/yaw 파라미터를 따로 얻는 것"입니다.
