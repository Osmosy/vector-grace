-- События, объявленные в шапке, но ни разу не встреченные в логе: ветка кода не проходилась.
SELECT me.module_id, me.event, m.path FROM module_event me JOIN module m USING (module_id)
WHERE NOT EXISTS (SELECT 1 FROM log l WHERE l.module_id = me.module_id AND l.event = me.event)
ORDER BY 1, 2;
