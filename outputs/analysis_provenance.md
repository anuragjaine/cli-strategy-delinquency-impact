# Analysis provenance — official UCI workbook

## Source and handling

- Dataset: UCI Machine Learning Repository, *Default of Credit Card Clients* (dataset 350).
- Official page: https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients
- Citation: Yeh, I.-C. (2009). *Default of Credit Card Clients*. UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H
- The user manually downloaded the official UCI ZIP and uploaded it to this project session. The workbook \`default of credit card clients.xls\` was extracted from that ZIP and placed at \`data/raw/default of credit card clients.xls\`.
- The download script was intentionally skipped. No third-party GitHub mirror or substitute data source was used for the current generated outputs.
- Workbook SHA-256: \`30c6be3abd8dcfd3e6096c828bad8c2f011238620f5369220bd60cfc82700933\`.
- Workbook size: 5,539,328 bytes.
- Data worksheet: \`Data\`. The loader skips the descriptive first row and reads the actual field-name row.
- Records processed: 30,000. Raw workbook remains under \`data/raw/\`, excluded from version control by \`.gitignore\`.

## Execution environment note

The environment did not have \`xlrd\` installed and outbound package installation was unavailable. The loader therefore used the installed LibreOffice command-line converter to create a temporary \`.xlsx\` copy for reading. The original \`.xls\` file was not modified; the temporary converted file was not stored in the repository. Normal installs can use \`xlrd\` from \`requirements.txt\`.

## Output generation

All current result tables and charts under \`outputs/\` were regenerated from the official workbook by \`python src/run_all.py\`. The pipeline includes preparation, updated risk segmentation, SQLite/pandas parity validation, CLI simulation, annualised economics, policy grid, tornado sensitivity, logistic PD model and visualisations. The unit suite was run separately using \`pytest -q\`.

## Important interpretation notes

The target is default payment in the following month. It is used as an annual-PD proxy in the illustrative scenario model because annual performance data is not present; that proxy likely understates annual risk. The economic inputs are assumptions, not measured bank economics. The dataset contains no observed CLI assignment or actual limit-change date, so causal CLI impact is not identified.
