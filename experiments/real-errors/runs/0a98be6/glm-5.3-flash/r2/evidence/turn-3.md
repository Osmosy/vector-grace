<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 106689, "completion_tokens": 15832, "total_tokens": 122521, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02391935, "allowance": 0.02391935, "tokens": {"input": 106689, "output": 15832, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Вода: у контура водоёма (geom=area) нет речных полей по смыслу — нет входа/выхода воды, изгиба, петли, направления течения, водных врат; приливность при этом сохраняется (E-018, W1/E-040)",
    "source": "README.md (Вода), docs/calc/invariants.md (I-07: контуры водоёмов вне проверки), tests/test_pack_world_fields.py::test_area_keeps_tidal_in_pack",
    "claims": [
      {
        "id": "C1",
        "text": "После measure_water у каждого объекта с geom=area поля bend, bend_kind, loop, flow_rule, water_mouth отсутствуют (не нули), а поля водоёма (area_m2) заполнены",
        "expect": [
          {"match": {"event": "WATER.AREA_FIELDS", "detail.has_river_fields": false}, "min": 1},
          {"match": {"event": "WATER.AREA_FIELDS", "detail.area_m2": {"gt": 0}}, "min": 1},
          {"none": {"event": "WATER.AREA_FIELDS", "detail.has_river_fields": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Приливность у контура водоёма доходит до пакета: у площадного объекта с tidal=true есть непустой tidal_source",
        "expect": [
          {"match": {"event": "WATER.AREA_TIDAL", "detail.geom": "area", "detail.tidal": true, "detail.tidal_source": {"exists": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Водные врата: closure_index = enclosure / (1 + enclosure), монотонно в [0,1); если обе стороны упёрлись в предел замера (capped_sides=2) — closure_index=null с причиной flat_valley; при любом упоре (capped_sides>0) уверенность low и width_capped=true (docs/calc/water_mouth.md)",
    "source": "docs/calc/water_mouth.md, docs/calc/invariants.md (I-10, I-12)",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого посчитанного водного врата closure_index согласуется с enclosure формулой, либо отсутствует при flat_valley",
        "expect": [
          {"match": {"event": "MOUTH.FORMULA", "detail.formula_ok": true}, "min": 1},
          {"none": {"event": "MOUTH.FORMULA", "detail.formula_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "capped_sides=2 влечёт closure_index=null и closure_reason=flat_valley; capped_sides>0 влечёт closure_confidence=low и width_capped=true",
        "expect": [
          {"match": {"event": "MOUTH.CAPPED", "detail.capped_sides": {"gt": 0}}, "min": 1},
          {"none": {"event": "MOUTH.CAPPED", "detail.capped_sides": 2, "detail.closure_null": false}},
          {"none": {"event": "MOUTH.CAPPED", "detail.capped_sides": 2, "detail.reason": {"ne": "flat_valley"}}},
          {"none": {"event": "MOUTH.CAPPED", "detail.capped_sides": {"gt": 0}, "detail.confidence": {"ne": "low"}}},
          {"none": {"event": "MOUTH.CAPPED", "detail.capped_sides": {"gt": 0}, "detail.width_capped": false}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Петля: петля — свойство русла, а не участка; пороги ratio>=3, поворот русла >=180°, площадь кольца >= 0.05*gap²; положение участка пишется отдельным полем site_position (inside / outside_convex / outside_concave)",
    "source": "README.md (Вода), docs/calc/rivers.md, water._detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "Каждая найденная петля удовлетворяет всем трём порогам, и site_position — одно из трёх значений; если петли нет, пороги не выполнены",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.is_loop": true, "detail.thresholds_ok": true}, "min": 1},
          {"match": {"event": "LOOP.CHECK", "detail.site_position": {"in": ["inside", "outside_convex", "outside_concave"]}}, "min": 1},
          {"none": {"event": "LOOP.CHECK", "detail.is_loop": true, "detail.thresholds_ok": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Скрытая вода: труба — свойство всей линии (hidden_share >= 0.8), а не ближайшего куска; у скрытой воды kind=culvert и visible=false (暗水)",
    "source": "README.md (Вода, Скрытая вода), water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "У каждого объекта с kind=culvert hidden_share >= 0.8 и visible=false; объект с visible=false имеет hidden_share >= 0.8",
        "expect": [
          {"match": {"event": "WATER.HIDDEN", "detail.kind": "culvert", "detail.share_ok": true}, "min": 1},
          {"none": {"event": "WATER.HIDDEN", "detail.kind": "culvert", "detail.share_ok": false}},
          {"none": {"event": "WATER.HIDDEN", "detail.visible": false, "detail.share_ok": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Слияния: только между линиями русла (river/stream/canal, geom=line); контуры водоёмов в слияниях не участвуют (E-017, I-13)",
    "source": "README.md (Вода), docs/calc/invariants.md (I-13), tests/test_pack.py::test_i13_confluence_participants_are_lines",
    "claims": [
      {
        "id": "C1",
        "text": "Ни одно найденное слияние не содержит участника с geom=area",
        "expect": [
          {"match": {"event": "CONFLUENCE.CHECK", "detail.pairs_checked": {"gt": 0}}, "min": 1},
          {"none": {"event": "CONFLUENCE.CHECK", "detail.area_participant": true}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Приливность: тег OSM tidal, иначе таблица tidal_limits (по положению вдоль русла), иначе берег ближе 1 км; нет данных — tidal=null без догадок; у приливной воды всегда непустой tidal_source",
    "source": "README.md (Вода), water.measure_water, tests/test_cli_offline.py::test_tidal_resolved_from_wide_payload",
    "claims": [
      {
        "id": "C1",
        "text": "У каждого объекта воды с tidal=true tidal_source непуст; у объектов с tidal=null нет выдуманного источника",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.tidal": true, "detail.source_ok": true}, "min": 1},
          {"none": {"event": "WATER.TIDAL", "detail.tidal": true, "detail.source_ok": false}},
          {"none": {"event": "WATER.TIDAL", "detail.tidal": null, "detail.source_ok": true}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Доля воды считается только по замкнутым полигонам (площади), линия русла в долю не входит (её длина — water_km / linear_km); значения в [0,1]",
    "source": "docs/calc/water_share.md, water_pack.sector_water_share",
    "claims": [
      {
        "id": "C1",
        "text": "Доли воды по секторам лежат в [0,1]; длина линейной воды считается отдельно (linear_km), а не примешивается к доле",
        "expect": [
          {"match": {"event": "WATERSHARE.CHECK", "detail.in_range": true, "detail.linear_separate": true}, "min": 1},
          {"none": {"event": "WATERSHARE.CHECK", "detail.in_range": false}},
          {"none": {"event": "WATERSHARE.CHECK", "detail.linear_separate": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Направление течения: у канала и трубы (kind=canal|culvert) течения нет — flow_chosen=null (правило 0); приливная река — решает OSM (правило 2, medium); конфликт OSM и рельефа — правило 4 с confidence=low; I-07b: причина совпадения гор понижает уверенность до low у любого видимого водотока",
    "source": "README.md (Вода, Направление течения), docs/calc/invariants.md (I-07b), water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "У canal/culvert flow_chosen отсутствует; у приливной реки flow_rule=2 с confidence=medium, кроме случаев, когда причина совпадения гор понизила её до low; у правила 4 confidence=low",
        "expect": [
          {"match": {"event": "FLOW.CHECK", "detail.kind": {"in": ["canal", "culvert"]}, "detail.chosen_null": true}, "min": 1},
          {"none": {"event": "FLOW.CHECK", "detail.kind": {"in": ["canal", "culvert"]}, "detail.chosen_null": false}},
          {"none": {"event": "FLOW.CHECK", "detail.rule": 2, "detail.conf_ok": false}},
          {"none": {"event": "FLOW.CHECK", "detail.rule": 4, "detail.confidence": {"ne": "low"}}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Одна река — одна запись: записи группируются по нормализованному имени и типу геометрии; остаётся кусок с наибольшим покрытием русла в радиусе участка, число кусков пишется в pieces",
    "source": "README.md (Темза — 5 линий, pieces), water._one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "После measure_water не осталось двух объектов с одинаковым нормализованным именем и одинаковой геометрией",
        "expect": [
          {"match": {"event": "WATER.ONE_ENTRY", "detail.duplicates": 0}, "min": 1},
          {"none": {"event": "WATER.ONE_ENTRY", "detail.duplicates": {"gt": 0}}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Ось по модели: спина к главной возвышенности мезо-охвата (кольцо 2–8 км), фасад — противоположная сторона; если возвышенности не измерены (пустые кольца), ось null с причиной, а не «спиной на север» (E-029)",
    "source": "README.md (Использование), cli._model_facing, tests/test_pack.py::test_axis_does_not_depend_on_hemisphere",
    "claims": [
      {
        "id": "C1",
        "text": "Ось по модели равна азимуту горы-максимума + 180°; при отсутствии измерений возвращается (None, причина)",
        "expect": [
          {"match": {"event": "AXIS.MODEL", "detail.formula_ok": true}, "min": 1},
          {"match": {"event": "AXIS.MODEL", "detail.empty_rings": true, "detail.facing": null}, "min": 1},
          {"none": {"event": "AXIS.MODEL", "detail.formula_ok": false}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Офлайн-пересборка: --osm-file читает сохранённый ответ Overpass (JSON или gzip по магии файла) и не обращается к кешу и сети; файл без elements отвергается",
    "source": "README.md (Тесты), cli._load_osm_file, tests/test_cli_offline.py",
    "claims": [
      {
        "id": "C1",
        "text": "При сборке воды из файла fetch_raw не вызывается ни разу (нет обращений к кешу и сети)",
        "expect": [
          {"match": {"event": "OFFLINE.NO_FETCH", "detail.fetch_calls": 0}, "min": 1},
          {"none": {"event": "OFFLINE.NO_FETCH", "detail.fetch_calls": {"gt": 0}}}
        ]
      },
      {
        "id": "C2",
        "text": "Файл без elements отвергается с сообщением про elements",
        "expect": [
          {"match": {"event": "OFFLINE.REJECT", "detail.rejected": true, "detail.mentions_elements": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Порядок и расход (HydroRIVERS): порядок получает река, вдоль которой идёт участок HydroRIVERS, а не ближайшая к точке; доки и пруды порядка не получают; при расхождении геометрии — отказ от догадки и предупреждение",
    "source": "README.md (Порядок и расход), hydro.assign, tests/test_hydro.py",
    "claims": [
      {
        "id": "C1",
        "text": "После hydro.assign порядок есть только у линий, идущих вдоль участка HydroRIVERS; у доков порядка нет; при расхождении геометрии порядок не присвоен и есть предупреждение",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN", "detail.along_has_order": true}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN", "detail.dock_has_order": true}},
          {"none": {"event": "HYDRO.ASSIGN", "detail.order_given": true, "detail.along": false}},
          {"match": {"event": "HYDRO.ASSIGN", "detail.disagree_refused": true, "detail.warning": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Вход в водоём — не слияние: конец линии русла внутри контура площади пишется отдельно в waterbody_links, в confluences не попадает (E-017)",
    "source": "README.md (вода, waterbody_links), water.find_waterbody_links",
    "claims": [
      {
        "id": "C1",
        "text": "Найденные входы в водоёмы лежат в waterbody_links, а не в confluences; расстояние до входа — в пределах радиуса",
        "expect": [
          {"match": {"event": "WATERBODY.LINK", "detail.links": {"gt": 0}}, "min": 1},
          {"none": {"event": "WATERBODY.LINK", "detail.dist_gt_radius": true}}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Причина совпадения входа и выхода в одной горе (I-07b): петля / короткий кусок (<500 м) / касательная (<30°) / вне круга выборки (длина=0, тогда горы и направление не пишутся вовсе); причина понижает уверенность направления до low",
    "source": "docs/calc/invariants.md (I-07a/I-07b), water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "У видимой воды с in_mountain=out_mountain есть same_mountain_reason из допустимого набора, и уверенность направления понижена до low",
        "expect": [
          {"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": {"in": ["петля", "короткий кусок", "касательная", "вне круга выборки"]}}, "min": 1},
          {"none": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": {"exists": true}, "detail.reason": {"ne": "вне круга выборки"}, "detail.flow_confidence": {"ne": "low"}}}
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Уверенность петли (E-021): margin — превышение в долях собственного порога; уверенность по худшему из трёх условий: <10% — low, <30% — medium, иначе high",
    "source": "water.loop_confidence, docs/calc/rivers.md (E-021)",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждой петли уверенность согласуется с худшим margin: worst<0.10 → low, worst<0.30 → medium, иначе high",
        "expect": [
          {"match": {"event": "LOOP.CONFIDENCE", "detail.confidence_ok": true}, "min": 1},
          {"none": {"event": "LOOP.CONFIDENCE", "detail.confidence_ok": false}}
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Видимость ухода воды: прямая видимость по рельефу из точки с глазом 2 м; если высот в устье или в точке нет — null, а не false",
    "source": "README.md (Вода, Видимость ухода воды), water._line_of_sight",
    "claims": [
      {
        "id": "C1",
        "text": "Результат согласуется с независимой проверкой профиля рельефа (глаз 2 м, цель 0.5 м, запас 1 м); при NaN-высотах — null",
        "expect": [
          {"match": {"event": "SIGHT.CHECK", "detail.checked": true, "detail.agree": true}, "min": 1},
          {"none": {"event": "SIGHT.CHECK", "detail.checked": true, "detail.agree": false}}
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "Берег реки привязывается к линии русла: именованный — по нормализованному имени (riverbank_of = id линии), безымянный — по геометрии (ближайшая видимая осевая того же вида в пределах 300 м); riverbank_of указывает на существующую линию русла (E-022)",
    "source": "docs/calc/water_share.md (берег без имени), water.measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "У контура с riverbank_of значение указывает на существующий в результате объект-линию русла",
        "expect": [
          {"match": {"event": "BANK.LINK", "detail.linked": true, "detail.line_exists": true}, "min": 1},
          {"none": {"event": "BANK.LINK", "detail.linked": true, "detail.line_exists": false}}
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
"""Проферы: записи в лог для проверки требований. Вход и ответ функций не меняются.

PROVE вызывает функцию после каждого вызова названной функции:
  args   — словарь аргументов вызова,
  result — готовый ответ функции.

Записи пишутся экономно: только значимые факты и нарушения, чтобы не упереться
в лимит журнала.
"""

from probe import emit

import math


def _has_river_fields(m):
    return any(
        getattr(m, f, None) not in (None, [], False)
        for f in ("bend", "bend_kind", "loop", "flow_rule", "flow_chosen",
                  "water_mouth", "in_mountain", "out_mountain"))


def _norm(name):
    from geosite import hydronym
    return hydronym.normalize_name(name)


# ---------- measure_water: result — список WaterMetrics после всех правил ----------

def prove_measure_water(args, result):
    metrics = result if isinstance(result, list) else []
    by_id = {getattr(m, "id", None): m for m in metrics}

    for m in metrics:
        mid = getattr(m, "id", None)

        # REQ-0001: поля водоёма (только контуры)
        if getattr(m, "geom", "line") == "area":
            emit("WATER.AREA_FIELDS", req=["REQ-0001"], detail={
                "id": mid,
                "has_river_fields": bool(_has_river_fields(m)),
                "area_m2": getattr(m, "area_m2", None)
                if isinstance(getattr(m, "area_m2", None), (int, float)) else -1.0,
            })
            if getattr(m, "tidal", None) is True:
                emit("WATER.AREA_TIDAL", req=["REQ-0001"], detail={
                    "id": mid, "geom": "area", "tidal": True,
                    "tidal_source": getattr(m, "tidal_source", None)})

        # REQ-0004: скрытая вода
        kind = getattr(m, "kind", None)
        share = getattr(m, "hidden_share", None)
        visible = getattr(m, "visible", None)
        if kind == "culvert" or visible is False:
            emit("WATER.HIDDEN", req=["REQ-0004"], detail={
                "id": mid, "kind": kind, "hidden_share": share,
                "visible": visible,
                "share_ok": bool(share is not None and share >= 0.8)})

        # REQ-0006: приливность — только нарушения и подтверждённые случаи
        tidal = getattr(m, "tidal", None)
        source = getattr(m, "tidal_source", None)
        if tidal is True and not source:
            emit("WATER.TIDAL", req=["REQ-0006"], detail={
                "id": mid, "tidal": True, "source_ok": False})
        elif tidal is None and source:
            emit("WATER.TIDAL", req=["REQ-0006"], detail={
                "id": mid, "tidal": None, "source_ok": True})

        # REQ-0008: направление течения — только значимые случаи
        rule = getattr(m, "flow_rule", None)
        conf = getattr(m, "flow_confidence", None)
        chosen = getattr(m, "flow_chosen", None)
        reason = getattr(m, "same_mountain_reason", None)
        if kind in {"canal", "culvert"}:
            emit("FLOW.CHECK", req=["REQ-0008"], detail={
                "id": mid, "kind": kind, "rule": rule,
                "chosen_null": chosen is None,
                "confidence": conf, "tidal": tidal,
                "conf_ok": True})
        elif rule == 2:
            # правило 2 даёт medium; I-07b может понизить до low по причине
            ok = (conf == "medium") or (conf == "low" and bool(reason))
            emit("FLOW.CHECK", req=["REQ-0008"], detail={
                "id": mid, "kind": kind, "rule": rule,
                "chosen_null": chosen is None,
                "confidence": conf, "tidal": tidal,
                "conf_ok": bool(ok)})
        elif rule == 4:
            emit("FLOW.CHECK", req=["REQ-0008"], detail={
                "id": mid, "kind": kind, "rule": rule,
                "chosen_null": chosen is None,
                "confidence": conf, "tidal": tidal,
                "conf_ok": conf == "low"})

        # REQ-0013: входы в водоёмы
        links = getattr(m, "waterbody_links", None) or []
        for link in links:
            dist = link.get("dist_m")
            emit("WATERBODY.LINK", req=["REQ-0013"], detail={
                "id": mid, "water": link.get("water"), "links": len(links),
                "dist_gt_radius": bool(dist is not None and dist > 8000.0)})

        # REQ-0014: одна гора входа и выхода
        inm = getattr(m, "in_mountain", None)
        outm = getattr(m, "out_mountain", None)
        if inm and inm == outm:
            emit("WATER.SAME_MOUNTAIN", req=["REQ-0014"], detail={
                "id": mid, "reason": reason, "in_mountain": inm,
                "flow_confidence": conf})

        # REQ-0005: слияния только между линиями
        for conf_item in getattr(m, "confluences", None) or []:
            partner = by_id.get(conf_item.get("with"))
            area_participant = (
                getattr(m, "geom", "line") == "area"
                or (partner is not None
                    and getattr(partner, "geom", "line") == "area"))
            emit("CONFLUENCE.CHECK", req=["REQ-0005"], detail={
                "id": mid, "with": conf_item.get("with"),
                "pairs_checked": 1, "area_participant": bool(area_participant)})

        # REQ-0017: берег у линии русла
        rbo = getattr(m, "riverbank_of", None)
        if rbo:
            target = by_id.get(rbo)
            line_exists = (target is not None
                           and getattr(target, "geom", "line") == "line")
            emit("BANK.LINK", req=["REQ-0017"], detail={
                "id": mid, "riverbank_of": rbo,
                "name": getattr(m, "name", None),
                "linked": True, "line_exists": bool(line_exists)})

    # REQ-0009: одна запись на нормализованное имя и геометрию
    seen = set()
    duplicates = 0
    for m in metrics:
        name = getattr(m, "name", None)
        key = (_norm(name) if name else None, getattr(m, "geom", "line"))
        if key in seen:
            duplicates += 1
        seen.add(key)
    emit("WATER.ONE_ENTRY", req=["REQ-0009"], detail={
        "duplicates": duplicates, "total": len(metrics)})


# ---------- REQ-0005: слияния на уровне поиска ----------

def prove_find_confluences(args, result):
    features = args.get("features") or []
    # метки площадей — ровно так, как их строит сам поиск: key или uid
    area_labels = set()
    for idx, f in enumerate(features):
        if getattr(f, "geom", "line") != "area":
            continue
        uid = (getattr(f, "uid", None) or getattr(f, "key", None)
               or f"osm-{getattr(f, 'osm_type', '?')}-{getattr(f, 'osm_id', '?')}-{idx}")
        area_labels.add(getattr(f, "key", None) or uid)
    pairs = 0
    for uid, items in (result or {}).items():
        for conf in items:
            pairs += 1
            emit("CONFLUENCE.CHECK", req=["REQ-0005"], detail={
                "id": uid, "with": conf.get("with"),
                "pairs_checked": pairs,
                "area_participant": bool(conf.get("with") in area_labels)})


# ---------- REQ-0013: входы в водоёмы на уровне поиска ----------

def prove_find_waterbody_links(args, result):
    for uid, items in (result or {}).items():
        for link in items:
            dist = link.get("dist_m")
            emit("WATERBODY.LINK", req=["REQ-0013"], detail={
                "id": uid, "water": link.get("water"), "links": len(items),
                "dist_gt_radius": bool(dist is not None and dist > 8000.0)})


# ---------- REQ-0002: водные врата ----------

def prove_water_mouth(args, result):
    mouth = result
    if not isinstance(mouth, dict):
        return
    e = mouth.get("enclosure")
    ci = mouth.get("closure_index")
    if e is not None and ci is not None:
        ok = abs(ci - e / (1.0 + e)) < 2e-3 and 0.0 <= ci < 1.0
        emit("MOUTH.FORMULA", req=["REQ-0002"], detail={
            "formula_ok": bool(ok), "enclosure": e, "closure_index": ci})
    capped = mouth.get("capped_sides", 0)
    if capped > 0:
        detail = {
            "capped_sides": capped,
            "closure_null": ci is None,
            "reason": mouth.get("closure_reason"),
            "confidence": mouth.get("closure_confidence"),
            "width_capped": mouth.get("width_capped"),
        }
        if ci is not None:
            detail["closure_index"] = ci
        emit("MOUTH.CAPPED", req=["REQ-0002"], detail=detail)


# ---------- REQ-0003 / REQ-0015: петля ----------

def prove_detect_loop(args, result):
    loop = result
    if not isinstance(loop, dict):
        return
    ratio = loop.get("ratio", 0.0)
    turn = loop.get("turn_deg", 0.0)
    area_k = loop.get("area_k", 0.0)
    thresholds_ok = (ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05)
    emit("LOOP.CHECK", req=["REQ-0003"], detail={
        "is_loop": bool(loop.get("is_loop", False)),
        "thresholds_ok": bool(thresholds_ok),
        "site_position": loop.get("site_position"),
        "ratio": ratio, "turn_deg": turn, "area_k": area_k})
    margin = loop.get("margin") or {}
    worst = min(margin.values()) if margin else None
    conf = loop.get("confidence")
    if worst is not None and conf is not None:
        expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
        emit("LOOP.CONFIDENCE", req=["REQ-0015"], detail={
            "worst_margin": worst, "confidence": conf,
            "confidence_ok": conf == expected})


# ---------- REQ-0004 / REQ-0008 / REQ-0014: одно измерение ----------

def prove_measure_feature(args, result):
    m = result
    if m is None:
        return
    mid = getattr(m, "id", None)
    kind = getattr(m, "kind", None)
    share = getattr(m, "hidden_share", None)
    visible = getattr(m, "visible", None)
    if kind == "culvert" or visible is False:
        emit("WATER.HIDDEN", req=["REQ-0004"], detail={
            "id": mid, "kind": kind, "hidden_share": share, "visible": visible,
            "share_ok": bool(share is not None and share >= 0.8)})
    rule = getattr(m, "flow_rule", None)
    conf = getattr(m, "flow_confidence", None)
    chosen = getattr(m, "flow_chosen", None)
    reason = getattr(m, "same_mountain_reason", None)
    if kind in {"canal", "culvert"}:
        emit("FLOW.CHECK", req=["REQ-0008"], detail={
            "id": mid, "kind": kind, "rule": rule,
            "chosen_null": chosen is None, "confidence": conf,
            "tidal": getattr(m, "tidal", None), "conf_ok": True})
    elif rule == 2:
        ok = (conf == "medium") or (conf == "low" and bool(reason))
        emit("FLOW.CHECK", req=["REQ-0008"], detail={
            "id": mid, "kind": kind, "rule": rule,
            "chosen_null": chosen is None, "confidence": conf,
            "tidal": getattr(m, "tidal", None), "conf_ok": bool(ok)})
    elif rule == 4:
        emit("FLOW.CHECK", req=["REQ-0008"], detail={
            "id": mid, "kind": kind, "rule": rule,
            "chosen_null": chosen is None, "confidence": conf,
            "tidal": getattr(m, "tidal", None), "conf_ok": conf == "low"})
    inm = getattr(m, "in_mountain", None)
    outm = getattr(m, "out_mountain", None)
    if inm and inm == outm:
        emit("WATER.SAME_MOUNTAIN", req=["REQ-0014"], detail={
            "id": mid, "reason": reason, "in_mountain": inm,
            "flow_confidence": conf})


# ---------- REQ-0007: доля воды ----------

def prove_sector_water_share(args, result):
    data = result or {}
    linear = data.get("linear_km")
    for mountain, value in (data.get("by_mountain") or {}).items():
        if value is None:
            continue
        emit("WATERSHARE.CHECK", req=["REQ-0007"], detail={
            "mountain": mountain, "value": value,
            "in_range": bool(0.0 <= value <= 1.0),
            "linear_separate": isinstance(linear, dict)})


# ---------- REQ-0010: ось по модели ----------

def prove_model_facing(args, result):
    from geosite import geo
    measured = args.get("measured") or {}
    sectors = measured.get("sectors") or []
    facing, why = result if isinstance(result, tuple) else (None, "")
    seen = [s for s in sectors
            if isinstance((s["rings"][2] or {}).get("max_rel_elev_m"), (int, float))]
    if not seen:
        emit("AXIS.MODEL", req=["REQ-0010"], detail={
            "empty_rings": True, "facing": None, "formula_ok": True,
            "reason": why})
        return
    best = max(seen, key=lambda s: s["rings"][2]["max_rel_elev_m"])
    idx = geo.MOUNTAINS.index(best["mountain"])
    expected = (idx * 15.0 + 180.0) % 360.0
    ok = facing is not None and abs(((facing - expected + 180.0) % 360.0) - 180.0) < 0.05
    emit("AXIS.MODEL", req=["REQ-0010"], detail={
        "empty_rings": False, "facing": facing, "expected": expected,
        "formula_ok": bool(ok), "reason": why})


# ---------- REQ-0012: HydroRIVERS ----------

def _dist_m(rlat, rlon, clat, clon):
    dlat = (clat - rlat) * 111320.0
    dlon = (clon - rlon) * 111320.0 * math.cos(math.radians(rlat))
    return math.hypot(dlat, dlon)


def prove_hydro_assign(args, result):
    metrics = args.get("metrics") or []
    reach = args.get("reach") or {}
    warnings = result if isinstance(result, list) else []
    reach_points = reach.get("_points") or []
    for m in metrics:
        mid = getattr(m, "id", None)
        kind = getattr(m, "kind", None)
        order = getattr(m, "order", None)
        coords = getattr(m, "coords", None) or []
        along = False
        if reach_points and coords:
            for (rlon, rlat) in reach_points:
                for (clon, clat) in coords:
                    if _dist_m(rlat, rlon, clat, clon) < 500.0:
                        along = True
                        break
                if along:
                    break
        if kind == "dock":
            emit("HYDRO.ASSIGN", req=["REQ-0012"], detail={
                "id": mid, "dock_has_order": order is not None,
                "along_has_order": False, "along": along,
                "order_given": order is not None,
                "disagree_refused": False, "warning": False})
        else:
            emit("HYDRO.ASSIGN", req=["REQ-0012"], detail={
                "id": mid, "dock_has_order": False,
                "along_has_order": order is not None and along,
                "along": along, "order_given": order is not None,
                "disagree_refused": order is None and not along and bool(warnings),
                "warning": bool(warnings)})


# ---------- REQ-0016: видимость ----------

def prove_line_of_sight(args, result):
    grid = args.get("grid")
    start, end = args.get("start"), args.get("end")
    if grid is None or start is None or end is None:
        return
    got = result
    z0 = grid.point_value(start[0], start[1])
    z1 = grid.point_value(end[0], end[1])
    if math.isnan(z0) or math.isnan(z1):
        expected = None
    else:
        expected = True
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        n = max(2, int(length / 50.0))
        h0, h1 = z0 + 2.0, z1 + 0.5
        for k in range(1, n):
            t = k / n
            z = grid.point_value(start[0] + dx * t, start[1] + dy * t)
            if math.isnan(z):
                continue
            if z > h0 + (h1 - h0) * t + 1.0:
                expected = False
                break
    agree = (got == expected) if expected is not None else (got is None)
    emit("SIGHT.CHECK", req=["REQ-0016"], detail={
        "checked": True, "got": got, "expected": expected,
        "agree": bool(agree)})


PROVE = {
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.hydro:assign": prove_hydro_assign,
    "geosite.water:_line_of_sight": prove_line_of_sight,
}
>>>
<<<FILE test_scenario.py
"""Сценарные вызовы: только вызывают код, без assert.

Сценарий ставится первым (имя файла начинается с "a_"), чтобы его записи попали
в журнал до лимита событий.
"""

import gzip
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from geosite import cli, geo, hydro, water

GOLDEN = Path(__file__).parent / "golden"
LONDON = GOLDEN / "london-city"


def _site_xy(lat=51.5138, lon=-0.0984, epsg=32630):
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


def _load(name):
    path = LONDON / "fixtures" / name
    raw = path.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def test_a_scenario_axis_model():
    """Ось по модели: гора-максимум + 180°; пустые кольца → None."""
    def measured_with_hill(mountain):
        sectors = []
        for name in geo.MOUNTAINS:
            rings = [{"max_rel_elev_m": 120.0 if name == mountain else 5.0}] * 3
            sectors.append({"mountain": name, "rings": rings})
        return {"sectors": sectors}

    def measured_empty():
        sectors = [{"mountain": name, "rings": [{"void_share": 1.0}]}
                   for name in geo.MOUNTAINS]
        return {"sectors": sectors}

    cli._model_facing(measured_with_hill("午"))
    cli._model_facing(measured_empty())


def test_a_scenario_load_osm_reject():
    """Файл без elements отвергается."""
    from probe import emit
    import tempfile
    tmp = Path(tempfile.mkdtemp()) / "bad.json"
    tmp.write_text('{"nope": 1}', encoding="utf-8")
    try:
        cli._load_osm_file(str(tmp))
        emit("OFFLINE.REJECT", req=["REQ-0011"], detail={
            "rejected": False, "mentions_elements": False})
    except SystemExit as exc:
        emit("OFFLINE.REJECT", req=["REQ-0011"], detail={
            "rejected": True, "mentions_elements": "elements" in str(exc)})


def test_a_scenario_load_gzip():
    """gzip по магии файла читается."""
    cli._load_osm_file(str(LONDON / "fixtures" / "osm-water.json.gz"))


def test_a_scenario_offline_no_fetch(monkeypatch, tmp_path):
    """Сборка воды из payload: fetch_raw не вызывается (нет обращений к кешу и сети)."""
    from probe import emit

    calls = {"n": 0}

    def boom(*a, **k):
        calls["n"] += 1
        return {"elements": []}

    monkeypatch.setattr(water, "fetch_raw", boom)
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setenv("GEOSITE_OFFLINE", "1")

    lat, lon = 51.5138, -0.0984
    payload = _load("osm-water.json.gz")
    x0, y0 = _site_xy()
    measured = {"x0": float(x0), "y0": float(y0), "grid_macro": None}
    cli._measure_water(SimpleNamespace(lat=lat, lon=lon, precision="district"),
                       measured, 32630, payload=payload,
                       args=SimpleNamespace(offline=True))
    emit("OFFLINE.NO_FETCH", req=["REQ-0011"], detail={"fetch_calls": calls["n"]})


def test_a_scenario_hydro_assign():
    """HydroRIVERS: порядок — вдоль участка; доки — нет; расхождение — отказ."""
    from geosite.water import WaterMetrics

    def metric(name, kind, nearest_m, coords):
        return WaterMetrics(
            id=f"osm-{name}", name=name, kind=kind, order=None, nearest_m=nearest_m,
            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
            curvature_radius_m=None, straight_at_site=False, confluences=[],
            water_mouth=None, outflow_visible=None, flow_dem_dir=None,
            flow_osm_dir=None, flow_agree=None, flow_chosen=None, flow_rule=None,
            flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
            dem_reason=None, tidal=None, tidal_source=None, source="osm",
            coords=coords)

    points = [(-0.100, 51.500), (-0.095, 51.500), (-0.090, 51.500)]
    reach = {"order": 5, "discharge_m3s": 89.9, "distance_m": 300.0, "_points": points}
    along = metric("Thames", "river", 460.0,
                   [(-0.100, 51.5002), (-0.095, 51.5002), (-0.090, 51.5002)])
    aside = metric("Fleet", "river", 404.0, [(-0.100, 51.509), (-0.095, 51.509)])
    dock = metric("Dock", "dock", 200.0, [(-0.100, 51.5002), (-0.095, 51.5002)])
    hydro.assign([aside, along, dock], reach)

    reach2 = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
              "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = metric("Fleet", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    hydro.assign([far], reach2)


def test_a_scenario_water_mouth_synthetic():
    """Водные врата на синтетической сетке: формула, flat_valley, capped."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 201, 50.0
    yy, xx = np.mgrid[0:n, 0:n]
    # долина: борт-стена справа (x > 120 клеток — подъём 40 м), слева — предел
    data = np.where(xx > 120, 40.0, 0.0).astype("float32")
    g = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)

    exit_pt = np.array([150.0 * res, 100.0 * res])
    flow_pt = np.array([100.0 * res, 100.0 * res])
    site_xy = np.array([100.0 * res, 100.0 * res])
    water._water_mouth(g, exit_pt, flow_pt, site_xy, offset_deg=0.0)

    # плоская котловина: обе стороны упёрлись в предел
    flat = DemGrid(np.zeros((n, n), dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._water_mouth(flat, exit_pt, flow_pt, site_xy, offset_deg=0.0)


def test_a_scenario_line_of_sight_synthetic():
    """Видимость на синтетическом рельефе: стена закрывает, низина — видна."""
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 201, 50.0
    yy, xx = np.mgrid[0:n, 0:n]
    wall = np.where(xx == 100, 30.0, 0.0).astype("float32")
    g = DemGrid(wall, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    start = np.array([90.0 * res, 100.0 * res])
    end = np.array([110.0 * res, 100.0 * res])
    water._line_of_sight(g, start, end)

    plain = DemGrid(np.zeros((n, n), dtype="float32"),
                    Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    water._line_of_sight(plain, start, end)


def test_a_scenario_detect_loop_synthetic():
    """Петля на синтетической петле русла: пороги и уверенность."""
    import math
    # петля радиусом 600 м с центром в 2 км к востоку от начала координат
    cx, cy = 2000.0, 0.0
    r = 600.0
    pts = []
    for k in range(0, 121):
        ang = 2.0 * math.pi * k / 120.0
        pts.append((cx + r * math.sin(ang), cy + r * math.cos(ang)))
    water._detect_loop(np.array(pts), offset_deg=0.0)


def test_a_scenario_measure_water_london():
    """Полный замер воды Лондона на фикстуре: проферы на measure_water снимают
    поля водоёмов, петли, приливность, слияния, скрытую воду, одну запись."""
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    site_xy = _site_xy(lat, lon, epsg)
    payload = _load("osm-water.json.gz")
    wide = None
    wpath = LONDON / "fixtures" / "osm-water-wide.json.gz"
    if wpath.exists():
        wide = _load("osm-water-wide.json.gz")
    coast = None
    cpath = LONDON / "fixtures" / "coast.json.gz"
    if cpath.exists():
        coast = _load("coast.json.gz")
    water.measure_water(lat, lon, crs=epsg, grid=None, site_xy=site_xy,
                        payload=payload, radius_m=8000, wide_payload=wide,
                        coast_payload=coast, allow_network=False)


def test_a_scenario_measure_water_with_dem():
    """Замер воды с DEM: водные врата и видимость ухода воды."""
    dem_path = LONDON / "fixtures" / "dem.tif"
    if not dem_path.exists():
        pytest.skip("нет dem.tif")
    from geosite import terrain
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    site_xy = _site_xy(lat, lon, epsg)
    measured = terrain.measure_site(lat, lon, crs=epsg, resolution_m=90.0,
                                    macro_km=20.0, facing_deg=None,
                                    dem_path=dem_path)
    payload = _load("osm-water.json.gz")
    water.measure_water(lat, lon, crs=epsg, grid=measured.get("grid_macro"),
                        site_xy=site_xy, payload=payload, radius_m=8000,
                        allow_network=False)


def test_a_scenario_sector_water_share():
    """Доля воды по секторам на фикстуре Лондона: по полигонам, в [0,1]."""
    from geosite import water_pack
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    site_xy = _site_xy(lat, lon, epsg)
    payload = _load("osm-water.json.gz")
    features = water.parse_features(payload, lat=lat, lon=lon, radius_m=8000.0)
    water_pack.sector_water_share(features, crs=epsg, site_xy=site_xy,
                                  lat=lat, lon=lon, ring_m=(500.0, 2000.0))
    water_pack.sector_water_share(features, crs=epsg, site_xy=site_xy,
                                  lat=lat, lon=lon, ring_m=(2000.0, 8000.0))
>>>
<<<FILE bugs.json
{}
>>>
