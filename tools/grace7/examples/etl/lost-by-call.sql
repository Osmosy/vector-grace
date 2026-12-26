-- <module-contract id="M-ETL-LOST" version="1.0.0" role="diagnostics">
--   <purpose>Показывает, через какие вызовы API пропали строки</purpose>
--   <depends>M-ETL</depends>
-- </module-contract>
-- Где пропали строки: лог знает, как ответил API, таблицы фаз — какие строки были до и после вызова.
SELECT json_extract(l.detail, '$.status') AS status, count(DISTINCT l.cid) AS calls, count(*) AS sent,
       sum(p3.data IS NULL) AS lost,
       group_concat(CASE WHEN p3.data IS NULL THEN json_extract(p2.data, '$.id') END, ' ') AS lost_ids
FROM log l
JOIN trace_phase2 p2 ON p2.proc = l.proc AND p2.cid = l.cid
LEFT JOIN trace_phase3 p3 ON p3.proc = p2.proc AND json_extract(p3.data, '$.id') = json_extract(p2.data, '$.id')
WHERE l.event = 'ETL.LOAD_CALL'
GROUP BY status ORDER BY status;
