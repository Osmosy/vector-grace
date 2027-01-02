<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 77721, "completion_tokens": 22594, "total_tokens": 100315, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02295515, "allowance": 0.02295515, "tokens": {"input": 77721, "output": 22594, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "24 горы — сектора по 15°, гора 子 центрирована на севере (352.5°…7.5°); сектора детерминированы",
    "source": "README.md, раздел «Что именно считается»; tests/test_terrain.py::test_sectors_are_deterministic",
    "claims": [
      {"id": "C1", "text": "гор ровно 24 и все имена различны", "expect": [
        {"match": {"event": "SECTORS", "detail.count": 24, "detail.unique": 24}, "min": 1}
      ]},
      {"id": "C2", "text": "子 присутствует и её границы 352.5…7.5 (центр 0°)", "expect": [
        {"match": {"event": "SECTORS", "detail.has_zi": true, "detail.zi_from": 352.5, "detail.zi_to": 7.5}, "min": 1}
      ]},
      {"id": "C3", "text": "два прогона на одной сетке дают одинаковые максимумы колец", "expect": [
        {"match": {"event": "SECTORS", "detail.run": 1}, "min": 1},
        {"match": {"event": "SECTORS", "detail.run": 2}, "min": 1},
        {"match": {"event": "SECTORS.DETERMINISTIC", "detail.equal": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0002": {
    "text": "Четыре духа считаются от оси участка (фасада), а не от сторон света: при фасаде на север холм на востоке — тигр (справа), при фасаде на юг тот же холм — дракон (слева)",
    "source": "README.md «Четыре духа — от оси участка, а не от сторон света»; tests/test_terrain.py::test_four_spirits_follow_axis_not_cardinal",
    "claims": [
      {"id": "C1", "text": "фасад 0° (север): холм на востоке даёт правого выше 50 м, левого ниже 5 м", "expect": [
        {"match": {"event": "SPIRITS", "detail.facing_deg": 0.0, "detail.right_rel_elev_m": {"gt": 50}}, "min": 1},
        {"match": {"event": "SPIRITS", "detail.facing_deg": 0.0, "detail.left_rel_elev_m": {"lt": 5}}, "min": 1}
      ]},
      {"id": "C2", "text": "фасад 180° (юг): тот же холм — слева, выше 50 м; разница левый−правый больше 40", "expect": [
        {"match": {"event": "SPIRITS", "detail.facing_deg": 180.0, "detail.left_rel_elev_m": {"gt": 50}}, "min": 1},
        {"match": {"event": "SPIRITS", "detail.facing_deg": 180.0, "detail.left_vs_right": {"gt": 40}}, "min": 1}
      ]}
    ]
  },
  "REQ-0003": {
    "text": "Драконья жила идёт вверх по градиенту до локального максимума; на плоской равнине не блуждает — длина не больше 2 км, перепад 0",
    "source": "README.md «Драконья жила»; tests/test_terrain.py::test_dragon_vein_climbs_cone_to_peak, test_dragon_vein_does_not_wander_on_flat",
    "claims": [
      {"id": "C1", "text": "на конусе жила длиннее 3 км с перепадом больше 50 м и приходит в окрестность вершины", "expect": [
        {"match": {"event": "VEIN", "detail.scenario": "cone", "detail.length_km": {"gt": 3}, "detail.drop_m": {"gt": 50}, "detail.near_peak": true}, "min": 1}
      ]},
      {"id": "C2", "text": "на плоской сетке длина не больше 2 км и перепад ровно 0", "expect": [
        {"match": {"event": "VEIN", "detail.scenario": "flat", "detail.length_km": {"lte": 2.0}, "detail.drop_m": 0.0}, "min": 1}
      ]}
    ]
  },
  "REQ-0004": {
    "text": "Уклон и экспозиция: на плоскости, падающей к югу, уклон равен arctg(уклона высоты), экспозиция (азимут ската) — 180°",
    "source": "docs/calc/dem.md (выборка сетки); tests/test_terrain.py::test_slope_and_aspect_on_plane_falling_south",
    "claims": [
      {"id": "C1", "text": "в центре сетки уклон 11–12°", "expect": [
        {"match": {"event": "GRADIENT", "detail.slope_mid": {"gt": 11.0}}, "min": 1},
        {"match": {"event": "GRADIENT", "detail.slope_mid": {"lt": 12.0}}, "min": 1}
      ]},
      {"id": "C2", "text": "экспозиция в центре 179–181°", "expect": [
        {"match": {"event": "GRADIENT", "detail.aspect_mid": {"gt": 179.0}}, "min": 1},
        {"match": {"event": "GRADIENT", "detail.aspect_mid": {"lt": 181.0}}, "min": 1}
      ]}
    ]
  },
  "REQ-0005": {
    "text": "Запасной источник рельефа: если Copernicus недоступен, берётся SRTM, и источник записывается (source: srtm); молчаливой подмены нет",
    "source": "docs/calc/dem.md «Порядок источников»; tests/test_dem.py::test_load_dem_falls_back_to_srtm",
    "claims": [
      {"id": "C1", "text": "после падения основного источника load_dem вернул сетку с source=srtm и SRTM-подписью", "expect": [
        {"match": {"event": "DEM.LOADED", "detail.source": "srtm", "detail.label_has_srtm": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0006": {
    "text": "HGT-тайл SRTM: int16 big-endian, −32768 означает «нет данных» → NaN, а не глубину; transform указывает на угол тайла",
    "source": "docs/calc/dem.md «Что проверяется тестами»; tests/test_dem.py::test_read_hgt_decodes_and_marks_nodata",
    "claims": [
      {"id": "C1", "text": "в декодированной сетке есть NaN, углы transform: lon 0, lat 52", "expect": [
        {"match": {"event": "HGT.READ", "detail.n_nan": {"gte": 1}, "detail.c": 0.0, "detail.f": 52.0}, "min": 1}
      ]}
    ]
  },
  "REQ-0007": {
    "text": "Скрытая вода — свойство всей линии: hidden_share ≥ 0.8 → kind: culvert и visible: false; река с коротким засыпанным куском (доля мала) остаётся рекой и видимой; труба не получает правила течения (flow_rule 0)",
    "source": "README.md, строка «Скрытая вода» и «труба — свойство всей линии (hidden_share ≥ 0.8)»; tests/test_water.py::test_partly_buried_river_is_not_a_culvert, test_almost_fully_buried_river_is_a_culvert, test_culvert_gets_no_flow_rule, test_hidden_share_hides_from_visible",
    "claims": [
      {"id": "C1", "text": "hidden_share 0.93 → culvert, невидима", "expect": [
        {"match": {"event": "WATER.MEASURE", "detail.hidden_share": 0.93, "detail.kind": "culvert", "detail.visible": false}, "min": 1}
      ]},
      {"id": "C2", "text": "hidden_share 0.1 → река, видима", "expect": [
        {"match": {"event": "WATER.MEASURE", "detail.hidden_share": 0.1, "detail.kind": "river", "detail.visible": true}, "min": 1}
      ]},
      {"id": "C3", "text": "у трубы flow_rule = 0 (и по тегу, и по доле)", "expect": [
        {"match": {"event": "WATER.MEASURE", "detail.kind": "culvert", "detail.flow_rule": 0}, "min": 2}
      ]},
      {"id": "C4", "text": "слипшийся водоток с долей скрытого более 0.8 не считается видимым и в общем замере", "expect": [
        {"match": {"event": "WATER.MEASURE", "detail.name": "Culverted Brook", "detail.visible": false}, "min": 1}
      ]}
    ]
  },
  "REQ-0008": {
    "text": "Петля: ratio = длина по руслу / разрыв; петля только при ratio ≥ 3 вместе с поворотом ≥ 180° и площадью ≥ 0.05·gap²; положение участка — отдельное поле site_position (inside / outside_*), петля не зависит от участка",
    "source": "README.md, таблица воды (Петля или изгиб; Излучина); tests/test_water.py::test_detect_loop_on_u_shape, test_loop_circle_neck_positions, test_loop_not_taken_from_far_reach",
    "claims": [
      {"id": "C1", "text": "U-образное русло (x от 0 до 1000, y от 0 до 3000): петля найдена, разрыв < 1100 м, путь по руслу > 1500 м", "expect": [
        {"match": {"event": "LOOP", "detail.scenario": "u_shape", "detail.found": true, "detail.gap_m": {"lt": 1100}, "detail.along_m": {"gt": 1500}}, "min": 1}
      ]},
      {"id": "C2", "text": "прямая линия — петли нет", "expect": [
        {"match": {"event": "LOOP", "detail.scenario": "straight", "detail.found": false}, "min": 1}
      ]},
      {"id": "C3", "text": "кольцо с перешейком: ratio ≥ 5, поворот ≥ 180°, area_k ≥ 0.05; у точки в центре site_position=inside, у точки под перешейком — outside_*", "expect": [
        {"match": {"event": "LOOP", "detail.scenario": "neck_inside", "detail.ratio": {"gte": 5}, "detail.turn_deg": {"gte": 180}, "detail.area_k": {"gte": 0.05}, "detail.site_position": "inside"}, "min": 1},
        {"match": {"event": "LOOP", "detail.scenario": "neck_outside", "detail.site_position": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
      ]},
      {"id": "C4", "text": "петля в 40 км от участка при пороге near_site_m=3000 не берётся", "expect": [
        {"match": {"event": "LOOP", "detail.scenario": "far", "detail.found": false}, "min": 1}
      ]}
    ]
  },
  "REQ-0009": {
    "text": "Водные врата: на плоской равнине closure_index — null с причиной flat_valley и width_capped=true (обе стороны упёрлись); в V-образной долине (крутые борта, 30°) индекс не ниже 0.7 и без флага предела",
    "source": "README.md «Водные врата … при упоре замера в предел — width_capped и null с причиной flat_valley»; tests/test_water.py::test_mouth_v_valley_high_closure, test_mouth_flat_plane_is_null",
    "claims": [
      {"id": "C1", "text": "плоская долина: closure_index null, reason flat_valley, width_capped true, capped_sides 2", "expect": [
        {"match": {"event": "MOUTH", "detail.scenario": "flat", "detail.closure_index_none": true, "detail.closure_reason": "flat_valley", "detail.width_capped": true, "detail.capped_sides": 2}, "min": 1}
      ]},
      {"id": "C2", "text": "V-долина с бортами круче 20°: индекс ≥ 0.7, width_capped false", "expect": [
        {"match": {"event": "MOUTH", "detail.scenario": "v30", "detail.closure_index": {"gte": 0.7}, "detail.width_capped": false}, "min": 1}
      ]}
    ]
  },
  "REQ-0010": {
    "text": "Склейка по имени: «River X» и «The X» — один водоток; теги (приливность) берутся у куска, ближайшего к участку; без участка остаются только общие теги — один кусок в трубе не делает трубой всю реку (полностью труба остаётся трубой — это не нарушение); куски одной реки с разрывом получают разные uid",
    "source": "README.md «линии сначала склеиваются по имени… теги для приливности… берутся у куска, ближайшего к участку»; tests/test_water.py::test_alias_names_merge, test_merge_takes_tags_of_piece_nearest_site, test_merge_without_site_keeps_only_common_tags, test_merge_gives_unique_uid_per_chunk",
    "claims": [
      {"id": "C1", "text": "алиасы River/The склеились в одну линию из 2 ways", "expect": [
        {"match": {"event": "MERGE", "detail.name": "River Loddon", "detail.ways": 2}, "min": 1}
      ]},
      {"id": "C2", "text": "с участком: тег tidal взят у ближайшего куска (yes)", "expect": [
        {"match": {"event": "MERGE", "detail.name": "T", "detail.site_given": true, "detail.tag_tidal": "yes"}, "min": 1}
      ]},
      {"id": "C3", "text": "без участка у смешанной реки C (один кусок в трубе, один открытый): общий tidal=yes остаётся, tunnel в теги линии не попадает", "expect": [
        {"match": {"event": "MERGE", "detail.name": "C", "detail.site_given": false, "detail.tag_tidal": "yes", "detail.tag_tunnel_exists": false}, "min": 1}
      ]},
      {"id": "C4", "text": "два куска одной реки с разрывом: key одинаковый, uid разные", "expect": [
        {"match": {"event": "MERGE", "detail.scenario": "uid", "detail.lines": 2, "detail.same_key": true, "detail.distinct_uid": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0011": {
    "text": "Кусок без имени получает имя отношения waterway=river|stream|canal; члены дальше 2.5 радиуса не тянутся; члены отношения-линии не помечаются замкнутыми (замкнутым — только кольцо)",
    "source": "README.md «к куску добавляются члены отношений… кусок без своего имени получает имя отношения»; tests/test_water.py::test_relation_ways_take_name_from_relation, test_relation_ways_drop_far_members, test_relation_closed_flag_only_for_rings",
    "claims": [
      {"id": "C1", "text": "безымянный член получил имя отношения «Тест» и метку _rel", "expect": [
        {"match": {"event": "REL.WAYS", "detail.names": ["Тест"], "detail.has_rel_tag": true}, "min": 1}
      ]},
      {"id": "C2", "text": "дальний член (широта 54 при участке 56.33) отброшен — остался только id 1", "expect": [
        {"match": {"event": "REL.WAYS", "detail.ids": [1]}, "min": 1}
      ]},
      {"id": "C3", "text": "у линии-члена closed=false, у кольца closed=true", "expect": [
        {"match": {"event": "REL.CLOSED", "detail.closed_flags": [false, true]}, "min": 1}
      ]}
    ]
  },
  "REQ-0012": {
    "text": "Инвариант I-07a/I-07b: длинное (≥500 м в круге 2 км) видимое русло с углом ≥30°, входящее и выходящее в одну гору — нарушение I-07; короткий кусок и касательная — не нарушение, а предупреждение с причиной (same_mountain_reason); скрытая вода и контуры водоёмов исключены",
    "source": "docs/calc/invariants.md I-07; tests/test_validate.py::test_i07a_long_course_with_same_mountain_is_violation, test_i07b_short_course_is_warning_not_violation, test_i07_ignores_area_and_far_water",
    "claims": [
      {"id": "C1", "text": "длина 800 м, угол 90°, одна гора → нарушение I-07", "expect": [
        {"match": {"event": "VALIDATE", "detail.w0_len2km": 800.0, "detail.has_i07": true}, "min": 1}
      ]},
      {"id": "C2", "text": "длина 120 м (короткий кусок) → нарушения I-07 нет", "expect": [
        {"none": {"event": "VALIDATE", "detail.w0_len2km": 120.0, "detail.has_i07": true}}
      ]},
      {"id": "C3", "text": "длина 900 м, угол 4° (касательная) → нарушения I-07 нет", "expect": [
        {"none": {"event": "VALIDATE", "detail.w0_len2km": 900.0, "detail.w0_angle": 4.0, "detail.has_i07": true}}
      ]},
      {"id": "C4", "text": "предупреждение I-07b с причинами «короткий кусок» и «касательная» попадает в warnings()", "expect": [
        {"match": {"event": "I07.WARN", "detail.has_short": true}, "min": 1},
        {"match": {"event": "I07.WARN", "detail.has_tangent": true}, "min": 1}
      ]},
      {"id": "C5", "text": "контур водоёма (geom=area) и вода дальше 3 км проверкой не накрываются", "expect": [
        {"none": {"event": "VALIDATE", "detail.w0_geom": "area", "detail.has_i07": true}},
        {"none": {"event": "VALIDATE", "detail.w0_nearest": 5000.0, "detail.has_i07": true}}
      ]}
    ]
  },
  "REQ-0013": {
    "text": "I-04/I-12/I-05/I-06 по вратам, петле и слияниям: closure_index при обеих упёртых сторонах — нарушение; нулевые значения при флаге предела — нарушение; петля без ratio или с ratio<3 — нарушение (ratio 6.7 — нет); дубли слияний одной пары ближе 50 м — нарушение (разнос 400 м — нет)",
    "source": "docs/calc/invariants.md I-04, I-05, I-06, I-12; tests/test_validate.py::test_i04_*, test_i05_*, test_i06_*, test_i12_*",
    "claims": [
      {"id": "C1", "text": "обе стороны упёрлись и индекс задан → I-04", "expect": [
        {"match": {"event": "VALIDATE", "detail.has_i04": true, "detail.w0_capped_sides": 2}, "min": 1}
      ]},
      {"id": "C2", "text": "closure_index=0 при флаге предела → I-12", "expect": [
        {"match": {"event": "VALIDATE", "detail.has_i12": true, "detail.w0_capped_sides": 1}, "min": 1}
      ]},
      {"id": "C3", "text": "петля без ratio → I-05; ratio 1.5 → I-05; ratio 6.7 → I-05 нет", "expect": [
        {"match": {"event": "VALIDATE", "detail.has_i05": true, "detail.w0_loop_ratio_none": true}, "min": 1},
        {"match": {"event": "VALIDATE", "detail.has_i05": true, "detail.w0_loop_ratio": 1.5}, "min": 1},
        {"none": {"event": "VALIDATE", "detail.w0_loop_ratio": 6.7, "detail.has_i05": true}}
      ]},
      {"id": "C4", "text": "дубль слияния с разносом 10 м → I-06; разнос 400 м → I-06 нет", "expect": [
        {"match": {"event": "VALIDATE", "detail.has_i06": true, "detail.w0_conf_mingap": {"lt": 50}}, "min": 1},
        {"none": {"event": "VALIDATE", "detail.w0_conf_mingap": {"gte": 50}, "detail.has_i06": true}}
      ]}
    ]
  },
  "REQ-0014": {
    "text": "I-10: эвристическое поле без парной уверенности — нарушение (closure_index без closure_confidence, flow_chosen без flow_confidence); flow_confidence=low без предупреждения в quality.warnings — нарушение, с предупреждением — нет",
    "source": "docs/calc/invariants.md I-10; tests/test_validate.py::test_i10_*",
    "claims": [
      {"id": "C1", "text": "closure_index есть, closure_confidence удалён → I-10; с confidence → I-10 нет", "expect": [
        {"match": {"event": "VALIDATE", "detail.has_i10": true, "detail.w0_mouth_conf": false}, "min": 1},
        {"none": {"event": "VALIDATE", "detail.w0_mouth_conf": true, "detail.has_i10": true}}
      ]},
      {"id": "C2", "text": "flow_confidence=low без предупреждения → I-10; с предупреждением → нет", "expect": [
        {"match": {"event": "VALIDATE", "detail.w0_flow_low": true, "detail.w0_warned": false, "detail.has_i10": true}, "min": 1},
        {"none": {"event": "VALIDATE", "detail.w0_flow_low": true, "detail.w0_warned": true, "detail.has_i10": true}}
      ]}
    ]
  },
  "REQ-0015": {
    "text": "I-11: версии модулей в пакете сверяются с версиями кода; расхождение — нарушение, в сообщении оба числа; отсутствие модуля в старом пакете нарушением не считается",
    "source": "docs/calc/invariants.md I-11; tests/test_validate.py::test_i11_*",
    "claims": [
      {"id": "C1", "text": "algo.water=6.0.0 против кодовой версии → нарушение I-11 по algo.water с обоими числами", "expect": [
        {"match": {"event": "VALIDATE", "detail.i11_module": "water", "detail.i11_got": "6.0.0", "detail.i11_code_in_msg": true}, "min": 1}
      ]},
      {"id": "C2", "text": "пакет без climate в algo — чист (нарушений нет вообще)", "expect": [
        {"match": {"event": "VALIDATE", "detail.scenario": "old_pack_no_climate", "detail.total": 0}, "min": 1}
      ]}
    ]
  },
  "REQ-0016": {
    "text": "I-14/I-15 калибровки: расхождение OSM и снимка выше допуска требует причины; уверенность high при расхождении выше допуска — нарушение; high при причине в допуске — тоже нарушение; доли вне [0,1] и сумма покрова больше 1 — нарушение",
    "source": "docs/calc/invariants.md I-14/I-15; tests/test_calibrate.py::test_i14_*, test_i15_*",
    "claims": [
      {"id": "C1", "text": "расхождение 10 п.п. без причины → I-14; с причиной tidal_flat и low → чисто", "expect": [
        {"match": {"event": "VALIDATE", "detail.scenario": "i14_no_reason", "detail.has_i14": true}, "min": 1},
        {"match": {"event": "VALIDATE", "detail.scenario": "i14_ok", "detail.total": 0}, "min": 1}
      ]},
      {"id": "C2", "text": "причина при совпадении долей и confidence high → I-14", "expect": [
        {"match": {"event": "VALIDATE", "detail.scenario": "i14_high_with_reason", "detail.has_i14": true}, "min": 1}
      ]},
      {"id": "C3", "text": "доля 1.4 → I-15; сумма покрова больше 1 → I-15 с «сумма»; корректный покров → I-15 нет", "expect": [
        {"match": {"event": "VALIDATE", "detail.scenario": "i15_out_of_range", "detail.has_i15": true}, "min": 1},
        {"match": {"event": "VALIDATE", "detail.scenario": "i15_sum_over", "detail.has_i15": true, "detail.i15_sum_msg": true}, "min": 1},
        {"match": {"event": "VALIDATE", "detail.scenario": "i15_fine", "detail.has_i15": false}, "min": 1}
      ]}
    ]
  },
  "REQ-0017": {
    "text": "Правило калибровки воды: OSM — основа; снимок подменяет её только когда OSM «слепа» (почти ноль против снимка); причины — закрытый список {axis_line, bridge, dock_lock, tidal_flat, stale_osm, shadow}",
    "source": "README.md «Калибровка … правило выбора»; tests/test_calibrate.py::test_choose_keeps_osm_except_when_osm_blind, test_reasons_cover_tz_list",
    "claims": [
      {"id": "C1", "text": "приливная ширина (0.49 против 0.39, tidal) → значение OSM 0.49", "expect": [
        {"match": {"event": "CALIB.CHOOSE", "detail.osm": 0.49, "detail.chosen": 0.49}, "min": 1}
      ]},
      {"id": "C2", "text": "слепой OSM (0.004 против 0.12 и 0.042 против 0.194) → значение снимка", "expect": [
        {"match": {"event": "CALIB.CHOOSE", "detail.osm": 0.004, "detail.chosen": 0.12}, "min": 1},
        {"match": {"event": "CALIB.CHOOSE", "detail.osm": 0.042, "detail.chosen": 0.194}, "min": 1}
      ]},
      {"id": "C3", "text": "OSM видит сопоставимо (0.10 против 0.20; 0.04 против 0.06) → значение OSM", "expect": [
        {"match": {"event": "CALIB.CHOOSE", "detail.osm": 0.10, "detail.chosen": 0.10}, "min": 1},
        {"match": {"event": "CALIB.CHOOSE", "detail.osm": 0.04, "detail.chosen": 0.04}, "min": 1}
      ]},
      {"id": "C4", "text": "причины — закрытый список из шести", "expect": [
        {"match": {"event": "CALIB.REASONS", "detail.reasons": ["axis_line", "bridge", "dock_lock", "shadow", "stale_osm", "tidal_flat"]}, "min": 1}
      ]}
    ]
  },
  "REQ-0018": {
    "text": "Причина калибровки по ситуации: река осевой линией при пустом полигоне — axis_line (уверенность low); тень работает только в плотной застройке и на малом разрыве; приливной осушке — tidal_flat только при tidal=true",
    "source": "tests/test_calibrate.py::test_axis_line_when_osm_has_no_area, test_shadow_in_built_up_area, test_tidal_flat_when_osm_wider",
    "claims": [
      {"id": "C1", "text": "osm=0, wc=0.35, linear_km=1.2 → axis_line, уверенность low", "expect": [
        {"match": {"event": "CALIB.REASON", "detail.scenario": "axis", "detail.reason": "axis_line"}, "min": 1},
        {"match": {"event": "CALIB.CONF", "detail.scenario": "axis", "detail.confidence": "low"}, "min": 1}
      ]},
      {"id": "C2", "text": "тень: (0.02, 0.09, built 0.8) → shadow; (0.02, 0.09, built 0.1) → stale_osm; большой разрыв в городе → stale_osm", "expect": [
        {"match": {"event": "CALIB.REASON", "detail.scenario": "shadow_small_gap_dense", "detail.reason": "shadow"}, "min": 1},
        {"match": {"event": "CALIB.REASON", "detail.scenario": "shadow_small_gap_sparse", "detail.reason": "stale_osm"}, "min": 1},
        {"match": {"event": "CALIB.REASON", "detail.scenario": "shadow_big_gap_dense", "detail.reason": "stale_osm"}, "min": 1}
      ]},
      {"id": "C3", "text": "tidal=True → tidal_flat; tidal=False → stale_osm", "expect": [
        {"match": {"event": "CALIB.REASON", "detail.scenario": "tidal_yes", "detail.reason": "tidal_flat"}, "min": 1},
        {"match": {"event": "CALIB.REASON", "detail.scenario": "tidal_no", "detail.reason": "stale_osm"}, "min": 1}
      ]}
    ]
  },
  "REQ-0019": {
    "text": "Пакет: у площадного объекта воды (geom=area) речные поля по смыслу отсутствуют (не null) — _strip_area_fields убирает их у area и не трогает линии; _prune выбрасывает пустые поля, но оставляет явные null из KEEP_NULL (closure_index, tidal и др.)",
    "source": "src/geosite/pack.py AREA_DROP/KEEP_NULL (E-018, П1); tests/test_pack.py::test_pack_roundtrip",
    "claims": [
      {"id": "C1", "text": "у area-объекта ни одно поле из AREA_DROP не просочилось; у линии объект возвращён без изменений", "expect": [
        {"match": {"event": "STRIP.AREA", "detail.is_area": true, "detail.leaked": 0}, "min": 1},
        {"match": {"event": "STRIP.AREA", "detail.is_area": false, "detail.unchanged": true}, "min": 1}
      ]},
      {"id": "C2", "text": "_prune на словаре: null из KEEP_NULL остался, обычный null и пустые список/словарь выброшены", "expect": [
        {"match": {"event": "PRUNE", "detail.kind": "dict", "detail.kept_keep_null": true, "detail.dropped_plain_null": true, "detail.dropped_empty_list": true, "detail.dropped_empty_dict": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0020": {
    "text": "Солнце: полдень в Северном полушарии на юге, в Южном — на севере; счёт дней полуденного солнца (Лондон 0/365, Сидней 365/0, Сингапур почти поровну); блок sun не содержит школьной терминологии",
    "source": "tests/test_sun.py::test_noon_is_south_in_north_and_north_in_south, test_noon_side_days_replace_equatorial_threshold, test_block_carries_hemisphere_free_facts",
    "claims": [
      {"id": "C1", "text": "Лондон: июньский полдень side8=S, высота 60–64°; декабрьский S, 14–17°", "expect": [
        {"match": {"event": "SUN.NOON", "detail.place": "london", "detail.event": "june_solstice", "detail.side8": "S"}, "min": 1},
        {"match": {"event": "SUN.NOON", "detail.place": "london", "detail.event": "june_solstice", "detail.alt": {"gt": 60.0}}, "min": 1},
        {"match": {"event": "SUN.NOON", "detail.place": "london", "detail.event": "june_solstice", "detail.alt": {"lt": 64.0}}, "min": 1},
        {"match": {"event": "SUN.NOON", "detail.place": "london", "detail.event": "december_solstice", "detail.side8": "S"}, "min": 1},
        {"match": {"event": "SUN.NOON", "detail.place": "london", "detail.event": "december_solstice", "detail.alt": {"gt": 14.0}}, "min": 1},
        {"match": {"event": "SUN.NOON", "detail.place": "london", "detail.event": "december_solstice", "detail.alt": {"lt": 17.0}}, "min": 1}
      ]},
      {"id": "C2", "text": "Сидней: оба полдня side8=N; декабрьская высота выше 78°", "expect": [
        {"match": {"event": "SUN.NOON", "detail.place": "sydney", "detail.event": "june_solstice", "detail.side8": "N"}, "min": 1},
        {"match": {"event": "SUN.NOON", "detail.place": "sydney", "detail.event": "december_solstice", "detail.side8": "N"}, "min": 1},
        {"match": {"event": "SUN.NOON", "detail.place": "sydney", "detail.event": "december_solstice", "detail.alt": {"gt": 78.0}}, "min": 1}
      ]},
      {"id": "C3", "text": "счёт дней: Лондон 0/365, Сидней 365/0, Сингапур 150–215 и 150–215", "expect": [
        {"match": {"event": "SUN.NOONSIDE", "detail.place": "london", "detail.north": 0, "detail.south": 365}, "min": 1},
        {"match": {"event": "SUN.NOONSIDE", "detail.place": "sydney", "detail.north": 365, "detail.south": 0}, "min": 1},
        {"match": {"event": "SUN.NOONSIDE", "detail.place": "singapore", "detail.north": {"gt": 150}}, "min": 1},
        {"match": {"event": "SUN.NOONSIDE", "detail.place": "singapore", "detail.north": {"lt": 215}}, "min": 1},
        {"match": {"event": "SUN.NOONSIDE", "detail.place": "singapore", "detail.south": {"gt": 150}}, "min": 1},
        {"match": {"event": "SUN.NOONSIDE", "detail.place": "singapore", "detail.south": {"lt": 215}}, "min": 1}
      ]},
      {"id": "C4", "text": "блок sun не содержит терминов школ (青龍, 白虎, dragon, tiger, 风水, фэншуй)", "expect": [
        {"match": {"event": "SUN.BLOCK", "detail.place": "sydney", "detail.forbidden_found": false}, "min": 1}
      ]}
    ]
  },
  "REQ-0021": {
    "text": "trim_water: реки — до 3 км, док/море — до 2 км, прочая вода — до 1 км; объект с слияниями остаётся независимо от расстояния; в пакет не должен попасть объект, нарушающий порог своего типа (исключение — объект, удержанный слияниями)",
    "source": "src/geosite/pack.py RIVER_KEEP_M/OTHER_KEEP_M/WATERBODY_KEEP_M (E-018); README «в пакет попадают 44 значимых»",
    "claims": [
      {"id": "C1", "text": "проверены объекты всех порогов; ни один оставленный не нарушает порог без оправдания слияниями; ни один подходящий по порогу (без слияний) не выброшен", "expect": [
        {"match": {"event": "TRIM.CHECKED", "detail.checked": {"gte": 6}}, "min": 1},
        {"none": {"event": "TRIM", "detail.kept": true, "detail.violates_threshold": true, "detail.has_confluences": false}},
        {"none": {"event": "TRIM", "detail.kept": false, "detail.within_threshold": true, "detail.has_confluences": false}}
      ]}
    ]
  },
  "REQ-0022": {
    "text": "Валидатор честно пишет результат в пакет: при любом нарушении quality.valid=false и violations непусты; чистый пакет — violations пуст",
    "source": "src/geosite/validate.py apply_to_pack; tests/test_validate.py::test_apply_to_pack_marks_invalid, test_clean_pack_has_no_violations",
    "claims": [
      {"id": "C1", "text": "чистый пакет → 0 нарушений", "expect": [
        {"match": {"event": "VALIDATE", "detail.scenario": "clean", "detail.total": 0}, "min": 1}
      ]},
      {"id": "C2", "text": "пакет с отрицательным nearest_m и высотой 12000 → есть и I-02, и I-09 одновременно", "expect": [
        {"match": {"event": "VALIDATE", "detail.scenario": "multi", "detail.has_i02": true, "detail.has_i09": true}, "min": 1}
      ]},
      {"id": "C3", "text": "apply_to_pack: invalid → valid=false и violations непусты; чистый → valid=true", "expect": [
        {"match": {"event": "APPLY", "detail.scenario": "invalid", "detail.valid": false, "detail.violations_n": {"gt": 0}}, "min": 1},
        {"match": {"event": "APPLY", "detail.scenario": "clean", "detail.valid": true, "detail.violations_n": 0}, "min": 1}
      ]}
    ]
  }
}
>>>
<<<FILE provers.py
"""Проферы: снимают записи лога после вызовов функций geosite.

Аргументы приходят словарём {имя параметра: значение}; значения читаются через args.get.
"""

from probe import emit

import math


def _vals(args):
    return list(args.values()) if isinstance(args, dict) else list(args)


def _codes(result):
    return [v.get("code") for v in (result or [])]


# --- рельеф / terrain ---

def prove_mountain_sectors(args, result):
    sectors = list(result or [])
    names = []
    rings_of = {}
    for s in sectors:
        name = getattr(s, "name", None) or (s.get("mountain") if isinstance(s, dict) else None)
        names.append(name)
        rings = getattr(s, "rings", None)
        if rings is None and isinstance(s, dict):
            rings = s.get("rings")
        rings_of[name] = [(r.get("max_rel_elev_m") if isinstance(r, dict) else None) for r in (rings or [])]
    zi_from = zi_to = None
    if "子" in names:
        idx = names.index("子")
        center = idx * 15.0
        zi_from = round((center - 7.5) % 360.0, 6)
        zi_to = round((center + 7.5) % 360.0, 6)
    grid = _vals(args)[0] if _vals(args) else None
    key = id(grid)
    prev = _SECTORS_PREV.get(key)
    run = _SECTORS_RUN.get(key, 0) + 1
    _SECTORS_RUN[key] = run
    cur = {n: rings_of[n] for n in names}
    emit("SECTORS", req=["REQ-0001"],
         detail={"count": len(names), "unique": len(set(names)), "has_zi": "子" in names,
                 "zi_from": zi_from, "zi_to": zi_to, "run": run})
    if prev is not None:
        emit("SECTORS.DETERMINISTIC", req=["REQ-0001"], detail={"equal": prev == cur, "run": run})
    _SECTORS_PREV[key] = cur


_SECTORS_PREV = {}
_SECTORS_RUN = {}


def prove_four_spirits(args, result):
    facing = args.get("facing_deg")
    sp = result or {}
    left = sp.get("left") or {}
    right = sp.get("right") or {}
    emit("SPIRITS", req=["REQ-0002"],
         detail={"facing_deg": facing,
                 "left_rel_elev_m": left.get("rel_elev_m"),
                 "right_rel_elev_m": right.get("rel_elev_m"),
                 "left_vs_right": sp.get("left_vs_right")})


def prove_dragon_vein(args, result):
    v = result
    length = getattr(v, "length_km", None)
    drop = getattr(v, "drop_m", None)
    path = getattr(v, "path", None) or []
    vals = _vals(args)
    g = vals[0] if len(vals) > 0 else None
    cx = vals[1] if len(vals) > 1 else None
    cy = vals[2] if len(vals) > 2 else None
    scenario = "flat" if drop == 0 else "cone"
    near_peak = True
    if scenario == "cone" and path and cx is not None:
        px, py = path[-1]
        peak_x, peak_y = cx + 6000.0, cy + 6000.0
        near_peak = math.hypot(px - peak_x, py - peak_y) < 3000.0
    emit("VEIN", req=["REQ-0003"],
         detail={"scenario": scenario, "length_km": length, "drop_m": drop,
                 "near_peak": near_peak, "path_len": len(path)})


def prove_gradient(args, result):
    slope, aspect = result
    g = _vals(args)[0]
    h, w = g.data.shape
    r, c = h // 2, w // 2
    emit("GRADIENT", req=["REQ-0004"],
         detail={"slope_mid": round(float(slope[r, c]), 2),
                 "aspect_mid": round(float(aspect[r, c]), 1)})


# --- dem ---

def prove_load_dem(args, result):
    emit("DEM.LOADED", req=["REQ-0005"],
         detail={"source": result.source, "label_has_srtm": "SRTM" in (result.label or ""),
                 "resolution_m": result.resolution_m})


def prove_read_hgt(args, result):
    import numpy as np
    data, transform = result
    n_nan = int(np.isnan(np.asarray(data, dtype="float64")).sum())
    emit("HGT.READ", req=["REQ-0006"],
         detail={"n_nan": n_nan, "c": float(transform.c), "f": float(transform.f)})


# --- вода ---

def prove_measure_feature(args, result):
    m = result
    if m is None:
        return
    emit("WATER.MEASURE", req=["REQ-0007"],
         detail={"name": getattr(m, "name", None), "kind": getattr(m, "kind", None),
                 "visible": getattr(m, "visible", None),
                 "hidden_share": getattr(m, "hidden_share", None),
                 "flow_rule": getattr(m, "flow_rule", None)})


def prove_detect_loop(args, result):
    import numpy as np
    vals = _vals(args)
    pts = vals[0] if vals else None
    near_site = args.get("near_site_m")
    loop = result
    if loop is None:
        arr = np.asarray(pts, dtype="float64")
        if arr.size and float(np.ptp(arr[:, 1])) == 0.0:
            scenario = "straight"
        elif arr.size and float(np.abs(arr[:, 0]).max()) > 30000.0:
            scenario = "far"
        else:
            scenario = "other_none"
        emit("LOOP", req=["REQ-0008"], detail={"scenario": scenario, "found": False,
                                               "near_site_m": near_site})
        return
    d = {"found": True, "gap_m": loop.get("gap_m"), "along_m": loop.get("along_m"),
         "ratio": loop.get("ratio"), "turn_deg": loop.get("turn_deg"),
         "area_k": loop.get("area_k"), "site_position": loop.get("site_position"),
         "near_site_m": near_site}
    # сценарий — по геометрии точек, не по site_position: у U-образного русла все x ≥ 0,
    # у кольца с перешейком x в [-1100, 1100]
    arr = np.asarray(pts, dtype="float64")
    if arr.size and float(arr[:, 0].min()) >= -0.01:
        d["scenario"] = "u_shape"
    elif arr.size and float(np.abs(arr[:, 0]).max()) <= 1100.0:
        d["scenario"] = "neck_inside" if d["site_position"] == "inside" else "neck_outside"
    else:
        d["scenario"] = "other"
    emit("LOOP", req=["REQ-0008"], detail=d)


def prove_water_mouth(args, result):
    import numpy as np
    m = result or {}
    g = _vals(args)[0]
    flat = bool(np.all(g.data == g.data.flat[0]))
    slope = None
    if not flat:
        # борта: разница между краем и центром сетки на половине ширины
        edge = (float(g.data[:, 0].mean()) + float(g.data[:, -1].mean())) / 2.0
        center_col = g.data.shape[1] // 2
        center = float(g.data[:, center_col].mean())
        half_w = g.data.shape[1] * g.resolution_m / 2.0
        slope = math.degrees(math.atan(max(edge - center, 0.0) / half_w))
    scenario = "flat" if flat else ("v30" if slope and slope > 20 else "v10")
    emit("MOUTH", req=["REQ-0009"],
         detail={"scenario": scenario,
                 "closure_index": m.get("closure_index"),
                 "closure_index_none": m.get("closure_index") is None,
                 "closure_reason": m.get("closure_reason"),
                 "width_capped": m.get("width_capped"),
                 "capped_sides": m.get("capped_sides"),
                 "closure_confidence": m.get("closure_confidence")})


def prove_merge_by_name(args, result):
    near = args.get("near")
    lines = list(result or [])
    same_key = len({getattr(l, "key", None) for l in lines}) == 1
    distinct_uid = len({getattr(l, "uid", None) for l in lines}) == len(lines)
    scenario = "uid" if (len(lines) == 2 and same_key and distinct_uid) else None
    for line in lines:
        tags = getattr(line, "tags", {}) or {}
        emit("MERGE", req=["REQ-0010"],
             detail={"name": getattr(line, "name", None), "ways": getattr(line, "ways", None),
                     "site_given": near is not None,
                     "tag_tidal": tags.get("tidal"),
                     "tag_tunnel_exists": "tunnel" in tags,
                     "scenario": scenario, "lines": len(lines),
                     "same_key": same_key, "distinct_uid": distinct_uid})


def prove_relation_ways(args, result):
    ways = list(result or [])
    names = [((w.get("tags") or {}).get("name")) for w in ways]
    ids = [w.get("id") for w in ways]
    has_rel = any("_rel" in (w.get("tags") or {}) for w in ways)
    emit("REL.WAYS", req=["REQ-0011"], detail={"names": names, "ids": ids, "has_rel_tag": has_rel})


def prove_parse_features(args, result):
    feats = list(result or [])
    flags = [getattr(f, "closed", None) for f in feats]
    if len(feats) == 2 and all(f is not None for f in flags):
        emit("REL.CLOSED", req=["REQ-0011"],
             detail={"closed_flags": [bool(f) for f in flags]})


# --- валидатор ---

def prove_validate(args, result):
    pack = args.get("pack")
    if pack is None and _vals(args):
        pack = _vals(args)[0]
    pack = pack or {}
    codes = _codes(result)
    ws = (pack or {}).get("water") or []
    w = ws[0] if ws else {}
    mouth = w.get("water_mouth") or {}
    loop = w.get("loop") or {}
    confs = w.get("confluences") or []
    gaps = []
    seen = {}
    for c in confs:
        other = str(c.get("with"))
        dist = c.get("dist_m") or 0.0
        if other in seen:
            gaps.append(abs(dist - seen[other]))
        seen[other] = dist
    mingap = min(gaps) if gaps else None
    warnings_join = " ".join((pack.get("quality") or {}).get("warnings") or [])
    i11 = [v for v in (result or []) if v.get("code") == "I-11" and str(v.get("path", "")).startswith("algo.")]
    i11_msg = next((v["message"] for v in i11 if "water" in str(v.get("path"))), None)
    i15 = [v for v in (result or []) if v.get("code") == "I-15"]
    detail = {
        "scenario": pack.get("_scenario"),
        "total": len(codes),
        "has_i02": "I-02" in codes, "has_i04": "I-04" in codes, "has_i05": "I-05" in codes,
        "has_i06": "I-06" in codes, "has_i07": "I-07" in codes, "has_i10": "I-10" in codes,
        "has_i12": "I-12" in codes, "has_i14": "I-14" in codes, "has_i15": "I-15" in codes,
        "has_i09": "I-09" in codes,
        "w0_len2km": w.get("length_2km_m"),
        "w0_angle": w.get("crossing_angle_deg"),
        "w0_geom": w.get("geom", "line"),
        "w0_nearest": w.get("nearest_m"),
        "w0_capped_sides": mouth.get("capped_sides"),
        "w0_loop_ratio": loop.get("ratio"),
        "w0_loop_ratio_none": loop.get("ratio") is None,
        "w0_conf_mingap": mingap,
        "w0_mouth_conf": ("closure_confidence" in mouth) if mouth else None,
        "w0_flow_low": w.get("flow_confidence") == "low",
        "w0_warned": ("water.flow" in warnings_join) or ("flow_conflict" in warnings_join),
        "i11_module": (i11[0].get("path", "").split(".")[-1] if i11 else None),
        "i11_got": (pack.get("algo") or {}).get("water") if i11 else None,
        "i11_code_in_msg": bool(i11_msg and "6.0.0" in i11_msg),
        "i15_sum_msg": any("сумма" in str(v.get("message")) for v in i15),
    }
    emit("VALIDATE", req=["REQ-0012", "REQ-0013", "REQ-0014", "REQ-0015", "REQ-0016",
                          "REQ-0022"], detail=detail)


def prove_warnings(args, result):
    text = list(result or [])
    emit("I07.WARN", req=["REQ-0012"],
         detail={"has_short": any("короткий кусок" in t for t in text),
                 "has_tangent": any("касательная" in t for t in text)})


def prove_apply_to_pack(args, result):
    pack = args.get("pack")
    if pack is None and _vals(args):
        pack = _vals(args)[0]
    pack = pack or {}
    q = (result or {}).get("quality") or {}
    emit("APPLY", req=["REQ-0022"],
         detail={"scenario": pack.get("_scenario"), "valid": q.get("valid"),
                 "violations_n": len(q.get("violations") or [])})


# --- калибровка ---

def prove_choose(args, result):
    emit("CALIB.CHOOSE", req=["REQ-0017"],
         detail={"osm": args.get("osm"), "wc": args.get("wc"),
                 "reason": args.get("reason"), "chosen": result})


def prove_reason_for(args, result):
    linear = args.get("linear_km")
    built = args.get("built_share")
    tidal = args.get("tidal")
    osm, wc = args.get("osm"), args.get("wc")
    if linear is not None:
        scenario = "axis"
    elif tidal is not None:
        scenario = "tidal_yes" if tidal else "tidal_no"
    elif built is not None:
        gap = (wc or 0) - (osm or 0)
        if built >= 0.5 and gap <= 0.1:
            scenario = "shadow_small_gap_dense"
        elif built < 0.5:
            scenario = "shadow_small_gap_sparse"
        else:
            scenario = "shadow_big_gap_dense"
    else:
        scenario = "plain"
    emit("CALIB.REASON", req=["REQ-0018"],
         detail={"scenario": scenario, "reason": result, "osm": osm, "wc": wc})


def prove_confidence_for(args, result):
    scenario = "axis" if args.get("reason") == "axis_line" else "plain"
    emit("CALIB.CONF", req=["REQ-0018"],
         detail={"scenario": scenario, "confidence": result})


# --- pack ---

def prove_strip_area_fields(args, result):
    props = args.get("props")
    if props is None and _vals(args):
        props = _vals(args)[0]
    props = props or {}
    is_area = props.get("geom") == "area"
    from geosite.pack import AREA_DROP
    leaked = sum(1 for k in AREA_DROP if k in (result or {}))
    unchanged = (not is_area) and result == props
    emit("STRIP.AREA", req=["REQ-0019"],
         detail={"is_area": is_area, "leaked": leaked if is_area else 0,
                 "unchanged": unchanged})


def prove_prune(args, result):
    src = args.get("value")
    if src is None and _vals(args):
        src = _vals(args)[0]
    # _prune рекурсивно вызывается и на скалярах — там нечего проверять
    if not isinstance(src, dict):
        return
    res = result if isinstance(result, dict) else {}
    emit("PRUNE", req=["REQ-0019"],
         detail={"kind": "dict",
                 "kept_keep_null": ("closure_index" in src and src.get("closure_index") is None
                                    and "closure_index" in res),
                 "dropped_plain_null": ("foo" in src and src.get("foo") is None and "foo" not in res),
                 "dropped_empty_list": ("bar" in src and src.get("bar") == [] and "bar" not in res),
                 "dropped_empty_dict": ("baz" in src and src.get("baz") == {} and "baz" not in res)})


def prove_trim_water(args, result):
    from geosite.water import is_watercourse
    kept_ids = {id(o) for o in (result or [])}
    checked = 0
    objects = args.get("objects")
    if objects is None and _vals(args):
        objects = _vals(args)[0]
    for item in (objects or []):
        nearest = item.nearest_m if item.nearest_m is not None else 1e9
        kind = item.kind
        if is_watercourse(item):
            within, violates = nearest <= 3000.0, nearest > 3000.0
        elif kind in {"dock", "sea"}:
            within, violates = nearest <= 2000.0, nearest > 2000.0
        else:
            within, violates = nearest <= 1000.0, nearest > 1000.0
        kept = id(item) in kept_ids
        emit("TRIM", req=["REQ-0021"],
             detail={"kind": kind, "nearest_m": item.nearest_m, "kept": kept,
                     "within_threshold": within, "violates_threshold": violates,
                     "has_confluences": bool(item.confluences)})
        checked += 1
    emit("TRIM.CHECKED", req=["REQ-0021"], detail={"checked": checked})


# --- солнце ---

def _place(lat):
    if lat > 50:
        return "london"
    if lat < -30:
        return "sydney"
    return "singapore"


def prove_noons(args, result):
    place = _place(args.get("lat"))
    for row in (result or []):
        emit("SUN.NOON", req=["REQ-0020"],
             detail={"place": place, "event": row.get("event"),
                     "side8": row.get("side8"), "alt": row.get("altitude_deg")})


def prove_noon_side(args, result):
    place = _place(args.get("lat"))
    emit("SUN.NOONSIDE", req=["REQ-0020"],
         detail={"place": place, "north": result.get("days_noon_north"),
                 "south": result.get("days_noon_south")})


def prove_sun_block(args, result):
    place = _place(args.get("lat"))
    text = str(result)
    forbidden = ("青龍", "白虎", "玄武", "朱雀", "dragon", "tiger", "风水", "фэншуй")
    emit("SUN.BLOCK", req=["REQ-0020"],
         detail={"place": place, "forbidden_found": any(f in text for f in forbidden)})


PROVE = {
    "geosite.terrain:mountain_sectors": prove_mountain_sectors,
    "geosite.terrain:four_spirits": prove_four_spirits,
    "geosite.terrain:dragon_vein": prove_dragon_vein,
    "geosite.terrain:gradient": prove_gradient,
    "geosite.dem:load_dem": prove_load_dem,
    "geosite.dem:read_hgt": prove_read_hgt,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.validate:apply_to_pack": prove_apply_to_pack,
    "geosite.calibrate:choose": prove_choose,
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.pack:_strip_area_fields": prove_strip_area_fields,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.sun:noons": prove_noons,
    "geosite.sun:noon_side": prove_noon_side,
    "geosite.sun:block": prove_sun_block,
}
>>>
<<<FILE test_scenario.py
"""Сценарные входы: только вызывают код, без assert."""


def test_scenario_gradient_plane():
    import numpy as np
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import terrain

    n, res = 41, 100.0
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    g = DemGrid((300 + 0.2 * yy).astype("float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    terrain.gradient(g)


def test_scenario_mountain_sectors_deterministic():
    import numpy as np
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import terrain

    n, res = 201, 100.0
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    g = DemGrid((100 + 40 * np.sin(xx / 2000) * np.cos(yy / 3000)).astype("float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    for _ in range(2):
        frame = terrain.polar_frame(g, n * res / 2, n * res / 2)
        z0 = g.point_value(n * res / 2, n * res / 2)
        terrain.mountain_sectors(g, frame, z0)


def test_scenario_four_spirits_axis():
    import numpy as np
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import terrain

    res, n = 200.0, 401
    cx = cy = n * res / 2
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    g = DemGrid((100 + 80 * np.exp(-((xx - cx - 3000) ** 2 + (yy - cy) ** 2) / (2 * 1000 ** 2))).astype("float32"),
                Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    frame = terrain.polar_frame(g, cx, cy)
    z0 = g.point_value(cx, cy)
    terrain.four_spirits(g, frame, z0, facing_deg=0.0, meso_km=8.0)
    terrain.four_spirits(g, frame, z0, facing_deg=180.0, meso_km=8.0)


def test_scenario_dragon_vein():
    import numpy as np
    from affine import Affine
    from geosite.dem import DemGrid
    from geosite import terrain

    res, n = 200.0, 401
    cx = cy = n * res / 2
    peak_x, peak_y = cx + 6000, cy + 6000
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    cone = DemGrid((100 + 150 * np.exp(-((xx - peak_x) ** 2 + (yy - peak_y) ** 2) / (2 * 3000 ** 2))).astype("float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    terrain.dragon_vein(cone, cx, cy, 100.0, max_km=30)
    flat = DemGrid(np.full((n, n), 50.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    terrain.dragon_vein(flat, 10_000, 10_000, 50.0, max_km=10)


def test_scenario_validate_matrix():
    from geosite import validate as V

    def base():
        return {
            "schema": "site_pack/1",
            "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
            "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
            "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                            "source": "model", "confidence": "low", "near_boundary": False},
            "chart_year": {"value": 2026, "source": "current_year"},
            "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                         "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                    "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
            "four_spirits": {"back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                             "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                             "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                             "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                             "left_vs_right": 1.0},
            "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                       "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                       "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                       "confluences": [], "flow_chosen": "downstream_toward_end",
                       "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
            "quality": {"dem": "test", "warnings": [], "notes": []},
            "algo": dict(V.CODE_VERSIONS),
            "attribution": [],
        }

    clean = base()
    clean["_scenario"] = "clean"
    V.validate(clean)

    multi = base()
    multi["_scenario"] = "multi"
    multi["site"]["elev_m"] = 12000.0
    multi["water"][0]["nearest_m"] = -1.0
    V.validate(multi)

    invalid = base()
    invalid["_scenario"] = "invalid"
    invalid["water"][0]["nearest_m"] = -1.0
    V.apply_to_pack(invalid, V.validate(invalid))

    clean2 = base()
    clean2["_scenario"] = "clean"
    V.apply_to_pack(clean2, V.validate(clean2))

    i07a = base()
    i07a["water"][0]["visible"] = True
    i07a["water"][0]["out_mountain"] = i07a["water"][0]["in_mountain"]
    i07a["water"][0]["length_2km_m"] = 800.0
    i07a["water"][0]["crossing_angle_deg"] = 90.0
    V.validate(i07a)

    i07b = base()
    i07b["water"][0]["visible"] = True
    i07b["water"][0]["out_mountain"] = i07b["water"][0]["in_mountain"]
    i07b["water"][0]["length_2km_m"] = 120.0
    i07b["water"][0]["crossing_angle_deg"] = 90.0
    i07b["water"][0]["same_mountain_reason"] = "короткий кусок"
    V.validate(i07b)
    V.warnings(i07b)

    tangent = base()
    tangent["water"][0]["visible"] = True
    tangent["water"][0]["out_mountain"] = tangent["water"][0]["in_mountain"]
    tangent["water"][0]["length_2km_m"] = 900.0
    tangent["water"][0]["crossing_angle_deg"] = 4.0
    tangent["water"][0]["same_mountain_reason"] = "касательная"
    V.validate(tangent)
    V.warnings(tangent)

    area = base()
    area["water"][0]["visible"] = True
    area["water"][0]["out_mountain"] = area["water"][0]["in_mountain"]
    area["water"][0]["length_2km_m"] = 900.0
    area["water"][0]["geom"] = "area"
    V.validate(area)

    far = base()
    far["water"][0]["visible"] = True
    far["water"][0]["out_mountain"] = far["water"][0]["in_mountain"]
    far["water"][0]["length_2km_m"] = 900.0
    far["water"][0]["nearest_m"] = 5000.0
    V.validate(far)

    i04 = base()
    i04["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                      "width_capped": True, "capped_sides": 2, "width_m": 4000.0}
    V.validate(i04)

    i12 = base()
    i12["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                      "width_capped": True, "capped_sides": 1, "width_m": 4850.0}
    V.validate(i12)

    i05a = base()
    i05a["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0, "site_inside": False}
    V.validate(i05a)

    i05b = base()
    i05b["water"][0]["loop"] = {"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5}
    V.validate(i05b)

    i05ok = base()
    i05ok["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7, "site_inside": True}
    V.validate(i05ok)

    i06bad = base()
    i06bad["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"}]
    V.validate(i06bad)

    i06ok = base()
    i06ok["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 900.0, "mountain": "卯"}]
    V.validate(i06ok)

    i10a = base()
    i10a["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01,
                                       "closure_confidence": "low", "width_m": 100.0}
    V.validate(i10a)

    i10b = base()
    del i10b["water"][0]["water_mouth"]["closure_confidence"]
    V.validate(i10b)

    i10c = base()
    i10c["water"][0]["flow_confidence"] = "low"
    V.validate(i10c)

    i10d = base()
    i10d["water"][0]["flow_confidence"] = "low"
    i10d["quality"]["warnings"] = ["water.flow: low — плоский профиль"]
    V.validate(i10d)

    i11 = base()
    i11["algo"]["water"] = "6.0.0"
    V.validate(i11)

    old = base()
    old["_scenario"] = "old_pack_no_climate"
    old["algo"].pop("climate", None)
    V.validate(old)

    i14a = base()
    i14a["_scenario"] = "i14_no_reason"
    i14a["sectors"][0].update({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                               "water_share_confidence": "high", "water_share_reason": None})
    V.validate(i14a)

    i14b = base()
    i14b["_scenario"] = "i14_ok"
    i14b["sectors"][0].update({"water_share": 0.49, "water_share_osm": 0.49, "water_share_wc": 0.39,
                               "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    V.validate(i14b)

    i14c = base()
    i14c["_scenario"] = "i14_high_with_reason"
    i14c["sectors"][0].update({"water_share": 0.2, "water_share_osm": 0.2, "water_share_wc": 0.2,
                               "water_share_confidence": "high", "water_share_reason": "shadow"})
    V.validate(i14c)

    i15a = base()
    i15a["_scenario"] = "i15_out_of_range"
    i15a["sectors"][0].update({"water_share": 1.4, "water_share_osm": 1.4, "water_share_wc": 1.2,
                               "water_share_confidence": "low", "water_share_reason": "tidal_flat"})
    V.validate(i15a)

    i15b = base()
    i15b["_scenario"] = "i15_sum_over"
    i15b["land_cover"] = {"water": 0.30, "water_wc": 0.20, "built": 0.70, "tree": 0.10, "open": 0.05}
    V.validate(i15b)

    i15c = base()
    i15c["_scenario"] = "i15_fine"
    i15c["land_cover"] = {"water": 0.30, "water_wc": 0.28, "built": 0.60, "tree": 0.10, "open": 0.02}
    V.validate(i15c)


def test_scenario_calibrate():
    from geosite import calibrate

    calibrate.reason_for(0.0, 0.35, linear_km=1.2)
    calibrate.confidence_for(0.0, 0.35, ring_diff=0.1, reason="axis_line")
    calibrate.reason_for(0.02, 0.09, built_share=0.8)
    calibrate.reason_for(0.02, 0.09, built_share=0.1)
    calibrate.reason_for(0.042, 0.194, built_share=0.8)
    calibrate.reason_for(0.49, 0.39, tidal=True)
    calibrate.reason_for(0.49, 0.39, tidal=False)
    calibrate.choose(0.49, 0.39, reason="tidal_flat")
    calibrate.choose(0.004, 0.12, reason="stale_osm")
    calibrate.choose(0.042, 0.194, reason="stale_osm")
    calibrate.choose(0.10, 0.20, reason="stale_osm")
    calibrate.choose(0.04, 0.06, reason="stale_osm")
    calibrate.choose(0.02, 0.09, reason="shadow")
    calibrate.choose(0.0, 0.35, reason="axis_line")


def test_scenario_pack_helpers():
    from geosite import pack as P

    area_props = {"id": "w1", "name": "Basin", "kind": "dock", "geom": "area",
                  "nearest_m": 800.0, "in_mountain": "坤", "out_mountain": "辰",
                  "tidal": None, "water_mouth": None, "confluences": []}
    line_props = {"id": "w2", "name": "R", "kind": "river", "geom": "line", "nearest_m": 100.0}
    P._strip_area_fields(area_props)
    P._strip_area_fields(line_props)

    P._prune({"closure_index": None, "tidal": None, "foo": None, "bar": [], "baz": {}})

    class Fake:
        def __init__(self, kind, nearest, confluences=()):
            self.kind = kind
            self.nearest_m = nearest
            self.confluences = list(confluences)
            self.id = kind + str(nearest)

    objs = [Fake("river", 2500.0), Fake("river", 3500.0), Fake("dock", 1800.0),
            Fake("dock", 2500.0), Fake("stream", 900.0), Fake("stream", 1500.0),
            Fake("river", 5000.0, confluences=[{"with": "x", "dist_m": 10.0}])]
    P.trim_water(objs)


def test_scenario_sun():
    from geosite import sun

    sun.noons(51.5138, -0.0984)
    sun.noons(-33.8568, 151.2153)
    sun.noon_side(51.5138, -0.0984)
    sun.noon_side(-33.8568, 151.2153)
    sun.noon_side(1.3521, 103.8198)
    sun.block(-33.8568, 151.2153)
>>>
<<<FILE bugs.json
{}
>>>
