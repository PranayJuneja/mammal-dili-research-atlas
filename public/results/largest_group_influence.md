# Post-hoc largest-group influence analysis

Status: complete. This analysis was specified after the primary result was known. The locked 675-drug analysis and its complete-group bootstrap remain primary and are not replaced or relabelled.

The largest development chemical group was `scaffold:c1ccccc1` with **69 drugs** (40 concern-positive; 29 vNo). Excluding the complete group left **606 drugs in 459 groups**.

| Analysis | Model fitting | Drugs | $\Delta$AUROC D minus B | 95% complete-group bootstrap interval | Shift from locked primary |
|---|---|---:|---:|---:|---:|
| Locked primary reference | Original locked nested CV | 675 | -0.080 | -0.114 to -0.042 | -- |
| Largest-group full refit | Full five-repeat nested CV refit after group exclusion | 606 | -0.084 | -0.124 to -0.046 | -0.003 |
| Frozen-OOF conditional deletion | No refit; delete group from locked OOF evaluation only | 606 | -0.077 | -0.117 to -0.038 | +0.003 |

The **full nested-CV refit** is the model-building influence analysis: removing the group changes both training data and held-out evaluation. The **frozen-OOF deletion** estimates only conditional evaluation-set contribution under the already fitted locked models; it must not be described as training or model-building influence.

Both sensitivity intervals use 2,000 complete-chemical-group resamples on the 606-drug post-hoc population with a deterministic post-hoc seed. They are sensitivity intervals, not replacements for the locked primary interval and not a comprehensive correction for model-selection or repeated-CV dependence.
