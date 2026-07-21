# Full-stack path 흐름과 복합 시나리오 설계

- 기준일: 2026-07-21
- 대상: `rover_kinematic_model` Isaac Sim full-stack 검증
- 현재 실행 브랜치: `feature/rover_kinematic_model`

## 현재 테스트의 입력은 무엇인가

현재 하네스는 시작점과 종료점만 local planner에 전달하지 않는다. `full_stack_goal_profile.py`가 첫 odometry를 시작점으로 잡고, 시나리오에 정의된 상대 목표를 odom 좌표계로 변환한 뒤 시작점부터 목표점까지 여러 pose로 샘플링한 `GlobalPathInfo.path`를 만든다.

예를 들어 `short_goal_5m`은 시작 자세 기준 전방 5m, 좌측 5m의 목표와 45도 최종 yaw를 사용한다. 시작점과 목표 사이의 위치와 yaw를 선형 보간해 48개의 global path pose를 생성한다.

따라서 현재 검증은 다음 두 극단의 중간 형태다.

- 목표점만 주고 global planner가 장애물을 고려해 경로를 탐색하는 완전 자율 경로 생성은 아니다.
- 미리 정한 trajectory를 motion controller에 직접 넣는 단순 line follower 시험도 아니다.
- 하네스가 기준 global path를 제공하고, 실제 `local_path_planner`가 로봇 상태에 따라 local trajectory를 매 주기 다시 생성한다.

## 실행 중 데이터 흐름

```text
Isaac Sim rover
  └─ /motor_driver_node/odom
       └─ full_stack_goal_profile
            ├─ 시작 pose + 시나리오 상대 목표로 GlobalPathInfo 생성
            └─ /global_path_planner_node/global_path_info
                 └─ local_path_planner (DWA, 20 Hz)
                      ├─ global path를 현재 pose 기준으로 transform/prune
                      ├─ dynamic window 안의 (v, omega) 후보 trajectory 예측
                      ├─ goal + speed + path + heading cost 평가
                      └─ /local_path_planner_node/trajectory
                           └─ motion_controller
                                ├─ trajectory와 /odom으로 MPC 계산
                                └─ /cmd_vel
                                     └─ Isaac Sim rover
```

`full_stack_goal_profile`은 local trajectory와 `/cmd_vel`을 구독해 기록만 하며, motion controller용 trajectory를 직접 발행하지 않는다.

## 현재 path의 의미

기존 goal 시나리오의 global path 위치는 시작점과 목표점을 잇는 직선이다. 대각선 목표에서도 공간적으로는 직선이며, 각 pose의 yaw도 시작 yaw에서 목표 yaw까지 선형 보간한다.

DWA는 이 직선을 그대로 출력하지 않는다. 현재 속도와 가속도 제한에서 여러 짧은 예측 궤적을 생성하고 다음 비용의 합이 가장 작은 local trajectory를 선택한다.

- goal cost: 예측 끝점과 local goal 사이 거리
- speed cost: 목표 속도와 예측 속도 차이
- path cost: 예측 궤적과 global path 사이 평균 거리
- heading cost: 예측 끝 yaw와 goal 방향 차이
- obstacle cost: 현재 구현에서는 항상 0

선택된 local trajectory를 motion controller의 MPC가 추종하고 `/cmd_vel`을 생성한다.

## ModeManager가 우회된 기존 검증

기존 대각선과 short-goal batch는 `task_id=1`을 사용했다. local planner는 task ID 1/2/3을 docking workflow로 간주해 upstream `ackermann` 요청을 그대로 유지한다. 따라서 해당 결과는 promoted profile의 직진·정지·Ackermann 부분은 검증하지만 spin 및 Ackermann↔spin 전환 부분을 직접 검증하지 않는다.

새 회전 batch는 `task_id=0`을 사용한다. normal workflow에서 ModeManager는 가까운 path waypoint 방향 오차가 45도보다 크면 `spin_turn`, 5도 이하가 되면 `linear`, 그 사이는 `ackermann`을 선택한다.

## 다음 복합도 단계

### 1. 급회전과 모드 전환

| 시나리오 | 상대 목표 | 초기 방향 오차 | 기대 동작 |
| --- | --- | ---: | --- |
| `turn_goal_2x8` | 전방 2m, 좌측 8m | 약 76도 | spin 후 linear/Ackermann 전환 |
| `turn_goal_0x8` | 전방 0m, 좌측 8m | 90도 | spin 후 직선 주행 전환 |

기존 코드의 `turn_goal_2x8`은 문서와 달리 전방 8m, 좌측 2m로 뒤집혀 있었다. 2026-07-21에 전방 2m, 좌측 8m로 수정했다. 두 시나리오는 current/promoted model과 두 planner 설정을 각각 5회 실행한다.

### 2. 여러 waypoint path

회전 목표 통과 후 다음 global path generator를 추가한다.

- 좌우 S자: 곡률 부호가 바뀌는 연속 path
- L자: 직선 후 90도 코너
- hairpin: 135도 이상 방향 전환
- stop-and-go: 경로 중간 정지 후 재출발
- spin→Ackermann→spin: 한 run에서 여러 모드 전환

이 단계에서는 경로 전체 cross-track error, 구간별 yaw error, 최대 overshoot, 모드 전환 횟수와 전환 후 안정화 시간을 평가한다.

## 장애물 검증의 현재 한계

현재 DWA의 `calculateObstacleCost()`는 TODO이며 항상 0을 반환한다. local planner에는 LaserScan header와 obstacle parameter가 일부 준비되어 있지만 실제 scan/costmap을 비용 계산에 사용하지 않는다. 따라서 지금 USD에 상자나 벽을 배치해도 planner는 이를 보고 우회하지 않는다.

현 상태에서 가능한 장애물 시험은 충돌 여부를 확인하는 negative test뿐이며, 이를 장애물 회피 검증이라고 부르면 안 된다.

의미 있는 장애물 회피 검증 순서:

1. Isaac Sim에 고정 box/wall prim과 lidar를 배치한다.
2. lidar scan 또는 local costmap이 ROS2로 정상 발행되는지 검증한다.
3. local planner가 장애물 입력을 구독하고 예측 trajectory와 장애물 사이 clearance를 계산하도록 구현한다.
4. 충돌 trajectory에는 무한대 비용, 안전거리 이내에는 거리 기반 비용을 적용한다.
5. 빈 환경 회귀 테스트 후 단일 장애물, corridor, offset gate, dead-end 순서로 확대한다.
6. 성공률뿐 아니라 minimum clearance, collision, replan 횟수, 정체 시간도 기록한다.

## 승격 판정에서의 위치

- 직선 goal 검증: 모델 비열화 screening
- 급회전/모드 전환: promoted spin 및 transition submodel 검증
- S자/L자: 연속 곡률과 local trajectory 추종 일반화
- 장애물/corridor: perception-planning-control 통합 검증
- 실제 로봇: actuator, 마찰, 지연, localization 오차가 포함된 최종 검증

promoted model의 회사 `develop` 승격은 최소한 급회전·모드 전환과 여러 waypoint path까지 통과한 뒤 판단한다. 장애물 회피 기능 자체가 이번 모델 변경의 직접 범위가 아니라면 별도 기능 브랜치로 구현하되, 실제 로봇 주행 전 full-stack safety gate에는 포함한다.

## 2026-07-21 `(2,8)` smoke 결과

첫 `task_id=0` smoke에서 ModeManager는 `spin_turn → ackermann`으로 전환했지만 약 0.12m 주행 후 다시 spin으로 돌아가 목표에 도달하지 못했다.

원인은 local planner가 ModeManager target으로 항상 `path.poses[1]`을 사용한 것이었다. 로봇이 고정된 두 번째 pose를 지나면 그 점이 뒤쪽에 놓여 yaw error가 다시 커졌다.

`gole_plant`의 local planner를 다음과 같이 수정했다.

- 현재 rover pose에서 가장 가까운 global path index 탐색
- 해당 index부터 전방 0.5m 이상 떨어진 첫 waypoint를 mode target으로 선택
- 경로 끝에서는 마지막 waypoint 사용

수정 후 동일 current-model smoke 결과:

- mode 흐름: `spin_turn → ackermann → stop`
- 목표 도달 sim time: 20.967초
- 최종 위치 오차: 약 0.467m
- 최종 yaw 오차: 약 0.0051rad
- 재차 spin으로 돌아가는 현상 없음

`goal_performance`의 trajectory end error 0.5548m는 목표 허용치 0.55m 직전 sample을 평가하는 기존 경계 현상이며, `summary.json`에는 목표 도달이 정상 기록됐다.
