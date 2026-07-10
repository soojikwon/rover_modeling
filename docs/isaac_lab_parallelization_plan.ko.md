# Isaac Lab 병렬 테스트 전환 계획

## 목적

현재 하네스는 Isaac Sim에서 로버 1대를 띄우고 순차적으로 테스트합니다. 이 방식은 실제 동작 검증에는 좋지만, 수백 가지 제어 파라미터와 경로 후보를 찾기에는 시간이 너무 오래 걸립니다.

다음 단계의 목표는 Isaac Lab 기반으로 로버를 여러 개 인스턴싱하고, GPU 병렬 시뮬레이션으로 많은 후보를 동시에 비교하는 것입니다.

## 왜 필요한가

팀장님이 말씀하신 테스트는 단순히 “직진 속도 gain을 바꿔본다”가 아닙니다. 예를 들어 `(0, 0)`에서 `(10, 10)`으로 갈 때 아래 후보 중 어떤 방식이 가장 빠르고 안정적인지 반복해서 찾는 문제에 가깝습니다.

- 바퀴를 조금만 틀고 크게 도는 경로
- 중간 곡률로 도는 경로
- 강한 곡률로 짧게 도는 경로
- 제자리 회전 후 직진하는 경로
- 일부만 제자리 회전하고 곡선 주행으로 이어가는 경로

즉, 지금 필요한 것은 “로버 모델 파라미터 1개를 손으로 넣어보기”보다 넓은 탐색입니다. 많은 경로 후보와 제어 파라미터 조합을 실제 시뮬레이션에서 비교하고, 그 결과로 로버의 유효 모델과 motion primitive 선택 기준을 만드는 방향이 더 맞습니다.

## 현재 확인 결과

현재 서버의 Isaac Sim 경로는 아래입니다.

```text
Isaac Sim root: /home/soojik/isaacsim
Isaac Sim version: 5.1.0-rc.19+release.26219.9c81211b.gl
Rover USD: /home/soojik/isaacsim/assets/robots/rover/rover/rover.usd
Existing launcher: /home/soojik/scripts/gole_isaacsim.py
```

현재 Isaac Lab Python module은 아직 import되지 않습니다.

```text
isaaclab: missing
omni.isaac.lab: missing
```

대신 현재 Isaac Sim 설치에는 `isaacsim.core.cloner`가 포함되어 있습니다. 따라서 선택지는 두 가지입니다.

1. Isaac Lab을 설치하고 정식 병렬 환경을 만든다.
2. Isaac Lab 설치 전, `isaacsim.core.cloner`로 다중 로버 spawn 가능 여부만 먼저 검증한다.

## 추천 진행 순서

### 1. 환경 확인

Isaac Sim Python에서 Isaac Lab이 import되는지 확인합니다.

```bash
cd /home/soojik/isaacsim
./python.sh ./rover_test_harness/scripts/check_isaac_lab_env.py
```

현재 상태에서는 Isaac Lab이 없다는 결과가 나오는 것이 정상입니다.

### 2. 병렬 sweep 설정 검증

아직 Isaac Lab 실행 코드는 작성하지 않았지만, 어떤 실험을 병렬화할지는 설정 파일로 먼저 고정합니다.

```bash
cd /home/soojik/isaacsim
./python.sh ./rover_test_harness/scripts/isaac_lab_rover_sweep_skeleton.py \
  --config ./rover_test_harness/config/isaac_lab_parallel_sweep.json \
  --dry-run
```

이 단계는 실제 시뮬레이션을 돌리지 않고, 설정 파일의 구조와 로버 USD 경로가 맞는지만 확인합니다.

### 3. 최소 병렬 spawn 검증

Isaac Lab 설치 전이라도 `isaacsim.core.cloner`를 사용하면 로버 USD를 여러 개 복제할 수 있는지 확인할 수 있습니다.

이 검증에서 확인할 것은 아래입니다.

- 로버 USD가 여러 개 로드되는가
- physics replication이 가능한가
- 각 로버가 서로 다른 위치에 배치되는가
- 여러 articulation view를 한 번에 잡을 수 있는가

이 단계에서는 ROS 2 bridge를 쓰지 않는 편이 좋습니다. ROS topic을 로버마다 분리하면 복잡도가 커지기 때문입니다. 병렬 sweep에서는 `/cmd_vel` 대신 articulation command 또는 physics API를 직접 쓰는 구조가 더 적합합니다.

### 4. Isaac Lab 환경 구현

정식 구현에서는 각 로버 인스턴스를 하나의 environment로 보고, 각 environment마다 서로 다른 후보를 할당합니다.

예시:

```text
env 0: medium_curve, v=0.4, curvature=0.10
env 1: wide_curve,   v=0.4, curvature=0.05
env 2: tight_curve,  v=0.3, curvature=0.20
env 3: spin_then_straight, w=0.8
...
```

각 environment가 끝나면 아래 지표를 모읍니다.

- 목표 도착 시간
- 최종 위치 오차
- 최종 yaw 오차
- 총 주행 거리
- 최대 lateral error
- 정지 후 밀림
- Ackermann/spin 전환 횟수
- 충돌 여부

## 보고용 메시지

이번 주 보고에서는 아래처럼 말하는 것이 가장 안전합니다.

```text
단일 로버 Isaac Sim 하네스로 smoke test, flat-grid 특성 측정, closed-loop MPC 검증까지 구성했습니다. 
측정값을 단순히 MPC 모델에 넣는 것만으로는 주행 성능이 바로 좋아지지 않는다는 것도 확인했습니다. 
따라서 다음 단계는 단일 파라미터 수동 튜닝이 아니라, 팀장님이 말씀하신 목표점 간 경로 후보와 제어 파라미터 조합을 대량으로 탐색하는 방향입니다. 
현재 순차 Isaac Sim 실행은 시간이 오래 걸리므로 Isaac Lab 또는 Isaac Sim cloner 기반 병렬 인스턴싱으로 전환해, 수백 개 후보를 동시에 비교하는 테스트 환경을 만들겠습니다.
```

## 성공 기준

병렬 테스트 전환이 성공했다고 보려면 아래 조건을 만족해야 합니다.

- 같은 시작점과 목표점에 대해 여러 motion primitive를 동시에 실행할 수 있다.
- 각 후보의 시간, 오차, 충돌 여부를 자동으로 저장할 수 있다.
- 결과를 정렬해서 “가장 빠른 후보”, “가장 안정적인 후보”, “실패한 후보”를 구분할 수 있다.
- 좋은 후보를 다시 기존 MPC/MPPI 또는 local planner의 선택 기준으로 옮길 수 있다.

## 아직 결정해야 할 것

- Isaac Lab을 서버에 설치할지
- 우선 `isaacsim.core.cloner`로 최소 병렬 spawn 검증부터 할지
- 병렬 환경에서 ROS 2 bridge를 완전히 제외하고 articulation command 기반으로 갈지
- 기존 GOLE drive script의 Ackermann/spin 로직을 Isaac Lab 환경에서 재사용할지, 테스트용 lightweight drive model로 분리할지
