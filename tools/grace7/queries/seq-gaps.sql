-- Пропуски seq внутри процесса: записи между after_seq и next_seq потеряны.
SELECT file, proc, after_seq, next_seq, next_seq - after_seq - 1 AS lost FROM (
  SELECT file, proc, seq AS next_seq,
         coalesce(lag(seq) OVER (PARTITION BY file, proc ORDER BY seq), 0) AS after_seq
  FROM log WHERE typeof(seq) = 'integer')
WHERE next_seq > after_seq + 1 ORDER BY file, proc, after_seq;
