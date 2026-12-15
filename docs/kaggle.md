# Kaggle and notebook workflow

## Reproducible local notebook

Install requirements.txt, launch jupyter lab from the repository root and open notebooks/01_service_desk_eda.ipynb. Run all cells. It covers quality checks, pandas, SQL, CTEs, window functions, visualizations and findings.

## Publish your own synthetic dataset (optional)

Run python prepare_kaggle.py kaggle-upload --username YOUR_USERNAME. The resulting folder contains the original sample, benchmark, dictionary and upload metadata. Review the proposed license and ownership first. Upload using Kaggle Datasets or the official CLI after configuring credentials outside the repository. Attach the resulting dataset to a Kaggle Notebook and import the first .ipynb. The notebook locates tickets.csv under /kaggle/input or via SERVICE_DESK_CSV.

## Explore an external dataset separately

Suggested source: [Customer IT Support - Ticket Dataset](https://www.kaggle.com/datasets/tobiasbueck/multilingual-customer-support-tickets) by Tobias Bueck. Check current license, selected version and file. Attach it to the second notebook, set KAGGLE_TICKET_CSV to the selected CSV, and run the profiling cells. Only categorical summaries and missing/duplicate counts are displayed; no free text or customer records are republished. It does not supply fabricated SLA targets or merge external data into the synthetic benchmark.

No Kaggle account action, upload or external dataset download has been performed. The second notebook is a runnable adapter awaiting an attached dataset.
