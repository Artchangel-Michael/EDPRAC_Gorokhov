-- Минимизация доступа к данным арендаторов (подраздел 2.3.2 отчета).
-- Техник видит только то, что нужно для выезда: помещение, неисправность и время работ.
-- Код арендатора, условия договора и канал обращения ему не нужны и не выдаются.

CREATE VIEW technician_task AS
SELECT a.starts_at,
       a.ends_at,
       t.code  AS technician,
       u.code  AS unit,
       u.floor,
       c.name  AS problem,
       r.scale
FROM assignment a
JOIN technician t ON t.id = a.technician_id
JOIN service_request r ON r.id = a.request_id
JOIN unit u ON u.id = r.unit_id
JOIN category c ON c.code = r.category;

CREATE ROLE technician_ro NOLOGIN;
GRANT SELECT ON technician_task TO technician_ro;

-- Отчет для собственника: агрегаты по объектам без сведений об отдельных арендаторах.
CREATE VIEW owner_monthly AS
SELECT p.name AS property,
       date_trunc('month', r.created_at)::date AS month,
       count(*) AS requests,
       count(*) FILTER (WHERE r.status = 'выполнена') AS done,
       round(avg(extract(epoch FROM r.closed_at - r.created_at) / 3600)::numeric, 1) AS avg_hours_to_close
FROM service_request r
JOIN unit u ON u.id = r.unit_id
JOIN property p ON p.id = u.property_id
GROUP BY p.name, date_trunc('month', r.created_at);

CREATE ROLE owner_ro NOLOGIN;
GRANT SELECT ON owner_monthly TO owner_ro;
