-- Run against the warehouse. Individual statements are portable SQL.
-- 1. Executive KPIs (weighted denominator; open tickets are not breaches).
SELECT COUNT(*) AS tickets, COUNT(hours) AS resolved, COUNT(*)-COUNT(hours) AS open_count,
 SUM(within_target) AS within_target,
 ROUND(100.0*SUM(within_target)/NULLIF(COUNT(hours),0),1) AS compliance_pct
 FROM ticket_detail;

-- 2. Queue bottlenecks and reopen rates
SELECT * FROM queue_kpi ORDER BY compliance_pct;

-- 3. CTE and window function: contribution to resolved SLA misses
WITH misses AS (
 SELECT queue_name,COUNT(hours)-SUM(within_target) AS missed
 FROM ticket_detail GROUP BY queue_name
)
SELECT queue_name,missed,ROUND(100.0*missed/NULLIF(SUM(missed) OVER (),0),1) AS share_pct,
 DENSE_RANK() OVER (ORDER BY missed DESC) AS investigation_rank
 FROM misses ORDER BY investigation_rank,queue_name;

-- 4. Monthly inflow and rolling three observed months (not resolution month)
WITH monthly AS (
 SELECT month_key,COUNT(*) AS opened,COUNT(hours) AS resolved
 FROM ticket_detail GROUP BY month_key
)
SELECT month_key,opened,resolved,ROUND(AVG(opened) OVER
 (ORDER BY month_key ROWS BETWEEN 2 PRECEDING AND CURRENT ROW),1) AS rolling_opened
 FROM monthly ORDER BY month_key;

-- 5. Priority segmentation and weighted SLA
SELECT priority_code,COUNT(*) AS tickets,COUNT(hours) AS resolved,
 ROUND(100.0*SUM(within_target)/NULLIF(COUNT(hours),0),1) AS compliance_pct
 FROM ticket_detail GROUP BY priority_code ORDER BY priority_code;

-- 6. Unresolved workload (age cannot be determined from month alone)
SELECT queue_name,priority_code,COUNT(*) AS backlog FROM ticket_detail
 WHERE status='Open' GROUP BY queue_name,priority_code ORDER BY backlog DESC;
