-- Живое требование: какие модули его держат, сколько о нём записей и доказательств в логе.
SELECT r.req_id, r.strength,
       (SELECT group_concat(module_id, ' ') FROM module_req mr WHERE mr.req_id = r.req_id) AS modules,
       count(l.id) AS records, coalesce(sum(l.evidence), 0) AS evidence,
       coalesce(sum(l.level IN ('ERROR', 'FATAL')), 0) AS errors
FROM requirement r LEFT JOIN log_req lr ON lr.req_id = r.req_id LEFT JOIN log l ON l.id = lr.log_id
WHERE r.live = 1 GROUP BY r.req_id ORDER BY evidence, r.req_id;
