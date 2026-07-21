# Rover Kinematic Model 검증 연구노트

- 작성일: 2026-07-21
- 연구 주제: 로버 운동학 모델 개선 및 Isaac Sim 기반 full-stack 검증
- 관련 브랜치: `feature/rover_kinematic_model`

## 1. 연구요약

Isaac Sim GPU 0에서 대각선·단거리 주행 80회를 수행해 전 회 성공과 모델 비열화 없음을 확인했다. 급회전 시험에서는 고정 waypoint로 인한 모드 재전환 문제를 찾아 lookahead 방식으로 개선했다.

## 2. 연구목적

실제 로버의 직진·정지·조향·제자리 회전 및 주행 모드 전환 특성을 반영한 운동학 모델을 MPC에 적용하고, 기존 모델 대비 주행 성능이 저하되지 않는지 검증하는 것을 목적으로 한다.

최종적으로 시뮬레이션에서 충분히 검증된 모델만 실제 로봇과 회사 `develop` 브랜치에 적용함으로써 모델 변경에 따른 주행 불안정, 목표 위치 오차, 정지 drift 및 모드 전환 실패 위험을 줄이고자 한다.

## 3. 연구내용

### 시험 환경 및 방법

- Isaac Sim, ROS2, local path planner, motion controller 및 MPC가 연결된 full-stack 시험 환경을 구성하였다.
- NVIDIA GPU 0에서 Isaac Sim을 실행하고 각 trial에 독립적인 ROS domain을 사용하였다.
- 현재 모델과 후보 모델을 planner 설정별 A/B/C/D 조건으로 나누어 비교하였다.
  - A: 현재 모델 + 현재 planner
  - B: 후보 모델 + 현재 planner
  - C: 현재 모델 + heading-aware planner
  - D: 후보 모델 + heading-aware planner
- 하네스가 시작 pose와 상대 목표를 이용해 global path를 생성하고, DWA local planner가 local trajectory를 계산한 후 MPC가 `/cmd_vel`을 출력하도록 구성하였다.
- Isaac Sim rover USD, ROS2 기반 `gole_rover`·`gole_plant` 패키지와 자체 제작한 검증 하네스를 활용하였다.

### 반복 주행 결과

- 평면·무장애물 환경에서 대각선 10m 주행 40회와 단거리 5m 주행 40회를 수행하였다.
- 총 80회 모두 목표에 도달했으며 실패와 timeout은 없었다.
- 단거리 시험에서 후보 모델 B는 현재 모델 A 대비 다음 결과를 보였다.
  - 도착 시간: 약 0.3% 감소
  - 최종 위치 오차: 약 0.8% 증가해 사실상 동등
  - 정지 drift: 약 7.4% 감소
  - 최종 yaw 오차: 약 40% 감소
- 후보 운동학 모델은 대각선 및 단거리 시나리오에서 현재 모델 대비 뚜렷한 성능 회귀 없이 동작하였다.
- heading-aware planner는 정지 drift를 줄였지만 도착 시간이 증가해 최종 기본 설정으로 확정하지 않았다.

### 급회전 및 모드 전환 시험

- 전방 2m, 좌측 8m, 최종 yaw 약 76도인 `turn_goal_2x8` 시나리오를 추가하였다.
- normal workflow인 `task_id=0`을 사용해 ModeManager의 `spin_turn → ackermann` 전환을 활성화하였다.
- 최초 smoke 시험에서는 spin 후 약 0.12m 이동한 뒤 다시 spin으로 전환되어 목표에 도달하지 못했다.
- 원인은 local planner가 ModeManager의 목표점으로 항상 global path의 두 번째 고정 waypoint를 사용한 것이었다. 로봇이 해당 점을 지나면 waypoint가 로봇 뒤에 놓이면서 yaw 오차가 다시 증가했다.
- 현재 rover 위치에서 가장 가까운 path index를 찾고, 그 지점에서 0.5m 이상 앞에 있는 waypoint를 ModeManager 목표로 선택하도록 개선하였다.
- 수정 후 동일 smoke 시험에서 `spin_turn → ackermann → stop` 전환이 정상 수행되었으며 20.97초에 목표에 도달하였다.
- 수정 후 최종 위치 오차는 약 0.467m, 최종 yaw 오차는 약 0.0051rad였다.

## 4. 개선 사항 및 향후 계획

- `(2,8)` 및 `(0,8)` 급회전 조건에서 기존·후보 모델을 반복 비교해 spin 및 모드 전환 모델을 검증한다.
- S자, L자, hairpin, 중간 정지·재출발 등 여러 waypoint를 포함한 global path를 추가한다.
- 경로 전체 cross-track error, 최대 overshoot, 모드 전환 횟수와 전환 후 안정화 시간을 평가 지표에 포함한다.
- 현재 DWA의 장애물 비용 계산이 구현되지 않아 장애물을 인식하지 못하므로 LiDAR 또는 local costmap 기반 충돌·안전거리 비용을 추가해야 한다.
- 장애물 기능 구현 후 단일 장애물, 좁은 corridor, offset gate 및 dead-end 순서로 회피 성능을 검증한다.
- 경사, 노면 마찰, wheel slip, payload, 센서 노이즈 및 통신 지연 조건을 추가한다.
- 목표 진입 직전 sample 때문에 evaluator 결과와 실제 목표 도달 판정이 달라지는 경계 문제를 개선한다.
- 복합 시나리오 통과 후 실제 로봇에서 비상정지와 속도 제한을 적용한 단계별 저속 주행 시험을 수행한다.
- 최종 검증을 통과한 제품 코드만 `gole_rover`와 `gole_plant`의 회사 `develop` 병합 대상으로 정리한다.
