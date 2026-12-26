-- Очередь по суткам (UTC): приход, обработка, накопленное отставание. Снимок — запись с числами
-- detail.arrived, detail.processed, detail.depth, detail.oldest_age_s (за период между снимками).
WITH s AS (
  SELECT module_id, event, date(ts) AS day,
         json_extract(detail, '$.arrived') AS arrived, json_extract(detail, '$.processed') AS processed,
         json_extract(detail, '$.depth') AS depth, json_extract(detail, '$.oldest_age_s') AS oldest
  FROM log WHERE json_type(detail, '$.arrived') IS NOT NULL AND json_type(detail, '$.processed') IS NOT NULL)
SELECT module_id, event, day, sum(arrived) AS arrived, sum(processed) AS processed,
       sum(arrived) - sum(processed) AS lag_added, max(depth) AS max_depth, max(oldest) AS max_oldest_age_s
FROM s GROUP BY module_id, event, day HAVING lag_added > 0 ORDER BY day, module_id, event;
