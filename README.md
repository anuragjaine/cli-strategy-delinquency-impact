# Can a credit-line increase grow profitable spend without exceeding credit risk?

## Recommendation

**No CLI policy is recommended from this analysis.** The fixed model-assisted rule selected 1,150 holdout accounts and recorded a 14.70% next-month default rate, but its 95% bootstrap interval is 12.67%–16.78%. The upper bound exceeds the **assumed 15% limit**. Its estimated difference from the segment-only rule is −0.48 percentage points, with a 95% interval of −1.19 to +0.18 points; this does not establish a clear improvement.

## Results at a glance

| Holdout / model measure | Result |
|---|---:|
| Logistic regression: AUC / KS / Brier | 0.7529 / 0.4039 / 0.1416 |
| Behaviour-only model features | 26; no demographics or derived demographic fields |
| Segment rule: accounts; default rate (95% CI) | 1,265; 15.18% (13.20%–17.15%) |
| Model rule after recent-late filter: accounts; default rate (95% CI) | 1,150; 14.70% (12.67%–16.78%) |
| Model-selected composition before exclusion | 1,150 Prime; 0 Standard; 0 Subprime |
| Model-selected accounts with a late payment in latest 3 months | 0; none excluded |
| Model minus segment-rule default-rate difference (95% CI) | −0.48 pp (−1.19 to +0.18 pp) |

## Main limitations

- The 15% risk limit and **all economic inputs** (spend turns, revolve share, APR, funding cost, interchange, spend conversion and LGD) are assumptions, not calibrated bank policy parameters.
- The UCI target is default payment in the following month. It is not annual PD; treating it as an annual-PD proxy likely understates annual risk. Stress results at 1x, 2x and 3x are scenarios, not estimates of annual PD.
- The data has no actual CLI assignment, credit-line change date or post-increase spend response. No effect of a real CLI is identified.
- The data describes Taiwan credit-card clients from 2005; the results should not be treated as a current portfolio benchmark.

## Business question and dataset

A bank may consider increasing a customer's credit line when utilisation is high and repayment behaviour is satisfactory. The potential return is additional spend and revolve-related income; the risk is additional exposure and loss. This project uses the UCI *Default of Credit Card Clients* dataset to profile repayment behaviour, simulate policy rules, estimate a behavioural PD model, and compare fixed policies on a stratified holdout sample.

- **Official source:** [UCI Machine Learning Repository — Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients).
- **Citation:** Yeh, I.-C. (2009), *Default of Credit Card Clients*, UCI Machine Learning Repository, DOI: [10.24432/C55S3H](https://doi.org/10.24432/C55S3H).
- **Sample:** 30,000 clients; six monthly repayment-status, bill and payment fields; next-month default target.
- **Provenance:** the user manually downloaded the official UCI ZIP and supplied the workbook. It was extracted to `data/raw/default of credit card clients.xls`. The SHA-256 and processing details are in [`outputs/analysis_provenance.md`](outputs/analysis_provenance.md). The raw workbook is ignored by Git and is not committed.

## Risk segmentation

The rule-based segments use the six repayment-status fields (`PAY_0`, `PAY_2`, `PAY_3`, `PAY_4`, `PAY_5`, `PAY_6`):

- **Prime:** no positive repayment-status value in any of the six months.
- **Standard:** at least one delayed month, the latest three months (`PAY_0`, `PAY_2`, `PAY_3`) are clean, and the maximum delay is no more than two months.
- **Subprime:** all remaining repayment histories.

Official-workbook outputs in `outputs/segment_profile.csv`:

| Segment | Accounts | Next-month default rate |
|---|---:|---:|
| Prime | 19,931 | 11.71% |
| Standard | 1,566 | 21.84% |
| Subprime | 8,503 | 46.57% |

## PD model: credit behaviour only

The logistic regression uses an explicit 26-column allow-list: `LIMIT_BAL`; `PAY_0`, `PAY_2`–`PAY_6`; `BILL_AMT1`–`BILL_AMT6`; `PAY_AMT1`–`PAY_AMT6`; `UTILISATION_LATEST`, `UTILISATION_AVG`; `PAYMENT_TO_BILL_LATEST`, `PAYMENT_TO_BILL_AVG`; `DELAYED_REPAYMENT_COUNT`; `MAX_DELAY`; and `RECENT_CLEAN`.

`AGE`, `SEX`, `EDUCATION`, `MARRIAGE`, and every column derived from those demographics are not in the allow-list and cannot enter the model. `ID` and the target are also excluded. The median imputer and standard scaler are fitted on the training data only. A stratified 75% train / 25% test split uses seed 42. The utilisation and PD thresholds were fixed before evaluating the holdout; no thresholds were tuned on the test set.

Holdout metrics are generated in `outputs/pd_model_metrics.csv`; the decile calibration table is `outputs/pd_model_calibration.csv`.

## Policy comparison and uncertainty

The two policies are evaluated on the same 7,500-account holdout:

1. **Segment rule:** Prime and latest-month utilisation of at least 80%.
2. **Model rule:** latest-month utilisation of at least 80% and model-predicted next-month PD of at most 15%, followed by a hard exclusion for any positive repayment-status value in the latest three months (`PAY_0`, `PAY_2`, `PAY_3`).

The initial model-selected population and the population after the recent-late exclusion are reported by segment in `outputs/model_policy_selection_audit.csv`. In this run, the model initially selected 1,150 Prime, 0 Standard and 0 Subprime accounts. None had a late payment in the latest three months, so the filter excluded zero accounts; the final model policy remains 1,150 accounts.

The 95% confidence intervals use a paired row bootstrap of the holdout (5,000 replicates; seed 42). The policy intervals are in `outputs/policy_model_comparison.csv`; the paired difference (model-policy rate minus segment-rule rate) is in `outputs/policy_default_rate_difference.csv`. The difference interval crosses zero, so this sample does not demonstrate a clear default-rate improvement. The model-policy point estimate is below 15%, but its confidence interval crosses the assumed 15% cap; therefore neither policy is recommended.

## Policy grid and economics

`outputs/policy_grid.csv` evaluates 45 combinations: three segments, utilisation cut-offs of 50%, 60%, 70%, 80% and 90%, and CLI increases of 10%, 15% and 25%. The grid is exploratory; **no row is marked as recommended**. Do not select a policy solely because its full-sample scenario has the highest total net benefit.

The annual economics function uses one balance and one horizon. The simulated incremental spend amount is treated as an average incremental balance:

- annual interchange revenue = balance × 12 annual spend turns × 1.75% interchange;
- interest income = balance × 50% revolve share × 15% APR;
- funding cost = balance × 3% funding cost;
- expected loss = balance × PD proxy × 65% LGD;
- net benefit = interchange + interest − funding − expected loss.

The values 12 turns, 50% revolve share, 15% APR, 3% funding cost, 1.75% interchange, 65% LGD and 50% spend conversion are assumptions in `src/config.py` and `outputs/scenario_assumptions.csv`. The one-month default rate is used as the 1x annual-PD proxy, then multiplied by 2x and 3x (capped at 100%). Full-drawdown stress calculates loss on the entire new credit line rather than on the incremental spend balance. These simplifying assumptions are not bank-observed cash flows.

`outputs/sensitivity_tornado.csv` and `outputs/sensitivity_tornado.svg` vary annual spend turns, revolve share, APR, LGD and the PD multiplier one at a time for the model-assisted holdout scenario. This is a sensitivity illustration, not a policy endorsement.

## SQL / pandas parity

`sql/segmentation.sql` implements the same segmentation rules. `src/sql_validation.py` executes it using Python's SQLite library and compares account counts with pandas. All three segment counts match; see `outputs/sql_segmentation_validation.csv`. The SQLite command-line executable was not used.

## Monitoring design for any future experiment

Any future evaluation should start with an approved protocol and a randomised test/control split among independently eligible accounts. Retain the control group and analyse on an intention-to-treat basis. Record assignment dates, actual credit-line changes, and customer-level outcomes. Track monthly:

- 30+ days-past-due rate and roll rates to 60+/90+ DPD;
- utilisation, incremental spend, average balance and revolve share;
- realised losses, charge-offs, recoveries and expected-versus-realised loss;
- interest, interchange, funding cost and net contribution;
- account closures and attrition.

The monitoring triggers in `outputs/scenario_assumptions.csv` are assumptions: pause if the 30+ DPD gap exceeds 2 percentage points for two consecutive monthly reads, realised loss exceeds 125% of the approved test budget, or incremental spend remains below 50% of forecast after 60 days. These thresholds must be reviewed against a bank's actual baseline and governance before any experiment.

## Reproduce the analysis

Place the official workbook at `data/raw/default of credit card clients.xls`. The downloader is optional when the workbook is already present.

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python src/run_all.py
pytest -q
```

## Repository structure

```text
cli-strategy-delinquency-impact/
├── README.md
├── requirements.txt
├── pytest.ini
├── .gitignore
├── .github/workflows/tests.yml
├── data/                     # raw official workbook is local and ignored
├── sql/segmentation.sql
├── src/                      # prep, segmentation, model, policy and reporting
├── tests/test_logic.py
└── outputs/                  # generated aggregate tables and charts
```

## Author

**Anurag Jain**
