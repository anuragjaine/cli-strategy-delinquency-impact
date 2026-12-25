# Sample analysis findings

**Sample size:** 30,000 borrowers. **Overall next-month default rate:** 22.12%. **Currency:** New Taiwan dollars (NT$).

## Risk grades

- Prime: 19,931 borrowers (66.44%); 11.71% next-month default rate; 34.0% mean six-month utilisation.
- Standard: 1,666 borrowers (5.55%); 25.09% next-month default rate; 3.3% mean six-month utilisation.
- Subprime: 8,403 borrowers (28.01%); 46.22% next-month default rate; 52.0% mean six-month utilisation.

## Targeted CLI policy

The 25% CLI policy selects 5,993 borrowers (19.98% of the sample): Prime/Standard, latest utilisation above 70%, and clean repayment status in the latest three months. Eligible borrowers have a 14.07% observed next-month default rate and 74.63% average utilisation across the six months.

- Incremental line: NT$182.04m
- Projected incremental spend: NT$67.62m
- Interchange revenue at 1.75%: NT$1.18m
- Expected loss at 65% LGD: NT$16.64m
- Net benefit: **−NT$15.46m**

## Sensitivity

| Default-rate uplift | Net benefit |
|---:|---:|
| 0 pp | −NT$15.46m |
| +1 pp | −NT$16.64m |
| +2 pp | −NT$17.83m |
| +5 pp | −NT$21.38m |

## DiD-style diagnostic

The descriptive difference-in-differences contrast is −8.21 percentage points: eligible-group monthly delinquency change is 0.00 pp and ineligible-group change is +8.21 pp. This is not a causal estimate because eligibility is defined using the same July–September repayment window used as the post period; the treated group's zero post-period delinquency is mechanical by construction. The dataset contains no observed CLI event or treatment assignment.

## Assumptions

25% line increase; 50% incremental-spend conversion; 1.75% interchange; 65% LGD; expected loss calculated as observed next-month default rate × full incremental line × LGD. These are scenario assumptions, not bank-observed economics. The simplified loss calculation and interchange-only revenue should not be used for a real credit policy without further data.
