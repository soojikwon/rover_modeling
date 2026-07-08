# Stage 2 Offline Model Validation

## Models

- `baseline`: no delay, no gain compensation
- `current`: current Ackermann/spin transition delay model
- `candidate`: Stage 1 delay/gain candidate model

## Aggregate Result

- Run count: 5
- Overall winner: `candidate`
- Winner counts: `{'candidate': 5}`

| model | position RMSE median (m) | yaw RMSE median (rad) | position final median (m) | yaw final median (rad) |
| --- | ---: | ---: | ---: | ---: |
| baseline | 1.45124 | 0.855445 | 1.906825 | 1.132458 |
| current | 1.454812 | 0.845969 | 1.920871 | 1.115173 |
| candidate | 1.236199 | 0.5857 | 1.931166 | 0.972071 |

## Per-Run Results

### `20260706_062604_flat_grid_characterization`

- Winner: `candidate`
- Comparison samples: 325

| model | position RMSE (m) | yaw RMSE (rad) | final position error (m) | final yaw error (rad) |
| --- | ---: | ---: | ---: | ---: |
| baseline | 1.437763 | 0.855445 | 1.882299 | 1.132458 |
| current | 1.441203 | 0.845969 | 1.895739 | 1.115173 |
| candidate | 1.222429 | 0.5857 | 1.904948 | 0.972071 |

### `20260706_064311_flat_grid_characterization`

- Winner: `candidate`
- Comparison samples: 325

| model | position RMSE (m) | yaw RMSE (rad) | final position error (m) | final yaw error (rad) |
| --- | ---: | ---: | ---: | ---: |
| baseline | 1.45124 | 0.848951 | 1.906825 | 1.119261 |
| current | 1.454812 | 0.839138 | 1.920871 | 1.10135 |
| candidate | 1.232738 | 0.580328 | 1.931166 | 0.9547 |

### `20260706_064457_flat_grid_characterization`

- Winner: `candidate`
- Comparison samples: 325

| model | position RMSE (m) | yaw RMSE (rad) | final position error (m) | final yaw error (rad) |
| --- | ---: | ---: | ---: | ---: |
| baseline | 1.465125 | 0.868655 | 1.911375 | 1.182446 |
| current | 1.46853 | 0.859107 | 1.924793 | 1.165181 |
| candidate | 1.236199 | 0.597489 | 1.924062 | 1.011497 |

### `20260706_064922_flat_grid_characterization`

- Winner: `candidate`
- Comparison samples: 325

| model | position RMSE (m) | yaw RMSE (rad) | final position error (m) | final yaw error (rad) |
| --- | ---: | ---: | ---: | ---: |
| baseline | 1.462437 | 0.831746 | 1.909763 | 1.077592 |
| current | 1.465969 | 0.822379 | 1.923698 | 1.060222 |
| candidate | 1.24997 | 0.5548 | 1.944932 | 0.910375 |

### `20260706_065110_flat_grid_characterization`

- Winner: `candidate`
- Comparison samples: 278

| model | position RMSE (m) | yaw RMSE (rad) | final position error (m) | final yaw error (rad) |
| --- | ---: | ---: | ---: | ---: |
| baseline | 1.30517 | 0.956232 | 1.739292 | 1.186368 |
| current | 1.308869 | 0.945383 | 1.751362 | 1.168081 |
| candidate | 1.366243 | 0.665998 | 2.000006 | 1.027866 |
