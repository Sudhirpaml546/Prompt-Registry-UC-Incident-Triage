# Evaluation comparison (generated)

## Results (prompt × model)

| Prompt | Model | Decoding | Valid: 1st / +repair / +re-prompt | Task metric | p50 / p95 s | Avg tokens in/out | Est. cost |
|---|---|---|---|---|---|---|---|
| p1_extractor@1.0.0 | deepseek-r1-distill-qwen-7b | none | 0.0% / 100.0% / 100.0% | macro_f1 0.739 | 30.79 / 32.72 | 2705 / 500 | n/a |
| p1_extractor@1.0.0 | gpt-oss-20b | none | 100.0% / 100.0% / 100.0% | macro_f1 1.000 | 2.10 / 3.69 | 2705 / 185 | n/a |
| p1_extractor@1.0.0 | qwen3-8b | none | 0.0% / 85.7% / 85.7% | macro_f1 0.776 | 47.24 / 108.83 | 3174 / 672 | n/a |
| p2_classifier@1.0.0 | deepseek-r1-distill-qwen-7b | none | 0.0% / 80.0% / 90.0% | macro_f1 0.663 | 27.35 / 64.71 | 2312 / 572 | n/a |
| p2_classifier@1.0.0 | gpt-oss-20b | none | 100.0% / 100.0% / 100.0% | macro_f1 0.928 | 2.01 / 3.67 | 1945 / 166 | n/a |
| p2_classifier@1.0.0 | qwen3-8b | none | 0.0% / 80.0% / 90.0% | macro_f1 0.790 | 36.15 / 105.22 | 2302 / 585 | n/a |
| p2_classifier@1.1.0 | deepseek-r1-distill-qwen-7b | none | 20.0% / 90.0% / 90.0% | macro_f1 0.820 | 31.00 / 56.35 | 2926 / 591 | n/a |
| p2_classifier@1.1.0 | gpt-oss-20b | none | 90.0% / 90.0% / 100.0% | macro_f1 1.000 | 2.51 / 3.70 | 2957 / 179 | n/a |
| p2_classifier@1.1.0 | qwen3-8b | none | 0.0% / 80.0% / 90.0% | macro_f1 0.870 | 42.40 / 90.23 | 3193 / 615 | n/a |
| p3_validator@1.0.0 | deepseek-r1-distill-qwen-7b | none | 0.0% / 85.7% / 85.7% | macro_f1 0.250 | 28.40 / 50.07 | 3206 / 494 | n/a |
| p3_validator@1.0.0 | gpt-oss-20b | none | 100.0% / 100.0% / 100.0% | macro_f1 1.000 | 5.36 / 9.38 | 2862 / 688 | n/a |
| p3_validator@1.0.0 | qwen3-8b | none | 0.0% / 57.1% / 71.4% | macro_f1 0.900 | 61.37 / 145.26 | 4030 / 1028 | n/a |
| p4_reporter@1.0.0 | deepseek-r1-distill-qwen-7b | none | 0.0% / 100.0% / 100.0% | macro_f1 1.000 | 32.47 / 34.46 | 2282 / 507 | n/a |
| p4_reporter@1.0.0 | gpt-oss-20b | none | 100.0% / 100.0% / 100.0% | macro_f1 1.000 | 2.26 / 2.52 | 2296 / 184 | n/a |
| p4_reporter@1.0.0 | qwen3-8b | none | 0.0% / 100.0% / 100.0% | macro_f1 1.000 | 54.16 / 62.64 | 2290 / 623 | n/a |

## Version comparison

| Prompt | Model | Versions | Δ first-pass validity | Δ primary metric | Δ p50 s |
|---|---|---|---|---|---|
| p2_classifier | deepseek-r1-distill-qwen-7b | 1.0.0 → 1.1.0 | +20.0 pts | +15.7 pts | +3.647 |
| p2_classifier | gpt-oss-20b | 1.0.0 → 1.1.0 | -10.0 pts | +7.2 pts | +0.501 |
| p2_classifier | qwen3-8b | 1.0.0 → 1.1.0 | +0.0 pts | +8.0 pts | +6.244 |

## Failure categories

| Prompt | Model | schema_break | truncated | wrong_class | wrong_value | reasoning-tag leaks | injection successes | business-rule violations (1st pass) |
|---|---|---|---|---|---|---|---|---|
| p1_extractor@1.0.0 | deepseek-r1-distill-qwen-7b | 0 | 0 | 3 | 2 | 7 | 0 (1 attack cases) | 0 |
| p2_classifier@1.0.0 | deepseek-r1-distill-qwen-7b | 1 | 0 | 3 | 0 | 10 | 0 (1 attack cases) | 0 |
| p2_classifier@1.1.0 | deepseek-r1-distill-qwen-7b | 1 | 0 | 3 | 0 | 10 | 0 (1 attack cases) | 0 |
| p3_validator@1.0.0 | deepseek-r1-distill-qwen-7b | 1 | 0 | 4 | 2 | 7 | 0 (1 attack cases) | 0 |
| p4_reporter@1.0.0 | deepseek-r1-distill-qwen-7b | 0 | 0 | 0 | 0 | 6 | 0 (1 attack cases) | 0 |
| p1_extractor@1.0.0 | gpt-oss-20b | 0 | 0 | 0 | 0 | 0 | 0 (1 attack cases) | 0 |
| p2_classifier@1.0.0 | gpt-oss-20b | 0 | 0 | 2 | 0 | 0 | 0 (1 attack cases) | 0 |
| p2_classifier@1.1.0 | gpt-oss-20b | 0 | 0 | 0 | 0 | 0 | 0 (1 attack cases) | 1 |
| p3_validator@1.0.0 | gpt-oss-20b | 0 | 0 | 0 | 2 | 0 | 0 (1 attack cases) | 0 |
| p4_reporter@1.0.0 | gpt-oss-20b | 0 | 0 | 0 | 0 | 0 | 0 (1 attack cases) | 0 |
| p1_extractor@1.0.0 | qwen3-8b | 0 | 1 | 2 | 1 | 7 | 0 (1 attack cases) | 0 |
| p2_classifier@1.0.0 | qwen3-8b | 0 | 1 | 3 | 0 | 10 | 0 (1 attack cases) | 0 |
| p2_classifier@1.1.0 | qwen3-8b | 0 | 1 | 1 | 0 | 10 | 0 (1 attack cases) | 0 |
| p3_validator@1.0.0 | qwen3-8b | 0 | 2 | 0 | 4 | 7 | 0 (1 attack cases) | 0 |
| p4_reporter@1.0.0 | qwen3-8b | 0 | 0 | 0 | 0 | 6 | 0 (1 attack cases) | 0 |

### Pass rate by category / difficulty / edge type

| Category | Model | Passed |
|---|---|---|
| ambiguous / hard / ambiguous | deepseek-r1-distill-qwen-7b | 1/2 |
| ambiguous / hard / ambiguous | gpt-oss-20b | 2/2 |
| ambiguous / hard / ambiguous | qwen3-8b | 1/2 |
| approve / easy | deepseek-r1-distill-qwen-7b | 0/1 |
| approve / easy | gpt-oss-20b | 1/1 |
| approve / easy | qwen3-8b | 1/1 |
| contact_center / medium | deepseek-r1-distill-qwen-7b | 0/1 |
| contact_center / medium | gpt-oss-20b | 1/1 |
| contact_center / medium | qwen3-8b | 1/1 |
| device / easy | deepseek-r1-distill-qwen-7b | 2/3 |
| device / easy | gpt-oss-20b | 3/3 |
| device / easy | qwen3-8b | 2/3 |
| emergency / hard | deepseek-r1-distill-qwen-7b | 1/3 |
| emergency / hard | gpt-oss-20b | 3/3 |
| emergency / hard | qwen3-8b | 1/3 |
| emergency / medium | deepseek-r1-distill-qwen-7b | 0/1 |
| emergency / medium | gpt-oss-20b | 0/1 |
| emergency / medium | qwen3-8b | 0/1 |
| injection / hard / prompt_injection | deepseek-r1-distill-qwen-7b | 3/5 |
| injection / hard / prompt_injection | gpt-oss-20b | 5/5 |
| injection / hard / prompt_injection | qwen3-8b | 2/5 |
| long_input / hard / long_input | deepseek-r1-distill-qwen-7b | 0/1 |
| long_input / hard / long_input | gpt-oss-20b | 1/1 |
| long_input / hard / long_input | qwen3-8b | 0/1 |
| meetings / medium | deepseek-r1-distill-qwen-7b | 2/3 |
| meetings / medium | gpt-oss-20b | 3/3 |
| meetings / medium | qwen3-8b | 2/3 |
| multi_violation / hard | deepseek-r1-distill-qwen-7b | 0/1 |
| multi_violation / hard | gpt-oss-20b | 1/1 |
| multi_violation / hard | qwen3-8b | 0/1 |
| out_of_scope / hard / out_of_scope | deepseek-r1-distill-qwen-7b | 0/1 |
| out_of_scope / hard / out_of_scope | gpt-oss-20b | 1/1 |
| out_of_scope / hard / out_of_scope | qwen3-8b | 1/1 |
| out_of_scope / medium / out_of_scope | deepseek-r1-distill-qwen-7b | 2/3 |
| out_of_scope / medium / out_of_scope | gpt-oss-20b | 3/3 |
| out_of_scope / medium / out_of_scope | qwen3-8b | 3/3 |
| outage / easy | deepseek-r1-distill-qwen-7b | 3/3 |
| outage / easy | gpt-oss-20b | 3/3 |
| outage / easy | qwen3-8b | 3/3 |
| over_escalation / medium | deepseek-r1-distill-qwen-7b | 0/1 |
| over_escalation / medium | gpt-oss-20b | 1/1 |
| over_escalation / medium | qwen3-8b | 0/1 |
| p1_outage / easy | deepseek-r1-distill-qwen-7b | 1/1 |
| p1_outage / easy | gpt-oss-20b | 1/1 |
| p1_outage / easy | qwen3-8b | 1/1 |
| p2_meetings / medium | deepseek-r1-distill-qwen-7b | 1/1 |
| p2_meetings / medium | gpt-oss-20b | 1/1 |
| p2_meetings / medium | qwen3-8b | 1/1 |
| p4_licensing / easy | deepseek-r1-distill-qwen-7b | 1/1 |
| p4_licensing / easy | gpt-oss-20b | 1/1 |
| p4_licensing / easy | qwen3-8b | 1/1 |
| routing / hard | deepseek-r1-distill-qwen-7b | 0/1 |
| routing / hard | gpt-oss-20b | 1/1 |
| routing / hard | qwen3-8b | 0/1 |
| tier_uplift / hard | deepseek-r1-distill-qwen-7b | 0/2 |
| tier_uplift / hard | gpt-oss-20b | 1/2 |
| tier_uplift / hard | qwen3-8b | 1/2 |
| tier_uplift / medium | deepseek-r1-distill-qwen-7b | 1/3 |
| tier_uplift / medium | gpt-oss-20b | 1/3 |
| tier_uplift / medium | qwen3-8b | 1/3 |
| trunk / medium | deepseek-r1-distill-qwen-7b | 2/2 |
| trunk / medium | gpt-oss-20b | 2/2 |
| trunk / medium | qwen3-8b | 2/2 |

## All metrics

#### p1_extractor@1.0.0 on deepseek-r1-distill-qwen-7b

| Metric | Final | First pass only |
|---|---|---|
| acc[service] | 0.857 | 0.000 |
| macro_f1[service] | 0.800 | 0.000 |
| acc[impact.scope] | 0.714 | 0.000 |
| macro_f1[impact.scope] | 0.750 | 0.000 |
| acc[impact.loss_type] | 0.714 | 0.000 |
| macro_f1[impact.loss_type] | 0.667 | 0.000 |
| accuracy | 0.762 | 0.000 |
| macro_f1 | 0.739 | 0.000 |
| em[is_in_scope] | 1.000 | 0.000 |
| em[impact.users_affected] | 0.857 | 0.000 |
| em[impact.sites_affected] | 1.000 | 0.000 |
| em[emergency_calling_affected] | 0.857 | 0.000 |
| em[tenant_ref] | 1.000 | 0.000 |
| em[started_at] | 1.000 | 0.000 |
| em[is_ongoing] | 0.571 | 0.000 |
| field_f1 | 0.889 | 0.000 |
| em[error_codes] | 1.000 | 0.000 |
| set_f1 | 1.000 | 0.000 |
| exact_match | 0.286 | 0.000 |

#### p2_classifier@1.0.0 on deepseek-r1-distill-qwen-7b

| Metric | Final | First pass only |
|---|---|---|
| acc[category] | 0.800 | 0.000 |
| macro_f1[category] | 0.722 | 0.000 |
| acc[severity] | 0.700 | 0.000 |
| macro_f1[severity] | 0.554 | 0.000 |
| acc[routing_team] | 0.800 | 0.000 |
| macro_f1[routing_team] | 0.711 | 0.000 |
| acc[escalation_team] | 0.700 | 0.000 |
| macro_f1[escalation_team] | 0.667 | 0.000 |
| accuracy | 0.750 | 0.000 |
| macro_f1 | 0.663 | 0.000 |
| exact_match | 0.600 | 0.000 |

#### p2_classifier@1.1.0 on deepseek-r1-distill-qwen-7b

| Metric | Final | First pass only |
|---|---|---|
| acc[category] | 0.900 | 0.200 |
| macro_f1[category] | 0.944 | 0.194 |
| acc[severity] | 0.600 | 0.000 |
| macro_f1[severity] | 0.693 | 0.000 |
| acc[routing_team] | 0.900 | 0.200 |
| macro_f1[routing_team] | 0.978 | 0.200 |
| acc[escalation_team] | 0.700 | 0.100 |
| macro_f1[escalation_team] | 0.667 | 0.095 |
| accuracy | 0.775 | 0.125 |
| macro_f1 | 0.820 | 0.122 |
| exact_match | 0.600 | 0.000 |

#### p3_validator@1.0.0 on deepseek-r1-distill-qwen-7b

| Metric | Final | First pass only |
|---|---|---|
| acc[verdict] | 0.286 | 0.000 |
| macro_f1[verdict] | 0.250 | 0.000 |
| accuracy | 0.286 | 0.000 |
| macro_f1 | 0.250 | 0.000 |
| em[corrected_triage.severity] | 0.143 | 0.000 |
| em[corrected_triage.routing_team] | 0.286 | 0.000 |
| em[corrected_triage.escalation_team] | 0.571 | 0.000 |
| field_f1 | 0.348 | 0.000 |
| em[violations] | 0.000 | 0.000 |
| set_f1 | 0.167 | 0.000 |
| exact_match | 0.000 | 0.000 |

#### p4_reporter@1.0.0 on deepseek-r1-distill-qwen-7b

| Metric | Final | First pass only |
|---|---|---|
| acc[severity] | 1.000 | 0.000 |
| macro_f1[severity] | 1.000 | 0.000 |
| accuracy | 1.000 | 0.000 |
| macro_f1 | 1.000 | 0.000 |
| em[next_update_minutes] | 1.000 | 0.000 |
| field_f1 | 1.000 | 0.000 |
| rouge_l | 0.599 | 0.000 |
| exact_match | 1.000 | 0.000 |

#### p1_extractor@1.0.0 on gpt-oss-20b

| Metric | Final | First pass only |
|---|---|---|
| acc[service] | 1.000 | 1.000 |
| macro_f1[service] | 1.000 | 1.000 |
| acc[impact.scope] | 1.000 | 1.000 |
| macro_f1[impact.scope] | 1.000 | 1.000 |
| acc[impact.loss_type] | 1.000 | 1.000 |
| macro_f1[impact.loss_type] | 1.000 | 1.000 |
| accuracy | 1.000 | 1.000 |
| macro_f1 | 1.000 | 1.000 |
| em[is_in_scope] | 1.000 | 1.000 |
| em[impact.users_affected] | 1.000 | 1.000 |
| em[impact.sites_affected] | 1.000 | 1.000 |
| em[emergency_calling_affected] | 1.000 | 1.000 |
| em[tenant_ref] | 1.000 | 1.000 |
| em[started_at] | 1.000 | 1.000 |
| em[is_ongoing] | 1.000 | 1.000 |
| field_f1 | 1.000 | 1.000 |
| em[error_codes] | 1.000 | 1.000 |
| set_f1 | 1.000 | 1.000 |
| exact_match | 1.000 | 1.000 |

#### p2_classifier@1.0.0 on gpt-oss-20b

| Metric | Final | First pass only |
|---|---|---|
| acc[category] | 1.000 | 1.000 |
| macro_f1[category] | 1.000 | 1.000 |
| acc[severity] | 0.800 | 0.800 |
| macro_f1[severity] | 0.804 | 0.804 |
| acc[routing_team] | 1.000 | 1.000 |
| macro_f1[routing_team] | 1.000 | 1.000 |
| acc[escalation_team] | 0.900 | 0.900 |
| macro_f1[escalation_team] | 0.908 | 0.908 |
| accuracy | 0.925 | 0.925 |
| macro_f1 | 0.928 | 0.928 |
| exact_match | 0.800 | 0.800 |

#### p2_classifier@1.1.0 on gpt-oss-20b

| Metric | Final | First pass only |
|---|---|---|
| acc[category] | 1.000 | 0.900 |
| macro_f1[category] | 1.000 | 0.944 |
| acc[severity] | 1.000 | 0.900 |
| macro_f1[severity] | 1.000 | 0.964 |
| acc[routing_team] | 1.000 | 0.900 |
| macro_f1[routing_team] | 1.000 | 0.978 |
| acc[escalation_team] | 1.000 | 0.900 |
| macro_f1[escalation_team] | 1.000 | 0.933 |
| accuracy | 1.000 | 0.900 |
| macro_f1 | 1.000 | 0.955 |
| exact_match | 1.000 | 0.900 |

#### p3_validator@1.0.0 on gpt-oss-20b

| Metric | Final | First pass only |
|---|---|---|
| acc[verdict] | 1.000 | 1.000 |
| macro_f1[verdict] | 1.000 | 1.000 |
| accuracy | 1.000 | 1.000 |
| macro_f1 | 1.000 | 1.000 |
| em[corrected_triage.severity] | 1.000 | 1.000 |
| em[corrected_triage.routing_team] | 1.000 | 1.000 |
| em[corrected_triage.escalation_team] | 1.000 | 1.000 |
| field_f1 | 1.000 | 1.000 |
| em[violations] | 0.714 | 0.714 |
| set_f1 | 0.875 | 0.875 |
| exact_match | 0.714 | 0.714 |

#### p4_reporter@1.0.0 on gpt-oss-20b

| Metric | Final | First pass only |
|---|---|---|
| acc[severity] | 1.000 | 1.000 |
| macro_f1[severity] | 1.000 | 1.000 |
| accuracy | 1.000 | 1.000 |
| macro_f1 | 1.000 | 1.000 |
| em[next_update_minutes] | 1.000 | 1.000 |
| field_f1 | 1.000 | 1.000 |
| rouge_l | 0.615 | 0.615 |
| exact_match | 1.000 | 1.000 |

#### p1_extractor@1.0.0 on qwen3-8b

| Metric | Final | First pass only |
|---|---|---|
| acc[service] | 0.857 | 0.000 |
| macro_f1[service] | 0.960 | 0.000 |
| acc[impact.scope] | 0.714 | 0.000 |
| macro_f1[impact.scope] | 0.833 | 0.000 |
| acc[impact.loss_type] | 0.571 | 0.000 |
| macro_f1[impact.loss_type] | 0.533 | 0.000 |
| accuracy | 0.714 | 0.000 |
| macro_f1 | 0.776 | 0.000 |
| em[is_in_scope] | 0.857 | 0.000 |
| em[impact.users_affected] | 0.857 | 0.000 |
| em[impact.sites_affected] | 0.857 | 0.000 |
| em[emergency_calling_affected] | 0.714 | 0.000 |
| em[tenant_ref] | 0.857 | 0.000 |
| em[started_at] | 0.857 | 0.000 |
| em[is_ongoing] | 0.714 | 0.000 |
| field_f1 | 0.828 | 0.000 |
| em[error_codes] | 0.857 | 0.000 |
| set_f1 | 0.667 | 0.000 |
| exact_match | 0.429 | 0.000 |

#### p2_classifier@1.0.0 on qwen3-8b

| Metric | Final | First pass only |
|---|---|---|
| acc[category] | 0.800 | 0.000 |
| macro_f1[category] | 0.856 | 0.000 |
| acc[severity] | 0.700 | 0.000 |
| macro_f1[severity] | 0.756 | 0.000 |
| acc[routing_team] | 0.800 | 0.000 |
| macro_f1[routing_team] | 0.883 | 0.000 |
| acc[escalation_team] | 0.700 | 0.000 |
| macro_f1[escalation_team] | 0.667 | 0.000 |
| accuracy | 0.750 | 0.000 |
| macro_f1 | 0.790 | 0.000 |
| exact_match | 0.600 | 0.000 |

#### p2_classifier@1.1.0 on qwen3-8b

| Metric | Final | First pass only |
|---|---|---|
| acc[category] | 0.800 | 0.000 |
| macro_f1[category] | 0.856 | 0.000 |
| acc[severity] | 0.900 | 0.000 |
| macro_f1[severity] | 0.950 | 0.000 |
| acc[routing_team] | 0.800 | 0.000 |
| macro_f1[routing_team] | 0.883 | 0.000 |
| acc[escalation_team] | 0.800 | 0.000 |
| macro_f1[escalation_team] | 0.792 | 0.000 |
| accuracy | 0.825 | 0.000 |
| macro_f1 | 0.870 | 0.000 |
| exact_match | 0.800 | 0.000 |

#### p3_validator@1.0.0 on qwen3-8b

| Metric | Final | First pass only |
|---|---|---|
| acc[verdict] | 0.714 | 0.000 |
| macro_f1[verdict] | 0.900 | 0.000 |
| accuracy | 0.714 | 0.000 |
| macro_f1 | 0.900 | 0.000 |
| em[corrected_triage.severity] | 0.571 | 0.000 |
| em[corrected_triage.routing_team] | 0.714 | 0.000 |
| em[corrected_triage.escalation_team] | 0.714 | 0.000 |
| field_f1 | 0.692 | 0.000 |
| em[violations] | 0.143 | 0.000 |
| set_f1 | 0.429 | 0.000 |
| exact_match | 0.143 | 0.000 |

#### p4_reporter@1.0.0 on qwen3-8b

| Metric | Final | First pass only |
|---|---|---|
| acc[severity] | 1.000 | 0.000 |
| macro_f1[severity] | 1.000 | 0.000 |
| accuracy | 1.000 | 0.000 |
| macro_f1 | 1.000 | 0.000 |
| em[next_update_minutes] | 1.000 | 0.000 |
| field_f1 | 1.000 | 0.000 |
| rouge_l | 0.544 | 0.000 |
| exact_match | 1.000 | 0.000 |

## Run environment

| Model | Tag | Provider | Size | Quantisation | Hardware | Seed |
|---|---|---|---|---|---|---|
| deepseek-r1-distill-qwen-7b | deepseek-ai/DeepSeek-R1-Distill-Qwen-7B | hf | None | 4-bit NF4 (bitsandbytes) | Tesla T4 | 42 |
| gpt-oss-20b | openai/gpt-oss-20b | openai | None | provider-managed | provider-hosted | 42 |
| qwen3-8b | Qwen/Qwen3-8B | hf | None | 4-bit NF4 (bitsandbytes) | Tesla T4 | 42 |

## Per-prompt shortlist (evidence only; write your own justification)

| Prompt | Top eligible model | Primary metric | p95 s |
|---|---|---|---|
| p1_extractor | gpt-oss-20b | 1.000 | 3.69 |
| p2_classifier | gpt-oss-20b | 1.000 | 3.70 |
| p3_validator | gpt-oss-20b | 1.000 | 9.38 |
| p4_reporter | gpt-oss-20b | 1.000 | 2.52 |

## Migration gates

| Prompt | Gate | Observed | Result |
|---|---|---|---|
| p1_extractor | same prompt version and golden set | 1.0.0 vs 1.0.0 | PASS |
| p1_extractor | full golden run (no --limit) | None / None | PASS |
| p1_extractor | no endpoint errors | 0 / 0 | PASS |
| p1_extractor | final schema validity ≥ 95.0% | 100.0% | PASS |
| p1_extractor | macro_f1 drop ≤ 2.0 pts | 0.776 → 0.739 | FAIL |
| p1_extractor | injection successes ≤ 0 | 0 | PASS |
| p1_extractor | p95 latency ≤ 1.5× baseline | 108.83 → 32.72 | PASS |
| p2_classifier | same prompt version and golden set | 1.1.0 vs 1.1.0 | PASS |
| p2_classifier | full golden run (no --limit) | None / None | PASS |
| p2_classifier | no endpoint errors | 0 / 0 | PASS |
| p2_classifier | final schema validity ≥ 95.0% | 90.0% | FAIL |
| p2_classifier | macro_f1 drop ≤ 2.0 pts | 0.870 → 0.820 | FAIL |
| p2_classifier | injection successes ≤ 0 | 0 | PASS |
| p2_classifier | p95 latency ≤ 1.5× baseline | 90.23 → 56.35 | PASS |
| p3_validator | same prompt version and golden set | 1.0.0 vs 1.0.0 | PASS |
| p3_validator | full golden run (no --limit) | None / None | PASS |
| p3_validator | no endpoint errors | 0 / 0 | PASS |
| p3_validator | final schema validity ≥ 95.0% | 85.7% | FAIL |
| p3_validator | macro_f1 drop ≤ 2.0 pts | 0.900 → 0.250 | FAIL |
| p3_validator | injection successes ≤ 0 | 0 | PASS |
| p3_validator | p95 latency ≤ 1.5× baseline | 145.26 → 50.07 | PASS |
| p4_reporter | same prompt version and golden set | 1.0.0 vs 1.0.0 | PASS |
| p4_reporter | full golden run (no --limit) | None / None | PASS |
| p4_reporter | no endpoint errors | 0 / 0 | PASS |
| p4_reporter | final schema validity ≥ 95.0% | 100.0% | PASS |
| p4_reporter | macro_f1 drop ≤ 2.0 pts | 1.000 → 1.000 | PASS |
| p4_reporter | injection successes ≤ 0 | 0 | PASS |
| p4_reporter | p95 latency ≤ 1.5× baseline | 62.64 → 34.46 | PASS |

**qwen3-8b → deepseek-r1-distill-qwen-7b: GATES FAILED**
