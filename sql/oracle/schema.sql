CREATE TABLE queue_dim (queue_id NUMBER(10) PRIMARY KEY, queue_name VARCHAR2(40) NOT NULL UNIQUE);
CREATE TABLE priority_dim (priority_code VARCHAR2(2) PRIMARY KEY, target_hours NUMBER(10) NOT NULL CHECK (target_hours > 0));
CREATE TABLE month_dim (month_key VARCHAR2(7) PRIMARY KEY);
CREATE TABLE ticket_fact (
 ticket_id NUMBER(10) PRIMARY KEY,
 month_key VARCHAR2(7) NOT NULL REFERENCES month_dim(month_key),
 queue_id NUMBER(10) NOT NULL REFERENCES queue_dim(queue_id),
 priority_code VARCHAR2(2) NOT NULL REFERENCES priority_dim(priority_code),
 status VARCHAR2(8) NOT NULL CHECK (status IN ('Open','Resolved')),
 hours NUMBER(10) CHECK (hours >= 0),
 reopened NUMBER(10) NOT NULL CHECK (reopened IN (0,1)),
 CHECK ((status='Open' AND hours IS NULL AND reopened=0) OR (status='Resolved' AND hours IS NOT NULL))
);
CREATE INDEX ix_ticket_queue_month ON ticket_fact(queue_id,month_key);
CREATE INDEX ix_ticket_priority ON ticket_fact(priority_code);
CREATE VIEW ticket_detail AS
 SELECT f.ticket_id,f.month_key,q.queue_name,p.priority_code,f.status,f.hours,p.target_hours,f.reopened,
 CASE WHEN f.status='Resolved' AND f.hours<=p.target_hours THEN 1 ELSE 0 END AS within_target
 FROM ticket_fact f JOIN queue_dim q ON f.queue_id=q.queue_id
 JOIN priority_dim p ON f.priority_code=p.priority_code;
CREATE VIEW queue_kpi AS
 SELECT queue_name,COUNT(*) AS tickets,COUNT(hours) AS resolved,
 COUNT(*)-COUNT(hours) AS open_count,SUM(within_target) AS within_target,
 ROUND(100.0*SUM(within_target)/NULLIF(COUNT(hours),0),1) AS compliance_pct,
 ROUND(100.0*SUM(reopened)/NULLIF(COUNT(hours),0),1) AS reopened_pct
 FROM ticket_detail GROUP BY queue_name;
