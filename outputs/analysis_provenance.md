# Output provenance

The included sample tables were computed from a 30,000-row CSV mirror carrying the canonical UCI Default of Credit Card Clients fields (ID, LIMIT_BAL, SEX, EDUCATION, MARRIAGE, AGE, PAY_0, PAY_2–PAY_6, bill/payment fields, and the next-month default target). The mirror was accessed from a public GitHub project during build because the execution environment could not retrieve the official UCI ZIP binary. Mirror file: https://github.com/tkarim45/Beginner-Data-Science-Projects/blob/main/Classification/Credit%20Card%20Default%20Prediction/data/credit_card_default.csv

The reproducible project downloader in `data/download_data.py` targets the official UCI archive. Re-run `python data/download_data.py` followed by `python src/run_all.py` to regenerate the analysis from the original UCI workbook. Do not commit the raw workbook or borrower-level intermediate file.

Official dataset page: https://archive.ics.uci.edu/dataset/350/defaultofcreditcardclients

UCI citation: Yeh, I.-C. (2009). *Default of Credit Card Clients*. UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H
