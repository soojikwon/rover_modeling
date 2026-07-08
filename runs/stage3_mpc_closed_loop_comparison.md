# Drive Performance Comparison

- Before: `current_mpc_closed_loop_flat_grid` (5 runs)
- After: `candidate_mpc_closed_loop_flat_grid` (5 runs)

| metric | before | after | delta | improvement | verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| final_displacement_m | 0.592 | 0.000 | -0.592 | - | reference |
| final_yaw_delta_rad | -0.076 | 0.000 | 0.076 | - | reference |
| max_stop_drift_m | 0.000 | 0.000 | 0.000 | - | unchanged |
| max_stop_yaw_drift_rad | 0.000 | 0.000 | 0.000 | - | unchanged |
| mean_abs_vx_error_mps | 0.002 | 0.144 | 0.142 | -6377.4% | regressed |
| median_vx_gain | 1.010 | -0.002 | -1.012 | -9800.7% | regressed |
| total_stop_drift_m | 0.000 | 0.000 | 0.000 | - | unchanged |
| final_delta_radius_m | 0.026 | 0.000 | -0.026 | 100.0% | improved |
