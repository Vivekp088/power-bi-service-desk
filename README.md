<div align="center">

# Service Desk Data Lab

Follow a ticket from raw CSV to a verified warehouse, a predictive model and a decision.

[Build the data pipeline](https://vivekp088.github.io/work/bi/pipeline.html) · [Run SQL and Python](https://vivekp088.github.io/work/bi/code.html) · [Visual analysis](https://vivekp088.github.io/work/bi/#visuals) · [Download files](https://vivekp088.github.io/work/bi/#files)

**From support tickets to database-backed operational decisions.**

Vivek Patel · Business intelligence · Data engineering · Database administration

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Warehouse-003B57?logo=sqlite)
![Oracle](https://img.shields.io/badge/Oracle-SQL%20lab-F80000)
![Power BI](https://img.shields.io/badge/Power%20BI-PBIP-F2C811)
[![Checks](https://github.com/Vivekp088/power-bi-service-desk/actions/workflows/checks.yml/badge.svg)](https://github.com/Vivekp088/power-bi-service-desk/actions/workflows/checks.yml)

[Architecture](docs/architecture.md) · [DBA labs](docs/database-labs.md) · [Kaggle guide](docs/kaggle.md) · [EDA notebook](notebooks/01_service_desk_eda.ipynb) · [SQL exercises](sql/analysis.sql)

[Launch app](https://vivekp088.github.io/work/bi/) · [Field guide](https://vivekp088.github.io/work/bi/guide.html)

Find which queue missed the most service targets. Set a goal and see exactly how many tickets separate it from the current result.

[FAQ](https://vivekp088.github.io/work/bi/guide.html#faq) · [Download source](https://github.com/Vivekp088/power-bi-service-desk/archive/refs/heads/main.zip)

</div>

Choose **Service brief · TXT** to download a dated plain-text snapshot of the current view. Open tickets are excluded from the SLA denominator. The target adjustment is a scenario only. Check the file for sensitive details before sharing.

## Abstract

I built Service Desk Analytics & Intelligence to investigate how support-ticket data can inform operational decisions through validated data pipelines, relational databases and business intelligence reporting. The project combines a 600-ticket synthetic benchmark, SQL warehouse, Python, Streamlit, Jupyter and an editable Power BI report to analyze service-level compliance, unresolved workload and queue performance. Its purpose is to make metrics reproducible across tools while documenting data limitations and database administration practices.

## Interactive analysis

Run `python -m http.server 8080 --bind 127.0.0.1 --directory site` and open http://127.0.0.1:8080. Use executive, SLA, ticket and data-quality pages; filter by queue, priority and opening cohort; inspect priority heatmaps and target sensitivity; download filtered CSV or import a schema-compatible unquoted CSV locally. Streamlit now exports the canonical schema accepted by the browser. New SQLite warehouses record a normalized dataset identity and distinguish the benchmark-equivalent dataset from unverified imports. [Methods and database lab](site/guide.html). The dashboard renders its own charts in JavaScript. Select a queue or month, then inspect the matching tickets. The query studio runs editable examples against the original benchmark independently of report filters. SQLite runs locally through sql.js and the Python exercises use Skulpt, a subset of Python 3. Use the notebook for pandas and other full Python packages. Both browser runtimes and their licenses are bundled in site/lib. The Streamlit app and database labs run separately. See the [engineering failure journal](docs/failure-journal.md).

## Launch the application

Python 3.10+ (3.12 recommended). Clone or download the repository.

```sh
python warehouse.py
python verify_database.py
python -m pip install -r requirements.txt
python -m streamlit run dashboard.py --server.address 127.0.0.1
```

Open the local URL printed by Streamlit. Filter queue, priority and month; inspect SLA, backlog, misses, duration and ticket detail; export filtered CSV. The database build refuses to overwrite existing files. The core warehouse and tests require only Python.

## Executive benchmark

| Queue | Resolved | Open | Within target | Compliance |
| --- | ---: | ---: | ---: | ---: |
| Devices | 126 | 17 | 74 | 58.7% |
| Connectivity | 150 | 12 | 122 | 81.3% |
| Identity | 120 | 11 | 99 | 82.5% |
| Applications | 149 | 15 | 126 | 84.6% |
| **Total** | **545** | **55** | **421** | **77.2%** |

Devices contributes 52 of 124 misses (41.9%). Investigate sample tickets by priority and collect assignment and waiting timestamps before making staffing changes. The data is intentionally synthetic.

## Project surfaces

| Surface | Skills |
| --- | --- |
| [Power BI project](ServiceDesk.pbip) | DAX, Power Query, interactive business reporting |
| [Streamlit](dashboard.py) | SQL-backed filters, visualizations, CSV export |
| [Jupyter EDA](notebooks/01_service_desk_eda.ipynb) | pandas, cleaning, distributions, SQL and charts |
| [External Kaggle adapter](notebooks/02_kaggle_external_eda.ipynb) | Source provenance, separate categorical profiling |
| [SQLite](warehouse.py) | ETL, normalized schema, transactions, constraints |
| [PostgreSQL](docs/database-labs.md) | Docker, SQL, query plans, grants, backup workflow |
| [Oracle](sql/oracle/schema.sql) | Dialect-specific DDL, Python loader, catalog/plan exercises |
| [DBA utilities](dba.py) | Integrity checks, verified SQLite backup and restore |
| [SQL analysis](sql/analysis.sql) | Joins, CTEs, windows, ranking, aggregation and KPIs |

## Data pipeline

```mermaid
flowchart LR
 A[Seeded CSV] --> B[Validated ETL]
 B --> C[Relational warehouse]
 C --> D[SQL KPI views]
 D --> E[Dashboard]
 A --> F[Power BI]
 A --> G[Jupyter / Kaggle]
 C --> H[Backup and restore]
```

## Engineering decisions

The correct SLA denominator is 545 resolved tickets, not all 600. Using 421/600 incorrectly produces 70.2%; the weighted resolved-only calculation is 77.2%. Open workload is separate, and equality counts within target. Filters with no resolved tickets show no rate.

The warehouse has a ticket fact and queue, priority and month dimensions. It enforces referential integrity, uses explicit transactions, and refuses destructive reloads. SQL views share definitions across engines. The [data dictionary](data/README.md) explains scope and source.

## Power BI

Download the full project folder, open ServiceDesk.pbip in Windows Power BI Desktop with project/enhanced report support and refresh. The embedded CSV matches the original source. Check cards against benchmark.csv and exercise the report filters. Existing model/visual sources are unchanged. Desktop rendering remains a manual acceptance step; no packaged PBIX is supplied.

```dax
SLA compliance = DIVIDE([Within target], [Resolved])
```

## Validation

```sh
python check.py
python -m unittest -v
```

CI covers the original PBIP consistency check, SQLite warehouse and restore drill, PostgreSQL benchmark and analytical queries, and execution of the primary notebook. The external notebook runs its no-data template in CI, not a downloaded Kaggle dataset. Oracle scripts need separate execution in an authorized instance. Review CI status before relying on the release.

## Scope

Synthetic educational data, not real employer or customer records. No external dataset redistribution, Kaggle publication, production DB access, Oracle runtime verification or Power BI Desktop test is claimed. The optional external notebook stays separate from SLA metrics. The original generator build.py can overwrite generated Power BI files; run only in a copy.

[Original benchmark](benchmark.csv) · [Architecture](docs/architecture.md)

## Data library

Open [site/datasets.html](site/datasets.html) for the original 600-ticket benchmark, generated 5,000 and 20,000-ticket teaching files, direct dashboard links and an import walkthrough. The public UCI dataset (Amaral, Fantinato & Peres, 2018, DOI 10.24432/C57S4H, CC BY 4.0) is processed separately with `prepare_uci.py` into an incident-level CSV for Power BI. Latest valid update per incident; ties retain the last input row, missing/invalid update times are excluded, and elapsed hours are wall-clock rather than business hours. Source SLA flags are preserved without assigning synthetic targets. The public adapter is tested with a fixture; actual full UCI execution must be verified separately.

## Model, compare and publish

After loading SQLite, run the [resolution-time notebook](notebooks/03_resolution_model.ipynb) and [visual analysis exercise](docs/visual-analysis.md). Compare holdout error before choosing a model. Build the Excel workbook and Tableau data source from the same warehouse with the commands below. The notebook workflow also publishes the benchmark files as an analysis-pack artifact.

```sh
python -m pip install openpyxl
python warehouse.py
python analysis_pack.py
python package_reports.py
python -m unittest -v test_packaged_reports
```

### Check a result across tools

1. Run the queue workload exercise in SQL and again in Python. Applications should have 164 tickets. Filter the visual report to Applications and verify that 149 are resolved and 15 remain open.
2. Extract [PowerBI.zip](site/files/PowerBI.zip) with its folder structure intact. Open ServiceDesk.pbip in Power BI Desktop. Check the queue totals against the browser report.
3. Open the [Tableau starter](site/files/ServiceDesk.twbx) and inspect workload by queue, monthly intake and mean resolution hours. If prompted for the text connection, select [tableau.csv](site/files/tableau.csv). To use the unpackaged TWB, place this CSV under Data next to the workbook.
4. Compare the [Excel detail sheet](site/files/operations.xlsx) against the SQLite ticket_detail view. Count ticket IDs for volume. Count nonblank hours for resolved work.

Rebuild downloads from a clean benchmark checkout. The automated package tests validate archive contents, data consistency and worksheet structure. Desktop rendering needs a separate check in each BI application.
