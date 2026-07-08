# 2단계 Offline Model Validation 정리

작성일: 2026-07-06

## 목적

2단계의 목적은 1단계에서 얻은 rover 성격표 후보가 실제 예측을 더 좋게 만드는지
확인하는 것입니다. 이 단계에서는 Isaac Sim을 새로 돌리지 않고, 이미 저장된
`telemetry.csv`를 다시 읽어서 여러 모델의 예측 경로를 비교했습니다.

쉽게 말하면 같은 실제 주행 기록을 놓고 아래 세 모델에게 물어본 것입니다.

```text
"너라면 이 로버가 어디로 갔을 거라고 예측하니?"
```

그리고 각 모델의 예측을 실제 odom과 비교했습니다.

## 비교한 모델

| 모델 | 의미 |
| --- | --- |
| `baseline` | 아무 지연도 없는 기본 kinematic 모델 |
| `current` | 사용자님이 넣은 Ackermann ↔ spin 전환 지연 0.66초 모델 |
| `candidate` | 1단계 clean run 5회에서 얻은 delay/gain 후보를 반영한 모델 |

`baseline`은 원래 아무 지연도 없던 모델을 뜻합니다.

`current`는 사용자님이 이번 feature 작업에서 추가한 모델입니다. Ackermann 주행과
spin 전환 사이에 약 `0.66 sec` 응답 지연을 반영합니다.

`candidate`는 아직 C++ `rover_modeling`에 들어간 최종 구현이 아닙니다. Python
validation script 안에서 1단계 후보값을 사용해 만든 offline 비교용 모델입니다.

## 사용한 입력 데이터

1단계 집계에서 accepted 처리된 clean run 5개를 사용했습니다.

집계 입력:

```text
/home/soojik/isaacsim/rover_test_harness/runs/stage1_flat_grid_aggregate.json
```

후보 파라미터:

```text
/home/soojik/isaacsim/rover_test_harness/config/rover_model_params_flat_grid_candidate.json
```

실행 script:

```text
/home/soojik/isaacsim/rover_test_harness/scripts/validate_models.py
```

결과 파일:

```text
/home/soojik/isaacsim/rover_test_harness/runs/stage2_offline_validation.md
/home/soojik/isaacsim/rover_test_harness/runs/stage2_offline_validation.json
```

실행 명령:

```bash
cd /home/soojik/isaacsim
python3 ./rover_test_harness/scripts/validate_models.py
```

## 결과 요약

clean run 5개 모두에서 `candidate` 모델이 전체 winner로 나왔습니다.

| 모델 | position RMSE median | yaw RMSE median | final position error median | final yaw error median |
| --- | ---: | ---: | ---: | ---: |
| `baseline` | `1.451 m` | `0.855 rad` | `1.907 m` | `1.132 rad` |
| `current` | `1.455 m` | `0.846 rad` | `1.921 m` | `1.115 rad` |
| `candidate` | `1.236 m` | `0.586 rad` | `1.931 m` | `0.972 rad` |

해석:

- `current`는 `baseline`보다 yaw error를 조금 줄였습니다.
- `candidate`는 position RMSE와 yaw RMSE를 모두 더 크게 줄였습니다.
- 특히 yaw RMSE가 `0.855 rad`에서 `0.586 rad`로 줄어 회전 예측이 좋아졌습니다.
- 다만 final position error는 `candidate`가 더 좋아지지 않았습니다.

## 쉬운 해석

`baseline`은 로버가 명령을 받으면 바로 움직인다고 생각합니다.

`current`는 Ackermann과 spin 전환에서만 조금 늦게 돈다고 생각합니다.

`candidate`는 아래처럼 더 현실적인 로버라고 생각합니다.

- 앞으로 가는 명령도 늦게 반영된다.
- 회전 명령도 늦게 반영된다.
- 명령한 회전 속도만큼 실제로 다 돌지는 않는다.
- 멈추거나 다시 spin으로 들어갈 때도 지연이 있다.

이번 offline 비교에서는 이 `candidate` 쪽이 실제 odom을 더 잘 따라갔습니다.

## 주의할 점

이번 결과만으로 바로 최종 성공이라고 보면 안 됩니다.

이유:

- 같은 1단계 데이터를 다시 사용한 offline 검증입니다.
- 아직 C++ `rover_modeling`에 candidate 모델을 실제로 넣은 것은 아닙니다.
- 아직 Isaac Sim ground truth pose/velocity와 비교하지 않았습니다.
- final position error는 아직 개선되지 않았습니다.

따라서 현재 결론은 아래 정도가 적절합니다.

```text
후보 파라미터는 방향성이 있다.
특히 yaw/회전 예측은 current 모델보다 좋아질 가능성이 크다.
하지만 position 예측과 최종 위치 오차는 추가 보정이 필요하다.
```

## 다음 작업

다음 단계는 candidate 모델을 실제 `rover_modeling` 코드에 provisional 형태로
연결하는 것입니다.

추천 순서:

1. C++ `rover_modeling`에 baseline/current/candidate를 선택할 수 있는 구조를 만든다.
2. candidate 값은 바로 확정값이 아니라 provisional parameter로 둔다.
3. 같은 `flat_grid_characterization` trial을 새로 실행한다.
4. 새 telemetry로 다시 `validate_models.py`를 돌린다.
5. candidate가 새 데이터에서도 좋아지면 3단계 ground truth 비교로 넘어간다.

아직 4단계의 벽/통로 환경으로 넘어가기 전입니다. 2단계에서는 flat grid에서 모델
예측 자체가 좋아지는지 먼저 확인합니다.
