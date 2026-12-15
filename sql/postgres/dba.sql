-- Run in the disposable lab database as the schema owner.
-- Creates a NOLOGIN capability role, not a password-bearing account.
CREATE ROLE desk_report_reader NOLOGIN;
GRANT CONNECT ON DATABASE service_desk TO desk_report_reader;
GRANT USAGE ON SCHEMA public TO desk_report_reader;
GRANT SELECT ON ticket_detail,queue_kpi TO desk_report_reader;

-- Demonstrate privilege boundaries. No write is attempted.
SET ROLE desk_report_reader;
SELECT * FROM queue_kpi;
SELECT has_table_privilege(current_user,'ticket_fact','INSERT') AS can_insert;
RESET ROLE;

-- Index and planner inspection (small tables may legitimately use sequential scans).
EXPLAIN (ANALYZE,BUFFERS)
SELECT ticket_id FROM ticket_fact WHERE queue_id=3 AND month_key='2026-01';
SELECT relname,n_live_tup,n_dead_tup FROM pg_stat_user_tables ORDER BY relname;
ANALYZE ticket_fact;
