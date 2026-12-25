# Analysis provenance — official UCI workbook

## Source and handling

- Dataset: UCI Machine Learning Repository, *Default of Credit Card Clients* (dataset 350).
- Official page: https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients
- Citation: Yeh, I.-C. (2009). *Default of Credit Card Clients*. UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H
- The user manually downloaded the official UCI ZIP and uploaded it. The workbook was extracted to \`data/raw/default of credit card clients.xls\`.
- The download script was skipped. No third-party GitHub mirror or substitute dataset was used.
- Workbook SHA-256: \`30c6be3abd8dcfd3e6096c828bad8c2f011238620f5369220bd60cfc82700933\`.
- Workbook size: 5,539,328 bytes. The file is a Microsoft Excel 97–2003 \`.xls\` workbook.
- Data worksheet: \`Data\`. The loader skips the descriptive first row and reads the actual field-name row.
- Records processed: 30,000.
- The workbook is under \`data/raw/\`, covered by \`.gitignore\`, and is not committed.

## Execution environment

The environment did not have \`xlrd\` installed and outbound package installation was unavailable. The loader used the installed LibreOffice command-line converter to create a temporary \`.xlsx\` copy for reading. The original \`.xls\` was not modified; the temporary converted file was not stored in the repository. A normal install of \`requirements.txt\` includes \`xlrd\` for direct \`.xls\` reading.

## Current modelling specification

- Logistic regression has an explicit 26-column credit-behaviour allow-list: credit limit, repayment-status values, bills, payments, utilisation, payment-to-bill ratios, delay counts, maximum delay and recent-clean status.
- \`AGE\`, \`SEX\`, \`EDUCATION\`, \`MARRIAGE\`, and all fields derived from those demographics are excluded. \`ID\` and the target are excluded.
- The median imputer and scaler are fitted on the training split only. The model uses a stratified 75%/25% split with seed 42.
- Fixed policy thresholds are latest utilisation >=80%, predicted next-month PD <=15%, and an assumed 10% CLI. No threshold was tuned using the test sample.
- The model policy also excludes any selected account with a positive repayment-status value in PAY_0, PAY_2 or PAY_3.
- Policy default-rate intervals and their difference use a paired row bootstrap with 5,000 replicates and seed 42.

## Output generation

The aggregate tables and charts under \`outputs/\` were regenerated from the official workbook by \`python src/run_all.py\`. The test suite was run separately with \`pytest -q\`. The raw workbook, cleaned borrower-level data, simulated borrower-level data and test-set prediction file are excluded from version control.

## Interpretation

The target is default payment in the following month. It is used as an annual-PD proxy in scenario economics because annual outcomes are not available; the proxy likely understates annual risk. The 15% limit and all economic inputs are assumptions, not calibrated bank parameters. The dataset contains no observed CLI assignment or actual limit-change date, so no effect of a real CLI is identified.
