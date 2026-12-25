# Findings summary — official UCI workbook

All values below are generated in the \`outputs/\` tables. Amounts are New Taiwan dollars (NT$).

## Data and segments

- 30,000 borrowers; overall next-month default rate: 22.12%.
- Prime: 19,931 borrowers; 11.71% next-month default rate.
- Standard: 1,566 borrowers; 21.84% next-month default rate.
- Subprime: 8,503 borrowers; 46.57% next-month default rate.

## Risk-constrained policy grid candidate

The 45-row policy grid marks Prime borrowers with latest utilisation >=80% and a 10% CLI as the conservative sample candidate. It selects 5,100 borrowers, has a 14.65% next-month default proxy against the illustrative 15% risk limit, and produces NT$3.66m net benefit at 1x. This falls to NT$1.48m at 2x and -NT$0.70m at 3x PD proxy. Full-drawdown net is NT$0.19m at 1x and -NT$11.12m at 3x.

The same segment rule selects 1,265 accounts on the 7,500-account holdout, where the observed default rate is 15.18%, slightly above the 15% proxy limit. It is therefore not recommended for deployment as a segment-only rule.

## PD model and holdout policy comparison

- Logistic regression: AUC-ROC 0.7562; KS 0.4026; Brier score 0.1410 (7,500-account holdout).
- Model-assisted policy (latest utilisation >=80%, predicted next-month PD <=15%): 937 test accounts; observed next-month default 13.66%; mean model PD 12.50%.
- Model-assisted holdout net benefit: NT$0.809m at 1x, NT$0.377m at 2x and -NT$0.055m at 3x PD proxy.
- Full-drawdown net: NT$0.122m at 1x and -NT$2.115m at 3x PD proxy.

## SQL parity

SQL and pandas account counts match exactly: Prime 19,931; Standard 1,566; Subprime 8,503. See \`sql_segmentation_validation.csv\`.

## Interpretation

The proposed model-assisted rule is a candidate for a randomised, controlled test only, not a production recommendation. Its 15% risk limit applies to a next-month PD proxy, not true annual PD. Scenario revenues, APR, revolve share, funding cost, spend conversion and LGD are assumptions. The dataset contains no actual CLI treatment, so no causal CLI effect is estimated.
