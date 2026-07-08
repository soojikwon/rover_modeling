# Stage 4 Straight Characterization 정리

작성일: 2026-07-08

## 목적

Stage 3 refined closed-loop 테스트는 직진, 정지, 좌회전, 우회전이 섞인 통합
시나리오였습니다. 그래서 `steady_vx_gain`이 정말 직진 성능을 좋게 만든 것인지,
아니면 회전/정지 구간과 섞여 보인 결과인지 분리해서 판단하기 어려웠습니다.

Stage 4 straight characterization의 목적은 회전을 거의 제거하고 직진 관련 지표만
따로 보는 것입니다.

확인하려는 값:

| 값 | 의미 |
| --- | --- |
| `median_vx_gain` | 직진 명령 대비 실제 직진 속도 비율 |
| `mean_abs_vx_error_mps` | 직진 명령과 실제 속도의 평균 차이 |
| `total_stop_drift_m` | 직진 후 정지 구간에서 밀린 거리 합 |
| `max_stop_drift_m` | 한 번의 정지 구간에서 가장 많이 밀린 거리 |
| `final_delta_radius_m` | 같은 직진 시나리오를 반복했을 때 최종 위치가 퍼지는 정도 |

## 시나리오 구성

추가한 scenario:

```text
straight_characterization
```

phase:

```text
settle_stop
straight_low
stop_after_low
straight_mid
stop_after_mid
straight_high
stop_final
```

속도/거리 구성:

| phase | target speed | length | duration |
| --- | ---: | ---: | ---: |
| `straight_low` | `0.15 m/s` | `0.8 m` | `8 s` |
| `straight_mid` | `0.25 m/s` | `1.2 m` | `8 s` |
| `straight_high` | `0.35 m/s` | `1.6 m` | `8 s` |

## 실행

Smoke test:

| profile | domain | 결과 |
| --- | ---: | --- |
| `current` | `180` | 정상. phase 기록 및 odom 유효 |

5회 반복:

| profile | domains | 비고 |
| --- | --- | --- |
| `current` | `181`-`185` | 유효 run 5개 |
| `candidate` | `186`-`190` | 유효 run 5개. 단, `190`은 최종 이동량이 작아 repeatability 악화에 반영됨 |
| `candidate_v2` | `200`-`204` | 유효 run 5개. `191`-`193`은 odom/topic 문제로 clean set에서 제외 |

topic probe timeout으로 batch가 중단되는 문제가 있어
`run_mpc_closed_loop_trial.py`에서 topic probe timeout을 polling 실패로 처리하도록
보강했습니다.

## 결과 파일

```text
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_current_clean5.md
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_current_clean5.json
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_clean5.md
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_clean5.json
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_v2_clean5.md
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_v2_clean5.json
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_vs_current.md
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_vs_current.json
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_v2_vs_current.md
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_v2_vs_current.json
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_v2_vs_candidate.md
/home/soojik/isaacsim/rover_test_harness/runs/stage4_straight_candidate_v2_vs_candidate.json
```

## current 대비 candidate

| 지표 | current median | candidate median | 변화 | 판단 |
| --- | ---: | ---: | ---: | --- |
| `median_vx_gain` | `1.120` | `1.091` | `24.3%` 개선 | 1.0에는 가까워짐 |
| `mean_abs_vx_error_mps` | `0.025` | `0.032` | `27.5%` 악화 | 속도 오차는 악화 |
| `total_stop_drift_m` | `0.261 m` | `0.267 m` | `2.2%` 악화 | 정지 밀림 악화 |
| `max_stop_drift_m` | `0.091 m` | `0.102 m` | `12.8%` 악화 | 정지 최대 밀림 악화 |
| `final_delta_radius_m` | `0.142 m` | `0.712 m` | `400.5%` 악화 | 반복성이 크게 악화 |

해석:

```text
candidate는 vx gain을 1.0에 가깝게 만드는 효과는 보였지만,
속도 오차와 반복성이 악화됐다.
따라서 직진 파라미터 후보로 승격하면 안 된다.
```

## current 대비 candidate_v2

| 지표 | current median | candidate_v2 median | 변화 | 판단 |
| --- | ---: | ---: | ---: | --- |
| `median_vx_gain` | `1.120` | `1.111` | `7.9%` 개선 | 아주 약하게 1.0에 가까워짐 |
| `mean_abs_vx_error_mps` | `0.025` | `0.025` | `2.2%` 개선 | 사실상 비슷함 |
| `total_stop_drift_m` | `0.261 m` | `0.249 m` | `4.7%` 개선 | 약간 개선 |
| `max_stop_drift_m` | `0.091 m` | `0.101 m` | `11.0%` 악화 | 최대 밀림은 악화 |
| `max_stop_yaw_drift_rad` | `0.0015 rad` | `0.0033 rad` | `112.9%` 악화 | 직진 후 yaw drift 악화 |
| `final_delta_radius_m` | `0.142 m` | `0.100 m` | `29.8%` 개선 | 반복성은 개선 |

해석:

```text
candidate_v2는 candidate보다 안정적이고 current보다 반복성은 좋다.
하지만 vx 개선 폭이 작고, max stop drift와 stop yaw drift가 악화됐다.
따라서 "직진 파라미터 검증 완료"로 승격하기에는 부족하다.
```

## 승격 판단

이번 Stage 4 기준에서 승격 조건은 아래처럼 잡았습니다.

| 기준 | 결과 |
| --- | --- |
| `mean_abs_vx_error_mps`가 current보다 명확히 작아야 함 | candidate 실패, candidate_v2는 거의 동일 |
| `median_vx_gain`이 current보다 1.0에 가까워야 함 | 둘 다 일부 통과 |
| `total_stop_drift_m`이 current와 같거나 작아야 함 | candidate 실패, candidate_v2 일부 통과 |
| `max_stop_drift_m`이 current와 같거나 작아야 함 | 둘 다 실패 |
| `final_delta_radius_m`이 current보다 작아야 함 | candidate 실패, candidate_v2 통과 |
| 직진 후 yaw drift가 악화되지 않아야 함 | candidate_v2 실패 |

결론:

```text
candidate와 candidate_v2 모두 직진 파라미터 승격 기준을 통과하지 못했다.
따라서 현재 steady_vx_gain=0.933798을 신뢰 가능한 직진 보정값으로 승격하지 않는다.
```

## 다음 작업

다음 단계는 두 갈래입니다.

1. 직진 후보를 다시 추정합니다.
   - 현재 후보 `steady_vx_gain=0.933798`은 mixed/open-loop 데이터에서 나온 값입니다.
   - closed-loop straight-only 결과에서는 과감한 gain 보정보다 보수적인 값이 필요할 수 있습니다.
   - 예: `steady_vx_gain=0.97`, `0.98`, `1.0` 같은 좁은 후보군 비교

2. 회전 전용 characterization은 예정대로 진행합니다.
   - 다만 회전 후보를 만들 때도 이번처럼 독립 시나리오에서 먼저 검증해야 합니다.

즉, 지금은 candidate_v3를 만들기보다 먼저 직진 gain 후보를 더 보수적으로 좁혀서
다시 테스트하는 것이 맞습니다.
