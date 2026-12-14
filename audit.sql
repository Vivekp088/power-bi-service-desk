SELECT COALESCE(Queue, 'All') AS Team, count(*) AS Tickets,
       count(Hours) AS Resolved, count(*)-count(Hours) AS Open,
       sum(Hours <= TargetHours) AS WithinTarget,
       round(100.0*sum(Hours <= TargetHours)/count(Hours),1) AS CompliancePct,
       round(100.0*sum(Reopened)/count(Hours),1) AS ReopenedPct
FROM tickets GROUP BY Queue ORDER BY CompliancePct;
