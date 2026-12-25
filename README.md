# Credit Line Increase (CLI) Strategy & Delinquency Impact Analysis

A reproducible, borrower-level credit-risk analytics project that segments credit-card clients, simulates a targeted credit-line-increase (CLI) policy, and quantifies an illustrative interchange-revenue versus expected-loss trade-off.

> **Important:** This is a scenario analysis, not a causal evaluation of a real CLI programme and not a production credit-decision model. The source dataset does not contain actual CLI assignments, before/after credit limits, spend responses, or account vintages.

## Business question

A bank may increase the credit line of customers who have high utilisation but a clean recent repayment record. The commercial opportunity is additional card spend; the risk is that a higher available line may increase loss exposure. This project makes those assumptions explicit and compares risk grades before recommending whether a policy is economically attractive under the stated assumptions.

## Dataset

- **Source:** [UCI Machine Learning Repository — Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients)
- **Creator / citation:** Yeh, I.-C. (2009), *Default of Credit Card Clients*, UCI Machine Learning Repository, [doi:10.24432/C55S3H](https://doi.org/10.24432/C55S3H).
- **Sample:** 30,000 Taiwan credit-card clients; monthly repayment and bill/payment history from April–September 2005; target is default payment in the following month.
- **Licence:** UCI lists the dataset under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Preserve attribution when redistributing adapted data or results.
- **Raw data policy:** the original workbook is downloaded by `data/download_data.py` into `data/raw/` and is not committed.

The original field names include `PAY_0`, `PAY_2`, `PAY_3`, `PAY_4`, `PAY_5`, and `PAY_6`—there is no `PAY_1` column in this dataset. `PAY_0` is the most recent month; `PAY_6` is the oldest month in the six-month history. Positive repayment-status values indicate delayed repayment; zero and negative values are treated as non-delinquent for the rule-based analysis.

## Methodology

1. **Preparation:** standardise column names, remove duplicate IDs, handle missing predictor values, recode demographic categories, one-hot encode the categorical labels, and engineer latest/average utilisation, payment-to-bill ratios, number of delayed months, maximum delay, and recent-clean indicators.
2. **Risk segmentation:**
   - **Prime:** no delayed month (`PAY > 0`) across the six observed months.
   - **Standard:** exactly one delayed month and the maximum delay is one month.
   - **Subprime:** all remaining repayment histories.
3. **CLI eligibility:** Prime or Standard clients with latest-month utilisation above 70% and no positive repayment-status value in the latest three observed months (`PAY_0`, `PAY_2`, `PAY_3`).
4. **CLI simulation:** increase the eligible client's credit limit by 25%. Project incremental spend as the incremental line multiplied by six-month average utilisation and a 50% spend-conversion assumption.
5. **Risk–return:** apply a 1.75% interchange rate to projected incremental spend. Estimate incremental expected loss as segment default rate × incremental credit line × 65% LGD. Stress the eligible-cohort default rate by +0, +1, +2 and +5 percentage points.
6. **DiD-style diagnostic:** compare average monthly delinquency rates in April–June versus July–September for eligible and ineligible groups. This is deliberately labelled descriptive, not causal (see limitations below).

## Sample findings

The sample outputs in `outputs/` cover 30,000 records, with an overall observed next-month default rate of **22.12%**. Monetary amounts are in **New Taiwan dollars (NT$)**.

### Risk segmentation

| Segment | Borrowers | Portfolio share | Next-month default rate | Average utilisation |
|---|---:|---:|---:|---:|
| Prime | 19,931 | 66.44% | 11.71% | 34.0% |
| Standard | 1,666 | 5.55% | 25.09% | 3.3% |
| Subprime | 8,403 | 28.01% | 46.22% | 52.0% |

The risk grades separate materially: the Subprime group's observed next-month default rate is about four times the Prime rate.

### Targeted CLI policy

The eligibility rule selects **5,993 clients (19.98% of the sample)**. Under the 25% line-increase and 50% spend-conversion assumptions:

| Metric | Sample estimate |
|---|---:|
| Average latest utilisation among eligible clients | 94.77% |
| Incremental credit line | NT$182.04 million |
| Projected incremental spend | NT$67.62 million |
| Interchange revenue at 1.75% | NT$1.18 million |
| Expected loss at 14.07% default rate and 65% LGD | NT$16.64 million |
| **Net benefit (interchange less expected loss)** | **−NT$15.46 million** |

On an interchange-only basis, this scenario is not economically attractive. This is not a complete customer-profitability result: interest income, fees, funding cost, operating cost, utilisation response, exposure-at-default conversion, and customer lifetime value are not observed here.

### Default-rate sensitivity for the eligible group

| Default-rate uplift | Expected loss | Net benefit |
|---:|---:|---:|
| +0 pp | NT$16.64m | −NT$15.46m |
| +1 pp | NT$17.83m | −NT$16.64m |
| +2 pp | NT$19.01m | −NT$17.83m |
| +5 pp | NT$22.56m | −NT$21.38m |

### DiD-style diagnostic (not causal)

The eligible group has a 0.00% monthly delinquency rate in both three-month windows, while the ineligible group moves from 13.27% in April–June to 21.48% in July–September. The descriptive difference-in-differences contrast is **−8.21 percentage points**.

This number must **not** be interpreted as the effect of a CLI. Eligibility itself requires clean repayment status in July–September, which overlaps the post period. The treated group's post-period delinquency outcome is therefore zero by construction. In addition, no account actually receives a measured line increase in this dataset. A credible causal study needs observed treatment timing, an untreated comparison group, pre-treatment outcome history, and a defensible identification strategy (for example, randomised rollout or a policy-threshold design).

## Charts

- `outputs/segment_default_rates.png` — next-month default rate by segment.
- `outputs/utilisation_distributions.png` — average six-month utilisation distribution (generated when the full pipeline is run).
- `outputs/risk_return_by_segment.png` — illustrative interchange revenue versus expected loss under a 25% increase for each segment.
- `outputs/historical_delinquency_trend.png` — historical delinquency rates by month and segment. This is not a vintage curve; the dataset has no account-origination dates.

## How to run

```bash
# 1. Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Download the original UCI workbook
python data/download_data.py

# 4. Run the entire pipeline
python src/run_all.py
```

Each stage can also run independently, in order:

```bash
python data/download_data.py
python src/data_prep.py
python src/segmentation.py
python src/cli_simulation.py
python src/risk_return.py
python src/did_analysis.py
python src/visualization.py
```

Run unit tests with `pytest -q`.

## Repository structure

```text
cli-strategy-delinquency-impact/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── download_data.py
│   └── raw/                  # downloaded locally; not committed
├── src/
│   ├── config.py
│   ├── data_prep.py
│   ├── segmentation.py
│   ├── cli_simulation.py
│   ├── risk_return.py
│   ├── did_analysis.py
│   ├── visualization.py
│   └── run_all.py
├── tests/
│   └── test_logic.py
└── outputs/                  # sample tables and charts
```

## Assumptions and limitations

- CLI increase is 25% of current credit limit.
- Projected incremental spend equals incremental line × average historical utilisation × 50% conversion. This is a scenario assumption, not an estimated behavioural response.
- Interchange is 1.75% of incremental spend; no other revenue or cost components are included.
- LGD is 65%. Incremental expected loss is calculated on the full incremental line (not expected drawn exposure), which is a deliberately simplified and potentially conservative EAD proxy.
- The target is next-month default, not a long-horizon PD. Applying it to a line-increase exposure is a horizon simplification.
- Segment assignment is a transparent heuristic, not a statistically trained scorecard.
- Historical 2005 Taiwan data should not be treated as a current Indian portfolio benchmark.
- The DiD-style result is non-causal because the data has no CLI treatment and the eligibility rule uses the post-period repayment status.
- No vintage analysis is possible without account-opening/origination dates.

## Build-time output provenance

The sample tables and charts were calculated from a 30,000-row CSV mirror carrying the canonical UCI field names and target. The included downloader points to the official UCI workbook; re-run `python src/run_all.py` after downloading it to regenerate outputs from the original workbook. The raw data and borrower-level intermediate files are excluded from version control.

## Tech stack

Python, pandas, NumPy, Matplotlib, requests, xlrd, pytest.

## Author

**Anurag Jain**
