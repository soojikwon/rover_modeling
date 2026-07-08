# 1단계 Flat Grid Characterization 정리

작성일: 2026-07-06

## 목적

1단계의 목적은 Isaac Sim의 `flat_grid` 환경에서 rover 자체의 입력-응답 특성을
분리해서 측정하는 것입니다. 이 단계에서는 장애물, map, local planner 판단을
의도적으로 제거하고, `/cmd_vel` 명령에 대해 `/motor_driver_node/odom`이 어떻게
반응하는지만 봅니다.

궁극적으로는 이 데이터를 바탕으로 `rover_modeling`의 delay/response 파라미터를
튜닝하고, local planner/MPC prediction이 실제 rover motion에 더 가깝게 예측하게
만드는 것이 목표입니다.

## 테스트 구성

사용한 profile:

```text
/home/soojik/isaacsim/rover_test_harness/config/flat_grid_characterization.json
```

실행 wrapper:

```text
/home/soojik/isaacsim/rover_test_harness/scripts/run_trial.py
```

분석 script:

```text
/home/soojik/isaacsim/rover_test_harness/scripts/analyze_trial.py
```

테스트 환경:

- robot: `rover`
- world: `flat_grid`
- mode: `headless`
- ROS domain: `77`
- bag recording: 비활성화
- command topic: `/cmd_vel`
- odom topic: `/motor_driver_node/odom`
- rtf topic: `/rtf`

기본 실행 명령:

```bash
cd /home/soojik/isaacsim
python3 ./rover_test_harness/scripts/run_trial.py \
  --profile ./rover_test_harness/config/flat_grid_characterization.json \
  --robot rover \
  --world flat_grid \
  --headless \
  --ros-domain-id 77
```

## Scenario 구성

`flat_grid_characterization.json`은 아래 phase를 순서대로 실행합니다.

| phase | 목적 | command |
| --- | --- | --- |
| `settle_initial` | 초기 정지 상태 확인 | `vx=0.0`, `wz=0.0` |
| `vx_step_slow` | 저속 직진 step response | `vx=0.15`, `wz=0.0` |
| `vx_step_nominal` | nominal 직진 step response | `vx=0.30`, `wz=0.0` |
| `stop_after_vx` | 직진 후 정지 응답 | `vx=0.0`, `wz=0.0` |
| `spin_left_step` | 좌회전 spin step response | `vx=0.0`, `wz=0.35` |
| `stop_after_spin_left` | spin 후 정지 응답 | `vx=0.0`, `wz=0.0` |
| `spin_right_step` | 우회전 spin step response | `vx=0.0`, `wz=-0.35` |
| `ackermann_left_transition` | spin에서 Ackermann 주행 전환 | `vx=0.25`, `wz=0.20` |
| `spin_left_transition` | Ackermann에서 spin 전환 | `vx=0.0`, `wz=0.45` |
| `ackermann_right_transition` | spin에서 반대 방향 Ackermann 전환 | `vx=0.25`, `wz=-0.20` |
| `stop_final` | 최종 정지 응답 | `vx=0.0`, `wz=0.0` |
| `settle_zero` | zero command settle | `vx=0.0`, `wz=0.0` |

## 생성되는 산출물

각 trial은 timestamp가 붙은 run directory를 생성하고 아래 파일을 남깁니다.

- `profile.json`: 실행에 사용한 command profile 사본
- `telemetry.csv`: phase별 command, odom, rtf sample
- `summary.json`: 기본 요약값
- `analysis.json`: delay/gain/time-constant 후보값
- `analysis.md`: 사람이 읽기 쉬운 분석 요약
- `trial_manifest.json`: robot/world/domain/return code 등 실행 메타데이터
- `isaacsim.log`: Isaac Sim 실행 로그

분석 전에 반드시 `analysis.md`의 `Quality flags`를 확인해야 합니다.

- `none`: 모델링 후보 데이터로 사용 가능
- `odom_stamp_regression`: odom stamp가 뒤로 돌아간 구간이 있음
- `odom_pose_jump`: pose가 비정상적으로 크게 점프한 구간이 있음

`odom_stamp_regression` 또는 `odom_pose_jump`가 있으면 데이터 연속성이 깨진
것이므로 해당 trial은 모델 튜닝에 사용하지 않습니다.

## 반복 수행 기록

목표는 clean trial 5회를 확보하는 것이었습니다. `Quality flags: none`인 run만
집계에 사용했습니다.

집계 결과 파일:

```text
/home/soojik/isaacsim/rover_test_harness/runs/stage1_flat_grid_aggregate.md
/home/soojik/isaacsim/rover_test_harness/runs/stage1_flat_grid_aggregate.json
```

Accepted clean runs:

- `20260706_062604_flat_grid_characterization`
- `20260706_064311_flat_grid_characterization`
- `20260706_064457_flat_grid_characterization`
- `20260706_064922_flat_grid_characterization`
- `20260706_065110_flat_grid_characterization`

Rejected runs:

- `20260706_061622_flat_grid_characterization`
- `20260706_064614_flat_grid_characterization`
- `20260706_064731_flat_grid_characterization`

Rejected run은 `odom_stamp_regression` 또는 `odom_pose_jump`가 있어 데이터
연속성이 깨졌다고 판단했습니다. 이 run들은 모델 튜닝 통계에 포함하지 않았습니다.

## 후보 선정 기준

파라미터 후보 승격 기준은 아래와 같이 정했습니다.

- 공통: clean run이 최소 5개 이상이어야 함
- 공통: `Quality flags`가 비어 있어야 함
- gain 후보: `CV <= 0.15`, `IQR <= 0.15`, median이 `[0.0, 1.5]` 범위
- delay 후보: `IQR <= 0.5 sec`이고, `CV <= 0.35`이거나 5개 중 4개 이상이
  median 주변 `0.4 sec` 안에 있어야 함
- time constant 후보: `IQR <= 0.25 sec`, 전체 range `<= 0.5 sec`

여기서 `CV`는 표준편차를 median으로 나눈 상대 변동량이고, `IQR`은 25~75%
구간 폭입니다. 평균보다 median/IQR을 우선한 이유는 일부 trial에서 튀는 값이
나와도 중심 경향을 보수적으로 보기 위해서입니다.

## 파라미터 후보로 옮긴 값

아래 값은 5개 clean run 기준에서 후보 승격 기준을 통과했습니다.

후보 파일:

```text
/home/soojik/isaacsim/rover_test_harness/config/rover_model_params_flat_grid_candidate.json
```

| 항목 | 후보값 | 후보가 된 기준 |
| --- | ---: | --- |
| `vx_command_delay_sec` | `2.090 sec` | delay IQR `0.199 sec`, CV `0.297` |
| `wz_command_delay_sec` | `2.022 sec` | delay IQR `0.240 sec`, CV `0.334` |
| `wz_time_constant_sec` | `0.121 sec` | time constant IQR `0.199 sec`, range `0.241 sec` |
| `steady_vx_gain` | `0.934` | gain IQR `0.054`, CV `0.055` |
| `steady_wz_gain` | `0.624` | gain IQR `0.041`, CV `0.085` |
| `ackermann_to_spin` | `0.000 sec` | 5개 clean run 모두 median `0.000 sec` |
| `spin_to_stop` | `2.289 sec` | transition delay IQR `0.123 sec`, CV `0.038` |
| `stop_to_spin` | `2.189 sec` | transition delay IQR `0.222 sec`, CV `0.066` |

이 값들은 `rover_modeling`에 넣어볼 수 있는 첫 후보입니다. 아직 최종 보정값은
아니며, 이후 ground truth 비교와 planner/MPC validation을 거쳐 확정해야 합니다.

## 보류한 값

아래 값은 아직 후보로 옮기지 않습니다.

| 항목 | median | 보류 이유 |
| --- | ---: | --- |
| `vx_time_constant_sec` | `0.241 sec` | range가 `0.904 sec`로 커서 time constant 안정성 기준 미달 |
| `ackermann_to_stop` | `1.486 sec` | clean sample 수가 4개이고 IQR `1.419 sec`로 큼 |
| `spin_to_ackermann` | `0.916 sec` | IQR `0.625 sec`, CV `0.420`으로 delay 안정성 기준 미달 |

보류한 값은 버린 것이 아니라, 다음 단계에서 scenario를 더 분리하거나 ground truth
측정을 추가한 뒤 다시 판단합니다.

## 현재 하네스 상태

현재 하네스는 아래 일을 자동으로 수행합니다.

1. Isaac Sim 실행
2. ROS topic 준비 대기
3. command profile publish
4. telemetry CSV 저장
5. summary JSON 저장
6. trial 후 분석 자동 실행
7. `analysis.json`, `analysis.md` 생성
8. odom stamp regression / pose jump quality flag 계산

## 다음에 할 일

사용자님이 지금 해야 할 일은 크게 두 갈래입니다.

첫째, 후보 파라미터를 `rover_modeling` 쪽 설정으로 옮길 준비를 합니다.

- `rover_model_params_flat_grid_candidate.json`의 후보값을 기준으로 parameter
  mapping을 정합니다.
- 기존 `rover_modeling` 코드가 어떤 parameter 이름과 단위를 기대하는지 확인합니다.
- 바로 확정값으로 넣기보다 `provisional` 설정으로 분리하는 것이 좋습니다.

둘째, 측정 기준을 더 정확하게 만들어야 합니다.

- 현재는 `/motor_driver_node/odom`만 기준으로 분석합니다.
- 다음 단계에서는 Isaac Sim ground truth pose/velocity를 별도 topic 또는 CSV로
  저장하는 것이 좋습니다.
- ground truth와 odom을 비교하면 odom 자체의 필터/모델 영향이 섞였는지 확인할 수
  있습니다.

추천 순서:

1. `rover_modeling`의 현재 parameter 구조와 단위 확인
2. 후보값을 provisional parameter file 또는 launch/config override로 연결
3. Isaac ground truth pose/velocity 저장 방법 확인
4. ground truth 포함 trial 재실행
5. `rover_modeling` prediction과 telemetry를 비교하는 validation script 추가
6. 보류 항목인 `vx_time_constant`, `spin_to_ackermann`을 별도 scenario로 재측정

현재 단계에서 바로 planner/MPC를 수정하기보다는, 반복 측정과 ground truth 추가를
먼저 진행하는 것이 좋습니다.
