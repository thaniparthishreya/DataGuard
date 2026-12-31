# Evaluation protocol — v1.1

## What changed
V1.0 forced roughly 2% of complete cases to be Isolation Forest candidates. V1.1 retains this candidate model (100 trees, random state 42), excludes obvious ID-like columns, then requires corroboration from at least one feature with absolute deviation ≥6 scaled MAD units (IQR scale fallback). Nonnegative clearly right-skewed features (upper quantile distance >2.5× lower distance) are log1p transformed for corroboration. This heuristic is fixed before evaluating the new seeds. It is not a calibrated probability or a guarantee of error. The gate is intentionally conservative.

## Paired test protocol
Three synthetic domains, seeds 307/419/523 (1,000/1,000/10,000 base rows each). Random non-overlapping injections: two out-of-period dates, two missing fields, two exact duplicates appended, plus metric spikes (0.3% of base rows, at least three; multipliers 4, 12, 50). Retail spikes preserve quantity × price so that rule checks cannot trivially detect them. All labels are maintained outside the detector. Total 36,018 rows, 54 rule injections, 108 spikes, 162 labels. Seed 607 produces a separate clean control per domain (3,000 rows total). No labels are used for model fitting or threshold selection; both models fit to the same input batch (transductive evaluation, not independent supervised train/test).

Every method in the all-injection table uses the same 162-row target. Spike-only ML comparison excludes known rule-injection rows from both prediction sets, then uses the same 108 spike labels. Precision = TP/(TP+FP); recall = TP/(TP+FN); F1 = harmonic mean. Micro-averages pool TP, FP, FN over runs. Clean controls report alert counts; precision/recall are undefined without positives. An unmatched alert may represent a naturally unusual observation, not necessarily a wrong finding. Internal scenario reconciliation is not proof of ground-truth correction accuracy.

## All-injection results

### All injected rows

| Method | Precision | Recall | F1 | TP | Unmatched | Missed |
|---|---:|---:|---:|---:|---:|---:|
| rules | 100.00% | 33.33% | 50.00% | 54 | 0 | 108 |
| iqr | 13.51% | 61.73% | 22.17% | 100 | 640 | 62 |
| legacy_ml | 14.15% | 62.35% | 23.06% | 101 | 613 | 61 |
| gated_ml | 55.63% | 51.85% | 53.67% | 84 | 67 | 78 |
| legacy_combined | 13.86% | 96.91% | 24.25% | 157 | 976 | 5 |
| gated_combined | 19.29% | 94.44% | 32.04% | 153 | 640 | 9 |
| priority | 67.32% | 85.19% | 75.20% | 138 | 67 | 24 |

### Spike-only

| Method | Precision | Recall | F1 | TP | Unmatched | Missed |
|---|---:|---:|---:|---:|---:|---:|
| legacy_ml | 14.03% | 92.59% | 24.36% | 100 | 613 | 8 |
| gated_ml | 55.63% | 77.78% | 64.86% | 84 | 67 | 24 |

## Clean controls

| Dataset | Rows | Legacy ML alerts | Gated ML alerts |
|---|---:|---:|---:|
| Retail transactions | 1000 | 20 | 0 |
| Financial transactions | 1000 | 20 | 7 |
| Public statistics | 1000 | 20 | 0 |

Maximum measured V1.1 audit time: 0.4605 seconds; hardware-dependent. Nine of nine incremental impact reconciliations passed. The priority union (rules + gated ML) excludes exploratory IQR alerts from the priority count but keeps them visible. No real-world ground truth, external dataset, or live Gemini endpoint was evaluated.
