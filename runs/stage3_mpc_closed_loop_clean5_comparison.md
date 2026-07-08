# Drive Performance Comparison

- Before: `current_mpc_closed_loop_flat_grid_clean5` (5 runs)
- After: `candidate_mpc_closed_loop_flat_grid_clean5` (5 runs)

| metric | before | after | delta | improvement | verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| final_displacement_m | 0.592 | 0.694 | 0.102 | - | reference |
| final_yaw_delta_rad | -0.076 | -0.100 | -0.024 | - | reference |
| mean_abs_vx_error_mps | 0.004 | 0.006 | 0.002 | -48.5% | regressed |
| mean_abs_wz_error_radps | 0.127 | 0.063 | -0.064 | 50.2% | improved |
| median_vx_gain | 1.010 | 0.978 | -0.032 | -118.1% | regressed |
| median_wz_gain | 4.861 | 2.700 | -2.162 | 56.0% | improved |
| path_length_m | 0.592 | 0.694 | 0.102 | - | reference |
| total_stop_drift_m | 0.000 | 0.000 | 0.000 | - | unchanged |
| final_delta_radius_m | 0.044 | 0.045 | 0.001 | -1.3% | regressed |
