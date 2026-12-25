# Findings summary — official UCI workbook

All results are from the official UCI workbook. Model metrics and policy rates below use a stratified 7,500-account holdout. Amounts in the economics tables are New Taiwan dollars (NT$).

## Model performance

- Logistic regression used 26 explicitly allow-listed credit-behaviour features; no demographic or derived demographic fields were included.
- Train / test: 22,500 / 7,500; stratified split; seed 42.
- AUC-ROC: 0.752919.
- KS: 0.403884.
- Brier score: 0.141565.

## Model-policy selection audit

Before recent-late exclusion, 1,150 accounts met the fixed model policy (latest utilisation >=80%, predicted next-month PD <=15%):

| Segment | Selected accounts | Late payment in latest 3 months |
|---|---:|---:|
| Prime | 1,150 | 0 |
| Standard | 0 | 0 |
| Subprime | 0 | 0 |
| **Total** | **1,150** | **0** |

The policy excludes any selected borrower with a positive repayment-status value in PAY_0, PAY_2 or PAY_3. Since no selected account had a recent late payment, zero accounts were removed. The final model-policy cohort remains 1,150 accounts.

## Holdout policy rates and 95% bootstrap intervals

| Policy | Accounts | Observed next-month default | 95% paired-bootstrap interval |
|---|---:|---:|---:|
| Prime segment rule; utilisation >=80% | 1,265 | 15.1779% | 13.1999%–17.1501% |
| Model PD <=15%; utilisation >=80%; recent-clean | 1,150 | 14.6957% | 12.6671%–16.7827% |

Model-policy minus segment-rule difference: **−0.4822 percentage points**; 95% paired-bootstrap interval: **−1.1899 to +0.1805 percentage points** (5,000 replicates; seed 42). The interval crosses zero. The model-policy point estimate is below the assumed 15% cap, but its upper confidence bound is above it. The segment-rule point estimate is also above the cap. Therefore, no policy is recommended from this holdout.

## Segments

| Segment | Accounts | Next-month default rate |
|---|---:|---:|
| Prime | 19,931 | 11.7104% |
| Standard | 1,566 | 21.8391% |
| Subprime | 8,503 | 46.5718% |

## Economics and risk assumptions

For the model-assisted holdout cohort, illustrative net benefit is NT$0.877m at 1x PD proxy, NT$0.352m at 2x and −NT$0.174m at 3x. Under full drawdown of the new limit, net benefit is approximately NT$0.049m at 1x and −NT$2.657m at 3x.

The 15% cap and all economic inputs are assumptions. The one-month default label is used as an annual-PD proxy because annual outcome data is unavailable; this likely understates annual risk. The dataset contains no actual CLI assignment or post-increase behaviour, so no effect of a real CLI is identified.

## Policy grid

The 45-row full-sample grid is exploratory only. No row is marked as recommended. It is not used to tune the logistic model or its holdout policy thresholds.
