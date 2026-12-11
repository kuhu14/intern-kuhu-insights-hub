| Field | classify_v1 | classify_v2 |
|---|---|---|
| category | 7/10 (70%) | 9/10 (90%) |
| sentiment | 7/10 (70%) | 7/10 (70%) |
| urgency | 6/10 (60%) | 8/10 (80%) |
| sku_codes | 9/10 (90%) | 9/10 (90%) |

**classify_v1 disagreements** (mine -> model):

- N009 urgency: medium -> high
- N011 sentiment: neutral -> positive
- N015 sentiment: neutral -> negative
- N015 urgency: low -> medium
- N020 category: product_quality -> demand_feedback
- N025 urgency: low -> high
- N030 urgency: high -> medium
- N035 category: stock_out -> other
- N035 sentiment: negative -> neutral
- N040 category: payment_credit -> demand_feedback
- N040 sku_codes: EM-1016;EM-1002 -> EM-1007;EM-1016

**classify_v2 disagreements** (mine -> model):

- N011 sentiment: neutral -> positive
- N015 sentiment: neutral -> negative
- N015 urgency: low -> medium
- N030 urgency: high -> medium
- N035 category: stock_out -> other
- N040 sentiment: neutral -> negative
- N040 sku_codes: EM-1016;EM-1002 -> EM-1002
