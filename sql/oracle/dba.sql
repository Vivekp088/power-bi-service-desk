-- Read-only DBA learning queries as the dedicated lab schema owner.
SELECT table_name, num_rows FROM user_tables ORDER BY table_name;
SELECT index_name, table_name, uniqueness FROM user_indexes ORDER BY index_name;
SELECT constraint_name, table_name, constraint_type, status FROM user_constraints ORDER BY table_name;
-- Run with permission to use PLAN_TABLE and DBMS_XPLAN.
EXPLAIN PLAN FOR SELECT ticket_id FROM ticket_fact WHERE queue_id=3 AND month_key='2026-01';
SELECT * FROM TABLE(DBMS_XPLAN.DISPLAY());
-- Optional, schema owner only: update optimizer stats on the lab table.
BEGIN DBMS_STATS.GATHER_TABLE_STATS(USER,'TICKET_FACT'); END;
/
