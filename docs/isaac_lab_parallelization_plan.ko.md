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
Rover scene USD: /home/soojik/isaacsim/assets/robots/rover/rover/rover.usd
Rover physics USD: /home/soojik/isaacsim/assets/robots/rover/rover/configuration/rover_physics.usd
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

이 검증에서는 전체 scene 파일인 `/home/soojik/isaacsim/assets/robots/rover/rover/rover.usd`가 아니라, 순수 로봇 물리 계층에 가까운 `/home/soojik/isaacsim/assets/robots/rover/rover/configuration/rover_physics.usd`를 사용합니다. 전체 scene 파일은 flat grid, render 설정, world 구성까지 함께 들어 있어서 병렬 로봇 인스턴싱에는 무겁고 부적합합니다.

이 검증에서 확인할 것은 아래입니다.

- 로버 USD가 여러 개 로드되는가
- physics replication이 가능한가
- 각 로버가 서로 다른 위치에 배치되는가
- 여러 articulation view를 한 번에 잡을 수 있는가

이 단계에서는 ROS 2 bridge를 쓰지 않는 편이 좋습니다. ROS topic을 로버마다 분리하면 복잡도가 커지기 때문입니다. 병렬 sweep에서는 `/cmd_vel` 대신 articulation command 또는 physics API를 직접 쓰는 구조가 더 적합합니다.

실행 명령:

```bash
cd /home/soojik/isaacsim
./python.sh ./rover_test_harness/scripts/check_rover_cloner_spawn.py \
  --num-clones 4 \
  --steps 120 \
  --renderer None \
  --out ./rover_test_harness/runs/rover_cloner_spawn_check.json
```

이 테스트가 통과하면 “로버 asset을 병렬 환경에 올리는 것”은 1차로 가능하다고 볼 수 있습니다. 다만 이것은 아직 주행 성능 테스트가 아니라, 병렬 테스트 환경으로 넘어가기 위한 asset/physics 준비 검증입니다.

현재 실행 결과:

```text
date: 2026-07-10
command: check_rover_cloner_spawn.py --num-clones 4 --steps 30 --renderer None
asset: /home/soojik/isaacsim/assets/robots/rover/rover/configuration/rover_physics.usd
status: passed
clone paths:
  /World/Rovers/Rover_0
  /World/Rovers/Rover_1
  /World/Rovers/Rover_2
  /World/Rovers/Rover_3
articulation roots:
  /World/Rovers/Rover_0/base_link
  /World/Rovers/Rover_1/base_link
  /World/Rovers/Rover_2/base_link
  /World/Rovers/Rover_3/base_link
```

주의할 점:

- 현재 검증은 ground plane 없이 실행했습니다. 따라서 step 이후 z 위치가 아래로 떨어지는 것은 정상이며, 이번 검증의 실패 조건이 아닙니다.
- 현재 터미널 세션에서는 `NVML_ERROR_DRIVER_NOT_LOADED`, `no CUDA-capable device is detected` 경고가 출력됐습니다. `nvidia-smi`도 `couldn't communicate with the NVIDIA driver`로 실패했습니다. 병렬 Isaac Lab 테스트의 목적은 GPU 병렬화이므로, 실제 대량 sweep 전에는 이 세션에서 GPU가 정상적으로 잡히는지 반드시 다시 확인해야 합니다.
- `rover.usd` 전체 scene 파일로는 default prim reference 경고가 발생했습니다. 병렬 로봇 인스턴싱에는 `configuration/rover_physics.usd`를 기준 asset으로 사용하는 편이 더 적합합니다.
- 이후 local static ground collider를 직접 생성해서 다시 실행했을 때도 4개 clone이 모두 바닥 근처에 유지됐습니다. 즉 외부 flat-grid asset 없이도 병렬 테스트용 최소 바닥 환경을 만들 수 있습니다.

### 4. Isaac Lab 환경 구현

Isaac Lab로 넘어가기 전, `isaacsim.core.cloner` 기반으로 각 clone에 서로 다른 open-loop motion primitive를 넣을 수 있는지 확인합니다.

```bash
cd /home/soojik/isaacsim
./python.sh ./rover_test_harness/scripts/run_cloner_motion_primitive_probe.py \
  --settle-steps 60 \
  --steps 240 \
  --renderer None \
  --out ./rover_test_harness/runs/cloner_motion_primitive_probe.json
```

이 probe는 아직 최종 성능 평가가 아닙니다. 목적은 아래 세 가지입니다.

- 여러 rover clone에 서로 다른 primitive를 동시에 할당할 수 있는지 확인한다.
- ROS 2 `/cmd_vel` 없이 USD joint drive target을 직접 바꾸는 구조가 가능한지 확인한다.
- Isaac Lab 병렬 환경에서 사용할 action interface의 초안을 잡는다.

현재 실행 결과:

```text
date: 2026-07-10
command: run_cloner_motion_primitive_probe.py --settle-steps 60 --steps 240 --renderer None
status: passed

primitive       xy displacement
straight        1.598 m
left_curve      1.207 m
right_curve     1.176 m
spin_left       0.010 m
```

이 결과의 의미:

- 각 clone에 서로 다른 wheel/steer drive target을 동시에 넣을 수 있음을 확인했습니다.
- straight, curve, spin primitive가 서로 다른 이동 패턴을 만들었습니다.
- 특히 `spin_left`는 거의 제자리 이동으로 남아서, “제자리 회전 계열 primitive”를 별도 후보로 다룰 수 있는 가능성을 보여줍니다.
- 아직 yaw 변화량은 기록하지 않았습니다. 다음 probe에서는 yaw, path length, 도착 시간, 목표점 오차를 추가해야 합니다.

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
