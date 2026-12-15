# One dataset, three reporting tools

Start in the repository root with Python 3.10 or newer. Use a fresh working copy. The commands create a new database and output directory and refuse to replace them.

```sh
python warehouse.py
python -m pip install openpyxl pandas matplotlib jupyter
python analysis_pack.py
jupyter lab
```

Open **notebooks/03_resolution_model.ipynb** in Jupyter and run the cells in order. The benchmark has 479 resolved training records and 66 June holdout records. The priority median reduces mean absolute error from 6.65 to 5.29 hours on this split. Grouping by queue alone increases error to 6.77 hours. Try an earlier cutoff before recommending a model. Resolution dates are missing, so training could include late closures. The exercise measures retrospective fit.

## Excel

Open **analysis/operations.xlsx**. Compare Workload with a pivot table built from Tickets. Put queue_name on rows, count ticket_id for volume and count numeric hours for resolved work. Subtract the two for open work. Verify 600 total and 55 open. Do not convert blank hours to zero. Compare the Holdout sheet against the notebook.

## Tableau Desktop or Public

Connect to **analysis/tableau.csv** as a text file. Keep ticket_id as a dimension, hours as numeric and month_key as a string. Use only the supplied synthetic data with a public service.

1. Build a bar chart with queue_name on Rows and COUNT(ticket_id) on Columns. Sort descending.
2. Create a second sheet with month_key on Columns and MEDIAN(hours) on Rows. Color by priority_code.
3. Create a calculation named Open tickets with `SUM(IF [status] = "Open" THEN 1 ELSE 0 END)`.
4. Place both sheets on a dashboard. Enable the queue chart as a filter. Selecting Devices should show 143 tickets including 17 open.
5. Save your workbook locally. Explain why a busy queue may have a shorter median than a quieter one.

## Power BI Desktop

Open **ServiceDesk.pbip** following the repository setup instructions. Refresh the benchmark and reconcile ticket totals with the Excel pivot and SQL below. The supplied Power BI project and browser report are separate clients. A browser upload does not change the Power BI source.

```sql
SELECT queue_name, COUNT(*) AS volume, COUNT(*) - COUNT(hours) AS open_work,
       SUM(reopened) AS returned
FROM ticket_detail
GROUP BY queue_name
ORDER BY volume DESC;
```

Record the dataset, the refresh date and any differences. If one report has fewer records, clear report filters and check the fact-to-dimension join before changing the measures.
