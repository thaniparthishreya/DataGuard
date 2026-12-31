# DataGuard · v1.1
**Data integrity & decision impact** — Trust your data before you trust your decisions.

DataGuard is an interactive Python application for investigating unreliable datasets and estimating the consequences of proposed corrections. It separates deterministic evidence, statistical screening and conservative ML alerts, and keeps the analyst in control of changes.

## Why it matters

A synthetic retail dataset of 1,002 records reports revenue of $239,553. Simulating three proposed corrections changes the total to $215,001 (−$24,552, or −10.25%). One arithmetic mismatch accounts for $23,940 of the difference. DataGuard helps prioritize a consequential error instead of treating every flagged record equally. These figures are a synthetic demonstration, not realized savings.

| Correction | Incremental simulated impact |
|---|---:|
| Duplicate records | −$476 |
| Out-of-period date | −$136 |
| Revenue arithmetic mismatch | −$23,940 |
| Total | −$24,552 |

## Quick start
Python 3.12 recommended; macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m streamlit run app.py
```
Open http://localhost:8501. No cloud account or API key required. For matching direct dependency versions, install `requirements-tested.txt` instead. These are direct pins, not a complete transitive lock.

## Workflow

1. Choose a synthetic retail, financial or public-statistics demo, or upload a CSV/XLSX (up to 100,000 rows).
2. Select a numeric metric to sum, optional record key and reporting date/year.
3. Inspect rule findings, corroborating features for ML alerts and exploratory IQR alerts. Prioritize by impact.
4. Select proposed corrections, inspect the waterfall and review the adjusted total.
5. Export the scenario CSV, audit CSV or self-contained responsive HTML report. Example: [synthetic retail audit](examples/retail_audit.html).
6. Explore the Evaluation tab; switch between all-injection and spike-only model comparisons.

## Screenshots

### Dataset overview
![Overview](screenshots/overview.webp)

### Decision-impact simulation
![Decision impact](screenshots/decision_impact.webp)

### Paired ML evaluation
![Evaluation](screenshots/evaluation.webp)

## Architecture

```mermaid
flowchart TD
  A[CSV / XLSX / synthetic generator] --> B[Rule checks]
  A --> C[IQR exploratory screening]
  A --> D[Isolation Forest + robust feature gate]
  B --> E[Evidence and action review]
  C --> E
  D --> E
  E --> F[Selected scenario simulation]
  F --> G[Waterfall and audit exports]
  F -. opt-in aggregate only .-> H[Optional Gemini explanation]
  I[Reproducible benchmark] --> J[Evaluation dashboard]
```

- `engine.py`: deterministic checks, evidence and exclusion-first simulation
- `anomaly.py`: V1.0 baseline and conservative ML detector
- `datasets.py`: original demos and randomized evaluation fixtures
- `benchmark.py`: paired synthetic evaluation
- `report.py`: escaped, responsive HTML rendering
- `app.py`: interactive Streamlit UI; optional Gemini
- `test_engine.py`, `test_app.py`: regression and integration tests

## Evaluation highlights

Nine corrupted runs (36,018 rows, 162 injected labels) and three clean controls (3,000 rows), totaling 39,018 synthetic records. Both models are evaluated on the **same input rows and labels**. For the spike-only comparison, known rule-injection rows are excluded from predictions for both models.

| Spike-only evaluation | V1.0 | V1.1 |
|---|---:|---:|
| Precision | 14.03% | 55.63% |
| Recall | 92.59% | 77.78% |
| F1 | 24.36% | 64.86% |
| Unmatched alerts | 613 | 67 |
| Alerts on clean controls | 60 | 7 |

The conservative model reduces unmatched alerts while losing some recall. IQR remains available as a broad exploratory screen. See [BENCHMARK.md](BENCHMARK.md) for the all-label comparison, protocol and limitations.

```bash
python benchmark.py
```
The command writes `benchmark_results.json` with per-run and micro-averaged metrics, timings and version metadata.

## Optional Gemini

The app works entirely without Gemini. If you already have a key with available free quota, enter it in the Decision impact panel and explicitly consent to sending aggregate audit counts/actions and totals to Google. Raw rows are not sent by that feature. Model ID is configurable. No payment setup is required for DataGuard; free quotas and availability are account-dependent and not guaranteed. A billed key could incur charges. Keep secrets out of GitHub. Live Gemini calls were not tested for this release.

## Limitations and privacy

- Synthetic labels establish reproducibility, not real-world detection accuracy. Isolation Forest fits on each batch, not a separately trained production model.
- The robust gate can miss collective, subtle or contextual anomalies and features with zero robust scale. Complete-case numeric feature selection excludes some rows; inferred numeric columns may not be meaningful.
- Review-only findings are never automatically removed. Exact duplicates may represent legitimate events; the retail arithmetic rule assumes revenue equals quantity × price, with no discounts/taxes. Confirm selected correction assumptions before use.
- Dates are interpreted in UTC; invalid/missing numeric metric values are excluded from sums. The app expects unique column names and uses floating-point sums, not accounting-grade decimal arithmetic.
- Public hosting would process uploaded datasets server-side. Use local execution for private data. CSV preserves original text; be careful with untrusted formulas in spreadsheet applications.
- No public application deployment. Streamlit AppTest checks passed, and the overview, decision impact and evaluation screens were visually verified on macOS.

## Development and validation
26 automated tests passed, including Streamlit integration tests.

Python, pandas, NumPy, scikit-learn, Plotly, Streamlit, pytest. Developed as an independent portfolio project with AI-assisted implementation. No hackathon award or submission is claimed.
