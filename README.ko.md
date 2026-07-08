# Rover Isaac Sim 테스트 하네스

이 디렉터리는 기존 GOLE Isaac Sim launcher인
`/home/soojik/scripts/gole_isaacsim.py`를 편하게 사용하기 위한 작은 테스트
하네스입니다.

목표는 작업 흐름을 세 단계로 나누어 편하게 만드는 것입니다.

1. GUI에서 수동 smoke test 수행
2. 반복 가능한 command-profile test와 telemetry CSV 출력
3. 이후 MPC 튜닝을 위한 headless/semi-automated trial sweep 확장

이 하네스는 기존 Isaac scene 코드를 대체하지 않습니다. ROS 2 `/cmd_vel`을
통해 rover를 구동하고, `/motor_driver_node/odom`에서 발행되는 odometry를
기록합니다.

## 현재 경로

```text
Isaac Sim root: /home/soojik/isaacsim
Existing launcher: /home/soojik/scripts/gole_isaacsim.py
Rover USD: /home/soojik/isaacsim/assets/robots/rover/rover/rover.usd
Default manual world: flat_grid
Default manual robot: rover
```

`/opt/isaacsim`도 이 서버에 존재하며, 기존 launcher가 사용하는 공용 Isaac
Sim install/assets를 가리킵니다.

## 중요 차단 요소 확인

Isaac Sim 실행에는 NVIDIA driver, ROS 2 Humble, 그리고 빌드된 GOLE workspace
overlay가 필요합니다. GUI 또는 headless simulation을 기대하기 전에 먼저
환경 체크를 실행하십시오.

```bash
/home/soojik/isaacsim/rover_test_harness/scripts/check_env.sh
```

이 체크는 `rover_test_harness/scripts/source_ros_env.sh`를 source하며, 아래
경로를 전제로 합니다.

```text
ROS 2 setup: /opt/ros/humble/setup.bash
GOLE workspace: /home/soojik/gole_ws/install/setup.bash
```

Gazebo는 의도적으로 이 하네스에 포함하지 않습니다. 여기의 low-level smoke
test에서는 rover Isaac Sim launcher가 `/cmd_vel`, `/motor_driver_node/odom`,
`/clock`, `/rtf`를 담당합니다.

## 수동 GUI Smoke Test

GUI 명령은 `DISPLAY`가 설정된 desktop/Remmina/XFCE 터미널에서 실행해야
합니다. `DISPLAY`가 비어 있으면 Isaac Sim이 자동으로 headless `--no-window`
mode로 전환되므로 ROS smoke test는 동작할 수 있지만 GUI 창은 나타나지
않습니다.

Terminal A: flat grid 위에 bare rover를 올린 Isaac Sim을 시작합니다.

```bash
cd /home/soojik/isaacsim
./rover_test_harness/scripts/run_manual_sim.sh --robot rover --world flat_grid
```

Terminal B: 간단한 profile을 publish하고 odometry telemetry를 기록합니다.

```bash
cd /home/soojik/isaacsim
source ./rover_test_harness/scripts/source_ros_env.sh
python3 ./rover_test_harness/scripts/cmd_vel_profile.py \
  --profile ./rover_test_harness/config/manual_smoke.json \
  --out ./rover_test_harness/runs/manual_smoke/telemetry.csv \
  --summary ./rover_test_harness/runs/manual_smoke/summary.json
```

첫 수동 테스트에서는 Remmina를 열어두고 rover가 실제로 움직이는지, steering이
진동하지 않는지, odometry가 시각적으로 보이는 움직임과 맞는지 확인하십시오.

## Transition Probe

이 profile은 Ackermann-like motion과 spin-in-place command를 의도적으로
번갈아 실행합니다. 순수 직선 주행보다 delay-compensation 작업을 위한 첫
probe로 더 적합합니다.

```bash
source ./rover_test_harness/scripts/source_ros_env.sh
python3 ./rover_test_harness/scripts/cmd_vel_profile.py \
  --profile ./rover_test_harness/config/spin_transition_probe.json \
  --out ./rover_test_harness/runs/spin_transition_probe/telemetry.csv \
  --summary ./rover_test_harness/runs/spin_transition_probe/summary.json
```

## 1단계: Flat Grid Characterization

로버 모델링 파라미터를 뽑기 위한 첫 자동 테스트입니다. 목적은 장애물이나
planner 판단을 제거하고, `/cmd_vel` 입력에 대한 rover 자체의 `/odom` 응답을
측정하는 것입니다.

이 scenario는 아래 구간을 포함합니다.

- 정지 상태 settle
- 저속/nominal 직진 step response
- 정지 응답
- 좌/우 제자리 회전 step response
- spin에서 Ackermann 주행으로 전환
- Ackermann 주행에서 spin으로 전환

```bash
cd /home/soojik/isaacsim
python3 ./rover_test_harness/scripts/run_trial.py \
  --profile ./rover_test_harness/config/flat_grid_characterization.json \
  --robot rover \
  --world flat_grid \
  --headless \
  --ros-domain-id 77
```

trial이 끝나면 timestamp가 붙은 run directory 아래에 아래 파일들이 남습니다.

- `profile.json`: 실행한 command profile
- `telemetry.csv`: phase별 command와 odom/rtf sample
- `summary.json`: 기본 요약
- `analysis.json`: delay/gain/time-constant 후보값
- `analysis.md`: 사람이 보기 쉬운 분석 요약
- `trial_manifest.json`: robot/world/domain/return code 기록

`analysis.md`의 `Quality flags`가 `none`인지 먼저 확인하십시오.
`odom_stamp_regression` 또는 `odom_pose_jump`가 있으면 데이터 연속성이 깨진
것이므로, 해당 trial은 모델 튜닝에 사용하지 않는 것이 안전합니다.

## 선택적 Rosbag 기록

CSV와 함께 bag도 남기고 싶다면 아래를 실행합니다.

```bash
./rover_test_harness/scripts/record_topics.sh ./rover_test_harness/runs/manual_smoke/bag
```

Profile이 끝난 뒤 recorder는 `Ctrl-C`로 중지합니다.

## Semi-Automated Trial Wrapper

GUI/수동 동작을 이해한 뒤에는 같은 profile을 wrapper를 통해 실행할 수
있습니다. 환경이 안정화되기 전까지는 `--headless` 없이 시작하십시오. Wrapper는
GOLE ROS 환경을 자동으로 source합니다.

```bash
python3 ./rover_test_harness/scripts/run_trial.py \
  --profile ./rover_test_harness/config/manual_smoke.json \
  --robot rover \
  --world flat_grid
```

Headless mode:

```bash
python3 ./rover_test_harness/scripts/run_trial.py \
  --profile ./rover_test_harness/config/spin_transition_probe.json \
  --robot rover \
  --world flat_grid \
  --headless \
  --ros-domain-id 77 \
  --record-bag
```

각 trial은 `rover_test_harness/runs/` 아래에 timestamp가 붙은 디렉터리를
만들고, 그 안에 아래 파일들을 생성합니다.

- `profile.json`
- `telemetry.csv`
- `summary.json`
- `analysis.json`
- `analysis.md`
- `trial_manifest.json`
- wrapper가 Isaac Sim을 launch한 경우 `isaacsim.log`
- 선택적 `bag/`

## 첫 버전에서 기록하는 Metric

첫 버전은 의도적으로 metric을 단순하게 유지합니다.

- 최종 odometry pose
- 최종 displacement
- 대략적인 odometry path length
- odometry angular velocity의 최대 절댓값
- commanded angular velocity의 최대 절댓값
- sample count

나중에 target path와 map이 고정되면 아래 항목을 추가합니다.

- cross-track error
- reference path에 대한 heading error
- lap time 또는 goal arrival time
- steering oscillation score
- collision/failure flag
- RTF stability
