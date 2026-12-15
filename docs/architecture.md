# Service desk analytics architecture

```mermaid
flowchart LR
 A[Seeded synthetic CSV] --> B[Validation and ETL]
 B --> C[SQLite warehouse]
 B --> D[PostgreSQL lab]
 B --> E[Oracle lab schema]
 C --> F[Streamlit dashboard]
 A --> G[Power BI PBIP]
 A --> H[Jupyter EDA]
 C --> I[Benchmark reconciliation]
 D --> I
 E --> I
 C --> J[DBA backup and restore]
 K[Optional Kaggle dataset] --> L[Separate exploratory notebook]
```

## Data model

```mermaid
erDiagram
 QUEUE_DIM ||--o{ TICKET_FACT : queue_id
 PRIORITY_DIM ||--o{ TICKET_FACT : priority_code
 MONTH_DIM ||--o{ TICKET_FACT : month_key
```

Ticket fact grain is one ticket. Dimensions constrain valid queue, target and opening month. Primary/foreign keys, status and reopening checks protect the contract. Source validation occurs before writes; loaders use a transaction. PostgreSQL and Oracle require a new dedicated empty schema; the loader will not delete or replace data. Oracle DDL commits implicitly and is a separate provisioning step.

Views define shared metrics. SQL uses JOIN, GROUP BY, conditional aggregation, CTEs, window functions and NULLIF. A separate benchmark reconciles all engines. Power BI remains an independent consumer of the original CSV, not a live database connection.

## Skills

Python ETL, pandas, Jupyter, relational modeling, SQL, PostgreSQL, SQLite, Oracle SQL and administration concepts, query plans, indexing, transaction boundaries, backup/restore, least privilege, DAX, Power Query, data visualization and business interpretation.

## Boundaries

Synthetic data only; no production credentials, enterprise SLAs, exact resolution dates, causal claims or customer information. SQLite/PG verification is automated; Oracle and Power BI Desktop require separate runtime acceptance. Streamlit uses parameterized filters and a read-only DB. The local dashboard is not a multi-user application.
