<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 54470, "completion_tokens": 79385, "total_tokens": 133855, "prompt_tokens_details": {"cached_tokens": 53760}, "completion_tokens_details": {"reasoning_tokens": 64247}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04789878, "allowance": 0.02873927, "tokens": {"input": 710, "output": 79385, "reasoning": 64247, "cache_read": 53760, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Водные врата считаются по профилю поперёк течения у точки выхода воды из круга 8 км: ширина до подъёма на 20 м, максимум борта по всему профилю до 3 км, enclosure и closure_index по формуле; при двух упёршихся сторонах closure_index null и причина flat_valley; уверенность пишется по правилам.",
    "source": "README.md (Вода / Водные врата), docs/calc/water_mouth.md",
    "claims": [
      {
        "id": "C1",
        "text": "Плоская котловина: оба борта не поднялись за 3 км, capped_sides=2, closure_index=null, closure_reason=flat_valley.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.flat_ok": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "V-долина со склонами 30° даёт высокий closure_index без упора, а enclosure и closure_index согласуются с формулой.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.v_valley_high": {"eq": true}, "detail.formula_checked": {"eq": true}, "detail.formula_ok": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Флаг width_capped согласован с числом упёршихся сторон; closure_index лежит в [0,1); при любом упоре уверенность low.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.width_capped_matches": {"eq": true}, "detail.closure_range_ok": {"eq": true}, "detail.cap_conf_low": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Профиль у выхода из круга 8 км должен быть перпендикулярен местному направлению русла в точке выхода, а не направлению от ближайшей вершины русла к точке выхода.",
        "expect": [
          {"match": {"event": "WATER.MOUTH.TANGENT", "detail.width_matches_tangent": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Петля русла распознаётся только при отношении длины к разрыву не меньше 3, повороте не меньше 180° и площади кольца не меньше 0.05·gap²; иначе это не петля; положение участка относительно петли пишется отдельным полем site_position.",
    "source": "README.md (Вода / Излучина), src/geosite/water.py:_detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "На настоящем кольцевом русле регистрируется петля с ratio≥3, turn_deg≥180 и area_k≥0.05.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.found": {"eq": true}, "detail.is_loop": {"eq": true}, "detail.ratio": {"gte": 3.0}, "detail.turn_deg": {"gte": 180.0}, "detail.area_k": {"gte": 0.05}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На прямой или далёкой от участка петле кандидат не принимается за петлю.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.found": {"eq": false}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Одна и та же петля классифицируется независимо от участка, а site_position различает inside и внешнюю сторону.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.found": {"eq": true}, "detail.is_loop": {"eq": true}, "detail.site_position": {"eq": "inside"}}, "min": 1},
          {"match": {"event": "WATER.LOOP", "detail.found": {"eq": true}, "detail.is_loop": {"eq": true}, "detail.site_position": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Скрытая вода: теги culvert, covered, underground распознаются единым предикатом; труба — свойство всей линии при hidden_share≥0.8, такая вода получает kind=culvert и visible=false; частично подземная река остаётся видимой рекой и не превращается в трубу из-за тега одного куска.",
    "source": "README.md (Вода / Скрытая вода), src/geosite/water.py:is_hidden, merge_by_name, measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "Предикат скрытой воды возвращает true для culvert/covered/underground и false для обычной реки.",
        "expect": [
          {"match": {"event": "WATER.HIDDEN", "detail.hidden": {"eq": true}}, "min": 1},
          {"match": {"event": "WATER.HIDDEN", "detail.hidden": {"eq": false}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share≥0.8 получает kind=culvert и visible=false.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.name": {"eq": "Buried"}, "detail.kind": {"eq": "culvert"}, "detail.visible": {"eq": false}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Частично скрытая река с hidden_share=0.10 остаётся kind=river и visible=true.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.name": {"eq": "Mixed"}, "detail.kind": {"eq": "river"}, "detail.visible": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Труба не получает направления течения: flow_rule=0.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.kind": {"eq": "culvert"}, "detail.flow_rule": {"eq": 0}}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "При склейке доля скрытой длины реки вычисляется по длинам кусков, а не только по наличию тега.",
        "expect": [
          {"match": {"event": "WATER.MERGE.LINE", "detail.name": {"eq": "Culverted Brook"}, "detail.hidden_share": {"gte": 0.8}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Река в OSM разрезана на ways: куски одного водотока склеиваются по имени и связности до измерения; алиасы вроде River X и The X — один водоток; разные и далёкие водотоки не склеиваются; тип берётся по старшему; куски разных линий получают разные uid; теги для приливности берутся у куска, ближайшего к участку, а без участка — только общие теги всех кусков.",
    "source": "README.md (Вода), src/geosite/water.py:merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Непрерывные куски и алиасные имена склеиваются в одну линию с числом ways=2.",
        "expect": [
          {"match": {"event": "WATER.MERGE.CASE", "detail.case": {"eq": "alias"}, "detail.ok": {"eq": true}}, "min": 1},
          {"match": {"event": "WATER.MERGE.CASE", "detail.case": {"eq": "contiguous"}, "detail.ok": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Разные и далёкие друг от друга водотоки остаются отдельными линиями.",
        "expect": [
          {"match": {"event": "WATER.MERGE.CASE", "detail.case": {"eq": "different"}, "detail.ok": {"eq": true}}, "min": 1},
          {"match": {"event": "WATER.MERGE.CASE", "detail.case": {"eq": "distant"}, "detail.ok": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Тип склеенной реки выбирается по старшему рангу: river важнее stream.",
        "expect": [
          {"match": {"event": "WATER.MERGE.CASE", "detail.case": {"eq": "kind_priority"}, "detail.ok": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Разные куски одной реки имеют разные uid, хотя общий ключ имени сохраняется.",
        "expect": [
          {"match": {"event": "WATER.MERGE.CASE", "detail.case": {"eq": "unique_uid"}, "detail.ok": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "При известном участке теги берутся у ближайшего куска; без участка сохраняются только общие теги кусков.",
        "expect": [
          {"match": {"event": "WATER.MERGE.CASE", "detail.case": {"eq": "near_tags"}, "detail.ok": {"eq": true}}, "min": 1},
          {"match": {"event": "WATER.MERGE.CASE", "detail.case": {"eq": "common_tags"}, "detail.ok": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "К выборке добавляются куски рек из отношений OSM: кусок без имени получает имя отношения и ссылку на отношение, а слишком далёкие куски отбрасываются.",
    "source": "README.md (Вода), src/geosite/water.py:relation_ways",
    "claims": [
      {
        "id": "C1",
        "text": "Кусок из отношения без собственного имени получает имя и id отношения.",
        "expect": [
          {"match": {"event": "WATER.RELATION.WAYS", "detail.takes_name": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Кусок отношения дальше допустимого окна не попадает в выборку.",
        "expect": [
          {"match": {"event": "WATER.RELATION.WAYS", "detail.far_dropped": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Слияния водотоков ищутся как пересечения разных русел и общие узлы, близкие точки одной пары схлопываются, разные пересечения остаются разными, расстояние и гора пишутся, тип слияния различает confluence/canal_junction/culvert_outfall, на линию ставится не больше 5 ближайших слияний, список отсортирован по расстоянию.",
    "source": "README.md (Вода / Слияния), src/geosite/water.py:find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Пересекающиеся русла дают хотя бы одно слияние.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.total": {"gt": 0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Пересечение реки с каналом получает тип canal_junction.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.has_canal_junction": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Близкие пересечения одной пары схлопываются в одну запись.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE.CASE", "detail.case": {"eq": "ab_one"}, "detail.count": {"eq": 1}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Два разнесённых пересечения одной пары остаются двумя записями.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE.CASE", "detail.case": {"eq": "ab_two"}, "detail.count": {"gte": 2}}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Число слияний на одну линию ограничено пятью ближайшими.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE.CAP", "detail.ok": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "Слияния в каждой записи отсортированы по расстоянию.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.all_sorted": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Приливность определяется тегом OSM, иначе известной границей по широкой выгрузке; приливная река выбирает направление по правилу 2; если широкой выгрузки нет, tidal остаётся null с причиной no_wide_payload.",
    "source": "README.md (Вода / Приливность, Направление течения), src/geosite/water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Приливный тег даёт tidal=true и правило течения 2.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.tidal": {"eq": true}, "detail.flow_rule": {"eq": 2}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При отсутствии тега, но наличии широкой выгрузки граница из таблицы даёт tidal=true с источником known_limit.",
        "expect": [
          {"match": {"event": "WATER.TIDAL.REACH", "detail.has_known_limit": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Без широкой выгрузки приливность не угадывается, а пишется причина no_wide_payload.",
        "expect": [
          {"match": {"event": "WATER.TIDAL.REACH", "detail.has_no_wide": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Результат измерения воды публикует одну запись на реку и геометрию, расстояния в пределах радиуса, контуры водоёмов без речных полей, согласованность hidden_share/visible; рельефный уклон реки считается регрессией с SNR; эвристические поля несут пару rule/confidence; площадной водоём не получает речных полей.",
    "source": "README.md (Вода), src/geosite/water.py:measure_water, measure_feature, _measure_waterbody",
    "claims": [
      {
        "id": "C1",
        "text": "Пакет измерения воды не содержит дублей записей одной реки и геометрии, расстояния неотрицательны и не превышают радиус, площадные водоёмы чистые от речных полей, hidden_share согласован с visible.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.duplicate_names": {"eq": false}, "detail.dist_ok": {"eq": true}, "detail.has_area": {"eq": true}, "detail.waterbody_clean": {"eq": true}, "detail.hidden_consistent": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "На реке с наклонным DEM уклон по регрессии измерен и сопровождается SNR.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.name": {"eq": "PROBE-DEM"}, "detail.dem_measured": {"eq": true}, "detail.dem_pair_ok": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Контур водоёма получает geom=area и не получает in/out, bend, flow и water_mouth.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.name": {"eq": "PROBE-AREA"}, "detail.geom": {"eq": "area"}, "detail.waterbody_clean": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "У каждого измеренного водотока выбранное направление сопровождается правилом и уверенностью.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.flow_pair_ok": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Валидатор проверяет инварианты I-01…I-12 и пишет нарушения кодами; чистый пакет не имеет нарушений; I-07 применяется к видимой проходящей реке с одинаковыми горами входа и выхода, кроме явно записанных исключений (скрыта при hidden_share≥0.8 или visible=false, петля, пересечений круга меньше двух); I-05 требует одновременно ratio≥3, turn≥180 и area≥0.05·gap²; при capped_sides=2 closure_index должен быть null; эвристическое поле обязано иметь реальное значение парной уверенности.",
    "source": "docs/calc/invariants.md, docs/calc/water_mouth.md, src/geosite/validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "Чистый пакет проходит validate без нарушений.",
        "expect": [
          {"match": {"event": "VALIDATE.SUMMARY", "detail.count": {"eq": 0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Валидатор умеет выдать каждый из кодов I-01…I-12 на соответствующем испорченном пакете.",
        "expect": [
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-01"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-02"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-03"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-04"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-05"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-06"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-07"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-08"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-09"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-10"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-11"}}, "min": 1},
          {"match": {"event": "VALIDATE.VIOLATION", "detail.code": {"eq": "I-12"}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Видимая проходящая река с hidden_share=0.1 и одинаковыми горами входа/выхода должна нарушать I-07: это не случай исключения hidden_share≥0.8.",
        "expect": [
          {"match": {"event": "VALIDATE.PROBE", "detail.case": {"eq": "i07_partial_hidden"}, "detail.has_i07": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Видимая река с двумя пересечениями круга и одинаковыми горами входа/выхода должна нарушать I-07 независимо от угла пересечения: угол не входит в записанные исключения.",
        "expect": [
          {"match": {"event": "VALIDATE.PROBE", "detail.case": {"eq": "i07_shallow_angle"}, "detail.has_i07": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Петля с ratio≥3 и достаточной площадью, но поворотом меньше 180°, должна нарушать I-05.",
        "expect": [
          {"match": {"event": "VALIDATE.PROBE", "detail.case": {"eq": "i05_low_turn"}, "detail.has_i05": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "Петля с ratio≥3 и поворотом ≥180°, но площадью меньше 0.05·gap², должна нарушать I-05.",
        "expect": [
          {"match": {"event": "VALIDATE.PROBE", "detail.case": {"eq": "i05_low_area"}, "detail.has_i05": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C7",
        "text": "Поле closure_confidence со значением null не является парной уверенностью: при заданном closure_index валидатор должен выдать I-10.",
        "expect": [
          {"match": {"event": "VALIDATE.PROBE", "detail.case": {"eq": "i10_null_conf"}, "detail.has_i10": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C8",
        "text": "При capped_sides=2 closure_index обязан быть null независимо от согласованности флага width_capped: иначе I-04.",
        "expect": [
          {"match": {"event": "VALIDATE.PROBE", "detail.case": {"eq": "i04_capped2_noflag"}, "detail.has_i04": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Overpass-запрос принимает пустой ответ только тогда, когда пусто ответили все зеркала; непустой ответ любого зеркала возвращается сразу; ошибка остальных зеркал не превращает пустой ответ частичного зеркала в факт об отсутствии воды.",
    "source": "src/geosite/water.py:_ask (docstring и комментарий о зеркалах)",
    "claims": [
      {
        "id": "C1",
        "text": "Если все зеркала вернули пустой список elements, _ask возвращает пустой ответ.",
        "expect": [
          {"match": {"event": "WATER.ASK.ALL_EMPTY_OK", "detail.empty": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если зеркало вернуло непустой elements, ответ возвращается сразу.",
        "expect": [
          {"match": {"event": "WATER.ASK.NONEMPTY_OK", "detail.elements_count": {"eq": 1}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Если пустым ответило только одно зеркало, а остальные недоступны, пустой ответ не должен приниматься за результат.",
        "expect": [
          {"none": {"event": "WATER.ASK.BAD_EMPTY"}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from __future__ import annotations

import math
from probe import emit


def _get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _num(x):
    if isinstance(x, bool) or x is None:
        return None
    try:
        v = float(x)
        if math.isfinite(v):
            return v
    except Exception:
        pass
    return None


def _bool(x):
    return bool(x)


def prove_water_mouth(args, result):
    d = result if isinstance(result, dict) else {}
    closure = _get(d, "closure_index")
    reason = _get(d, "closure_reason")
    sides = _get(d, "capped_sides") or 0
    width_capped = _get(d, "width_capped")
    width = _num(_get(d, "width_m")) or 0.0
    enclosure = _num(_get(d, "enclosure"))
    left = _num(_get(d, "left_hill_m")) or 0.0
    right = _num(_get(d, "right_hill_m")) or 0.0
    conf = _get(d, "closure_confidence")

    closure_num = _num(closure)
    flat_ok = (
        closure is None
        and reason == "flat_valley"
        and sides == 2
        and width_capped is True
    )
    v_valley_high = (
        closure_num is not None
        and closure_num >= 0.7
        and width_capped is False
    )

    formula_checked = False
    formula_ok = True
    if closure_num is not None and enclosure is not None and width > 0.0:
        formula_checked = True
        half = width / 2.0
        if half > 1.0:
            exp_enc = ((left + right) / 2.0) / half
            exp_closure = exp_enc / (1.0 + exp_enc)
            formula_ok = abs(enclosure - exp_enc) <= 0.01 and abs(closure_num - exp_closure) <= 0.01
        else:
            formula_ok = False

    width_capped_matches = bool(width_capped) == (sides > 0)
    closure_range_ok = closure_num is None or (0.0 <= closure_num < 1.0)
    cap_conf_low = (sides == 0) or (conf == "low")

    emit(
        "WATER.MOUTH",
        req=["REQ-0001"],
        detail={
            "closure_index": closure,
            "closure_reason": reason,
            "capped_sides": sides,
            "width_capped": width_capped,
            "width_m": width,
            "enclosure": enclosure,
            "closure_confidence": conf,
            "flat_ok": bool(flat_ok),
            "v_valley_high": bool(v_valley_high),
            "formula_checked": bool(formula_checked),
            "formula_ok": bool(formula_ok),
            "width_capped_matches": bool(width_capped_matches),
            "closure_range_ok": bool(closure_range_ok),
            "cap_conf_low": bool(cap_conf_low),
        },
    )


def prove_detect_loop(args, result):
    if result is None:
        emit(
            "WATER.LOOP",
            req=["REQ-0002"],
            detail={"found": False, "is_loop": False},
        )
        return
    d = result if isinstance(result, dict) else {}
    emit(
        "WATER.LOOP",
        req=["REQ-0002"],
        detail={
            "found": True,
            "is_loop": bool(d.get("is_loop")),
            "ratio": _num(d.get("ratio")),
            "turn_deg": _num(d.get("turn_deg")),
            "area_k": _num(d.get("area_k")),
            "gap_m": _num(d.get("gap_m")),
            "along_m": _num(d.get("along_m")),
            "site_position": d.get("site_position"),
        },
    )


def prove_merge_by_name(args, result):
    features = args.get("features") or []
    near = args.get("near")
    merged = result if isinstance(result, list) else []

    for line in merged:
        emit(
            "WATER.MERGE.LINE",
            req=["REQ-0003", "REQ-0004"],
            detail={
                "name": _get(line, "name"),
                "kind": _get(line, "kind"),
                "ways": _get(line, "ways"),
                "hidden_share": _num(_get(line, "hidden_share")),
                "geom": _get(line, "geom", "line"),
                "uid": _get(line, "uid"),
                "key": _get(line, "key"),
            },
        )

    names = [_get(f, "name") for f in features]

    if "River Loddon" in names and "The Loddon" in names:
        ok = len(merged) == 1 and _get(merged[0], "ways") == 2
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "alias", "ok": bool(ok)})

    if names.count("R") == 2 and len(features) == 2:
        if len(merged) == 1:
            ok = _get(merged[0], "ways") == 2
            emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "contiguous", "ok": bool(ok)})
        else:
            emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "distant", "ok": len(merged) == 2})
            if len(merged) == 2:
                ok = (
                    _get(merged[0], "key") == _get(merged[1], "key")
                    and _get(merged[0], "uid") != _get(merged[1], "uid")
                )
                emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "unique_uid", "ok": bool(ok)})

    if set(x for x in names if x is not None) == {"A", "B"}:
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "different", "ok": len(merged) == 2})

    if any(x == "Волга" for x in names):
        ok = len(merged) == 1 and _get(merged[0], "kind") == "river"
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "kind_priority", "ok": bool(ok)})

    if near is not None and names.count("T") == 2 and merged:
        tags = _get(merged[0], "tags", {}) or {}
        ok = len(merged) == 1 and tags.get("tidal") == "yes"
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "near_tags", "ok": bool(ok)})

    if near is None and names.count("C") == 2 and merged:
        tags = _get(merged[0], "tags", {}) or {}
        ok = len(merged) == 1 and tags.get("tidal") == "yes" and "tunnel" not in tags
        emit("WATER.MERGE.CASE", req=["REQ-0004"], detail={"case": "common_tags", "ok": bool(ok)})


def prove_is_hidden(args, result):
    emit(
        "WATER.HIDDEN",
        req=["REQ-0003"],
        detail={"hidden": bool(result)},
    )


def prove_relation_ways(args, result):
    ways = result if isinstance(result, list) else []
    tags = (_get(ways[0], "tags", {}) or {}) if ways else {}
    takes_name = (
        len(ways) == 1
        and tags.get("name") == "Тест"
        and str(tags.get("_rel")) == "99"
    )
    ids = [_get(w, "id") for w in ways]
    far_dropped = ids == [1]
    emit(
        "WATER.RELATION.WAYS",
        req=["REQ-0005"],
        detail={
            "count": len(ways),
            "takes_name": bool(takes_name),
            "far_dropped": bool(far_dropped),
        },
    )


def prove_find_confluences(args, result):
    features = args.get("features") or []
    res = result if isinstance(result, dict) else {}
    counts = [len(v) for v in res.values() if isinstance(v, list)]
    max_count = max(counts) if counts else 0
    total = sum(counts)
    kinds = {
        item.get("kind")
        for items in res.values()
        if isinstance(items, list)
        for item in items
        if isinstance(item, dict)
    }
    has_canal_junction = "canal_junction" in kinds
    all_sorted = True
    for items in res.values():
        if not isinstance(items, list):
            continue
        distances = [_num(it.get("dist_m")) for it in items if isinstance(it, dict)]
        distances = [d for d in distances if d is not None]
        if distances != sorted(distances):
            all_sorted = False
            break

    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0006"],
        detail={
            "total": total,
            "max_count": max_count,
            "has_canal_junction": bool(has_canal_junction),
            "all_sorted": bool(all_sorted),
        },
    )

    names = {_get(f, "name") for f in features}
    if names == {"A", "B"}:
        if max_count >= 2:
            emit(
                "WATER.CONFLUENCE.CASE",
                req=["REQ-0006"],
                detail={"case": "ab_two", "count": max_count},
            )
        else:
            emit(
                "WATER.CONFLUENCE.CASE",
                req=["REQ-0006"],
                detail={"case": "ab_one", "count": max_count},
            )

    if len(features) > 5:
        emit(
            "WATER.CONFLUENCE.CAP",
            req=["REQ-0006"],
            detail={"ok": max_count <= 5, "max_count": max_count},
        )


def _point_value(grid, x, y):
    z = grid.point_value(float(x), float(y))
    try:
        if z is None or math.isnan(float(z)):
            return None
        return float(z)
    except Exception:
        return None


def _expected_mouth_width_from_tangent(feature, site_xy, grid, epsg, radius, flow_chosen):
    import numpy as np
    from pyproj import Transformer

    coords = list(_get(feature, "coords", []) or [])
    if len(coords) < 2:
        return None
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
    lons = [float(c[0]) for c in coords]
    lats = [float(c[1]) for c in coords]
    xs, ys = tr.transform(lons, lats)
    pts = np.column_stack([
        np.array(xs, dtype=float) - float(site_xy[0]),
        np.array(ys, dtype=float) - float(site_xy[1]),
    ])

    R = float(radius)
    crossings = []
    for k in range(len(pts) - 1):
        a = pts[k]
        b = pts[k + 1]
        d = b - a
        A = float(np.dot(d, d))
        if A <= 1e-12:
            continue
        B = float(2.0 * np.dot(a, d))
        C = float(np.dot(a, a) - R * R)
        disc = B * B - 4.0 * A * C
        if disc < -1e-9:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        for t in ((-B - root) / (2.0 * A), (-B + root) / (2.0 * A)):
            if -1e-6 <= t <= 1.0 + 1e-6:
                tt = min(1.0, max(0.0, t))
                pt = a + d * tt
                tangent = d / math.sqrt(A)
                crossings.append((pt, tangent))

    if not crossings:
        return None
    if flow_chosen == "downstream_toward_start":
        exit_pt, tangent = crossings[0]
    else:
        exit_pt, tangent = crossings[-1]

    normal = np.array([-tangent[1], tangent[0]], dtype=float)
    z0 = _point_value(grid, float(site_xy[0]) + float(exit_pt[0]),
                      float(site_xy[1]) + float(exit_pt[1]))
    if z0 is None:
        return None

    total = 0.0
    for sign in (1.0, -1.0):
        half = 0.0
        for step in range(1, 61):
            dist = 50.0 * step
            rel = exit_pt + normal * sign * dist
            z = _point_value(grid, float(site_xy[0]) + float(rel[0]),
                             float(site_xy[1]) + float(rel[1]))
            if z is None:
                break
            if z - z0 > 20.0:
                half = dist
                break
            half = dist
        total += half
    return total


def prove_measure_feature(args, result):
    if result is None:
        return

    feature = args.get("feature")
    site_xy = args.get("site_xy")
    grid = args.get("grid")
    epsg = args.get("epsg") or 32630
    radius = args.get("meso_radius_m") or 8000.0

    name = _get(result, "name")
    kind = _get(result, "kind")
    geom = _get(result, "geom", "line")
    visible = _get(result, "visible")
    hidden_share = _num(_get(result, "hidden_share"))
    flow_chosen = _get(result, "flow_chosen")
    flow_rule = _get(result, "flow_rule")
    flow_conf = _get(result, "flow_confidence")
    dem_slope = _num(_get(result, "dem_slope_m_per_km"))
    dem_snr = _num(_get(result, "dem_slope_snr"))
    mouth = _get(result, "water_mouth")

    if flow_chosen is not None:
        flow_pair_ok = flow_rule is not None and flow_conf in {"low", "medium", "high"}
    elif flow_rule is not None:
        flow_pair_ok = flow_conf in {"low", "medium", "high"}
    else:
        flow_pair_ok = True

    dem_pair_ok = (dem_slope is None) or (dem_snr is not None)

    waterbody_clean = True
    if geom == "area":
        waterbody_clean = (
            _get(result, "in_mountain") is None
            and _get(result, "out_mountain") is None
            and _get(result, "bend") is None
            and _get(result, "flow_chosen") is None
            and _get(result, "water_mouth") is None
            and _get(result, "loop") is None
        )

    emit(
        "WATER.METRIC",
        req=["REQ-0003", "REQ-0007", "REQ-0008"],
        detail={
            "name": name,
            "kind": kind,
            "geom": geom,
            "visible": visible,
            "hidden_share": hidden_share,
            "tidal": _get(result, "tidal"),
            "tidal_source": _get(result, "tidal_source"),
            "flow_rule": flow_rule,
            "flow_confidence": flow_conf,
            "flow_chosen": flow_chosen,
            "flow_pair_ok": bool(flow_pair_ok),
            "dem_measured": dem_slope is not None,
            "dem_pair_ok": bool(dem_pair_ok),
            "waterbody_clean": bool(waterbody_clean),
        },
    )

    if name == "PROBE-MOUTH-TANGENT" and isinstance(mouth, dict) and grid is not None:
        actual = _num(mouth.get("width_m"))
        expected = None
        try:
            expected = _expected_mouth_width_from_tangent(
                feature, site_xy, grid, epsg, radius, flow_chosen
            )
        except Exception:
            expected = None
        ok = (
            actual is not None
            and expected is not None
            and abs(actual - expected) <= 10.0
        )
        emit(
            "WATER.MOUTH.TANGENT",
            req=["REQ-0001"],
            detail={
                "actual_width_m": actual,
                "expected_width_m": expected,
                "width_matches_tangent": bool(ok),
            },
        )


def _waterbody_clean(metric):
    return (
        _get(metric, "geom", "line") != "area"
        or (
            _get(metric, "in_mountain") is None
            and _get(metric, "out_mountain") is None
            and _get(metric, "bend") is None
            and _get(metric, "flow_chosen") is None
            and _get(metric, "water_mouth") is None
            and _get(metric, "loop") is None
        )
    )


def prove_measure_water(args, result):
    metrics = result if isinstance(result, list) else []
    radius = _num(args.get("radius_m")) or 8000.0

    keys = [
        (str(_get(m, "name") or _get(m, "id")), str(_get(m, "geom", "line")))
        for m in metrics
    ]
    duplicate_names = len(keys) != len(set(keys))

    dist_ok = True
    hidden_consistent = True
    waterbody_clean = True
    has_area = False

    for m in metrics:
        nearest = _num(_get(m, "nearest_m"))
        if nearest is None or nearest < 0.0 or nearest > radius + 1.0:
            dist_ok = False
        share = _num(_get(m, "hidden_share"))
        visible = _get(m, "visible")
        if share is not None and share >= 0.8 and visible is not False:
            hidden_consistent = False
        if visible is False and (share is None or share < 0.8):
            hidden_consistent = False
        if _get(m, "geom", "line") == "area":
            has_area = True
        if not _waterbody_clean(m):
            waterbody_clean = False

    emit(
        "WATER.MEASURE",
        req=["REQ-0008"],
        detail={
            "count": len(metrics),
            "duplicate_names": bool(duplicate_names),
            "dist_ok": bool(dist_ok),
            "has_area": bool(has_area),
            "waterbody_clean": bool(waterbody_clean),
            "hidden_consistent": bool(hidden_consistent),
        },
    )


def prove_resolve_tidal_by_reach(args, result):
    metrics = args.get("metrics") or []
    no_wide = False
    known_limit = False
    for m in metrics:
        reason = _get(m, "tidal_reason")
        if reason == "no_wide_payload":
            no_wide = True
        if _get(m, "tidal") is True and _get(m, "tidal_source") == "known_limit":
            known_limit = True
    emit(
        "WATER.TIDAL.REACH",
        req=["REQ-0007"],
        detail={
            "has_no_wide": bool(no_wide),
            "has_known_limit": bool(known_limit),
        },
    )


def prove_ask(args, result):
    query = str(args.get("query") or "")
    payload = result if isinstance(result, dict) else {}
    elements = payload.get("elements") if isinstance(payload.get("elements"), list) else []
    empty = len(elements) == 0

    if "PROBE_ASK_ALL_EMPTY" in query:
        if empty:
            emit(
                "WATER.ASK.ALL_EMPTY_OK",
                req=["REQ-0010"],
                detail={"empty": True},
            )
    elif "PROBE_ASK_ONE_EMPTY" in query:
        if empty:
            emit(
                "WATER.ASK.BAD_EMPTY",
                req=["REQ-0010"],
                detail={"empty": True},
            )
    elif "PROBE_ASK_NONEMPTY" in query:
        if not empty:
            emit(
                "WATER.ASK.NONEMPTY_OK",
                req=["REQ-0010"],
                detail={"elements_count": len(elements)},
            )


def prove_validate(args, result):
    pack = args.get("pack") or {}
    violations = result if isinstance(result, list) else []
    codes = [v.get("code") for v in violations if isinstance(v, dict)]

    emit(
        "VALIDATE.SUMMARY",
        req=["REQ-0009"],
        detail={
            "count": len(violations),
            "valid": len(violations) == 0,
        },
    )

    for v in violations:
        if isinstance(v, dict):
            emit(
                "VALIDATE.VIOLATION",
                req=["REQ-0009"],
                detail={
                    "code": v.get("code"),
                    "path": v.get("path"),
                },
            )

    marker = ((pack.get("query") or {}).get("input") if isinstance(pack, dict) else None)
    case_map = {
        "PROBE_I07_PARTIAL_HIDDEN": "i07_partial_hidden",
        "PROBE_I07_SHALLOW_ANGLE": "i07_shallow_angle",
        "PROBE_I05_LOW_TURN": "i05_low_turn",
        "PROBE_I05_LOW_AREA": "i05_low_area",
        "PROBE_I10_NULL_CONF": "i10_null_conf",
        "PROBE_I04_CAPPED2_NOFLAG": "i04_capped2_noflag",
    }
    case = case_map.get(marker)
    if case is not None:
        code_set = set(codes)
        emit(
            "VALIDATE.PROBE",
            req=["REQ-0009"],
            detail={
                "case": case,
                "has_i07": "I-07" in code_set,
                "has_i05": "I-05" in code_set,
                "has_i10": "I-10" in code_set,
                "has_i04": "I-04" in code_set,
            },
        )


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:relation_ways": prove_relation_ways,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_resolve_tidal_by_reach": prove_resolve_tidal_by_reach,
    "geosite.water:_ask": prove_ask,
    "geosite.validate:validate": prove_validate,
}
>>>

<<<FILE test_scenario.py
from __future__ import annotations

import copy
import math


def _base_pack(marker: str) -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": marker, "kind": "point", "resolved_by": "probe"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {
            "facing_true_deg": 180.0,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "model",
            "confidence": "low",
            "near_boundary": False,
        },
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [
            {
                "mountain": "子",
                "from_deg": 352.5,
                "to_deg": 7.5,
                "rings": [
                    {
                        "r_km": [2.0, 8.0],
                        "max_rel_elev_m": 10.0,
                        "mean_rel_elev_m": 2.0,
                        "horizon_deg": 0.5,
                        "hill_share": 0.2,
                        "water_share": None,
                        "peaks": [],
                    }
                ],
            }
        ],
        "four_spirits": {
            "tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "dragon_vs_tiger": 1.0,
        },
        "water": [
            {
                "id": "osm-A-river",
                "name": "A",
                "kind": "river",
                "nearest_m": 500.0,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "bend": "outer",
                "crossings_2km": 2,
                "crossing_angle_deg": 90.0,
                "loop": None,
                "confluences": [],
                "flow_chosen": "downstream_toward_end",
                "flow_rule": 1,
                "flow_confidence": "high",
                "water_mouth": None,
            }
        ],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def test_probe_validate_invariant_edge_cases():
    from geosite import validate as V

    p = _base_pack("PROBE_I07_PARTIAL_HIDDEN")
    w = p["water"][0]
    w["visible"] = True
    w["hidden_share"] = 0.1
    w["crossings_2km"] = 2
    w["crossing_angle_deg"] = 90.0
    w["out_mountain"] = w["in_mountain"]
    V.validate(p)

    p = _base_pack("PROBE_I07_SHALLOW_ANGLE")
    w = p["water"][0]
    w["visible"] = True
    w["crossings_2km"] = 2
    w["crossing_angle_deg"] = 10.0
    w["out_mountain"] = w["in_mountain"]
    V.validate(p)

    p = _base_pack("PROBE_I05_LOW_TURN")
    p["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "turn_deg": 90.0,
        "area_k": 1.0,
    }
    V.validate(p)

    p = _base_pack("PROBE_I05_LOW_AREA")
    p["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "turn_deg": 360.0,
        "area_k": 0.01,
    }
    V.validate(p)

    p = _base_pack("PROBE_I10_NULL_CONF")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.01,
        "enclosure": 0.01,
        "closure_confidence": None,
        "width_m": 100.0,
        "left_hill_m": 1.0,
        "right_hill_m": 1.0,
        "width_capped": False,
        "capped_sides": 0,
    }
    V.validate(p)

    p = _base_pack("PROBE_I04_CAPPED2_NOFLAG")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "enclosure": 0.4,
        "closure_confidence": "low",
        "width_m": 4000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
        "width_capped": False,
        "capped_sides": 2,
    }
    V.validate(p)


def test_probe_ask_empty_and_nonempty(monkeypatch):
    import urllib.error
    from geosite import water

    class Resp:
        def __init__(self, payload: bytes):
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return self.payload

    monkeypatch.setattr(water.time, "sleep", lambda *a, **k: None)

    def all_empty(req, timeout=0):
        return Resp(b'{"elements": []}')

    monkeypatch.setattr(water.urllib.request, "urlopen", all_empty)
    try:
        water._ask("PROBE_ASK_ALL_EMPTY", retries=1, timeout=1)
    except Exception:
        pass

    def one_empty_others_fail(req, timeout=0):
        url = getattr(req, "full_url", str(req))
        if "maps.mail.ru" in url:
            return Resp(b'{"elements": []}')
        raise urllib.error.URLError("probe mirror down")

    monkeypatch.setattr(water.urllib.request, "urlopen", one_empty_others_fail)
    try:
        water._ask("PROBE_ASK_ONE_EMPTY", retries=1, timeout=1)
    except Exception:
        pass

    def first_nonempty(req, timeout=0):
        return Resp(b'{"elements": [{"type": "way", "id": 1}]}')

    monkeypatch.setattr(water.urllib.request, "urlopen", first_nonempty)
    try:
        water._ask("PROBE_ASK_NONEMPTY", retries=1, timeout=1)
    except Exception:
        pass


def _site():
    import numpy as np
    from pyproj import Transformer

    lat, lon = 51.5138, -0.0984
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(lon, lat)
    return lat, lon, np.array([x0, y0], dtype=float)


def _lonlat_from_relative(site_xy, points):
    from pyproj import Transformer

    inv = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    out = []
    for dx, dy in points:
        lon, lat = inv.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        out.append((lon, lat))
    return out


def test_probe_mouth_profile_tangent():
    import numpy as np
    from affine import Affine
    from geosite import water
    from geosite.dem import DemGrid

    lat, lon, site_xy = _site()
    n, res = 241, 100.0
    half = n * res / 2.0
    x_origin = float(site_xy[0] - half)
    y_top = float(site_xy[1] + half)

    cols = np.arange(n, dtype=float)
    rows = np.arange(n, dtype=float)
    xs = x_origin + (cols + 0.5) * res
    ys = y_top - (rows + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)

    rx = xx - float(site_xy[0]) - 8000.0
    ry = yy - float(site_xy[1])
    nx = 3000.0 / math.hypot(3000.0, 1000.0)
    ny = 1000.0 / math.hypot(3000.0, 1000.0)
    along_normal = rx * nx + ry * ny
    z = 100.0 + np.maximum(0.0, np.abs(along_normal) - 200.0) * 0.2

    grid = DemGrid(
        z.astype("float32"),
        Affine(res, 0.0, x_origin, 0.0, -res, y_top),
        "EPSG:32630",
        res,
    )

    rel = [
        (-8200.0, 1000.0),
        (-1000.0, 1000.0),
        (1000.0, -1000.0),
        (7000.0, 3000.0),
        (8000.0, 0.0),
        (8200.0, -600.0),
    ]
    coords = _lonlat_from_relative(site_xy, rel)
    feature = water.MergedLine(
        "osm-probe-mouth-river",
        "PROBE-MOUTH-TANGENT",
        "river",
        coords,
        1,
        False,
        0.0,
        uid="probe-mouth",
        tags={"waterway": "river", "tidal": "yes"},
        geom="line",
    )

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=32630,
        grid=grid,
        meso_radius_m=8000.0,
    )


def test_probe_dem_regression():
    import numpy as np
    from affine import Affine
    from geosite import water
    from geosite.dem import DemGrid

    lat, lon, site_xy = _site()
    n, res = 201, 100.0
    half = n * res / 2.0
    x_origin = float(site_xy[0] - half)
    y_top = float(site_xy[1] + half)

    cols = np.arange(n, dtype=float)
    rows = np.arange(n, dtype=float)
    xs = x_origin + (cols + 0.5) * res
    ys = y_top - (rows + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + 0.01 * (xx - float(site_xy[0]))

    grid = DemGrid(
        z.astype("float32"),
        Affine(res, 0.0, x_origin, 0.0, -res, y_top),
        "EPSG:32630",
        res,
    )

    rel = [(float(x), 0.0) for x in range(-5000, 5001, 500)]
    coords = _lonlat_from_relative(site_xy, rel)
    feature = water.MergedLine(
        "osm-probe-dem-river",
        "PROBE-DEM",
        "river",
        coords,
        1,
        False,
        0.0,
        uid="probe-dem",
        tags={"waterway": "river"},
        geom="line",
    )

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=32630,
        grid=grid,
    )


def test_probe_area_metric():
    from geosite import water

    lat, lon, site_xy = _site()
    rel = [
        (-200.0, -200.0),
        (200.0, -200.0),
        (200.0, 200.0),
        (-200.0, 200.0),
        (-200.0, -200.0),
    ]
    coords = _lonlat_from_relative(site_xy, rel)
    feature = water.MergedLine(
        "osm-probe-area-lake",
        "PROBE-AREA",
        "lake",
        coords,
        1,
        False,
        0.0,
        uid="probe-area",
        tags={"natural": "water"},
        geom="area",
    )

    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=32630,
        grid=None,
    )
>>>

<<<FILE bugs.json
{
  "REQ-0001#C4": "measure_feature передаёт в _water_mouth направление от ближайшей вершины русла к точке выхода, а не местное направление течения в точке выхода; профиль строится не поперёк течения.",
  "REQ-0009#C3": "I-07 пропускает видимую реку с ненулевым hidden_share<0.8: условие `not water.get('hidden_share')` исключает любой слой скрытости, хотя исключение по документации только при hidden_share≥0.8 или visible=false.",
  "REQ-0009#C4": "I-07 дополнительно требует crossing_angle_deg≥30, хотя такого исключения в docs/calc/invariants.md нет.",
  "REQ-0009#C5": "I-05 проверяет недостаточный поворот и недостаточную площадь через AND: при хорошей площади и повороте<180° нарушение не выдаётся, хотя оба условия обязательны.",
  "REQ-0009#C6": "I-05 не выдаёт нарушение при недостаточной площади кольца, если поворот≥180°, из-за условия AND.",
  "REQ-0009#C7": "I-10 считает наличие ключа confidence достаточным даже при значении null; парная уверенность фактически отсутствует, но нарушение не выдаётся.",
  "REQ-0009#C8": "I-04 проверяет только width_capped=true вместе с capped_sides≥2 и не ловит capped_sides=2 с заданным closure_index при width_capped=false, хотя по документу при двух упёршихся сторонах closure_index обязан быть null.",
  "REQ-0010#C3": "_ask принимает пустой ответ, полученный хотя бы от одного зеркала, если остальные зеркала завершились ошибкой; docstring обещает принимать пустой ответ только после пустого ответа всех зеркал."
}
>>>
