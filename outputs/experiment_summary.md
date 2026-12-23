# Zippto Night Owl - Experiment Readout

**Author:** Shivva Santhosh

## Executive Summary

- Assigned users: 42,000
- Frequency lift: 14.85%
- Incremental night orders: 2,038
- Incremental total variable contribution: INR -157,497.20

## Randomisation

No statistically significant sample ratio mismatch. This does not prove perfect randomisation.

| total_assigned | control_users | treatment_users | expected_per_group | chi_square | p_value | sample_ratio_mismatch |
| --- | --- | --- | --- | --- | --- | --- |
| 42000 | 20902 | 21098 | 21000.0 | 0.9147 | 0.3389 | False |

## Baseline Balance

| metric | control_mean | treatment_mean | standardised_mean_difference | potential_imbalance |
| --- | --- | --- | --- | --- |
| pre_orders | 3.4141 | 3.4076 | -0.0021 | False |
| pre_gmv | 1972.9106 | 1961.7794 | -0.0061 | False |
| pre_net_gmv | 1938.3735 | 1925.2889 | -0.0073 | False |
| pre_variable_margin | 333.5692 | 331.3982 | -0.0068 | False |
| pre_day_orders | 3.4141 | 3.4076 | -0.0021 | False |
| city_Bengaluru | 0.3406 | 0.3439 | 0.0069 | False |
| city_Gurugram | 0.1817 | 0.1767 | -0.0129 | False |
| city_Hyderabad | 0.1785 | 0.1767 | -0.0048 | False |
| city_Mumbai | 0.2992 | 0.3027 | 0.0077 | False |

## Treatment Effects

| metric | control | free_delivery | absolute_effect | relative_lift_pct | ci_95_lower | ci_95_upper | p_value | significant_at_5pct | holm_adjusted_p | significant_after_adjustment |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Night conversion (%) | 21.175 | 21.5281 | 0.3531 | 1.6675 | -0.4307 | 1.1369 | 0.3773 | False | 0.7546 | False |
| Night orders per assigned user | 0.6501 | 0.7467 | 0.0966 | 14.855 | 0.067 | 0.1262 | 0.0 | True | 0.0 | True |
| Night repeat conversion (%) | 17.6299 | 18.9686 | 1.3387 | 7.5935 | 0.5993 | 2.0782 | 0.0004 | True | 0.0016 | True |
| Night AOV (INR) | 474.5427 | 475.5359 | 0.9932 | 0.2093 | -4.3072 | 6.6829 | 0.7081 | False | 0.7546 | False |
| Night variable margin per order (INR) | 61.9853 | 37.2584 | -24.7269 | -39.8916 | -25.8951 | -23.5782 | 0.0 | True | 0.0 | True |
| Night variable margin per assigned user (INR) | 40.2984 | 27.8211 | -12.4774 | -30.9625 | -14.1554 | -10.7993 | 0.0 | True | 0.0 | True |
| Total variable margin per assigned user (INR) | 371.8357 | 364.3706 | -7.465 | -2.0076 | -13.7721 | -1.158 | 0.0204 | True | 0.0611 | False |
| Night fully loaded margin per order (INR) | -8.3149 | -32.9137 | -24.5987 | -295.8385 | -26.1691 | -23.0057 | 0.0 | True | 0.0 | True |
| Night delivery fees per assigned user (INR) | 16.2532 | 0.0 | -16.2532 | -100.0 | -16.7474 | -15.7591 | 0.0 | True | 0.0 | True |

## Weekly Novelty Effect

| launch_week | control_orders_per_user | treatment_orders_per_user | absolute_effect | lift_pct | ci_95_lower | ci_95_upper | p_value | holm_adjusted_p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.0794 | 0.1084 | 0.029 | 36.5735 | 0.0222 | 0.0358 | 0.0 | 0.0 |
| 2 | 0.0789 | 0.1003 | 0.0214 | 27.1882 | 0.0149 | 0.028 | 0.0 | 0.0 |
| 3 | 0.0851 | 0.0954 | 0.0103 | 12.0466 | 0.0037 | 0.0169 | 0.0023 | 0.0093 |
| 4 | 0.079 | 0.0904 | 0.0114 | 14.4234 | 0.0051 | 0.0177 | 0.0004 | 0.0023 |
| 5 | 0.0801 | 0.0883 | 0.0082 | 10.1906 | 0.0019 | 0.0145 | 0.0112 | 0.0337 |
| 6 | 0.0815 | 0.0917 | 0.0102 | 12.5093 | 0.0038 | 0.0166 | 0.0017 | 0.0087 |
| 7 | 0.0819 | 0.088 | 0.0061 | 7.4668 | -0.0003 | 0.0125 | 0.062 | 0.1239 |
| 8 | 0.0843 | 0.0842 | -0.0 | -0.0289 | -0.0063 | 0.0063 | 0.994 | 0.994 |

Evidence that the absolute frequency effect declined in the final four weeks.

| early_effect | late_effect | change_in_treatment_effect | ci_95_lower | ci_95_upper | p_value | evidence_of_decay |
| --- | --- | --- | --- | --- | --- | --- |
| 0.018 | 0.0061 | -0.0119 | -0.0159 | -0.0079 | 0.0 | True |

## Daytime Spillover

| metric | control | free_delivery | absolute_effect | relative_lift_pct | ci_95_lower | ci_95_upper | p_value | method |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Day orders per assigned user | 3.4213 | 3.4539 | 0.0326 | 0.9537 | -0.026 | 0.0912 | 0.2752 | Welch t-test, customer level |
| Day orders pre-post change | 0.0072 | 0.0464 | 0.0392 | 545.9429 | -0.0109 | 0.0893 | 0.1252 | Welch t-test, customer level |
| Day variable margin per assigned user | 331.5372 | 336.5496 | 5.0124 | 1.5119 | -1.0687 | 11.0934 | 0.1062 | Welch t-test, customer level |

## Night User Behaviour

| night_user | customers | pre_day_orders_per_user | post_day_orders_per_user | day_order_change |
| --- | --- | --- | --- | --- |
| Night user | 8968 | 3.4539 | 3.4391 | -0.0148 |
| Non-night user | 33032 | 3.3991 | 3.4373 | 0.0382 |

This comparison is observational, not causal.

## Business Recommendation

Negative incremental variable contribution. Do not expand blanket free delivery.

## Methodology and Limitations

- Intention-to-treat analysis includes all assigned users.
- Frequency is measured per assigned customer.
- Conversion means at least one delivered night order.
- AOV is total GMV divided by total delivered orders.
- Confidence intervals are at the customer level.
- Ratio metrics use 2,000 bootstrap resamples.
- Holm correction addresses multiple testing.
- Shared fixed store costs are not incremental user-level costs.
- Fully loaded margin uses allocated active-night costs.
- AOV among realised orders may reflect customer selection.
- Delivered-order data cannot measure checkout conversion.
- Eight weeks cannot establish long-term habit formation.
- Night user versus non-night user comparisons may contain selection bias.
- Shared rider and store capacity may create interference between experiment groups.
