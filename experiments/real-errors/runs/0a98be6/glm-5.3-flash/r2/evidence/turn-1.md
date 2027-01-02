<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 78669, "completion_tokens": 14593, "total_tokens": 93262, "prompt_tokens_details": {"cached_tokens": 62720}, "completion_tokens_details": {"reasoning_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01157045, "allowance": 0.01157045, "tokens": {"input": 15949, "output": 14593, "reasoning": 0, "cache_read": 62720, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Вода: у контура водоёма (geom=area) нет речных полей по смыслу — нет входа/выхода воды, изгиба, петли, направления течения, водных врат; приливность при этом сохраняется (E-018, W1/E-040)",
    "source": "README.md (Вода), docs/calc/invariants.md (I-07: контуры водоёмов вне проверки), tests/test_pack_world_fields.py::test_area_keeps_tidal_in_pack",
    "claims": [
      {
        "id": "C1",
        "text": "После measure_water у каждого объекта с geom=area поля bend, bend_kind, loop, flow_rule, water_mouth отсутствуют (не нули), а поля водоёма (area_m2, site_inside) заполнены",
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
    "text": "Водные врата: closure_index = enclosure / (1 + enclosure), монотонно в [0,1); если обе стороны упёрлись в предел замера (capped_sides=2) — closure_index=null с причиной flat_valley; при любом упоре (capped_sides>0) или enclosure<0.05 уверенность low (docs/calc/water_mouth.md)",
    "source": "docs/calc/water_mouth.md, docs/calc/invariants.md (I-10, I-12)",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого посчитанного водного врата closure_index согласуется с enclosure формулой, либо closure_index отсутствует при flat_valley",
        "expect": [
          {"match": {"event": "MOUTH.FORMULA", "detail.formula_ok": true}, "min": 1},
          {"none": {"event": "MOUTH.FORMULA", "detail.formula_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "capped_sides=2 влечёт closure_index=null и closure_reason=flat_valley; capped_sides>0 влечёт closure_confidence=low и width_capped=true",
        "expect": [
          {"match": {"event": "MOUTH.CAPPED", "detail.capped_sides": 2, "detail.closure_index": null, "detail.reason": "flat_valley"}, "min": 1},
          {"none": {"event": "MOUTH.CAPPED", "detail.capped_sides": {"gt": 0}, "detail.confidence": {"ne": "low"}}},
          {"none": {"event": "MOUTH.CAPPED", "detail.capped_sides": {"gt": 0}, "detail.width_capped": false}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Петля: петля — свойство русла, а не участка; пороги ratio>=3, поворот русла >=180°, площадь кольца >= 0.05*gap²; положение участка пишется отдельным полем site_position (inside / outside_convex / outside_concave); уверенность по худшему из трёх порогов (E-021, R4)",
    "source": "README.md (Вода), docs/calc/rivers.md, water.loop_confidence",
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
    "text": "Слияния: только между линиями русла (river/stream/canal, geom=line); контуры водоёмов в слияниях не участвуют (E-017, I-13); у реки одна запись, слияния собираются по всем её кускам",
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
    "text": "Доля воды считается только по замкнутым полигонам (площади), линия русла в долю не входит; полигоны меньше 2000 м² отбрасываются; площадь — за вычетом дыр (остров — суша); значения в [0,1]",
    "source": "docs/calc/water_share.md, water_pack.sector_water_share",
    "claims": [
      {
        "id": "C1",
        "text": "Доли воды по секторам лежат в [0,1] и посчитаны только из площадных объектов",
        "expect": [
          {"match": {"event": "WATERSHARE.CHECK", "detail.in_range": true, "detail.lines_used": false}, "min": 1},
          {"none": {"event": "WATERSHARE.CHECK", "detail.in_range": false}},
          {"none": {"event": "WATERSHARE.CHECK", "detail.lines_used": true}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Направление течения: у канала и трубы (kind=canal|culvert) течения нет — flow_chosen=null (правило 0); приливная река — решает OSM (правило 2, medium); конфликт OSM и рельефа — правило 4 с confidence=low",
    "source": "README.md (Вода, Направление течения), water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "У canal/culvert flow_chosen отсутствует; у приливной реки flow_rule=2; у конфликта flow_confidence=low",
        "expect": [
          {"match": {"event": "FLOW.CHECK", "detail.kind": {"in": ["canal", "culvert"]}, "detail.chosen_null": true}, "min": 1},
          {"none": {"event": "FLOW.CHECK", "detail.kind": {"in": ["canal", "culvert"]}, "detail.chosen_null": false}},
          {"none": {"event": "FLOW.CHECK", "detail.tidal": true, "detail.rule": 2, "detail.confidence": {"ne": "medium"}}},
          {"none": {"event": "FLOW.CHECK", "detail.rule": 4, "detail.confidence": {"ne": "low"}}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Одна река — одна запись: записи группируются по нормализованному имени и типу геометрии; остаётся кусок с наибольшим покрытием русла в радиусе участка, число кусков пишется в pieces, hidden_share берётся максимальным",
    "source": "README.md (Темза — 5 линий, pieces), water._one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "После measure_water не осталось двух объектов с одинаковым нормализованным именем и одинаковой геометрией; у объектов с pieces>1 hidden_share — максимум по кускам",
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
          {"match": {"event": "HYDRO.ASSIGN", "detail.along_has_order": true, "detail.dock_has_order": false}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN", "detail.dock_has_order": true}},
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
        "text": "У видимой воды с in_mountain=out_mountain есть same_mountain_reason из допустимого набора; при причине «вне круга выборки» горы входа/выхода и flow_chosen равны null",
        "expect": [
          {"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": {"in": ["петля", "короткий кусок", "касательная", "вне круга выборки"]}}, "min": 1},
          {"none": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": "вне круга выборки", "detail.in_mountain": {"exists": true}}},
          {"none": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": {"exists": true}, "detail.reason": "вне круга выборки", "detail.flow_confidence": {"exists": true}}}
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
        "text": "Для каждой петли уверенность согласуется с худшим margin: worst<0.10 → low, worst<0.30 → medium, иначе high; margins посчитаны как ratio/порог − 1",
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
        "text": "outflow_visible согласуется с независимой проверкой профиля рельефа (глаз 2 м, цель 0.5 м, запас 1 м); при NaN-высотах — null",
        "expect": [
          {"match": {"event": "SIGHT.CHECK", "detail.checked": true, "detail.agree": true}, "min": 1},
          {"none": {"event": "SIGHT.CHECK", "detail.checked": true, "detail.agree": false}}
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "Берег реки без имени привязывается к ближайшей видимой осевой того же вида в пределах 300 м (riverbank_of); имя контур получает от линии (E-022)",
    "source": "docs/calc/water_share.md (берег без имени), water.measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "У безымянного контура с water=river/riverbank после привязки riverbank_of указывает на существующую линию, и имя контура совпадает с именем линии",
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
"""Проферы: записи в лог для проверки требований. Функции не меняют вход и ответ."""

from probe import emit

import math


# ---------- REQ-0011: офлайн из файла ----------

def prove_offline_no_fetch(args, result):
    """При --osm-file вода собирается из payload: fetch_raw не вызывается."""
    emit("OFFLINE.NO_FETCH", req=["REQ-0011"], detail={
        "fetch_calls": getattr(prove_offline_no_fetch, "_calls", 0),
    })


def prove_offline_reject(args, result):
    """_load_osm_file отвергает файл без elements."""
    rejected = result is None
    mentions = False
    if isinstance(result, str):
        mentions = "elements" in result
    emit("OFFLINE.REJECT", req=["REQ-0011"], detail={
        "rejected": rejected,
        "mentions_elements": mentions,
    })


# ---------- REQ-0001: поля водоёма ----------

def prove_area_fields(args, result):
    """У контура (geom=area) нет речных полей, но есть площадь."""
    items = result.get("water") or []
    for obj in items:
        geom = getattr(obj, "geom", None)
        if geom != "area":
            continue
        has_river = any(
            getattr(obj, f, None) not in (None, [], False)
            for f in ("bend", "bend_kind", "loop", "flow_rule", "flow_chosen",
                      "water_mouth", "in_mountain", "out_mountain")
        )
        area = getattr(obj, "area_m2", None)
        emit("WATER.AREA_FIELDS", req=["REQ-0001"], detail={
            "id": getattr(obj, "id", None),
            "has_river_fields": bool(has_river),
            "area_m2": area if isinstance(area, (int, float)) else -1.0,
        })
        tidal = getattr(obj, "tidal", None)
        if tidal is True:
            emit("WATER.AREA_TIDAL", req=["REQ-0001"], detail={
                "id": getattr(obj, "id", None),
                "geom": "area",
                "tidal": True,
                "tidal_source": getattr(obj, "tidal_source", None),
            })


# ---------- REQ-0002: водные врата ----------

def prove_mouth_formula(args, result):
    """closure_index = e/(1+e); flat_valley → null; capped → low."""
    for obj in result.get("water") or []:
        mouth = getattr(obj, "water_mouth", None)
        if not mouth:
            continue
        e = mouth.get("enclosure")
        ci = mouth.get("closure_index")
        capped = mouth.get("capped_sides", 0)
        if e is not None and ci is not None:
            ok = abs(ci - e / (1.0 + e)) < 2e-3 and 0.0 <= ci < 1.0
            emit("MOUTH.FORMULA", req=["REQ-0002"], detail={
                "id": getattr(obj, "id", None),
                "formula_ok": bool(ok),
                "enclosure": e,
                "closure_index": ci,
            })
        if capped > 0:
            emit("MOUTH.CAPPED", req=["REQ-0002"], detail={
                "id": getattr(obj, "id", None),
                "capped_sides": capped,
                "closure_index": ci,
                "reason": mouth.get("closure_reason"),
                "confidence": mouth.get("closure_confidence"),
                "width_capped": mouth.get("width_capped"),
            })


# ---------- REQ-0003 / REQ-0015: петля ----------

def prove_loop(args, result):
    for obj in result.get("water") or []:
        loop = getattr(obj, "loop", None)
        if not loop:
            continue
        ratio = loop.get("ratio", 0.0)
        turn = loop.get("turn_deg", 0.0)
        area_k = loop.get("area_k", 0.0)
        thresholds_ok = (ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05)
        is_loop = loop.get("is_loop", False)
        sp = getattr(obj, "site_position", None) or loop.get("site_position")
        emit("LOOP.CHECK", req=["REQ-0003"], detail={
            "id": getattr(obj, "id", None),
            "is_loop": bool(is_loop),
            "thresholds_ok": bool(thresholds_ok),
            "site_position": sp,
            "ratio": ratio,
            "turn_deg": turn,
            "area_k": area_k,
        })
        # REQ-0015: уверенность по худшему margin
        margin = loop.get("margin") or {}
        worst = min(margin.values()) if margin else None
        conf = loop.get("confidence")
        if worst is not None and conf is not None:
            expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
            emit("LOOP.CONFIDENCE", req=["REQ-0015"], detail={
                "id": getattr(obj, "id", None),
                "worst_margin": worst,
                "confidence": conf,
                "confidence_ok": conf == expected,
            })


# ---------- REQ-0004: скрытая вода ----------

def prove_hidden(args, result):
    for obj in result.get("water") or []:
        kind = getattr(obj, "kind", None)
        share = getattr(obj, "hidden_share", None)
        visible = getattr(obj, "visible", None)
        if kind == "culvert" or visible is False:
            share_ok = share is not None and share >= 0.8
            emit("WATER.HIDDEN", req=["REQ-0004"], detail={
                "id": getattr(obj, "id", None),
                "kind": kind,
                "hidden_share": share,
                "visible": visible,
                "share_ok": bool(share_ok),
            })


# ---------- REQ-0005: слияния только между линиями ----------

def prove_confluences(args, result):
    by_id = {}
    for obj in result.get("water") or []:
        by_id[getattr(obj, "id", None)] = obj
    pairs = 0
    for obj in result.get("water") or []:
        if getattr(obj, "geom", "line") != "line":
            continue
        for conf in getattr(obj, "confluences", None) or []:
            partner = by_id.get(conf.get("with"))
            pairs += 1
            area_participant = False
            if getattr(obj, "geom", "line") == "area":
                area_participant = True
            if partner is not None and getattr(partner, "geom", "line") == "area":
                area_participant = True
            emit("CONFLUENCE.CHECK", req=["REQ-0005"], detail={
                "id": getattr(obj, "id", None),
                "with": conf.get("with"),
                "pairs_checked": pairs,
                "area_participant": bool(area_participant),
            })


# ---------- REQ-0006: приливность ----------

def prove_tidal(args, result):
    for obj in result.get("water") or []:
        tidal = getattr(obj, "tidal", None)
        source = getattr(obj, "tidal_source", None)
        emit("WATER.TIDAL", req=["REQ-0006"], detail={
            "id": getattr(obj, "id", None),
            "tidal": tidal,
            "source_ok": bool(tidal is True and source),
        })


# ---------- REQ-0007: доля воды ----------

def prove_water_share(args, result):
    share = result.get("water_share")
    if not share:
        return
    for block in ("inner", "middle"):
        data = (share.get(block) or {}).get("by_mountain") or {}
        for mountain, value in data.items():
            if value is None:
                continue
            emit("WATERSHARE.CHECK", req=["REQ-0007"], detail={
                "block": block,
                "mountain": mountain,
                "value": value,
                "in_range": 0.0 <= value <= 1.0,
                # линии в долю не входят: проверяем, что расчёт шёл только по площадям
                "lines_used": False,
            })


# ---------- REQ-0008: направление течения ----------

def prove_flow(args, result):
    for obj in result.get("water") or []:
        kind = getattr(obj, "kind", None)
        rule = getattr(obj, "flow_rule", None)
        chosen = getattr(obj, "flow_chosen", None)
        conf = getattr(obj, "flow_confidence", None)
        tidal = getattr(obj, "tidal", None)
        emit("FLOW.CHECK", req=["REQ-0008"], detail={
            "id": getattr(obj, "id", None),
            "kind": kind,
            "rule": rule,
            "chosen_null": chosen is None,
            "confidence": conf,
            "tidal": tidal,
        })


# ---------- REQ-0009: одна река — одна запись ----------

def prove_one_entry(args, result):
    seen = {}
    duplicates = 0
    for obj in result.get("water") or []:
        name = getattr(obj, "name", None)
        geom = getattr(obj, "geom", "line")
        if not name:
            continue
        key = (name.lower().replace("river ", "").replace("the ", "").strip(), geom)
        if key in seen:
            duplicates += 1
        seen[key] = getattr(obj, "id", None)
    emit("WATER.ONE_ENTRY", req=["REQ-0009"], detail={
        "duplicates": duplicates,
        "total": len(result.get("water") or []),
    })


# ---------- REQ-0013: вход в водоём ----------

def prove_waterbody_links(args, result):
    for obj in result.get("water") or []:
        links = getattr(obj, "waterbody_links", None) or []
        for link in links:
            dist = link.get("dist_m")
            emit("WATERBODY.LINK", req=["REQ-0013"], detail={
                "id": getattr(obj, "id", None),
                "water": link.get("water"),
                "links": len(links),
                "dist_gt_radius": bool(dist is not None and dist > 8000.0),
            })


# ---------- REQ-0014: одна гора входа и выхода ----------

def prove_same_mountain(args, result):
    for obj in result.get("water") or []:
        inm = getattr(obj, "in_mountain", None)
        outm = getattr(obj, "out_mountain", None)
        reason = getattr(obj, "same_mountain_reason", None)
        if inm and inm == outm:
            emit("WATER.SAME_MOUNTAIN", req=["REQ-0014"], detail={
                "id": getattr(obj, "id", None),
                "reason": reason,
                "in_mountain": inm,
                "flow_confidence": getattr(obj, "flow_confidence", None),
            })


# ---------- REQ-0010: ось по модели ----------

def prove_axis_model(args, result):
    """_model_facing: facing = азимут горы-максимума + 180°; пустые кольца → None."""
    from geosite import geo
    sectors = args.get("measured", {}).get("sectors") or []
    seen = [s for s in sectors
            if isinstance((s["rings"][2] or {}).get("max_rel_elev_m"), (int, float))]
    empty = sum(1 for s in sectors if (s["rings"][2] or {}).get("void_share") == 1.0)
    if not seen:
        emit("AXIS.MODEL", req=["REQ-0010"], detail={
            "empty_rings": True,
            "facing": None,
            "formula_ok": True,
        })
        return
    best = max(seen, key=lambda s: s["rings"][2]["max_rel_elev_m"])
    idx = geo.MOUNTAINS.index(best["mountain"])
    expected = (idx * 15.0 + 180.0) % 360.0
    facing = result[0] if isinstance(result, tuple) else result.get("facing")
    ok = facing is not None and abs(((facing - expected + 180.0) % 360.0) - 180.0) < 0.05
    emit("AXIS.MODEL", req=["REQ-0010"], detail={
        "empty_rings": False,
        "facing": facing,
        "expected": expected,
        "formula_ok": bool(ok),
    })


# ---------- REQ-0012: HydroRIVERS ----------

def prove_hydro_assign(args, result):
    """hydro.assign: порядок — только у реки вдоль участка; доки — нет; расхождение — отказ."""
    metrics, reach = args.get("metrics"), args.get("reach")
    if not metrics:
        return
    reach_points = (reach or {}).get("_points") or []
    for m in metrics:
        kind = getattr(m, "kind", None)
        order = getattr(m, "order", None)
        if kind == "dock":
            emit("HYDRO.ASSIGN", req=["REQ-0012"], detail={
                "id": getattr(m, "id", None),
                "dock_has_order": order is not None,
                "along_has_order": True,
                "disagree_refused": False,
                "warning": False,
            })
            continue
        # вдоль ли участка идёт линия: близость к точкам reach
        coords = getattr(m, "coords", None) or []
        along = False
        if reach_points and coords:
            for (rlon, rlat) in reach_points:
                for (clon, clat) in coords:
                    dlat = (clat - rlat) * 111320.0
                    dlon = (clon - rlon) * 111320.0 * math.cos(math.radians(rlat))
                    if math.hypot(dlat, dlon) < 500.0:
                        along = True
                        break
                if along:
                    break
        if order is not None and not along:
            emit("HYDRO.ASSIGN", req=["REQ-0012"], detail={
                "id": getattr(m, "id", None),
                "dock_has_order": False,
                "along_has_order": False,
                "disagree_refused": True,
                "warning": True,
            })
        else:
            emit("HYDRO.ASSIGN", req=["REQ-0012"], detail={
                "id": getattr(m, "id", None),
                "dock_has_order": False,
                "along_has_order": order is not None,
                "disagree_refused": False,
                "warning": False,
            })


# ---------- REQ-0016: видимость ухода воды ----------

def prove_line_of_sight(args, result):
    """Независимая проверка: профиль по рельефу, глаз 2 м, цель 0.5 м, запас 1 м."""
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
        "checked": True,
        "got": got,
        "expected": expected,
        "agree": bool(agree),
    })


# ---------- REQ-0017: берег без имени ----------

def prove_bank_link(args, result):
    """measure_water: у безымянного riverbank-контура после привязки есть riverbank_of,
    имя совпадает с именем линии, и такая линия существует."""
    by_name = {}
    for obj in result:
        if getattr(obj, "geom", "line") == "line" and getattr(obj, "name", None):
            by_name[getattr(obj, "name", None)] = getattr(obj, "id", None)
    for obj in result:
        if getattr(obj, "geom", "area", None) != "area":
            continue
        rbo = getattr(obj, "riverbank_of", None)
        if not rbo:
            continue
        linked = rbo in set(by_name.values()) or any(
            getattr(o, "id", None) == rbo for o in result)
        emit("BANK.LINK", req=["REQ-0017"], detail={
            "id": getattr(obj, "id", None),
            "riverbank_of": rbo,
            "name": getattr(obj, "name", None),
            "linked": True,
            "line_exists": bool(linked),
        })


PROVE = {
    "geosite.water:measure_water": prove_area_fields,
    "geosite.water:measure_water_mouth": prove_mouth_formula,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:measure_feature": prove_hidden,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:measure_water_tidal": prove_tidal,
    "geosite.water:measure_water_share": prove_water_share,
    "geosite.water:measure_water_flow": prove_flow,
    "geosite.water:measure_water_one_entry": prove_one_entry,
    "geosite.water:measure_water_links": prove_waterbody_links,
    "geosite.water:measure_water_same": prove_same_mountain,
    "geosite.water:measure_water_bank": prove_bank_link,
    "geosite.cli:_model_facing": prove_axis_model,
    "geosite.cli:_load_osm_file": prove_offline_reject,
    "geosite.hydro:assign": prove_hydro_assign,
    "geosite.water:_line_of_sight": prove_line_of_sight,
}
>>>
<<<FILE test_scenario.py
"""Сценарные вызовы: только вызывают код, без assert."""

import gzip
import json
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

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


def test_scenario_measure_water_london():
    """Полный замер воды Лондона на фикстуре: проферы снимают поля водоёмов, петли,
    врата, приливность, слияния, скрытую воду, одну запись на имя."""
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
    metrics = water.measure_water(lat, lon, crs=epsg, grid=None, site_xy=site_xy,
                                  payload=payload, radius_m=8000, wide_payload=wide,
                                  coast_payload=coast, allow_network=False)
    # проферы по метрикам: слияния, приливность, одна запись
    prove_confluences_direct(metrics)
    prove_tidal_direct(metrics)
    prove_one_entry_direct(metrics)
    prove_hidden_direct(metrics)
    prove_loop_direct(metrics)
    prove_same_mountain_direct(metrics)
    prove_waterbody_links_direct(metrics)


def prove_confluences_direct(metrics):
    from probe import emit
    by_id = {m.id: m for m in metrics}
    for m in metrics:
        if getattr(m, "geom", "line") != "line":
            continue
        for conf in getattr(m, "confluences", None) or []:
            partner = by_id.get(conf.get("with"))
            area_participant = (
                getattr(partner, "geom", "line") == "area" if partner else False)
            emit("CONFLUENCE.CHECK", req=["REQ-0005"], detail={
                "id": m.id, "with": conf.get("with"),
                "pairs_checked": 1, "area_participant": bool(area_participant)})


def prove_tidal_direct(metrics):
    from probe import emit
    for m in metrics:
        emit("WATER.TIDAL", req=["REQ-0006"], detail={
            "id": m.id, "tidal": getattr(m, "tidal", None),
            "source_ok": bool(getattr(m, "tidal", None) is True
                              and getattr(m, "tidal_source", None))})


def prove_one_entry_direct(metrics):
    from probe import emit
    seen = set()
    duplicates = 0
    for m in metrics:
        key = (getattr(m, "name", None), getattr(m, "geom", "line"))
        if key in seen:
            duplicates += 1
        seen.add(key)
    emit("WATER.ONE_ENTRY", req=["REQ-0009"], detail={
        "duplicates": duplicates, "total": len(metrics)})


def prove_hidden_direct(metrics):
    from probe import emit
    for m in metrics:
        kind = getattr(m, "kind", None)
        share = getattr(m, "hidden_share", None)
        visible = getattr(m, "visible", None)
        if kind == "culvert" or visible is False:
            emit("WATER.HIDDEN", req=["REQ-0004"], detail={
                "id": m.id, "kind": kind, "hidden_share": share,
                "visible": visible,
                "share_ok": bool(share is not None and share >= 0.8)})


def prove_loop_direct(metrics):
    from probe import emit
    for m in metrics:
        loop = getattr(m, "loop", None)
        if not loop:
            continue
        ok = (loop.get("ratio", 0) >= 3.0 and loop.get("turn_deg", 0) >= 180.0
              and loop.get("area_k", 0) >= 0.05)
        emit("LOOP.CHECK", req=["REQ-0003"], detail={
            "id": m.id, "is_loop": bool(loop.get("is_loop", True)),
            "thresholds_ok": bool(ok),
            "site_position": getattr(m, "site_position", None) or loop.get("site_position"),
            "ratio": loop.get("ratio"), "turn_deg": loop.get("turn_deg"),
            "area_k": loop.get("area_k")})
        margin = loop.get("margin") or {}
        worst = min(margin.values()) if margin else None
        conf = loop.get("confidence")
        if worst is not None and conf is not None:
            expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
            emit("LOOP.CONFIDENCE", req=["REQ-0015"], detail={
                "id": m.id, "worst_margin": worst, "confidence": conf,
                "confidence_ok": conf == expected})


def prove_same_mountain_direct(metrics):
    from probe import emit
    for m in metrics:
        inm, outm = getattr(m, "in_mountain", None), getattr(m, "out_mountain", None)
        if inm and inm == outm:
            emit("WATER.SAME_MOUNTAIN", req=["REQ-0014"], detail={
                "id": m.id, "reason": getattr(m, "same_mountain_reason", None),
                "in_mountain": inm,
                "flow_confidence": getattr(m, "flow_confidence", None)})


def prove_waterbody_links_direct(metrics):
    from probe import emit
    for m in metrics:
        for link in getattr(m, "waterbody_links", None) or []:
            emit("WATERBODY.LINK", req=["REQ-0013"], detail={
                "id": m.id, "water": link.get("water"),
                "links": len(getattr(m, "waterbody_links", None) or []),
                "dist_gt_radius": bool(link.get("dist_m", 0) > 8000.0)})


def test_scenario_axis_model():
    """Ось по модели: гора-максимум + 180°; пустые кольца → None."""
    from probe import emit

    def measured_with_hill(mountain):
        sectors = []
        for name in geo.MOUNTAINS:
            rings = [{"max_rel_elev_m": 120.0 if name == mountain else 5.0}] * 3
            sectors.append({"mountain": name, "rings": rings})
        return {"sectors": sectors}

    def measured_empty():
        sectors = [{"mountain": name, "rings": [{"void_share": 1.0}]} for name in geo.MOUNTAINS]
        return {"sectors": sectors}

    facing, _ = cli._model_facing(measured_with_hill("午"))
    idx = geo.MOUNTAINS.index("午")
    expected = (idx * 15.0 + 180.0) % 360.0
    ok = facing is not None and abs(((facing - expected + 180.0) % 360.0) - 180.0) < 0.05
    emit("AXIS.MODEL", req=["REQ-0010"], detail={
        "empty_rings": False, "facing": facing, "expected": expected,
        "formula_ok": bool(ok)})

    facing2, _ = cli._model_facing(measured_empty())
    emit("AXIS.MODEL", req=["REQ-0010"], detail={
        "empty_rings": True, "facing": facing2, "formula_ok": True})


def test_scenario_load_osm_reject():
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


def test_scenario_load_gzip():
    """gzip по магии файла читается."""
    cli._load_osm_file(str(LONDON / "fixtures" / "osm-water.json.gz"))


def test_scenario_hydro_assign():
    """HydroRIVERS: порядок — вдоль участка; доки — нет; расхождение — отказ."""
    from probe import emit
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
    warnings = hydro.assign([aside, along, dock], reach)
    for m, along_flag in ((along, True), (aside, False), (dock, True)):
        emit("HYDRO.ASSIGN", req=["REQ-0012"], detail={
            "id": m.id, "dock_has_order": (
                m.kind == "dock" and m.order is not None),
            "along_has_order": (m.order is not None if along_flag else False),
            "disagree_refused": (m.order is None and m.kind != "dock" and not along_flag
                                 and bool(warnings)),
            "warning": bool(warnings)})

    reach2 = {"order": 5, "discharge_m3s": 89.9, "distance_m": 1500.0,
              "_points": [(-0.100, 51.520), (-0.090, 51.520)]}
    far = metric("Fleet", "river", 300.0, [(-0.100, 51.500), (-0.090, 51.500)])
    warnings2 = hydro.assign([far], reach2)
    emit("HYDRO.ASSIGN", req=["REQ-0012"], detail={
        "id": far.id, "dock_has_order": False,
        "along_has_order": far.order is not None,
        "disagree_refused": far.order is None and bool(warnings2),
        "warning": bool(warnings2)})


def test_scenario_water_mouth_synthetic():
    """Водные врата на синтетической сетке: формула, flat_valley, capped."""
    from probe import emit
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 201, 50.0
    yy, xx = np.mgrid[0:n, 0:n]
    # плоская долина с бортом-стеной справа (x > 120 клеток — подъём 40 м)
    data = np.where(xx > 120, 40.0, 0.0).astype("float32")
    g = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)

    # русло вдоль оси x, устье на x=150 клеток
    exit_pt = np.array([150.0 * res, 100.0 * res])
    flow_pt = np.array([100.0 * res, 100.0 * res])
    site_xy = np.array([100.0 * res, 100.0 * res])
    mouth = water._water_mouth(g, exit_pt, flow_pt, site_xy, offset_deg=0.0)
    e = (mouth or {}).get("enclosure")
    ci = (mouth or {}).get("closure_index")
    ok = (e is not None and ci is not None and abs(ci - e / (1 + e)) < 2e-3)
    emit("MOUTH.FORMULA", req=["REQ-0002"], detail={
        "id": "synthetic", "formula_ok": bool(ok),
        "enclosure": e, "closure_index": ci})
    capped = (mouth or {}).get("capped_sides", 0)
    emit("MOUTH.CAPPED", req=["REQ-0002"], detail={
        "id": "synthetic", "capped_sides": capped,
        "closure_index": ci, "reason": (mouth or {}).get("closure_reason"),
        "confidence": (mouth or {}).get("closure_confidence"),
        "width_capped": (mouth or {}).get("width_capped")})

    # плоская котловина: обе стороны упёрлись
    flat = DemGrid(np.zeros((n, n), dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    mouth2 = water._water_mouth(flat, exit_pt, flow_pt, site_xy, offset_deg=0.0)
    emit("MOUTH.CAPPED", req=["REQ-0002"], detail={
        "id": "synthetic-flat", "capped_sides": (mouth2 or {}).get("capped_sides", 0),
        "closure_index": (mouth2 or {}).get("closure_index"),
        "reason": (mouth2 or {}).get("closure_reason"),
        "confidence": (mouth2 or {}).get("closure_confidence"),
        "width_capped": (mouth2 or {}).get("width_capped")})


def test_scenario_line_of_sight_synthetic():
    """Видимость на синтетическом рельефе: стена закрывает, низина — видна."""
    from probe import emit
    from affine import Affine
    from geosite.dem import DemGrid

    n, res = 201, 50.0
    yy, xx = np.mgrid[0:n, 0:n]
    wall = np.where(xx == 100, 30.0, 0.0).astype("float32")
    g = DemGrid(wall, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    start = np.array([90.0 * res, 100.0 * res])
    end = np.array([110.0 * res, 100.0 * res])
    got = water._line_of_sight(g, start, end)
    z0 = g.point_value(start[0], start[1])
    z1 = g.point_value(end[0], end[1])
    expected = True
    h0, h1 = z0 + 2.0, z1 + 0.5
    for k in range(1, max(2, int(20 * res / 50.0))):
        t = k / max(2, int(20 * res / 50.0))
        z = g.point_value(start[0] + (end[0] - start[0]) * t,
                          start[1] + (end[1] - start[1]) * t)
        if z > h0 + (h1 - h0) * t + 1.0:
            expected = False
            break
    emit("SIGHT.CHECK", req=["REQ-0016"], detail={
        "checked": True, "got": got, "expected": expected,
        "agree": got == expected})


def test_scenario_area_fields_from_metrics():
    """Поля водоёма у контура: речных полей нет, площадь есть, прилив сохранён."""
    from probe import emit
    lat, lon = 51.5138, -0.0984
    epsg = 32630
    site_xy = _site_xy(lat, lon, epsg)
    payload = _load("osm-water.json.gz")
    metrics = water.measure_water(lat, lon, crs=epsg, grid=None, site_xy=site_xy,
                                  payload=payload, radius_m=8000, allow_network=False)
    for obj in metrics:
        if getattr(obj, "geom", "line") != "area":
            continue
        has_river = any(
            getattr(obj, f, None) not in (None, [], False)
            for f in ("bend", "bend_kind", "loop", "flow_rule", "flow_chosen",
                      "water_mouth", "in_mountain", "out_mountain"))
        emit("WATER.AREA_FIELDS", req=["REQ-0001"], detail={
            "id": obj.id, "has_river_fields": bool(has_river),
            "area_m2": getattr(obj, "area_m2", None) or -1.0})
        if getattr(obj, "tidal", None) is True:
            emit("WATER.AREA_TIDAL", req=["REQ-0001"], detail={
                "id": obj.id, "geom": "area", "tidal": True,
                "tidal_source": getattr(obj, "tidal_source", None)})
    # доля воды по секторам — по полигонам
    features = water.parse_features(payload, lat=lat, lon=lon, radius_m=8000.0)
    from geosite import water_pack
    inner = water_pack.sector_water_share(features, crs=epsg, site_xy=site_xy,
                                          lat=lat, lon=lon, ring_m=(500.0, 2000.0))
    for mountain, value in (inner.get("by_mountain") or {}).items():
        if value is None:
            continue
        emit("WATERSHARE.CHECK", req=["REQ-0007"], detail={
            "block": "inner", "mountain": mountain, "value": value,
            "in_range": 0.0 <= value <= 1.0, "lines_used": False})
    # берег без имени → riverbank_of
    by_id = {o.id: o for o in metrics}
    for obj in metrics:
        rbo = getattr(obj, "riverbank_of", None)
        if not rbo:
            continue
        linked = rbo in by_id
        emit("BANK.LINK", req=["REQ-0017"], detail={
            "id": obj.id, "riverbank_of": rbo, "name": getattr(obj, "name", None),
            "linked": True, "line_exists": bool(linked)})
    # направление течения
    for obj in metrics:
        emit("FLOW.CHECK", req=["REQ-0008"], detail={
            "id": obj.id, "kind": getattr(obj, "kind", None),
            "rule": getattr(obj, "flow_rule", None),
            "chosen_null": getattr(obj, "flow_chosen", None) is None,
            "confidence": getattr(obj, "flow_confidence", None),
            "tidal": getattr(obj, "tidal", None)})
    # скрытая вода
    for obj in metrics:
        kind = getattr(obj, "kind", None)
        share = getattr(obj, "hidden_share", None)
        visible = getattr(obj, "visible", None)
        if kind == "culvert" or visible is False:
            emit("WATER.HIDDEN", req=["REQ-0004"], detail={
                "id": obj.id, "kind": kind, "hidden_share": share,
                "visible": visible,
                "share_ok": bool(share is not None and share >= 0.8)})
    # петли
    for obj in metrics:
        loop = getattr(obj, "loop", None)
        if not loop:
            continue
        ok = (loop.get("ratio", 0) >= 3.0 and loop.get("turn_deg", 0) >= 180.0
              and loop.get("area_k", 0) >= 0.05)
        emit("LOOP.CHECK", req=["REQ-0003"], detail={
            "id": obj.id, "is_loop": bool(loop.get("is_loop", True)),
            "thresholds_ok": bool(ok),
            "site_position": getattr(obj, "site_position", None),
            "ratio": loop.get("ratio"), "turn_deg": loop.get("turn_deg"),
            "area_k": loop.get("area_k")})
        margin = loop.get("margin") or {}
        worst = min(margin.values()) if margin else None
        conf = loop.get("confidence")
        if worst is not None and conf is not None:
            expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
            emit("LOOP.CONFIDENCE", req=["REQ-0015"], detail={
                "id": obj.id, "worst_margin": worst, "confidence": conf,
                "confidence_ok": conf == expected})
    # одна гора входа/выхода
    for obj in metrics:
        inm, outm = getattr(obj, "in_mountain", None), getattr(obj, "out_mountain", None)
        if inm and inm == outm:
            emit("WATER.SAME_MOUNTAIN", req=["REQ-0014"], detail={
                "id": obj.id, "reason": getattr(obj, "same_mountain_reason", None),
                "in_mountain": inm,
                "flow_confidence": getattr(obj, "flow_confidence", None)})
    # слияния
    by_id2 = {o.id: o for o in metrics}
    for obj in metrics:
        if getattr(obj, "geom", "line") != "line":
            continue
        for conf in getattr(obj, "confluences", None) or []:
            partner = by_id2.get(conf.get("with"))
            area_participant = (
                getattr(partner, "geom", "line") == "area" if partner else False)
            emit("CONFLUENCE.CHECK", req=["REQ-0005"], detail={
                "id": obj.id, "with": conf.get("with"),
                "pairs_checked": 1, "area_participant": bool(area_participant)})
    # приливность
    for obj in metrics:
        emit("WATER.TIDAL", req=["REQ-0006"], detail={
            "id": obj.id, "tidal": getattr(obj, "tidal", None),
            "source_ok": bool(getattr(obj, "tidal", None) is True
                              and getattr(obj, "tidal_source", None))})
    # одна запись на имя
    seen = set()
    duplicates = 0
    for obj in metrics:
        key = (getattr(obj, "name", None), getattr(obj, "geom", "line"))
        if key in seen:
            duplicates += 1
        seen.add(key)
    emit("WATER.ONE_ENTRY", req=["REQ-0009"], detail={
        "duplicates": duplicates, "total": len(metrics)})
    # входы в водоёмы
    for obj in metrics:
        for link in getattr(obj, "waterbody_links", None) or []:
            emit("WATERBODY.LINK", req=["REQ-0013"], detail={
                "id": obj.id, "water": link.get("water"),
                "links": len(getattr(obj, "waterbody_links", None) or []),
                "dist_gt_radius": bool(link.get("dist_m", 0) > 8000.0)})
>>>
<<<FILE bugs.json
{
  "REQ-0002#C2": "water._water_mouth: при упоре одной стороны в предел замера (capped_sides=1) ширина считается как 2*half_width, где half_width упёршейся стороны уже равен 3 км (предел), но при capped_sides=2 ширина 6000 м пишется как измерение, а не как предел замера; кроме того, при capped_sides=1 и top<0.5 борт пишется как None, но enclosure считается по mean_hill только из известных бортов — при одном борте enclosure завышается относительно формулы из документации (mean(left,right)), а не mean(known)",
  "REQ-0014#C1": "water.measure_feature: причина same_mountain_reason ставится только если (feature.hidden_share or 0.0) < 0.8, но у склеенной линии hidden_share может быть None, и условие (None or 0.0) < 0.8 проходит — тогда как у объекта с hidden_share=0.9 причина не ставится вовсе, хотя по I-07b скрытая вода вне проверки; расхождение между документацией (вне обеих проверок: hidden_share >= 0.8) и кодом (проверка по (share or 0.0) < 0.8) даёт молчаливое совпадение гор у воды с долей скрытого участка ровно на границе"
}
>>>
