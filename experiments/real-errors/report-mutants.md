# Внесённые ошибки: тесты проекта и доказательства

Внесено 300, хоть кто-то увидел 141, никто — 159 (часть из них ничего не меняет в ответе).

| Кто увидел | Ошибок |
|---|---|
| тесты проекта | 128 |
| доказательства хотя бы одной модели | 117 |
| **только доказательства** | **13** |

Добавляют ли доказательства к тестам проекта: **добавляют**.

| Модуль | Внесено | Тесты | Доказательства | Только доказательства |
|---|---|---|---|---|
| water | 30 | 14 | 8 | 1 |
| terrain | 30 | 6 | 6 | 1 |
| sun | 30 | 13 | 17 | 4 |
| sea | 30 | 16 | 15 | 0 |
| islands | 30 | 4 | 4 | 0 |
| validate | 30 | 18 | 14 | 1 |
| silhouette | 30 | 11 | 12 | 1 |
| hydro | 30 | 10 | 15 | 5 |
| water_pack | 30 | 13 | 4 | 0 |
| calibrate | 30 | 23 | 22 | 0 |

По видам: константа — 92, логика — 72, сравнение — 58, арифметика — 49, удалён вызов — 13, возврат — 13, цикл — 3.

## Только доказательства

Прочитать глазами: видна ли разница пользователю.

- `water.py:1619` арифметика: `half_widths[0] + half_widths[1]` → `(half_widths[0]) - (half_widths[1])` — {"deepseek-v4.1-flash": ["REQ-0004#C1"], "glm-5.3-flash": ["REQ-0001#C1", "REQ-0001#C2"]}
- `terrain.py:276` арифметика: `r - k` → `(r) + (k)` — {"deepseek-v4.1-flash": ["REQ-0006#C2"]}
- `sun.py:35` арифметика: `0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma) - 0.006758 * ` → `(0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)) + (0.006758` — {"glm-5.3-flash": ["REQ-0001#C1", "REQ-0006#C2"]}
- `sun.py:36` константа: `2` → `3` — {"glm-5.3-flash": ["REQ-0001#C1", "REQ-0006#C2"]}
- `sun.py:38` константа: `0.032077` → `1.032077` — {"deepseek-v4.1-flash": ["REQ-0002#C2"], "glm-5.3-flash": ["REQ-0006#C1"]}
- `sun.py:177` логика: `grid is not None and x0 is not None and y0 is not None and z0 is not None` → `not (grid is not None and x0 is not None and y0 is not None and z0 is not None)` — {"deepseek-v4.1-flash": ["REQ-0005#C3"]}
- `validate.py:365` удалён вызов: `existing.append(item)` → `pass` — {"deepseek-v4.1-flash": ["REQ-0004#C1"]}
- `silhouette.py:330` удалён вызов: `ds.update_tags(source=";".join(sil.sources), radius_km=sil.radius_km, cell_m=sil` → `pass` — {"deepseek-v4.1-flash": ["REQ-0009#C1"]}
- `hydro.py:124` логика: `best is None or best["distance_m"] > max_km * 1000.0` → `not (best is None or best["distance_m"] > max_km * 1000.0)` — {"deepseek-v4.1-flash": ["REQ-0002#C1"]}
- `hydro.py:124` сравнение: `best is None` → `best is not None` — {"deepseek-v4.1-flash": ["REQ-0002#C1"]}
- `hydro.py:138` арифметика: `lon + dlon` → `(lon) - (dlon)` — {"deepseek-v4.1-flash": ["REQ-0003#C2", "REQ-0004#C3"]}
- `hydro.py:138` арифметика: `lon - dlon` → `(lon) + (dlon)` — {"deepseek-v4.1-flash": ["REQ-0003#C2", "REQ-0004#C3"]}
- `hydro.py:203` удалён вызов: `warnings.append("hydro: участок есть, но совпадения с руслом проверить нечем — п` → `pass` — {"deepseek-v4.1-flash": ["REQ-0006#C3"]}
