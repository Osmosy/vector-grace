-- Цепочки (cid) с ошибками: путь событий по порядку и требования, которых цепочка касалась.
SELECT c.cid, sum(c.level IN ('ERROR', 'FATAL')) AS errors,
       group_concat(c.event, ' > ') AS path,
       (SELECT group_concat(DISTINCT lr.req_id) FROM log_req lr JOIN log x ON x.id = lr.log_id WHERE x.cid = c.cid) AS reqs
FROM (SELECT * FROM log ORDER BY ts, proc, seq, id) c
GROUP BY c.cid HAVING errors > 0 ORDER BY errors DESC, c.cid;
