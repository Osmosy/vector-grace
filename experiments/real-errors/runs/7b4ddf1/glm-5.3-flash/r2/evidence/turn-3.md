<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 100364, "completion_tokens": 9619, "total_tokens": 109983, "prompt_tokens_details": {"cached_tokens": 89600}, "completion_tokens_details": {"reasoning_tokens": 261}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0091121, "allowance": 0.0091121, "tokens": {"input": 10764, "output": 9619, "reasoning": 261, "cache_read": 89600, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Река в OSM разрезана на десятки ways: перед измерением куски склеиваются по нормализованному имени (соседние концы с разрывом в пределах порога — одна линия); разные водотоки не склеиваются; «River X» и «The X» — один водоток; uid кусков одной реки уникальны.",
    "source": "README.md, раздел «Вода»; docs/calc/rivers.md; tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "склейка состоялась: линия собрана более чем из одного куска, uid всех линий уникальны",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.has_multi": true, "detail.uids_unique": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "далёкие куски одного имени остаются отдельными линиями",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.n_in_names": 1, "detail.n_lines": 2}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "разные имена не склеиваются",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.n_in_names": 2, "detail.n_lines": 2}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "«River X»/«The X» дают одну линию из двух кусков",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.n_in_names": 2, "detail.n_lines": 1, "detail.has_multi": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Скрытая вода: линия с hidden_share >= 0.8 — вид culvert и visible: false; частично засыпанная река (hidden_share < 0.8) остаётся рекой и видимой.",
    "source": "README.md, раздел «Скрытая вода»; src/geosite/water.py (E-012); tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "полностью подземная линия: culvert и невидима",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.is_culvert": true, "detail.visible": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "поверхностная линия: не culvert и видима",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.is_culvert": false, "detail.visible": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "hidden_share < 0.8 не делает линию culvert",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.is_culvert": false, "detail.hidden_share": {"lt": 0.8}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "У трубы (culvert) течения нет: flow_rule = 0 и flow_chosen = null, каким бы путём линия трубой ни стала (тег куска или доля скрытого).",
    "source": "README.md (направление течения); src/geosite/water.py (E-012); tests/test_water.py::test_culvert_gets_no_flow_rule",
    "claims": [
      {
        "id": "C1",
        "text": "у culvert правило 0 и направление не выбрано",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.is_culvert": true, "detail.flow_rule": 0, "detail.flow_chosen": {"eq": null}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "у culvert не бывает иного правила",
        "expect": [
          {"none": {"event": "WATER.MEASURED", "detail.is_culvert": true, "detail.flow_rule": {"ne": 0}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Приливность по тегу OSM: tidal=yes у куска у участка даёт tidal: true, tidal_source: osm_tag, направление выбрано правилом 2 (решает OSM).",
    "source": "README.md (приливность; «направление выбрано правилом 2»); src/geosite/water.py (W5); tests/test_water.py::test_tidal_tag_reaches_flow_rule",
    "claims": [
      {
        "id": "C1",
        "text": "тег tidal=yes даёт правило 2 и источник osm_tag",
        "expect": [
          {"match": {"event": "WATER.MEASURED", "detail.tidal": true, "detail.tidal_source": "osm_tag", "detail.flow_rule": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "приливная по тегу вода не получает иного правила",
        "expect": [
          {"none": {"event": "WATER.MEASURED", "detail.tidal": true, "detail.tidal_source": "osm_tag", "detail.flow_rule": {"ne": 2}}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Петля — свойство русла, а не участка: ratio = длина по руслу / разрыв >= 3, накопленный поворот >= 180 градусов, площадь кольца >= 0.05*gap^2; положение участка — отдельное поле site_position и на is_loop не влияет.",
    "source": "README.md («Петля или изгиб»); docs/calc/invariants.md I-05; tests/test_water.py (R4)",
    "claims": [
      {
        "id": "C1",
        "text": "есть распознанная петля",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.is_loop": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "на прямой реке петли нет",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.present": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "флаг is_loop всегда согласован с тремя порогами",
        "expect": [
          {"none": {"event": "LOOP.DONE", "detail.loop_criteria_ok": false}}
        ]
      },
      {
        "id": "C4",
        "text": "у петли определено site_position (внутри кольца)",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.is_loop": true, "detail.site_position": "inside"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Водные врата: ширина — до подъёма борта на 20 м, предел 3 км на сторону; обе стороны в пределе — closure_index null, причина flat_valley; уверенность low при упоре в предел или enclosure < 0.05, high при enclosure >= 0.2; одна сторона в пределе — width_capped: true и low.",
    "source": "docs/calc/water_mouth.md; README.md (водные врата); tests/test_water.py (W1)",
    "claims": [
      {
        "id": "C1",
        "text": "плоская котловина: индекс null, причина flat_valley, обе стороны в пределе",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_reason": "flat_valley", "detail.closure_index": {"eq": null}, "detail.capped_sides": 2}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "V-долина: борта найдены, индекс высокий, без флага предела",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": 0, "detail.closure_index": {"gte": 0.7}, "detail.width_capped": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "индекс не задаётся, когда обе стороны упёрлись в предел",
        "expect": [
          {"none": {"event": "MOUTH.DONE", "detail.closure_index": {"ne": null}, "detail.capped_sides": {"gte": 2}}}
        ]
      },
      {
        "id": "C4",
        "text": "enclosure >= 0.2 даёт уверенность high",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_confidence": "high", "detail.enclosure": {"gte": 0.2}}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "одна сторона в пределе: width_capped true и уверенность low",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_sides": 1, "detail.width_capped": true, "detail.closure_confidence": "low"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Слияния: точки пересечения и общие узлы разных водотоков; куски одной реки не считаются слиянием; близкие точки схлопываются в одну запись; на линию не больше 5 ближайших слияний; контуры водоёмов не участвуют.",
    "source": "README.md (слияния); src/geosite/water.py (W3, E-014, E-017); tests/test_water.py (W3)",
    "claims": [
      {
        "id": "C1",
        "text": "слияния находятся",
        "expect": [
          {"match": {"event": "CONF.DONE", "detail.n": {"gte": 1}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "река не «впадает сама в себя»: пар внутри одной реки нет",
        "expect": [
          {"none": {"event": "CONF.DONE", "detail.same_river_pairs": {"gt": 0}}}
        ]
      },
      {
        "id": "C3",
        "text": "на линию не больше 5 слияний, и предел достигается",
        "expect": [
          {"none": {"event": "CONF.DONE", "detail.max_per_uid": {"gt": 5}}},
          {"match": {"event": "CONF.DONE", "detail.max_per_uid": 5}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Резка линии окном сохраняет границу круга точкой пересечения: край куска, пересекающего предел, лежит на радиусе (в пределах 1 м), а не на последнем узле внутри круга.",
    "source": "src/geosite/water.py clip_near (E-011); tests/test_water.py::test_clip_near_keeps_boundary_points",
    "claims": [
      {
        "id": "C1",
        "text": "край куска у границы — точно на радиусе",
        "expect": [
          {"none": {"event": "CLIP.DONE", "detail.boundary_err": {"gt": 1.0}}},
          {"match": {"event": "CLIP.DONE", "detail.boundary_err": {"lte": 1.0}, "detail.n_pieces": {"gte": 1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Одна река — одна запись: остаётся кусок, покрывающий больше всего русла в радиусе участка (при равенстве — ближайший), а не ближний обрывок; число кусков пишется в pieces.",
    "source": "README.md (Темза … pieces); src/geosite/water.py (E-014); tests/test_water.py",
    "claims": [
      {
        "id": "C1",
        "text": "многокусковая река схлопывается в одну запись с pieces > 1",
        "expect": [
          {"match": {"event": "ONEENTRY.DONE", "detail.multi_piece": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "из двух кусков сохранён тот, что покрывает больше русла (дальний длинный, а не ближний обрывок)",
        "expect": [
          {"match": {"event": "ONEENTRY.DONE", "detail.probe_had_near": true, "detail.probe_nearest": {"gte": 4000}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "I-07: у видимого проходящего водотока in_mountain не совпадает с out_mountain. Исключения записаны явно и исчерпывающе: водоток скрыт (hidden_share >= 0.8 или visible: false), есть петля, пересечений круга меньше двух.",
    "source": "docs/calc/invariants.md I-07 (R2); tests/test_validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "одинаковые горы у видимой проходящей реки — нарушение I-07",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.i07": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "скрытая вода с одинаковыми горами — исключение, нарушения нет",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.same_mtn_hidden": true, "detail.i07": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "частично скрытая река (0 < hidden_share < 0.8, видимая) с одинаковыми горами — нарушение I-07: исключение по документу только для скрытой воды",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.same_mtn_partial_hidden": true, "detail.i07": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "петля — исключение",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.same_mtn_looped": true, "detail.i07": false}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "меньше двух пересечений — исключение",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.same_mtn_few_crossings": true, "detail.i07": false}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "видимая проходящая река дальше 3 км с одинаковыми горами — нарушение I-07: документ не ограничивает правило расстоянием",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.same_mtn_far": true, "detail.i07": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "I-05: запись «петля» обязана иметь отношение и пороги — ratio >= 3 вместе с поворотом русла >= 180 градусов и площадью кольца >= 0.05*gap^2; нарушение любого из трёх при заявленной петле — I-05.",
    "source": "docs/calc/invariants.md I-05; README.md («петля — только при ratio >= 3 вместе с этими двумя условиями»); tests/test_validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "петля без отношения или с ratio < 3 — нарушение I-05",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.i05": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "петля с ratio >= 3, но без поворота >= 180 градусов или без площади — тоже нарушение I-05",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.loop_bad_area": true, "detail.i05": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "I-10: поле с эвристикой несёт парную уверенность (closure_index и enclosure — closure_confidence, flow_chosen — flow_confidence); низкая уверенность звучит в quality.warnings.",
    "source": "docs/calc/invariants.md I-10; tests/test_validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "есть нарушение I-10 (низкая уверенность без предупреждения)",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.i10": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "closure_index с парной confidence — нарушения нет",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.mouth_has_conf": true, "detail.i10": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "closure_index без парной confidence — I-10",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.mouth_missing_conf": true, "detail.i10": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "I-04/I-12: closure_index не задаётся, когда обе стороны упёрлись в предел; нулевые значения врат запрещены при флаге предела.",
    "source": "docs/calc/invariants.md (I-04, I-12); docs/calc/water_mouth.md; tests/test_validate.py",
    "claims": [
      {
        "id": "C1",
        "text": "I-04 срабатывает на индексе при двух упёртых сторонах",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.i04": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "I-12 срабатывает на нуле при флаге предела",
        "expect": [
          {"match": {"event": "VALIDATE.DONE", "detail.i12": true}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проберы: снимают факты с готовых ответов функций geosite для проверки требований.

Каждый пробер сверяет ответ с входом самостоятельно, не заглядывая в устройство кода.
"""

import numpy as np
from probe import emit


def prove_merge(args, result):
    feats = args.get("features") or []
    lines = result or []
    emit("MERGE.DONE", req=["REQ-0001"], detail={
        "n_in_names": len({f.name for f in feats}),
        "n_lines": len(lines),
        "has_multi": any(getattr(l, "ways", 1) > 1 for l in lines),
        "uids_unique": len({getattr(l, "uid", None) for l in lines}) == len(lines),
    })


def prove_measure(args, result):
    if result is None:
        return
    emit("WATER.MEASURED", req=["REQ-0002", "REQ-0003", "REQ-0004"], detail={
        "kind": result.kind,
        "is_culvert": result.kind == "culvert",
        "visible": result.visible,
        "hidden_share": result.hidden_share,
        "flow_rule": result.flow_rule,
        "flow_chosen": result.flow_chosen,
        "tidal": result.tidal,
        "tidal_source": result.tidal_source,
        "nearest_m": result.nearest_m,
    })


def prove_mouth(args, result):
    if result is None:
        return
    # служебные ключи не трогаем: результат функции не изменяем
    detail = {k: v for k, v in result.items() if k not in ("_x", "_y")}
    emit("MOUTH.DONE", req=["REQ-0006"], detail=detail)


def prove_loop(args, result):
    if result is None:
        emit("LOOP.DONE", req=["REQ-0005"], detail={"present": False})
        return
    detail = dict(result)
    detail["present"] = True
    detail["loop_criteria_ok"] = bool(detail.get("is_loop") == (
        (detail.get("ratio") or 0) >= 3.0
        and (detail.get("turn_deg") or 0) >= 180.0
        and (detail.get("area_k") or 0) >= 0.05))
    emit("LOOP.DONE", req=["REQ-0005"], detail=detail)


def prove_conf(args, result):
    feats = args.get("features") or []
    label_of = {}
    for f in feats:
        uid = getattr(f, "uid", None) or getattr(f, "key", None)
        if uid:
            label_of[uid] = getattr(f, "key", None) or uid
    pairs = 0
    same_river = 0
    max_per = 0
    for uid, items in (result or {}).items():
        max_per = max(max_per, len(items))
        for c in items:
            pairs += 1
            if label_of.get(uid) is not None and label_of[uid] == c.get("with"):
                same_river += 1
    emit("CONF.DONE", req=["REQ-0007"], detail={
        "n": pairs, "same_river_pairs": same_river, "max_per_uid": max_per})


def prove_clip(args, result):
    limit = float(args.get("limit_m"))
    errs = []
    for piece in result or []:
        d0 = float(np.hypot(piece[0][0], piece[0][1]))
        d1 = float(np.hypot(piece[-1][0], piece[-1][1]))
        if max(d0, d1) >= limit - 1.0:
            errs.append(max(abs(d0 - limit), abs(d1 - limit)))
    detail = {"n_pieces": len(result or [])}
    if errs:
        detail["boundary_err"] = round(max(errs), 3)
    emit("CLIP.DONE", req=["REQ-0008"], detail=detail)


def prove_one_entry(args, result):
    metrics = args.get("metrics") or []
    probe_in = [m for m in metrics if (m.name or "").startswith("PROBE")]
    kept = [m for m in (result or []) if (m.name or "").startswith("PROBE")]
    detail = {
        "n": len(result or []),
        "multi_piece": any(getattr(m, "pieces", 1) > 1 for m in (result or [])),
        "probe_had_near": any(m.nearest_m < 1000 for m in probe_in),
    }
    if kept:
        detail["probe_nearest"] = kept[0].nearest_m
    emit("ONEENTRY.DONE", req=["REQ-0009"], detail=detail)


def prove_validate(args, result):
    pack = args.get("pack") or {}
    codes = sorted({v["code"] for v in result})
    waters = pack.get("water") or []

    def same_mtn(w):
        return bool(w.get("in_mountain")) and w.get("in_mountain") == w.get("out_mountain")

    loop_bad_area = False
    mouth_missing_conf = False
    mouth_has_conf = False
    for w in waters:
        lp = w.get("loop") or {}
        if lp and (lp.get("ratio") or 0) >= 3.0 and (lp.get("turn_deg") or 0) >= 180.0 \
                and (lp.get("area_k") or 0) < 0.05:
            loop_bad_area = True
        m = w.get("water_mouth") or {}
        if m.get("closure_index") is not None:
            if "closure_confidence" in m:
                mouth_has_conf = True
            else:
                mouth_missing_conf = True
    emit("VALIDATE.DONE", req=["REQ-0010", "REQ-0011", "REQ-0012", "REQ-0013"], detail={
        "codes": codes,
        "i04": "I-04" in codes,
        "i05": "I-05" in codes,
        "i07": "I-07" in codes,
        "i10": "I-10" in codes,
        "i12": "I-12" in codes,
        "same_mtn_hidden": any(same_mtn(w) and (
            w.get("visible") is False or (w.get("hidden_share") or 0) >= 0.8) for w in waters),
        "same_mtn_partial_hidden": any(same_mtn(w) and w.get("visible") is not False
                                       and 0 < (w.get("hidden_share") or 0) < 0.8 for w in waters),
        "same_mtn_looped": any(same_mtn(w) and w.get("loop") for w in waters),
        "same_mtn_few_crossings": any(same_mtn(w) and (w.get("crossings_2km") or 0) < 2
                                      for w in waters),
        "same_mtn_far": any(same_mtn(w) and (w.get("nearest_m") or 0) >= 3000 for w in waters),
        "loop_bad_area": loop_bad_area,
        "mouth_missing_conf": mouth_missing_conf,
        "mouth_has_conf": mouth_has_conf,
    })


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:find_confluences": prove_conf,
    "geosite.water:clip_near": prove_clip,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.validate:validate": prove_validate,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для проберов: только вызовы кода, без assert."""

import math

import numpy as np
from pyproj import Transformer

from geosite import validate as V
from geosite import water
from geosite.water import Feature, MergedLine, WaterMetrics

EPSG = 32630
TR = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)


def feat(name, coords, kind="river", tags=None, oid=1):
    f = Feature(oid, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{oid}"
    return f


def seg(lon0, lon1, lat=51.5, n=5):
    return [(lon0 + (lon1 - lon0) * k / (n - 1), lat) for k in range(n)]


def test_sc_merge_variants():
    a = feat("R", seg(-0.100, -0.099), oid=1)
    b = feat("R", seg(-0.0991, -0.098), oid=2)
    water.merge_by_name([a, b])                       # соседние: одна линия
    far = feat("R", seg(-0.050, -0.049), oid=3)
    water.merge_by_name([a, far])                     # далёкие: две линии
    water.merge_by_name([feat("AliasA", seg(-0.100, -0.099), oid=4),
                         feat("AliasB", seg(-0.0991, -0.098), oid=5)])   # разные имена
    water.merge_by_name([feat("River Probe", seg(-0.100, -0.099), oid=6),
                         feat("The Probe", seg(-0.0991, -0.098), oid=7)])  # псевдонимы


def test_sc_culvert_visibility():
    site = np.array(TR.transform(-0.100, 51.500))
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    buried = MergedLine("osm-buried", "Buried", "river", coords, 3, False,
                        hidden_share=0.95, tags={"waterway": "river"})
    mixed = MergedLine("osm-mixed", "Mixed", "river", coords, 2, False,
                       hidden_share=0.10, tags={"waterway": "river"})
    water.measure_feature(buried, site_xy=site, lat=51.500, lon=-0.100, epsg=EPSG, grid=None)
    water.measure_feature(mixed, site_xy=site, lat=51.500, lon=-0.100, epsg=EPSG, grid=None)


def test_sc_tidal_tag():
    f = feat("Т", seg(-0.100, -0.097), tags={"waterway": "river", "tidal": "yes"}, oid=8)
    merged = water.merge_by_name([f], near=(51.50, -0.10))
    site = np.array(TR.transform(-0.100, 51.500))
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10, epsg=EPSG, grid=None)


def test_sc_loop():
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    water._detect_loop(pts)
    water._detect_loop(np.array([[x, 0.0] for x in range(0, 10000, 100)]))


def _grid(z, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    n = z.shape[0]
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   f"EPSG:{EPSG}", res)


def test_sc_mouth():
    n = 141
    coords = (np.arange(n) + 0.5) * 50.0
    xx, yy = np.meshgrid(coords, coords)
    center = n * 50.0 / 2.0
    v = _grid(100.0 + np.abs(xx - center) * math.tan(math.radians(30.0)))
    flat = _grid(np.full((n, n), 100.0))
    half = _grid(100.0 + np.maximum(xx - center, 0.0) * math.tan(math.radians(10.0)))
    site = np.array([center, center])
    exit_pt = np.array([0.0, 0.0])
    flow_pt = np.array([0.0, -100.0])
    water._water_mouth(v, exit_pt, flow_pt, site)
    water._water_mouth(flat, exit_pt, flow_pt, site)
    water._water_mouth(half, exit_pt, flow_pt, site)


def test_sc_confluences():
    site = np.array(TR.transform(-0.0975, 51.50))
    main = feat("Main", seg(-0.100, -0.095), oid=11)
    trib = feat("Trib", [(-0.0975, 51.495), (-0.0975, 51.505)], oid=12)
    water.find_confluences([main, trib], site_xy=site, epsg=EPSG)
    river = feat("Cap", seg(-0.12, -0.06), oid=13)
    tribs = [feat(f"T{i}", [(-0.115 + i * 0.01, 51.495), (-0.115 + i * 0.01, 51.505)],
                  oid=20 + i) for i in range(8)]
    water.find_confluences([river] + tribs,
                           site_xy=np.array(TR.transform(-0.10, 51.50)), epsg=EPSG)


def test_sc_clip_boundary():
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def _metric(name, nearest_m, coords):
    return WaterMetrics(
        id=f"osm-{name}", name=name, kind="river", order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[], water_mouth=None,
        outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        flow_chosen=None, flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None, source="osm",
        coords=coords)


def test_sc_one_entry():
    site = np.array(TR.transform(-0.100, 51.500))
    near = _metric("PROBE River", 100.0, [(-0.1005, 51.5), (-0.0995, 51.5)])
    far = _metric("PROBE River", 5000.0, [(-0.050, 51.5), (-0.020, 51.5)])
    water._one_entry_per_name([near, far], site_xy=site, epsg=EPSG, radius_m=8000.0)


def _base_pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午",
                        "sitting_mountain": "子", "source": "model", "confidence": "low",
                        "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0,
                                "mean_rel_elev_m": 2.0, "horizon_deg": 0.5,
                                "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0, "loop": None,
                   "confluences": [], "flow_chosen": "downstream_toward_end",
                   "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def test_sc_validate_i07_exceptions():
    p = _base_pack()
    p["water"][0].update(in_mountain="坤", out_mountain="坤", visible=False,
                         crossings_2km=2, crossing_angle_deg=90.0, nearest_m=500.0)
    V.validate(p)

    p2 = _base_pack()
    p2["water"][0].update(in_mountain="坤", out_mountain="坤",
                          loop={"gap_m": 300.0, "along_m": 2000.0, "ratio": 6.7,
                                "turn_deg": 190.0, "area_k": 0.2},
                          crossings_2km=2, crossing_angle_deg=90.0, nearest_m=500.0)
    V.validate(p2)

    p3 = _base_pack()
    p3["water"][0].update(in_mountain="坤", out_mountain="坤", crossings_2km=0,
                          nearest_m=500.0)
    V.validate(p3)


def test_sc_validate_i07_partial_hidden_and_far():
    p = _base_pack()
    p["water"][0].update(in_mountain="坤", out_mountain="坤", visible=True,
                         hidden_share=0.5, crossings_2km=2, crossing_angle_deg=90.0,
                         nearest_m=500.0)
    V.validate(p)

    p2 = _base_pack()
    p2["water"][0].update(in_mountain="坤", out_mountain="坤", visible=True,
                          crossings_2km=2, crossing_angle_deg=90.0, nearest_m=5000.0)
    V.validate(p2)


def test_sc_validate_i05_area():
    p = _base_pack()
    p["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 1500.0, "ratio": 5.0,
                             "turn_deg": 200.0, "area_k": 0.01}
    V.validate(p)


def test_sc_validate_i10_pair_ok():
    p = _base_pack()
    p["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.01,
                                    "closure_confidence": "low", "width_m": 100.0}
    V.validate(p)
>>>

<<<FILE bugs.json
{
  "REQ-0010#C3": "I-07: исключение «скрытая вода» в коде проверяется как `not water.get('hidden_share')`, поэтому видимая река с частичной подземностью (0 < hidden_share < 0.8) и одинаковыми горами входа/выхода не даёт нарушения. По docs/calc/invariants.md исключение — только скрытая вода (hidden_share >= 0.8 или visible: false).",
  "REQ-0010#C6": "I-07: код дополнительно требует nearest_m < 3000 и crossing_angle_deg >= 30. В docs/calc/invariants.md список исключений записан как исчерпывающий (скрытая вода, петля, меньше двух пересечений) — ограничений расстоянием и углом в правиле нет, поэтому дальняя видимая проходящая река с одинаковыми горами проходит без нарушения.",
  "REQ-0011#C2": "I-05: при ratio >= 3 код не проверяет поворот >= 180 градусов и площадь >= 0.05*gap^2 (ветка срабатывает только когда поворот < 180 градусов И площадь мала одновременно). Петля с ratio 5, поворотом 200 градусов и area_k 0.01 не даёт нарушения, хотя правило (docs/calc/invariants.md, README) требует все три условия вместе."
}
>>>
