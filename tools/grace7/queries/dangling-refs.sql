-- Ссылки лога в никуда: требования нет в реестре, модуля или события нет в шапках.
SELECT 'req' AS kind, lr.req_id AS ref, count(*) AS records, min(l.file || ':' || l.line) AS example
FROM log_req lr JOIN log l ON l.id = lr.log_id
WHERE lr.req_id NOT IN (SELECT req_id FROM requirement) GROUP BY lr.req_id
UNION ALL
SELECT 'module', l.module_id, count(*), min(l.file || ':' || l.line)
FROM log l WHERE l.module_id NOT IN (SELECT module_id FROM module) GROUP BY l.module_id
UNION ALL
SELECT 'event', l.module_id || ' ' || l.event, count(*), min(l.file || ':' || l.line)
FROM log l JOIN module m USING (module_id)
WHERE EXISTS (SELECT 1 FROM module_event me WHERE me.module_id = l.module_id)
  AND NOT EXISTS (SELECT 1 FROM module_event me WHERE me.module_id = l.module_id AND me.event = l.event)
GROUP BY l.module_id, l.event;
