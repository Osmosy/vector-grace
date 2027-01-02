<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 81348, "completion_tokens": 17098, "total_tokens": 98446, "prompt_tokens_details": {"cached_tokens": 67072}, "completion_tokens_details": {"reasoning_tokens": 3037}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01260142, "allowance": 0.00756085, "tokens": {"input": 14276, "output": 17098, "reasoning": 3037, "cache_read": 67072, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Река в OSM склеивается по нормализованному имени в связные линии: куски с разрывом до порога соединяются, далёкие остаются отдельными, анонимные не склеиваются; у каждого куска уникальный uid; доля скрытой воды лежит в 0..1; kind берётся по старшему типу среди исходных кусков.",
    "source": "README.md, раздел «Вода»; src/geosite/water.py: merge_by_name, is_hidden; tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Вызов merge_by_name завершается и не выдаёт дубли uid, долю скрытой воды вне 0..1 или тип, которого не было у исходных кусков.",
        "expect": [
          {"match": {"event": "MERGE.DONE"}, "min": 1},
          {"none": {"event": "MERGE.DONE", "detail.duplicate_uid": true}},
          {"none": {"event": "MERGE.DONE", "detail.invalid_hidden_share": true}},
          {"none": {"event": "MERGE.DONE", "detail.kind_not_from_input": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Скрытой считается вода с culvert/covered/underground; обычный waterway=river без этих признаков не скрыт.",
        "expect": [
          {"match": {"event": "HIDDEN.CASE"}, "min": 1},
          {"none": {"event": "HIDDEN.CASE", "detail.mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Петля русла определяется только при одновременном выполнении ratio = along/gap ≥ 3, поворота ≥ 180° и площади кольца ≥ 0.05·gap²; положение участка относительно петли хранится отдельно и принимает только inside / outside_convex / outside_concave.",
    "source": "README.md, раздел «Вода» (строка «Петля или изгиб»); src/geosite/water.py: _detect_loop, _site_position, loop_confidence",
    "claims": [
      {
        "id": "C1",
        "text": "_detect_loop возвращает петлю только при выполнении всех трёх порогов и не выдаёт иное положение участка.",
        "expect": [
          {"match": {"event": "LOOP.DETECT"}, "min": 1},
          {"none": {"event": "LOOP.DETECT", "detail.is_loop": true, "detail.loop_below_threshold": true}},
          {"none": {"event": "LOOP.DETECT", "detail.returned": true, "detail.site_position_bad": true}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Водные врата считаются профилем поперёк течения до 3 км в каждую сторону: ширина — до подъёма борта на 20 м, при упоре стороны ставится capped-флаг; высота борта — максимум по всему профилю; enclosure = mean(hills)/(width/2); closure_index = enclosure/(1+enclosure) в [0,1); при двух упёршихся сторонах closure_index=null и closure_reason=flat_valley; width_capped согласован с capped_sides.",
    "source": "docs/calc/water_mouth.md; src/geosite/water.py: _water_mouth; tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Результат _water_mouth согласован по capped_sides/width_capped, flat_valley, формуле enclosure/closure_index и диапазону [0,1).",
        "expect": [
          {"match": {"event": "MOUTH.DONE"}, "min": 1},
          {"none": {"event": "MOUTH.DONE", "detail.flat_valley_violation": true}},
          {"none": {"event": "MOUTH.DONE", "detail.width_capped_mismatch": true}},
          {"none": {"event": "MOUTH.DONE", "detail.formula_violation": true}},
          {"none": {"event": "MOUTH.DONE", "detail.range_violation": true}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Для измеренного водотока: при hidden_share ≥ 0.8 вид становится culvert и visible=false; visible=hidden_share<0.8; при совпадении гор входа и выхода причина пишется в same_mountain_reason и согласована с длиной/углом/петлёй; для короткого куска и касательной у river/stream с выбранным направлением уверенность понижается до low; при length_2km_m=0 у видимой воды вход/выход из круга 2 км не пишутся.",
    "source": "docs/calc/invariants.md, I-07b; README.md, таблицы «Вода» и «Скрытая вода»; src/geosite/water.py: measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Скрытая вода с hidden_share ≥ 0.8 имеет kind=culvert и visible=false; visible соответствует hidden_share<0.8.",
        "expect": [
          {"match": {"event": "WATER.FEATURE"}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.hidden_rule_ok": false}},
          {"none": {"event": "WATER.FEATURE", "detail.visible_rule_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Если у видимой линейной воды length_2km_m = 0 (в круге 2 км нет ни метра русла), поля in_mountain/out_mountain не публикуются.",
        "expect": [
          {"none": {"event": "WATER.FEATURE", "detail.length_zero_fields_written": true}}
        ]
      },
      {
        "id": "C3",
        "text": "same_mountain_reason согласован с фактическими условиями (петля/короткий кусок/касательная/вне круга); для короткого куска и касательной у river/stream с выбранным направлением flow_confidence=low.",
        "expect": [
          {"none": {"event": "WATER.FEATURE", "detail.reason_ok": false}},
          {"none": {"event": "WATER.FEATURE", "detail.short_conf_ok": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Правила выбора направления течения: у измеренного линейного водотока canal/culvert без объяснения same_mountain правило 0 (течения нет, flow_chosen пуст, уверенность high); у приливной реки без явного тега направления правило 2 (решает OSM, уверенность medium).",
    "source": "README.md, таблица «Вода» (направление течения); src/geosite/water.py: measure_feature, комментарий W4",
    "claims": [
      {
        "id": "C1",
        "text": "Для измеренного линейного canal/culvert без объяснения same_mountain применяется правило 0 с пустым flow_chosen и уверенностью high.",
        "expect": [
          {"none": {"event": "WATER.FEATURE", "detail.zero_rule_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Для приливной реки без явного направления применяется правило 2 с решением по OSM.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.tidal_rule_applicable": true}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.tidal_rule_ok": false}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Видимость ухода воды — прямая видимость по рельефу из точки участка с глазом 2 м; при наличии рельефа и рассчитанных водных врат результат видимости является булевым измерением, а не отсутствием данных.",
    "source": "README.md, таблица «Вода» (строка «Видимость ухода воды»); src/geosite/water.py: _line_of_sight, measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Когда сетка рельефа задана, точка участка лежит в сетке и водные врата посчитаны, outflow_visible не остаётся None.",
        "expect": [
          {"match": {"event": "WATER.FEATURE", "detail.visibility_should_be_bool": true}, "min": 1},
          {"none": {"event": "WATER.FEATURE", "detail.visibility_bug": true}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния водотоков ищутся только между линиями русла, не по контурам водоёмов; точки одной пары ближе merge_m схлопываются; список каждого водотока отсортирован по расстоянию и содержит не больше max_per_line записей; в полях «with» стоят только линейные водотоки. Повторные записи, приходящие от разных кусков одной реки, схлопываются при сведении слияний по реке (_dedupe_confluences).",
    "source": "README.md, раздел «Вода» (слияния; E-017); src/geosite/water.py: find_confluences, _dedupe_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Результат find_confluences не содержит ключей/участников-контуров, лишних записей сверх max_per_line и не отсортированных списков.",
        "expect": [
          {"match": {"event": "CONF.DONE"}, "min": 1},
          {"none": {"event": "CONF.DONE", "detail.non_line_key": true}},
          {"none": {"event": "CONF.DONE", "detail.non_line_participant": true}},
          {"none": {"event": "CONF.DONE", "detail.too_many": true}},
          {"none": {"event": "CONF.DONE", "detail.unsorted": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Результат _dedupe_confluences не содержит двух записей с одинаковым «with» и расстояниями ближе merge_m.",
        "expect": [
          {"match": {"event": "CONF.DEDUPE"}, "min": 1},
          {"none": {"event": "CONF.DEDUPE", "detail.duplicate": true}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Одна река (имя + вид геометрии) даёт в пакете одну запись, даже если русло разбито на несколько кусков; число кусков сохраняется в pieces и равно числу исходных записей этой группы.",
    "source": "README.md, раздел «Вода» (Лондон, pieces); src/geosite/water.py: _one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "После _one_entry_per_name нет двух записей одной группы и pieces совпадает с числом исходных кусков группы.",
        "expect": [
          {"match": {"event": "ONEENTRY.DONE"}, "min": 1},
          {"none": {"event": "ONEENTRY.DONE", "detail.duplicate_key": true}},
          {"none": {"event": "ONEENTRY.DONE", "detail.pieces_mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "HydroRIVERS: site.hydro выбирает главный участок в пределах 2 км по наибольшему порядку, а не просто ближайший; order/расход назначаются только реке, вдоль которой идёт участок HydroRIVERS (не докам и не водоёмам), при несовпадении геометрии порядок не выдумывается и пишется предупреждение; без источника пишется предупреждение с именем HydroRIVERS.",
    "source": "README.md, таблица «Вода» (порядок и расход); tests/test_hydro.py",
    "claims": [
      {
        "id": "C1",
        "text": "site_reach среди участков в 2 км выбирает участок с максимальным порядком и не выходит за 2 км.",
        "expect": [
          {"match": {"event": "HYDRO.SITE"}, "min": 1},
          {"none": {"event": "HYDRO.SITE", "detail.picked_max_order": false}},
          {"none": {"event": "HYDRO.SITE", "detail.chosen_within_2km": false}}
        ]
      },
      {
        "id": "C2",
        "text": "assign не даёт order докам/водоёмам, не назначает order далёкому руслу, назначает порядок явно совпадающему руслу, а при отказе или отсутствии источника выдаёт требуемое предупреждение.",
        "expect": [
          {"match": {"event": "HYDRO.ASSIGN"}, "min": 1},
          {"none": {"event": "HYDRO.ASSIGN", "detail.bad_dock_area_order": true}},
          {"none": {"event": "HYDRO.ASSIGN", "detail.far_assigned": true}},
          {"none": {"event": "HYDRO.ASSIGN", "detail.close_unassigned": true}},
          {"none": {"event": "HYDRO.ASSIGN", "detail.no_source_warning_missing": true}},
          {"none": {"event": "HYDRO.ASSIGN", "detail.no_assign_warning_missing": true}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Валидация пакета: I-07a срабатывает для видимого линейного русла ближе 3 км, не петли, с длиной в круге ≥500 м и углом ≥30° (или старым признаком crossings_2km≥2), если вход и выход в одной горе; I-07b пишет предупреждение с причиной петля/короткий кусок/касательная; I-10 требует парную уверенность и предупреждение при low; I-11 сверяет версии модулей с кодом, не требуя отсутствующих в старом пакете модулей.",
    "source": "docs/calc/invariants.md, I-07, I-10, I-11; tests/test_validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "Код I-07 в validate появляется ровно тогда, когда выполнено условие I-07a для видимого линейного русла.",
        "expect": [
          {"match": {"event": "VALIDATE.DONE"}, "min": 1},
          {"none": {"event": "VALIDATE.DONE", "detail.i07_expected": true, "detail.i07_present": false}},
          {"none": {"event": "VALIDATE.DONE", "detail.i07_expected": false, "detail.i07_present": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Для причин петля/короткий кусок/касательная V.warnings содержит причину в тексте предупреждения.",
        "expect": [
          {"match": {"event": "VALIDATE.WARN"}, "min": 1},
          {"none": {"event": "VALIDATE.WARN", "detail.missing_reason_warning": true}}
        ]
      },
      {
        "id": "C3",
        "text": "Отсутствие парной уверенности у flow_chosen/closure_index/enclosure и low-уверенность без предупреждения дают I-10.",
        "expect": [
          {"none": {"event": "VALIDATE.DONE", "detail.missing_flow_conf": true, "detail.i10_present": false}},
          {"none": {"event": "VALIDATE.DONE", "detail.missing_mouth_conf": true, "detail.i10_present": false}},
          {"none": {"event": "VALIDATE.DONE", "detail.low_no_warning": true, "detail.i10_present": false}}
        ]
      },
      {
        "id": "C4",
        "text": "Расхождение версии модуля даёт I-11 с путём algo.<модуль>; пустой algo даёт I-11; при совпадении всех присутствующих версий в непустом algo I-11 нет.",
        "expect": [
          {"none": {"event": "VALIDATE.I11", "detail.empty": false, "detail.path_found": false}},
          {"none": {"event": "VALIDATE.I11", "detail.empty": true, "detail.i11_present": false}},
          {"none": {"event": "VALIDATE.DONE", "detail.no_mismatch_nonempty": true, "detail.i11_present": true}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Контуры водоёмов отделяются от линий русел: geom принимает только line/area; is_watercourse истинна только для линейного river/stream/canal/culvert и никогда для area.",
    "source": "src/geosite/water.py: parse_features, _geom_of, is_watercourse; README.md (E-017/E-018); tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "parse_features возвращает только допустимый geom (line/area).",
        "expect": [
          {"match": {"event": "PARSE.DONE"}, "min": 1},
          {"none": {"event": "PARSE.DONE", "detail.bad_geom": true}}
        ]
      },
      {
        "id": "C2",
        "text": "is_watercourse никогда не истинна для area и согласована с правилом line + kind из набора водотоков.",
        "expect": [
          {"match": {"event": "WATERCOURSE.CHECK"}, "min": 1},
          {"none": {"event": "WATERCOURSE.CHECK", "detail.area_true": true}},
          {"none": {"event": "WATERCOURSE.CHECK", "detail.rule_mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Офлайн-вход --osm-file читает сохранённый ответ Overpass (включая gzip по магии файла), проверяет наличие elements и считает воду из payload без сетевого запроса; при переданном payload результат содержит воду без water_error.",
    "source": "README.md, раздел «Тесты» (офлайн-пересборка); tests/test_cli_offline.py",
    "claims": [
      {
        "id": "C1",
        "text": "Успешно прочитанный файл ответа Overpass (результат — словарь) содержит список elements.",
        "expect": [
          {"match": {"event": "LOADOSM.DONE"}, "min": 1},
          {"none": {"event": "LOADOSM.DONE", "detail.has_elements": false}}
        ]
      },
      {
        "id": "C2",
        "text": "При переданном payload _measure_water возвращает непустой список воды без water_error.",
        "expect": [
          {"match": {"event": "CLI.PAYLOAD", "detail.payload_ok": true}, "min": 1},
          {"none": {"event": "CLI.PAYLOAD", "detail.payload_supplied": true, "detail.payload_ok": false}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from __future__ import annotations

import math
from collections import Counter

from probe import emit


def _g(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _first_dict(args):
    if isinstance(args, dict):
        for key in ("pack", "payload", "result"):
            val = args.get(key)
            if isinstance(val, dict):
                return val
        for val in args.values():
            if isinstance(val, dict):
                return val
    return {}


def _num(value, default=0.0):
    try:
        return float(value)
    except Exception:
        return default


# ---------- water: склейка и скрытая вода ----------

def prove_merge_by_name(args, result):
    features = args.get("features") or []
    lines = result or []
    uids = [getattr(line, "uid", None) for line in lines]
    duplicate_uid = len(uids) != len(set(uids))
    shares = []
    for line in lines:
        share = getattr(line, "hidden_share", None)
        if share is not None:
            shares.append(_num(share, -1.0))
    invalid_share = any(share < 0.0 or share > 1.0 for share in shares)
    input_kinds = {getattr(f, "kind", None) for f in features}
    kind_not_from_input = any(getattr(line, "kind", None) not in input_kinds for line in lines)
    emit(
        "MERGE.DONE",
        req=["REQ-0001"],
        detail={
            "n_in": len(features),
            "n_out": len(lines),
            "duplicate_uid": bool(duplicate_uid),
            "invalid_hidden_share": bool(invalid_share),
            "kind_not_from_input": bool(kind_not_from_input),
        },
    )


def prove_is_hidden(args, result):
    tags = args.get("tags") or {}
    expected = None
    if tags.get("tunnel") == "culvert":
        expected = True
    elif tags.get("covered") in {"yes", "culvert"}:
        expected = True
    elif tags.get("location") == "underground":
        expected = True
    elif tags.get("waterway") == "river" and not any(
        key in tags for key in ("tunnel", "covered", "location")
    ):
        expected = False
    if expected is None:
        return
    emit(
        "HIDDEN.CASE",
        req=["REQ-0001"],
        detail={"expected": bool(expected), "got": bool(result), "mismatch": bool(result) != expected},
    )


# ---------- water: петля ----------

def prove_detect_loop(args, result):
    if not isinstance(result, dict):
        emit(
            "LOOP.DETECT",
            req=["REQ-0002"],
            detail={
                "returned": False,
                "is_loop": False,
                "loop_below_threshold": False,
                "site_position_bad": False,
            },
        )
        return
    ratio = _num(result.get("ratio"), 0.0)
    turn = _num(result.get("turn_deg"), 0.0)
    area_k = _num(result.get("area_k"), 0.0)
    is_loop = bool(result.get("is_loop"))
    below = bool(is_loop and (ratio < 3.0 or turn < 180.0 or area_k < 0.05))
    site_pos = result.get("site_position")
    site_bad = site_pos not in {"inside", "outside_convex", "outside_concave"}
    emit(
        "LOOP.DETECT",
        req=["REQ-0002"],
        detail={
            "returned": True,
            "is_loop": is_loop,
            "ratio": ratio,
            "turn_deg": turn,
            "area_k": area_k,
            "loop_below_threshold": below,
            "site_position_bad": bool(site_bad),
        },
    )


# ---------- water: водные врата ----------

def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        return
    capped = int(result.get("capped_sides") or 0)
    width_capped = bool(result.get("width_capped"))
    width_capped_mismatch = width_capped != (capped > 0)
    closure = result.get("closure_index")
    enclosure = result.get("enclosure")
    reason = result.get("closure_reason")

    flat_violation = False
    if capped == 2:
        if not (closure is None and reason == "flat_valley"):
            flat_violation = True
    elif reason == "flat_valley":
        flat_violation = True

    formula_violation = False
    if enclosure is not None and closure is not None:
        enc = _num(enclosure, 0.0)
        if enc > -1.0:
            expected = enc / (1.0 + enc)
            if abs(_num(closure, 0.0) - expected) > 0.01:
                formula_violation = True
    width = result.get("width_m")
    left_h = result.get("left_hill_m")
    right_h = result.get("right_hill_m")
    if enclosure is not None and width is not None and left_h is not None and right_h is not None:
        w = _num(width, 0.0)
        if w > 0.0:
            expected_enc = ((_num(left_h) + _num(right_h)) / 2.0) / (w / 2.0)
            if abs(_num(enclosure, 0.0) - expected_enc) > 0.02:
                formula_violation = True

    range_violation = False
    if closure is not None:
        c = _num(closure, -1.0)
        if not (0.0 <= c < 1.0):
            range_violation = True

    emit(
        "MOUTH.DONE",
        req=["REQ-0003"],
        detail={
            "capped_sides": capped,
            "width_capped": width_capped,
            "width_capped_mismatch": bool(width_capped_mismatch),
            "flat_valley_violation": bool(flat_violation),
            "formula_violation": bool(formula_violation),
            "range_violation": bool(range_violation),
            "closure_index": closure if closure is None else _num(closure),
        },
    )


# ---------- water: измерение объекта ----------

def prove_measure_feature(args, result):
    # measure_feature возвращает None для объекта дальше meso-радиуса или с <2 точками:
    # это не измеренный объект, и полей метрик у него нет — проверять нечего.
    if result is None:
        return
    feature = args.get("feature")
    grid = args.get("grid")
    site_xy = args.get("site_xy")

    geom = _g(result, "geom", _g(feature, "geom", "line"))
    kind = _g(result, "kind", _g(feature, "kind", None))
    hidden_share = _g(result, "hidden_share", None)
    visible = _g(result, "visible", None)
    flow_rule = _g(result, "flow_rule", None)
    flow_chosen = _g(result, "flow_chosen", None)
    flow_conf = _g(result, "flow_confidence", None)
    flow_osm = _g(result, "flow_osm_dir", None)
    tidal = _g(result, "tidal", None)
    same_reason = _g(result, "same_mountain_reason", None)
    loop = _g(result, "loop", None)
    length = _g(result, "length_2km_m", None)
    angle = _g(result, "crossing_angle_deg", None)
    in_m = _g(result, "in_mountain", None)
    out_m = _g(result, "out_mountain", None)
    mouth = _g(result, "water_mouth", None)
    outflow = _g(result, "outflow_visible", None)

    hidden_rule_ok = True
    if geom == "line" and hidden_share is not None and _num(hidden_share, 0.0) >= 0.8:
        hidden_rule_ok = bool(kind == "culvert" and visible is False)

    share_for_visible = 0.0 if hidden_share is None else _num(hidden_share, 0.0)
    vis_expected = share_for_visible < 0.8
    visible_rule_ok = True if visible is None else (bool(visible) == bool(vis_expected))

    # Правило 0 («у канала и трубы течения нет») относится к линейным руслам:
    # у площадного водоёма речных полей нет по смыслу (E-018), flow_rule=None — это норма.
    zero_rule_applicable = bool(
        geom != "area" and kind in {"canal", "culvert"} and same_reason is None
    )
    zero_rule_ok = True
    if zero_rule_applicable:
        zero_rule_ok = bool(flow_rule == 0 and flow_chosen is None and flow_conf == "high")

    tags = getattr(feature, "tags", None) or {}
    if not isinstance(tags, dict):
        tags = {}
    explicit = (str(tags.get("direction") or "").lower() in {"up", "down", "forward", "backward"}) or bool(
        tags.get("oneway")
    )
    tidal_rule_applicable = bool(
        geom == "line"
        and kind not in {"canal", "culvert", "lake", "sea", "dock"}
        and tidal is True
        and not explicit
        and same_reason is None
    )
    tidal_rule_ok = True
    if tidal_rule_applicable:
        tidal_rule_ok = bool(
            flow_rule == 2
            and flow_chosen is not None
            and flow_chosen == flow_osm
            and flow_conf == "medium"
        )

    reason_ok = True
    if same_reason == "петля":
        reason_ok = loop is not None
    elif same_reason == "короткий кусок":
        reason_ok = length is not None and 0.0 < _num(length) < 500.0
    elif same_reason == "касательная":
        reason_ok = (
            length is not None
            and _num(length) >= 500.0
            and angle is not None
            and _num(angle) < 30.0
        )
    elif same_reason == "вне круга выборки":
        reason_ok = length is not None and _num(length) <= 0.0 and in_m is None and out_m is None
    elif same_reason is not None:
        reason_ok = False

    short_conf_ok = True
    if same_reason in {"короткий кусок", "касательная"} and kind in {"river", "stream"} and flow_chosen is not None:
        short_conf_ok = flow_conf == "low"

    visible_water = geom == "line" and (hidden_share is None or _num(hidden_share, 0.0) < 0.8)
    length_zero_fields_written = bool(
        visible_water
        and length is not None
        and _num(length) <= 0.0
        and (in_m is not None or out_m is not None)
    )

    site_valid = False
    if grid is not None and site_xy is not None:
        try:
            x = float(site_xy[0])
            y = float(site_xy[1])
            z = grid.point_value(x, y)
            site_valid = z is not None and not math.isnan(float(z))
        except Exception:
            site_valid = False
    visibility_should_be_bool = bool(grid is not None and mouth is not None and site_valid)
    visibility_bug = bool(visibility_should_be_bool and outflow is None)

    emit(
        "WATER.FEATURE",
        req=["REQ-0004", "REQ-0005", "REQ-0006"],
        detail={
            "geom": str(geom),
            "kind": None if kind is None else str(kind),
            "visible": visible if isinstance(visible, (bool, type(None))) else bool(visible),
            "hidden_share": None if hidden_share is None else _num(hidden_share),
            "hidden_rule_ok": bool(hidden_rule_ok),
            "visible_rule_ok": bool(visible_rule_ok),
            "zero_rule_applicable": bool(zero_rule_applicable),
            "zero_rule_ok": bool(zero_rule_ok),
            "tidal_rule_applicable": bool(tidal_rule_applicable),
            "tidal_rule_ok": bool(tidal_rule_ok),
            "reason_ok": bool(reason_ok),
            "short_conf_ok": bool(short_conf_ok),
            "length_2km_zero": bool(length is not None and _num(length) <= 0.0),
            "length_zero_fields_written": length_zero_fields_written,
            "has_in": in_m is not None,
            "has_out": out_m is not None,
            "same_reason": "" if same_reason is None else str(same_reason),
            "visibility_should_be_bool": visibility_should_be_bool,
            "outflow_is_none": outflow is None,
            "visibility_bug": visibility_bug,
        },
    )


# ---------- water: слияния ----------

def prove_find_confluences(args, result):
    features = args.get("features")
    if features is None:
        for value in args.values():
            if isinstance(value, (list, tuple)) and value and hasattr(value[0], "kind"):
                features = value
                break
    features = list(features or [])
    result = result if isinstance(result, dict) else {}
    max_per_line = int(args.get("max_per_line", 5) or 5)

    line_uids = set()
    line_labels = set()
    for idx, f in enumerate(features):
        kind = getattr(f, "kind", None)
        geom = getattr(f, "geom", "line")
        coords = getattr(f, "coords", []) or []
        if kind in {"river", "stream", "canal"} and len(coords) > 1 and geom == "line":
            uid = getattr(f, "uid", None) or getattr(f, "key", None)
            if not uid:
                uid = f"osm-{getattr(f, 'osm_type', 'way')}-{getattr(f, 'osm_id', 0)}-{idx}"
            uid = str(uid)
            line_uids.add(uid)
            label = getattr(f, "key", None) or uid
            line_labels.add(str(label))

    non_line_key = False
    non_line_participant = False
    too_many = False
    unsorted = False
    for key, items in result.items():
        if str(key) not in line_uids:
            non_line_key = True
        items = items or []
        if len(items) > max_per_line:
            too_many = True
        dists = [_num(item.get("dist_m"), 0.0) for item in items]
        if any(dists[i] > dists[i + 1] + 1e-9 for i in range(len(dists) - 1)):
            unsorted = True
        for item in items:
            if str(item.get("with")) not in line_labels:
                non_line_participant = True
    emit(
        "CONF.DONE",
        req=["REQ-0007"],
        detail={
            "n_keys": len(result),
            "non_line_key": bool(non_line_key),
            "non_line_participant": bool(non_line_participant),
            "too_many": bool(too_many),
            "unsorted": bool(unsorted),
        },
    )


def prove_dedupe_confluences(args, result):
    items = args.get("items")
    if items is None:
        for value in args.values():
            if isinstance(value, (list, tuple)):
                items = value
                break
    items = list(items or [])
    out = list(result or []) if isinstance(result, (list, tuple)) else []
    merge_m = _num(args.get("merge_m", 50.0), 50.0)

    duplicate = False
    for i in range(len(out)):
        for j in range(i + 1, len(out)):
            a, b = out[i], out[j]
            if not isinstance(a, dict) or not isinstance(b, dict):
                continue
            if a.get("with") != b.get("with"):
                continue
            if abs(_num(a.get("dist_m")) - _num(b.get("dist_m"))) <= merge_m:
                duplicate = True
    emit(
        "CONF.DEDUPE",
        req=["REQ-0007"],
        detail={
            "n_in": len(items),
            "n_out": len(out),
            "duplicate": bool(duplicate),
            "merge_m": merge_m,
        },
    )


# ---------- water: одна запись на имя ----------

def prove_one_entry_per_name(args, result):
    metrics = args.get("metrics")
    if metrics is None:
        for value in args.values():
            if isinstance(value, (list, tuple)) and value and hasattr(value[0], "kind"):
                metrics = value
                break
    metrics = list(metrics or [])
    out = list(result or [])
    try:
        from geosite import hydronym

        def norm(value):
            return hydronym.normalize_name(value)
    except Exception:
        def norm(value):
            return (value or "").strip().lower() if isinstance(value, str) else None

    def key_of(metric):
        name = norm(_g(metric, "name", None)) or str(_g(metric, "id", ""))
        geom = _g(metric, "geom", "line")
        return f"{name}|{geom}"

    keys = [key_of(m) for m in out]
    duplicate_key = len(keys) != len(set(keys))
    counts = Counter(key_of(m) for m in metrics)
    pieces_mismatch = False
    for metric, key in zip(out, keys):
        expected = counts.get(key, 1)
        got = _g(metric, "pieces", 1)
        if got is None:
            got = 1
        try:
            got_int = int(got)
        except Exception:
            got_int = -1
        if got_int != expected:
            pieces_mismatch = True
    emit(
        "ONEENTRY.DONE",
        req=["REQ-0008"],
        detail={
            "n_in": len(metrics),
            "n_out": len(out),
            "duplicate_key": bool(duplicate_key),
            "pieces_mismatch": bool(pieces_mismatch),
        },
    )


# ---------- water: разбор геометрии ----------

def prove_parse_features(args, result):
    features = list(result or [])
    bad_geom = any(getattr(f, "geom", None) not in {"line", "area"} for f in features)
    emit(
        "PARSE.DONE",
        req=["REQ-0011"],
        detail={"n_features": len(features), "bad_geom": bool(bad_geom)},
    )


def prove_is_watercourse(args, result):
    obj = args.get("obj")
    if obj is None:
        for value in args.values():
            if hasattr(value, "geom") or hasattr(value, "kind"):
                obj = value
                break
    if obj is None:
        return
    geom = _g(obj, "geom", "line")
    kind = _g(obj, "kind", None)
    area_true = bool(result) and geom == "area"
    expected = geom == "line" and kind in {"river", "stream", "canal", "culvert"}
    emit(
        "WATERCOURSE.CHECK",
        req=["REQ-0011"],
        detail={
            "area_true": bool(area_true),
            "rule_mismatch": bool(bool(result) != bool(expected)),
            "geom": str(geom),
            "kind": None if kind is None else str(kind),
        },
    )


# ---------- hydro ----------

def _metric_coords(metric):
    coords = _g(metric, "coords", []) or []
    out = []
    for point in coords:
        try:
            if len(point) >= 2:
                out.append((float(point[0]), float(point[1])))
        except Exception:
            continue
    return out


def _point_to_polyline_m(lon, lat, points):
    if not points:
        return float("inf")
    if len(points) == 1:
        dlon = points[0][0] - lon
        dlat = points[0][1] - lat
        return math.hypot(dlon * 111320.0 * math.cos(math.radians(lat)), dlat * 110540.0)
    best = float("inf")
    coslat = math.cos(math.radians(lat))
    for a, b in zip(points[:-1], points[1:]):
        ax = (float(a[0]) - lon) * 111320.0 * coslat
        ay = (float(a[1]) - lat) * 110540.0
        bx = (float(b[0]) - lon) * 111320.0 * coslat
        by = (float(b[1]) - lat) * 110540.0
        dx, dy = bx - ax, by - ay
        denom = dx * dx + dy * dy
        if denom <= 1e-12:
            dist = math.hypot(ax, ay)
        else:
            t = -(ax * dx + ay * dy) / denom
            t = max(0.0, min(1.0, t))
            px, py = ax + t * dx, ay + t * dy
            dist = math.hypot(px, py)
        if dist < best:
            best = dist
    return best


def prove_hydro_site_reach(args, result):
    reaches = args.get("reaches")
    if reaches is None:
        for value in args.values():
            if isinstance(value, (list, tuple)) and value and isinstance(value[0], dict):
                reaches = value
                break
    reaches = list(reaches or [])
    if not isinstance(result, dict):
        emit(
            "HYDRO.SITE",
            req=["REQ-0009"],
            detail={"has_result": False, "picked_max_order": True, "chosen_within_2km": True},
        )
        return
    cands = []
    for reach in reaches:
        if not isinstance(reach, dict):
            continue
        dist = reach.get("distance_m")
        order = reach.get("ORD_STRA")
        if dist is None or order is None:
            continue
        if _num(dist, 1e18) <= 2000.0 + 1e-6:
            cands.append((int(order), _num(dist)))
    picked_max = True
    within = True
    if cands:
        max_order = max(item[0] for item in cands)
        order_got = result.get("order")
        try:
            picked_max = order_got is not None and int(order_got) == max_order
        except Exception:
            picked_max = False
        dist_got = result.get("distance_m")
        within = dist_got is not None and _num(dist_got, 1e18) <= 2000.0 + 1e-6
    emit(
        "HYDRO.SITE",
        req=["REQ-0009"],
        detail={
            "has_result": True,
            "order": result.get("order"),
            "picked_max_order": bool(picked_max),
            "chosen_within_2km": bool(within),
        },
    )


def prove_hydro_assign(args, result):
    metrics = None
    reach_marker = "__missing__"
    for key, value in (args.items() if isinstance(args, dict) else []):
        if key == "reach":
            reach_marker = value
        if isinstance(value, (list, tuple)) and (
            not value or hasattr(value[0], "kind") or (isinstance(value[0], dict) and "kind" in value[0])
        ):
            if metrics is None or key in {"metrics", "water", "items"}:
                metrics = list(value)
    if metrics is None:
        metrics = []
    reach = reach_marker
    if reach == "__missing__":
        reach = None
        for value in args.values():
            if isinstance(value, dict) and ("_points" in value or "order" in value):
                reach = value
                break

    warnings = result if isinstance(result, list) else []
    warnings_lower = " ".join(str(item) for item in warnings).lower()
    assigned_count = 0
    bad_dock_area_order = False
    far_assigned = False
    close_unassigned = False

    points = []
    if isinstance(reach, dict):
        raw_points = reach.get("_points") or reach.get("points") or []
        for point in raw_points:
            try:
                if len(point) >= 2:
                    points.append((float(point[0]), float(point[1])))
            except Exception:
                continue

    has_river = False
    for metric in metrics:
        kind = _g(metric, "kind", None)
        geom = _g(metric, "geom", "line")
        order = _g(metric, "order", None)
        if order is not None:
            assigned_count += 1
        if (kind in {"dock", "lake", "sea"} or geom == "area") and order is not None:
            bad_dock_area_order = True
        if kind in {"river", "stream"} and geom != "area":
            has_river = True
            coords = _metric_coords(metric)
            if coords and points and reach is not None:
                dists = [_point_to_polyline_m(lon, lat, points) for lon, lat in coords]
                min_dist = min(dists)
                max_dist = max(dists)
                if max_dist <= 30.0 and order is None:
                    close_unassigned = True
                if min_dist > 900.0 and order is not None:
                    far_assigned = True

    reach_none = reach is None
    no_source_warning_missing = bool(
        reach_none and has_river and "hydrorivers" not in warnings_lower
    )
    no_assign_warning_missing = bool(
        (not reach_none)
        and has_river
        and assigned_count == 0
        and "site.hydro" not in warnings_lower
    )
    emit(
        "HYDRO.ASSIGN",
        req=["REQ-0009"],
        detail={
            "reach_none": bool(reach_none),
            "warnings_count": len(warnings),
            "assigned_count": assigned_count,
            "bad_dock_area_order": bool(bad_dock_area_order),
            "far_assigned": bool(far_assigned),
            "close_unassigned": bool(close_unassigned),
            "no_source_warning_missing": no_source_warning_missing,
            "no_assign_warning_missing": no_assign_warning_missing,
        },
    )


# ---------- validate ----------

def _violation_present(violations, code, path=None):
    for item in violations:
        if not isinstance(item, dict):
            continue
        if item.get("code") != code:
            continue
        if path is None or item.get("path") == path:
            return True
    return False


def _i07_condition(water):
    if not isinstance(water, dict):
        return False
    if water.get("geom", "line") == "area":
        return False
    if water.get("visible") is False:
        return False
    share = water.get("hidden_share")
    if share is not None and _num(share, 0.0) >= 0.8:
        return False
    nearest = water.get("nearest_m")
    if nearest is None or _num(nearest, 1e18) >= 3000.0:
        return False
    if water.get("loop") is not None:
        return False
    in_m = water.get("in_mountain")
    out_m = water.get("out_mountain")
    if in_m is None or out_m is None or in_m != out_m:
        return False
    if "length_2km_m" in water and water.get("length_2km_m") is not None:
        length = _num(water.get("length_2km_m"), 0.0)
        if length < 500.0:
            return False
        angle = water.get("crossing_angle_deg")
        if angle is None or _num(angle, 0.0) < 30.0:
            return False
    else:
        if int(water.get("crossings_2km") or 0) < 2:
            return False
    return True


def prove_validate(args, result):
    pack = _first_dict(args)
    violations = result if isinstance(result, list) else []
    waters = pack.get("water") or []

    i07_expected = any(_i07_condition(water) for water in waters)
    i07_present = _violation_present(violations, "I-07")

    quality = pack.get("quality") if isinstance(pack.get("quality"), dict) else {}
    warnings_list = quality.get("warnings") or []
    joined_warnings = " ".join(str(item) for item in warnings_list).lower()
    missing_flow_conf = False
    missing_mouth_conf = False
    low_no_warning = False
    for water in waters:
        if not isinstance(water, dict):
            continue
        if water.get("flow_chosen") is not None and water.get("flow_confidence") is None:
            missing_flow_conf = True
        mouth = water.get("water_mouth")
        if isinstance(mouth, dict):
            if (
                mouth.get("closure_index") is not None or mouth.get("enclosure") is not None
            ) and mouth.get("closure_confidence") is None:
                missing_mouth_conf = True
        if water.get("flow_confidence") == "low":
            if not ("flow" in joined_warnings and "low" in joined_warnings):
                low_no_warning = True
    i10_present = _violation_present(violations, "I-10")
    i11_present = _violation_present(violations, "I-11")

    algo = pack.get("algo")
    mismatches = []
    empty_algo = False
    no_mismatch_nonempty = False
    if isinstance(algo, dict):
        try:
            from geosite import validate as validate_mod

            code_versions = getattr(validate_mod, "CODE_VERSIONS", {}) or {}
        except Exception:
            code_versions = {}
        mismatches = [
            str(key)
            for key, value in algo.items()
            if key in code_versions and value != code_versions[key]
        ]
        empty_algo = len(algo) == 0
        no_mismatch_nonempty = bool(len(algo) > 0 and not mismatches)

    emit(
        "VALIDATE.DONE",
        req=["REQ-0010"],
        detail={
            "i07_expected": bool(i07_expected),
            "i07_present": bool(i07_present),
            "i10_present": bool(i10_present),
            "i11_present": bool(i11_present),
            "missing_flow_conf": bool(missing_flow_conf),
            "missing_mouth_conf": bool(missing_mouth_conf),
            "low_no_warning": bool(low_no_warning),
            "empty_algo": bool(empty_algo),
            "no_mismatch_nonempty": bool(no_mismatch_nonempty),
        },
    )

    if empty_algo:
        emit(
            "VALIDATE.I11",
            req=["REQ-0010"],
            detail={
                "empty": True,
                "key": "",
                "i11_present": bool(i11_present),
                "path_found": True,
            },
        )
    for key in mismatches:
        path_found = _violation_present(violations, "I-11", f"algo.{key}")
        emit(
            "VALIDATE.I11",
            req=["REQ-0010"],
            detail={
                "empty": False,
                "key": key,
                "i11_present": bool(i11_present),
                "path_found": bool(path_found),
            },
        )


def prove_warnings(args, result):
    pack = _first_dict(args)
    warns = list(result or [])
    reasons = set()
    for water in pack.get("water") or []:
        if not isinstance(water, dict):
            continue
        reason = water.get("same_mountain_reason")
        if reason in {"петля", "короткий кусок", "касательная"}:
            reasons.add(reason)
    missing = False
    for reason in reasons:
        if not any(reason in str(item) for item in warns):
            missing = True
    emit(
        "VALIDATE.WARN",
        req=["REQ-0010"],
        detail={"missing_reason_warning": bool(missing), "n_reasons": len(reasons)},
    )


# ---------- cli offline ----------

def prove_load_osm_file(args, result):
    # На ошибочных путях _load_osm_file завершается исключением (SystemExit), и готового
    # ответа-словаря нет: это не «успешно прочитанный файл», проверять elements нечего.
    if not isinstance(result, dict):
        return
    has_elements = isinstance(result.get("elements"), list)
    count = len(result.get("elements")) if has_elements else 0
    emit(
        "LOADOSM.DONE",
        req=["REQ-0012"],
        detail={"has_elements": bool(has_elements), "n_elements": int(count)},
    )


def prove_cli_measure_water(args, result):
    payload_supplied = isinstance(args, dict) and args.get("payload") is not None
    if isinstance(result, dict):
        water_error = result.get("water_error")
        waters = result.get("water") or []
        n_water = len(waters) if isinstance(waters, (list, tuple)) else 0
    else:
        water_error = "no_result"
        n_water = 0
    payload_ok = bool(payload_supplied and water_error is None and n_water > 0)
    emit(
        "CLI.PAYLOAD",
        req=["REQ-0012"],
        detail={
            "payload_supplied": bool(payload_supplied),
            "payload_ok": payload_ok,
            "water_error_is_none": water_error is None,
            "n_water": int(n_water),
        },
    )


PROVE = {
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:_dedupe_confluences": prove_dedupe_confluences,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:is_watercourse": prove_is_watercourse,
    "geosite.hydro:site_reach": prove_hydro_site_reach,
    "geosite.hydro:assign": prove_hydro_assign,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
    "geosite.cli:_measure_water": prove_cli_measure_water,
}
>>>

<<<FILE test_scenario.py
"""Сценарии-провокаторы для логов: только вызовы кода, без assert."""

from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer


def test_scenario_far_arc_has_no_circle_entry():
    """Русло целиком вне круга 2 км, но проходит в 3 км: входа/выхода из круга нет."""
    from geosite import water

    lon0, lat0 = 0.0, 0.0
    epsg = 32631
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = to_utm.transform(lon0, lat0)

    coords = []
    for step in range(12):
        angle = math.radians(5.0 + 80.0 * step / 11.0)
        dx = 3000.0 * math.cos(angle)
        dy = 3000.0 * math.sin(angle)
        lon, lat = inv.transform(x0 + dx, y0 + dy)
        coords.append((lon, lat))

    line = water.MergedLine(
        key="osm-arc-river",
        name="Arc",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="scenario-arc",
        tags={"waterway": "river"},
        geom="line",
    )
    water.measure_feature(
        line,
        site_xy=np.array([x0, y0]),
        lat=lat0,
        lon=lon0,
        epsg=epsg,
        grid=None,
    )


def test_scenario_visibility_uses_site_coordinates():
    """Есть валидная сетка у участка и водные врата: видимость должна быть булевой."""
    from geosite import water

    lon0, lat0 = -0.0984, 51.5138
    epsg = 32630
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = to_utm.transform(lon0, lat0)

    coords = []
    for dx in np.arange(-10000.0, 10001.0, 500.0):
        lon, lat = inv.transform(x0 + float(dx), y0)
        coords.append((lon, lat))

    line = water.MergedLine(
        key="osm-straight-river",
        name="Straight",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="scenario-straight",
        tags={"waterway": "river"},
        geom="line",
    )

    class GridAroundSite:
        def point_value(self, x, y):
            if (x - x0) ** 2 + (y - y0) ** 2 <= 20000.0 ** 2:
                return 0.0
            return float("nan")

    water.measure_feature(
        line,
        site_xy=np.array([x0, y0]),
        lat=lat0,
        lon=lon0,
        epsg=epsg,
        grid=GridAroundSite(),
    )
>>>

<<<FILE bugs.json
{
  "REQ-0004#C2": "measure_feature вычисляет length_2km_m = 0, но при разных горах концов русла не обнуляет in_mountain/out_mountain (и flow_chosen), а берёт крайние точки русла вне круга 2 км. Это противоречит docs/calc/invariants.md (7.4.0): при отсутствии русла в круге 2 км вход/выход не пишутся; проверка обнуления стоит только внутри ветки совпадения гор.",
  "REQ-0006#C1": "measure_feature вызывает _line_of_sight(grid, np.zeros(2), ...), хотя сетка и водные врата заданы в абсолютных UTM-координатах участка (site_xy). В реальной сетке grid.point_value(0, 0) вне области → NaN, _line_of_sight возвращает None, и outflow_visible не является измерением видимости, хотя рельеф и врата посчитаны."
}
>>>
