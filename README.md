# Can a credit-line increase grow profitable spend without breaching credit risk?

## Recommendation

**Do not launch a broad segment-only credit-line-increase (CLI) policy from this analysis.** For a controlled test only, use a conservative model-assisted eligibility rule: latest-month utilisation of at least 80%, predicted next-month default probability no higher than the illustrative 15% risk limit, and an initial 10% credit-line increase. Randomise eligible accounts into test and control groups and retain the control group throughout monitoring.

On the held-out test sample, the model-assisted rule selected 937 of 7,500 accounts (12.49%), with a 13.66% observed next-month default rate and 12.50% mean predicted PD. This was below the 15% risk limit proxy. The comparable Prime-segment rule selected 1,265 accounts but had a 15.18% observed default rate on the same holdout, slightly above the limit. This is a pilot hypothesis, not a production approval: the PD target is next-month default, not annual PD, and the model has not been validated on a current bank portfolio.

## Headline results

All money amounts are in New Taiwan dollars (NT$). The values below come from generated files in outputs/.

| Measure | Official-workbook result |
|---|---:|
| UCI borrowers processed | 30,000 |
| Logistic regression holdout AUC / KS | 0.7562 / 0.4026 |
| Model-assisted holdout policy | 937 of 7,500 accounts (12.49%) |
| Observed next-month default in model-assisted cohort | 13.66% (15% proxy limit) |
| Mean model PD in model-assisted cohort | 12.50% |
| Net benefit at 1x / 2x / 3x PD proxy | NT$0.809m / NT$0.377m / −NT$0.055m |
| Full-drawdown net at 1x / 3x PD proxy | NT$0.122m / −NT$2.115m |

## Main limitations

- The UCI data contains no actual CLI assignment, line-change date, spend response, or control group. No causal treatment effect can be estimated; this project does not estimate the causal impact of a CLI.
- The target is default in the following month. It is used as an annual-PD proxy only to make an illustrative scenario calculation possible; this likely understates annual risk. The project therefore shows 1x, 2x and 3x PD sensitivities, capped at 100%.
- Revenue, interest, funding, spend conversion, revolve share, APR, interchange and LGD are assumptions, not bank-observed economics. The incremental-spend amount is treated as an average incremental balance. A separate full-drawdown stress applies loss to the entire new credit line.
- The data describes Taiwan credit-card clients in 2005. It is not a current Indian credit-card portfolio or a direct benchmark for an American Express risk decision.
- No account-origination dates are available, so account-age cohorts cannot be constructed.

## Business question and context

A bank may offer a higher credit line to customers with high utilisation and a satisfactory repayment record. The opportunity is additional spend and revolve-related income; the risk is additional credit exposure and expected loss. The project compares transparent repayment-history segments, tests candidate CLI rules, applies a consistent annualised scenario-economics calculation, and evaluates a logistic-regression PD model on a held-out sample.

## Dataset and provenance

- **Source:** UCI Machine Learning Repository — Default of Credit Card Clients.
- **Citation:** Yeh, I.-C. (2009), *Default of Credit Card Clients*, UCI Machine Learning Repository, DOI: 10.24432/C55S3H.
- **Data:** 30,000 Taiwan credit-card clients; six monthly repayment-status, bill and payment fields; target is default in the following month.
- **Workbook:** the user manually downloaded the official UCI ZIP and supplied it. The workbook was extracted to data/raw/default of credit card clients.xls. The raw workbook is excluded from Git.
- **Reproducibility:** outputs/analysis_provenance.md records the manual-download provenance and workbook checksum. No GitHub mirror or substitute dataset was used for the current outputs.

The original field names are PAY_0, PAY_2, PAY_3, PAY_4, PAY_5 and PAY_6—there is no PAY_1. Positive repayment-status values indicate delayed repayment; zero and negative values are treated as non-delinquent for the rule-based analysis. The UCI workbook has a descriptive first row and its actual field names on the next row; the loader skips the descriptive row.

## Methodology

### 1. Data preparation and features

The pipeline normalises column names, removes duplicate IDs, fills missing predictor values with medians (or category modes), and preserves the target without imputation. It engineers latest and average bill-to-limit utilisation, payment-to-bill ratios, number of delayed repayment months, maximum delay, and a recent-clean indicator. Demographic categories are labelled and one-hot encoded for downstream modelling. ID is excluded from the PD model.

### 2. Repayment-history risk segments

The segmentation logic is intentionally rule-based:

- **Prime:** no positive repayment-status value in any of the six observed months.
- **Standard:** at least one delayed month, the latest three months (PAY_0, PAY_2, PAY_3) are clean, and maximum observed delay is no more than two months.
- **Subprime:** all remaining borrowers.

Official-workbook results in outputs/segment_profile.csv:

- Prime: 19,931 borrowers; 11.71% next-month default rate.
- Standard: 1,566 borrowers; 21.84% next-month default rate.
- Subprime: 8,503 borrowers; 46.57% next-month default rate.

The Standard rule allows a resolved historical delay; it avoids classifying borrowers as Subprime solely because of one old late month when recent repayment is clean.

### 3. CLI simulation and policy grid

The baseline simulation applies a 25% line increase to Prime/Standard borrowers with latest-month utilisation above 70% and clean repayment over the latest three months. It is an assumed policy, not an observed bank intervention.

The policy grid evaluates 45 scenarios: utilisation cut-offs of 50%, 60%, 70%, 80% and 90%, CLI increases of 10%, 15% and 25%, and each of the three risk segments. For each combination it saves account count, default-rate proxy, incremental credit line, incremental spend balance, economics, break-even PD, and base/2x/3x and full-drawdown stress results in outputs/policy_grid.csv.

The grid's conservative Prime candidate is a 10% line increase for borrowers with latest-month utilisation of at least 80%. It selects 5,100 borrowers in the full sample, with a 14.65% observed next-month default proxy and NT$3.66m net benefit at 1x. Its net benefit falls to −NT$0.70m at 3x. This is a grid candidate only; on the holdout sample the corresponding Prime/utilisation rule recorded a 15.18% default rate and breached the 15% proxy limit. The final pilot recommendation therefore uses the model-PD gate described above.

### 4. Annual economics on a consistent balance basis

src/risk_return.py exposes the economics(balance, pd_annual, ...) calculation. Balance is the simulated incremental-spend amount, treated as an average incremental balance:

- Annual interchange revenue = balance × 12 annual spend turns × 1.75% interchange.
- Interest income = balance × 50% revolve share × 15% APR.
- Funding cost = balance × 3% funding cost.
- Expected loss = balance × PD proxy × 65% LGD.
- Net benefit = interchange + interest − funding − expected loss.
- Break-even PD = (interchange + interest − funding) / (balance × LGD).

The 12 annual spend turns, 50% revolve share, 15% APR, 3% funding cost, 1.75% interchange and 65% LGD are illustrative assumptions from src/config.py; they are not estimated from UCI. The observed next-month default rate is used as the 1x annual-PD proxy, with 2x and 3x stresses capped at 100%. For full-drawdown stress, expected loss is calculated on the entire new credit line rather than the incremental spend balance.

Generated economics are in outputs/risk_return_by_segment.csv, outputs/policy_risk_return.csv and outputs/policy_sensitivity.csv. One-at-a-time sensitivity to spend turns, revolve share, APR, LGD and PD is shown in outputs/sensitivity_tornado.csv and outputs/sensitivity_tornado.svg (the pipeline also generates a PNG).

### 5. SQL / pandas parity

sql/segmentation.sql implements the same segment rules in SQL. src/sql_validation.py executes it against the cleaned client table using Python's built-in SQLite engine and compares the resulting segment account counts with pandas. All three counts match exactly; the generated comparison is outputs/sql_segmentation_validation.csv. The SQLite command-line executable was not present in the build environment, so execution used the SQLite library via Python rather than the sqlite3 shell.

### 6. Logistic-regression PD model

The model uses 40 numeric/boolean feature columns and excludes both ID and DEFAULT. It uses a stratified 75% train / 25% test split with random_state=42, a standard scaler and logistic regression. The holdout results are written to:

- outputs/pd_model_metrics.csv — AUC-ROC, KS and Brier score.
- outputs/pd_model_calibration.csv — ten-bin calibration table.
- outputs/policy_model_comparison.csv — segment-rule versus model-PD eligibility on the same test set.
- The borrower-level intermediate file outputs/pd_model_test_predictions.csv is generated locally for reproducibility but excluded from Git. outputs/cli_simulation_clients.csv and the raw workbook are also excluded from version control.

The model-PD policy requires latest-month utilisation of at least 80% and predicted next-month PD at or below 15%. The observed holdout default rate is reported alongside mean predicted PD; the threshold is a risk guardrail assumption, not a validated bank risk appetite.

## Monitoring plan for a controlled test

Before any rollout, define eligibility using a frozen model version and randomise eligible accounts into test and control groups within risk and utilisation bands (the illustrative allocation in outputs/scenario_assumptions.csv is 50% treatment / 50% holdout). Keep credit-line changes and assignment dates in the experiment log, and compare groups on an intention-to-treat basis. Do not replace the holdout with a before/after comparison.

Track monthly, by treatment and control cohort:

- 30+ days-past-due rate and roll rates into 60+/90+ DPD.
- Utilisation, incremental spend, average incremental balance and revolve share.
- Net loss rate, charge-offs, recoveries and expected-versus-realised loss.
- Interest income, interchange, funding cost and net contribution.
- Account closures and attrition.

Illustrative stop rules (all thresholds are assumptions to be calibrated to the bank's baseline and risk appetite before launch; see outputs/scenario_assumptions.csv): pause new increases if 30+ DPD exceeds control by more than 2 percentage points for two consecutive monthly reads; pause if realised loss exceeds 125% of the approved test budget; or pause if incremental spend remains below 50% of forecast after 60 days. Review attrition and profitability together; do not optimise for spend alone. Follow customers for 6–12 months to assess delayed credit losses.

## How to run

Place the official workbook at data/raw/default of credit card clients.xls. The downloader is optional; it is not needed when the workbook is already present.

    python -m venv .venv
    # Windows PowerShell: .venv/Scripts/Activate.ps1
    # macOS/Linux: source .venv/bin/activate
    pip install -r requirements.txt
    python src/run_all.py
    pytest -q

To download the official workbook yourself in a fresh clone, run python data/download_data.py once, then python src/run_all.py.

## Repository structure

    cli-strategy-delinquency-impact/
    ├── README.md
    ├── requirements.txt
    ├── pytest.ini
    ├── .gitignore
    ├── .github/workflows/tests.yml
    ├── data/
    │   ├── download_data.py
    │   └── raw/                         # official workbook locally; ignored by Git
    ├── sql/
    │   └── segmentation.sql
    ├── src/
    │   ├── config.py
    │   ├── data_prep.py
    │   ├── segmentation.py
    │   ├── cli_simulation.py
    │   ├── risk_return.py
    │   ├── policy_grid.py
    │   ├── sensitivity.py
    │   ├── sql_validation.py
    │   ├── pd_model.py
    │   ├── reporting.py
    │   ├── visualization.py
    │   └── run_all.py
    ├── tests/
    │   └── test_logic.py
    └── outputs/                         # regenerated summaries, tables and charts

## Tech stack

Python, pandas, NumPy, scikit-learn, Matplotlib, SQLite, xlrd / LibreOffice fallback, pytest.

## Author

**Anurag Jain**
