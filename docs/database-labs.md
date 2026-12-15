# Database administration learning labs

Use disposable local databases only. Never run these setup or restore steps in a production database.

## SQLite — build, verify, backup and restore

```sh
python warehouse.py
python verify_database.py
python dba.py health warehouse.sqlite
python dba.py explain warehouse.sqlite
python dba.py backup warehouse.sqlite snapshot.sqlite
python dba.py restore snapshot.sqlite restored.sqlite
python verify_database.py --database restored.sqlite
```

The copy uses SQLite's backup API, checks integrity and foreign keys, and refuses to overwrite a destination. The recovery drill reconciles benchmark data after restore. These checks are not an enterprise backup strategy. SQLite foreign key enforcement is per connection; the loader enables it.

## PostgreSQL 17 — local Docker lab

Set POSTGRES_PASSWORD in your shell to a locally chosen lab password and DATABASE_URL to the matching PostgreSQL connection URI (URL-encode reserved characters). Do not commit either. Example URI shape: postgresql://lab_owner:PASSWORD@127.0.0.1:55432/service_desk.

```sh
docker compose up -d --wait
python -m pip install -r requirements-db.txt
python warehouse.py --engine postgres
python verify_database.py --engine postgres
```

The schema is created on first volume initialization. Use a fresh empty lab database for loading. The container binds to loopback only. Run sql/analysis.sql via psql or a SQL client. Run sql/postgres/dba.sql once as lab owner to demonstrate a read-only capability role, inspect plan and table stats. This role has no login; do not grant broad privileges to reporting accounts. Inspect why the optimizer may choose a sequential scan for 600 rows.

Backup exercise with local psql utilities and DATABASE_URL set (POSIX shell):

```sh
pg_dump --format=custom --file=service_desk.dump "$DATABASE_URL"
pg_restore --list service_desk.dump
```

Create a separate empty database named service_desk_restore as the lab owner, set RESTORE_DATABASE_URL to it, then use pg_restore --exit-on-error --no-owner --no-privileges --dbname="$RESTORE_DATABASE_URL" service_desk.dump. Point DATABASE_URL to the restore and rerun verify_database.py --engine postgres. No claim of tested recovery until you perform it. Stop with docker compose down (volume retained).

## Oracle Database Free — dedicated schema

Install or connect to an authorized Oracle Database Free instance following Oracle's installation guide. In its pluggable database, have an administrator create a dedicated local lab user with CREATE SESSION, CREATE TABLE, CREATE VIEW and a limited tablespace quota. Do not use SYS/SYSTEM for application operations. Run sql/oracle/schema.sql in the empty lab schema using SQL Developer or SQL*Plus. Oracle uses NUMBER and VARCHAR2. Set ORACLE_USER, ORACLE_PASSWORD, ORACLE_DSN (host:port/service_name) locally.

```sh
python -m pip install -r requirements-db.txt
python warehouse.py --engine oracle
python verify_database.py --engine oracle
```

Run sql/analysis.sql and sql/oracle/dba.sql statement by statement. Examine USER_TABLES, USER_INDEXES, USER_CONSTRAINTS, optimizer statistics and DBMS_XPLAN. Ask an authorized DBA to demonstrate Data Pump export/import into a separate lab schema with a dedicated DIRECTORY object and least-privilege grants. Validate imported facts and KPIs. No Oracle server, Data Pump execution or Oracle certification is claimed by this project.

## Acceptance

Record engine version, command output, 600 facts and all five matching KPI rows. Check expected constraint violations, inspect query plans, perform separate restore verification and document results. Do not report Oracle or Power BI as runtime-tested without executing them.
