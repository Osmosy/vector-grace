<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 114458, "completion_tokens": 14318, "total_tokens": 128776, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0243277, "allowance": 0.0243277, "tokens": {"input": 114458, "output": 14318, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля признаётся петлёй только при одновременном выполнении трёх условий: ratio = длина русла / разрыв ≥ 3, накопленный поворот русла ≥ 180°, площадь кольца ≥ 0.05·gap². Иначе это изгиб, а не петля: объект не помечается bend_kind='loop'.",
    "source": "README.md, таблица «Что считается по каждой воде», строка «Петля или изгиб»; docs/calc/invariants.md (R4)",
    "claims": [
      {
        "id": "C1",
        "text": "Замкнутая излучина (окружность русла вокруг участка) даёт is_loop=true, запись в loop и bend_kind='loop'.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.is_loop": true, "detail.ratio_gte3": true, "detail.turn_gte180": true, "detail.area_gte_threshold": true}, "min": 1},
          {"match": {"event": "WATER.METRIC", "detail.has_loop": true, "detail.bend_kind": "loop"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Нет противоречивых записей: все три условия выполнены (ratio ≥ 3, поворот ≥ 180°, площадь ≥ порога), но is_loop=false.",
        "expect": [
          {"none": {"event": "WATER.LOOP", "detail.is_loop": false, "detail.ratio_gte3": true, "detail.turn_gte180": true, "detail.area_gte_threshold": true}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Положение участка относительно излучины — отдельное поле site_position (inside / outside_convex / outside_concave), пишется независимо от того, признана ли излучина петлёй.",
    "source": "README.md, строка «Петля … положение участка — отдельным полем site_position»",
    "claims": [
      {
        "id": "C1",
        "text": "Участок внутри кольца излучины → site_position='inside'.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.site_position": "inside"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Участок снаружи кольца излучины → site_position='outside_convex' или 'outside_concave' (не inside, не пусто при наличии излучины).",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.site_position": {"in": ["outside_convex", "outside_concave"]}, "detail.has_loop": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Водные врата: closure_index монотонно в [0, 1). При capped_sides=2 closure_index=null и closure_reason='flat_valley'. Уверенность: low при любом упоре в предел или enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md, пункты 5–7 и раздел «Предел замера и флаг width_capped»",
    "claims": [
      {
        "id": "C1",
        "text": "Каждый ненулевой closure_index лежит в [0, 1).",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.closure_in_range": true}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.closure_in_range": false}}
        ]
      },
      {
        "id": "C2",
        "text": "При capped_sides=2 closure_index=null и reason='flat_valley'; при capped_sides=1 width_capped=true и уверенность low.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 2, "detail.closure_index": null, "detail.reason": "flat_valley"}, "min": 1},
          {"match": {"event": "WATER.MOUTH", "detail.capped_sides": 1, "detail.width_capped": true, "detail.confidence": "low"}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.capped_sides": 2, "detail.closure_index": {"ne": null}}}
        ]
      },
      {
        "id": "C3",
        "text": "Уверенность согласована с enclosure и упором: расхождений с правилом документа нет.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.confidence_consistent": true}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.confidence_consistent": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Ширина долины — расстояние до подъёма борта на 20 м по профилю шагом 50 м, не дальше 3 км в каждую сторону; упёршаяся сторона даёт полушаирину 3 км. При обоих упёршихся бортах ширина = 6 км.",
    "source": "docs/calc/water_mouth.md, пункты 1–2 и раздел «Предел замера и флаг width_capped»",
    "claims": [
      {
        "id": "C1",
        "text": "При capped_sides=2 ширина равна 6000 м (две стороны по 3 км), не меньше и не больше.",
        "expect": [
          {"match": {"event": "WATER.MOUTH.WIDTH", "detail.capped2_width_6000": true}, "min": 1},
          {"none": {"event": "WATER.MOUTH.WIDTH", "detail.capped2_width_6000": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Ширина не превышает 6000 м (предел замера 3 км + 3 км).",
        "expect": [
          {"match": {"event": "WATER.MOUTH.WIDTH", "detail.width_lte_6000": true}, "min": 1},
          {"none": {"event": "WATER.MOUTH.WIDTH", "detail.width_lte_6000": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Приливность: тег OSM tidal, иначе таблица известных границ, иначе берег в пределах 1 км; нет данных — null, без догадок. У решения пишется источник (tidal_source).",
    "source": "README.md, строка «Приливность»; docs/calc/water.py (G3.4, _resolve_tidal_by_reach)",
    "claims": [
      {
        "id": "C1",
        "text": "У каждой воды с tidal не null заполнен tidal_source; у tidal=null источника-догадки нет.",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.tidal": {"ne": null}, "detail.has_source": true}, "min": 1},
          {"none": {"event": "WATER.TIDAL", "detail.tidal": {"ne": null}, "detail.has_source": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Вода без тега, без записи в таблице и без берега рядом остаётся tidal=null (не выдумывается false).",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.tidal": null}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Приливность по границе из таблицы решается положением вдоль русла, а не по координате: участок ниже границы прилива по течению — tidal=true, источник known_limit.",
    "source": "docs/calc/water.py docstring _resolve_tidal_by_reach; README.md (Кингстон — граница прилива)",
    "claims": [
      {
        "id": "C1",
        "text": "Для русла, проходящего через границу прилива с участком ниже по течению, tidal=true и tidal_source='known_limit'.",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.tidal": true, "detail.tidal_source": "known_limit"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "I-07a/I-07b: совпадение in_mountain и out_mountain у видимого русла объясняется причиной (петля / короткий кусок / касательная / вне круга выборки), которая пишется в same_mountain_reason; причина согласована с length_2km_m и crossing_angle_deg; уверенность направления понижается до low; при «вне круга выборки» горы и направление не пишутся вовсе.",
    "source": "docs/calc/invariants.md, раздел I-07",
    "claims": [
      {
        "id": "C1",
        "text": "Каждая причина согласована с измерениями: 'касательная' только при length ≥ 500 и angle < 30; 'короткий кусок' только при 0 < length < 500; 'вне круга выборки' только при length = 0; 'петля' только при наличии петли.",
        "expect": [
          {"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason_consistent": true}, "min": 1},
          {"none": {"event": "WATER.SAME_MOUNTAIN", "detail.reason_consistent": false}}
        ]
      },
      {
        "id": "C2",
        "text": "При причине «вне круга выборки» in_mountain, out_mountain, flow_chosen и flow_confidence не пишутся (None), а не остаются совпавшими.",
        "expect": [
          {"match": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": "вне круга выборки", "detail.mountains_nulled": true}, "min": 1},
          {"none": {"event": "WATER.SAME_MOUNTAIN", "detail.reason": "вне круга выборки", "detail.mountains_nulled": false}}
        ]
      },
      {
        "id": "C3",
        "text": "Любая причина, кроме «вне круга выборки», понижает уверенность направления до low (записей с high/medium при причине нет).",
        "expect": [
          {"match": {"event": "WATER.SAME_MOUNTAIN", "detail.flow_confidence": "low"}, "min": 1},
          {"none": {"event": "WATER.SAME_MOUNTAIN", "detail.flow_confidence": {"in": ["high", "medium"]}}}
        ]
      },
      {
        "id": "C4",
        "text": "У скрытой воды (hidden_share ≥ 0.8) причина совпадения гор не пишется — скрытая вода вне обеих проверок.",
        "expect": [
          {"none": {"event": "WATER.SAME_MOUNTAIN", "detail.hidden_gte_08": true}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Скрытая вода: труба — свойство всей линии (hidden_share ≥ 0.8 → kind='culvert', visible=false); линия с hidden_share < 0.8 сохраняет исходный вид и остаётся видимой.",
    "source": "README.md, строка «Скрытая вода»; docs/calc/water.py комментарий E-012",
    "claims": [
      {
        "id": "C1",
        "text": "kind='culvert' не встречается у линий с известным hidden_share < 0.8.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.kind": {"ne": "culvert"}, "detail.hidden_share_lt_08": true}, "min": 1},
          {"none": {"event": "WATER.METRIC", "detail.kind": "culvert", "detail.hidden_share_lt_08": true}}
        ]
      },
      {
        "id": "C2",
        "text": "visible согласован с hidden_share: visible=true ⇔ hidden_share < 0.8.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.visible_consistent": true}, "min": 1},
          {"none": {"event": "WATER.METRIC", "detail.visible_consistent": false}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Слияния считаются только между разными водотоками-линиями: река не «впадает» сама в себя, контуры водоёмов (geom='area') в слияниях не участвуют (E-017, I-13).",
    "source": "README.md (E-017); docs/calc/water.py find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "В логе слияний нет самопар и нет участников-контуров.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.participants_distinct": true, "detail.both_lines": true}, "min": 1},
          {"none": {"event": "WATER.CONFLUENCE", "detail.participants_distinct": false}},
          {"none": {"event": "WATER.CONFLUENCE", "detail.both_lines": false}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Одна река — одна запись: после схлопывания у пары (имя, geom) остаётся одна метрика.",
    "source": "docs/calc/water.py docstring _one_entry_per_name (E-014)",
    "claims": [
      {
        "id": "C1",
        "text": "В итоговом списке метрик нет двух записей с одинаковыми именем и geom.",
        "expect": [
          {"match": {"event": "WATER.MERGE.ONE_ENTRY", "detail.groups": {"gte": 1}}, "min": 1},
          {"none": {"event": "WATER.MERGE.ONE_ENTRY", "detail.kept_mismatch": true}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Направление течения выбирается по пяти правилам: 0 — у канала/трубы течения нет (flow_chosen=null); 2 — приливная река (решает OSM, уверенность medium); правила 1, 3, 4, 5 для остальных случаев. У русла заполнены flow_rule (0…5) и пара flow_chosen/flow_confidence (I-10).",
    "source": "README.md, строка «Направление течения»; docs/calc/invariants.md (I-10)",
    "claims": [
      {
        "id": "C1",
        "text": "У линий-русел flow_rule в 0…5; у канала правило 0 и flow_chosen=null.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.is_watercourse": true, "detail.flow_rule_in_range": true}, "min": 1},
          {"match": {"event": "WATER.METRIC", "detail.kind": "canal", "detail.flow_rule": 0, "detail.flow_chosen": null}, "min": 1},
          {"none": {"event": "WATER.METRIC", "detail.is_watercourse": true, "detail.flow_rule_in_range": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Правило 2 (приливная река) даёт направление по OSM с уверенностью medium.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.flow_rule": 2, "detail.flow_chosen": "downstream_toward_end", "detail.flow_confidence": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Пара I-10: flow_chosen и flow_confidence заполнены или отсутствуют одновременно.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.is_watercourse": true, "detail.flow_pair_consistent": true}, "min": 1},
          {"none": {"event": "WATER.METRIC", "detail.is_watercourse": true, "detail.flow_pair_consistent": false}}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Ближайшее расстояние до воды — до ломаной русла в метрах (перпендикуляр к отрезкам, не до вершин).",
    "source": "README.md, строка «Ближайшее расстояние | до ломаной русла, метры»",
    "claims": [
      {
        "id": "C1",
        "text": "Расстояние, пересчитанное независимо (перпендикуляр к отрезкам в UTM), совпадает с nearest_m в пределах 1 м; расхождений больше 1 м нет.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.nearest_m_independent_check": true}, "min": 1},
          {"none": {"event": "WATER.METRIC", "detail.nearest_m_independent_check": false}}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Петля — свойство русла рядом с участком: кандидаты ограничены точками ближе 8 км, чтобы пакет не показывал чужой изгиб дальней части реки.",
    "source": "docs/calc/water.py docstring _detect_loop (R4)",
    "claims": [
      {
        "id": "C1",
        "text": "В сценариях с локальными руслами все точки-кандидаты лежат в круге 8 км.",
        "expect": [
          {"match": {"event": "WATER.LOOP.CAND", "detail.candidates_within_8km": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Вход русла в водоём пишется отдельным списком waterbody_links и не попадает в confluences (E-017).",
    "source": "README.md (waterbody_links); docs/calc/water.py find_waterbody_links",
    "claims": [
      {
        "id": "C1",
        "text": "Записи waterbody_links ссылаются на контуры (geom='area'), а не на русла.",
        "expect": [
          {"match": {"event": "WATER.LINKS", "detail.targets_are_areas": true}, "min": 1},
          {"none": {"event": "WATER.LINKS", "detail.targets_are_areas": false}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Профайеры: снимают доказательства с готовых ответов функций проекта.

Каждая функция вызывается после реального вызова кода и сверяет ответ с входом
независимым путём (свои формулы), ничего в ответе не меняя. Вызов защищён: какой бы
ни была форма аргументов профайлера (словарь, (args, result), один dict с result),
профайер не падает и всегда пишет запись.
"""

from __future__ import annotations

import math

import numpy as np

from probe import emit

WATERCOURSE_KINDS = {"river", "stream", "canal", "culvert"}

# позиционные имена параметров целевых функций (для связывания, если args — кортеж)
POS = {
    "geosite.water._detect_loop": ["pts"],
    "geosite.water.measure_feature": ["feature"],
    "geosite.water._water_mouth": ["grid", "exit_pt", "flow_pt", "site_xy"],
    "geosite.water.measure_water": ["lat", "lon"],
}


def _extract(a, k, target):
    """Достать (args_dict, result) из любой формы вызова профайера."""
    result = k.get("result")
    cargs = k.get("args")
    ckwargs = k.get("kwargs") or {}
    if cargs is None and a:
        if len(a) == 2:
            cargs, result = a[0], a[1]
        elif len(a) == 1:
            cargs, result = a[0], None
        else:
            cargs, result = tuple(a[:-1]), a[-1]
    if isinstance(cargs, dict):
        d = dict(cargs)
        if result is None and "result" in d:
            result = d["result"]
        d.pop("result", None)
        inner = d.pop("kwargs", None)
        if isinstance(inner, dict):
            d.update(inner)
        d.update(ckwargs)
        return d, result
    if isinstance(cargs, (tuple, list)):
        d = dict(ckwargs)
        for name, value in zip(POS.get(target, []), list(cargs)):
            d.setdefault(name, value)
        return d, result
    return dict(ckwargs), result


def _safe(emit_fn):
    def wrapper(*a, **k):
        try:
            return emit_fn(*a, **k)
        except Exception:
            pass
    return wrapper


def _independent_nearest_m(feature, site_xy, crs):
    """Своё расстояние до ломаной: UTM + перпендикуляр к отрезкам, без кода проекта."""
    coords = getattr(feature, "coords", None)
    if not coords or len(coords) < 2 or site_xy is None:
        return None
    try:
        from pyproj import Transformer
        crs_str = f"EPSG:{crs}" if isinstance(crs, int) else str(crs)
        tr = Transformer.from_crs("EPSG:4326", crs_str, always_xy=True)
        xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    except Exception:
        return None
    px, py = float(site_xy[0]), float(site_xy[1])
    best = None
    for i in range(len(xs) - 1):
        ax, ay = xs[i] - px, ys[i] - py
        abx, aby = xs[i + 1] - xs[i], ys[i + 1] - ys[i]
        denom = abx * abx + aby * aby
        t = 0.0 if denom == 0 else max(0.0, min(1.0, -(ax * abx + ay * aby) / denom))
        dist = math.hypot(ax + abx * t, ay + aby * t)
        if best is None or dist < best:
            best = dist
    return best


def prove_loop(*a, **k):
    args, result = _extract(a, k, "geosite.water._detect_loop")
    pts = args.get("pts")
    if result is None:
        emit("WATER.LOOP", req=["REQ-0001"], detail={
            "is_loop": None, "ratio_gte3": False, "turn_gte180": False,
            "area_gte_threshold": False})
    else:
        try:
            ratio = float(result.get("ratio", 0.0))
            turn = float(result.get("turn_deg", 0.0))
            area_k = float(result.get("area_k", 0.0))
            is_loop = bool(result.get("is_loop"))
        except Exception:
            return
        emit("WATER.LOOP", req=["REQ-0001"], detail={
            "is_loop": is_loop,
            "ratio_gte3": ratio >= 3.0,
            "turn_gte180": turn >= 180.0,
            "area_gte_threshold": area_k >= 0.05,
        })
    if pts is not None:
        try:
            p = np.asarray(pts, dtype=float)
            d = np.hypot(p[:, 0], p[:, 1])
            emit("WATER.LOOP.CAND", req=["REQ-0013"], detail={
                "candidates_within_8km": bool(float(d.max()) <= 8000.0 + 1e-6)})
        except Exception:
            pass


def prove_metric(*a, **k):
    args, result = _extract(a, k, "geosite.water.measure_feature")
    if result is None:
        return
    feature = args.get("feature")
    share = getattr(result, "hidden_share", None)
    kind = getattr(result, "kind", None)
    geom = getattr(result, "geom", "line")
    is_wc = geom == "line" and kind in WATERCOURSE_KINDS
    visible = getattr(result, "visible", None)
    d = {
        "id": getattr(result, "id", None),
        "kind": kind,
        "is_watercourse": is_wc,
        "has_loop": getattr(result, "loop", None) is not None,
        "bend_kind": getattr(result, "bend_kind", None),
        "site_position": getattr(result, "site_position", None),
        "hidden_share_lt_08": share is not None and share < 0.8,
        "visible": visible,
        "visible_consistent": (visible is None or visible == ((share or 0.0) < 0.8)),
        "flow_rule": getattr(result, "flow_rule", None),
        "flow_chosen": getattr(result, "flow_chosen", None),
        "flow_confidence": getattr(result, "flow_confidence", None),
    }
    d["flow_rule_in_range"] = d["flow_rule"] in (0, 1, 2, 3, 4, 5)
    d["flow_pair_consistent"] = ((d["flow_chosen"] is None)
                                 == (d["flow_confidence"] is None))
    emit("WATER.METRIC", req=["REQ-0001", "REQ-0002", "REQ-0008", "REQ-0011"], detail=d)

    # REQ-0012: независимый пересчёт ближайшего расстояния
    best = _independent_nearest_m(feature, args.get("site_xy"), args.get("crs"))
    nearest = getattr(result, "nearest_m", None)
    if best is not None and nearest is not None:
        emit("WATER.METRIC", req=["REQ-0012"], detail={
            "id": d["id"],
            "nearest_m": nearest,
            "independent_m": round(best, 2),
            "nearest_m_independent_check": bool(abs(nearest - best) <= 1.0),
        })

    # REQ-0007: причина совпадения гор входа/выхода
    reason = getattr(result, "same_mountain_reason", None)
    if reason is not None:
        length = getattr(result, "length_2km_m", None) or 0.0
        angle = getattr(result, "crossing_angle_deg", None)
        if reason == "петля":
            consistent = getattr(result, "loop", None) is not None
        elif reason == "вне круга выборки":
            consistent = length <= 0.0
        elif reason == "короткий кусок":
            consistent = 0.0 < length < 500.0
        elif reason == "касательная":
            consistent = length >= 500.0 and angle is not None and angle < 30.0
        else:
            consistent = False
        nulled = (getattr(result, "in_mountain", None) is None
                  and getattr(result, "out_mountain", None) is None
                  and d["flow_chosen"] is None and d["flow_confidence"] is None)
        emit("WATER.SAME_MOUNTAIN", req=["REQ-0007"], detail={
            "id": d["id"],
            "reason": reason,
            "length_2km_m": length,
            "crossing_angle_deg": angle,
            "flow_confidence": d["flow_confidence"],
            "hidden_gte_08": share is not None and share >= 0.8,
            "reason_consistent": bool(consistent),
            "mountains_nulled": bool(nulled) if reason == "вне круга выборки" else True,
        })


def prove_mouth(*a, **k):
    args, result = _extract(a, k, "geosite.water._water_mouth")
    if result is None:
        return
    closure = result.get("closure_index")
    enclosure = result.get("enclosure")
    conf = result.get("closure_confidence")
    capped = int(result.get("capped_sides", 0) or 0)
    in_range = closure is None or (isinstance(closure, (int, float))
                                   and 0.0 <= closure < 1.0)
    if enclosure is None:
        expected = "low" if capped > 0 else None
    elif capped > 0 or enclosure < 0.05:
        expected = "low"
    elif enclosure >= 0.2:
        expected = "high"
    else:
        expected = "medium"
    consistent = True if expected is None else (conf == expected)
    emit("WATER.MOUTH", req=["REQ-0003"], detail={
        "closure_index": closure,
        "closure_in_range": bool(in_range),
        "capped_sides": capped,
        "reason": result.get("closure_reason"),
        "width_capped": result.get("width_capped"),
        "confidence": conf,
        "confidence_consistent": bool(consistent),
    })
    width = result.get("width_m")
    emit("WATER.MOUTH.WIDTH", req=["REQ-0004"], detail={
        "width_m": width,
        "capped_sides": capped,
        "capped2_width_6000": bool(capped != 2 or (width is not None
                                                   and abs(width - 6000.0) <= 0.5)),
        "width_lte_6000": bool(width is None or width <= 6000.0 + 1e-6),
    })


def prove_measure_water(*a, **k):
    args, result = _extract(a, k, "geosite.water.measure_water")
    metrics = result if isinstance(result, (list, tuple)) else []
    by_id = {}
    for m in metrics:
        try:
            by_id[m.id] = m
        except Exception:
            pass
    # REQ-0005/0006: приливность
    for m in metrics:
        emit("WATER.TIDAL", req=["REQ-0005", "REQ-0006"], detail={
            "id": getattr(m, "id", None),
            "tidal": getattr(m, "tidal", None),
            "tidal_source": getattr(m, "tidal_source", None),
            "has_source": bool(getattr(m, "tidal_source", None)),
        })
    # REQ-0009: слияния — только разные линии
    for m in metrics:
        for conf in getattr(m, "confluences", None) or []:
            partner = by_id.get(conf.get("with"))
            same_name = (partner is not None
                         and bool(getattr(m, "name", None))
                         and (getattr(partner, "name", None) == getattr(m, "name", None)))
            emit("WATER.CONFLUENCE", req=["REQ-0009"], detail={
                "id": getattr(m, "id", None),
                "with": conf.get("with"),
                "participants_distinct": bool(conf.get("with") != getattr(m, "id", None)
                                              and not same_name),
                "both_lines": bool(getattr(m, "geom", "line") == "line"
                                   and (partner is None
                                        or getattr(partner, "geom", "line") == "line")),
            })
        # REQ-0014: входы в водоёмы
        for link in getattr(m, "waterbody_links", None) or []:
            target = by_id.get(link.get("water"))
            if target is None:
                target = next((c for c in metrics
                               if getattr(c, "name", None) == link.get("water")
                               or getattr(c, "id", None) == link.get("water")), None)
            emit("WATER.LINKS", req=["REQ-0014"], detail={
                "id": getattr(m, "id", None),
                "water": link.get("water"),
                "targets_are_areas": bool(target is None
                                          or getattr(target, "geom", "line") == "area"),
            })
    # REQ-0010: одна запись на (имя, geom)
    groups: dict[str, int] = {}
    for m in metrics:
        key = f"{getattr(m, 'name', None)}|{getattr(m, 'geom', 'line')}"
        groups[key] = groups.get(key, 0) + 1
    emit("WATER.MERGE.ONE_ENTRY", req=["REQ-0010"], detail={
        "groups": len(groups),
        "kept_mismatch": bool(any(v > 1 for v in groups.values())),
    })


PROVE = {
    "geosite.water._detect_loop": prove_loop,
    "geosite.water.measure_feature": prove_metric,
    "geosite.water._water_mouth": prove_mouth,
    "geosite.water.measure_water": prove_measure_water,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: синтетические русла, петли и врата — только вызовы кода, без assert о требованиях."""

from __future__ import annotations

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water

EPSG = 32630
SITE = (51.5138, -0.0984)


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x, y = tr.transform(SITE[1], SITE[0])
    return np.array([x, y])


def _line(points):
    return [(lon, lat) for lat, lon in points]


def _circle_around_site(radius_m, n=240):
    lat_m = 111320.0
    lon_m = 111320.0 * np.cos(np.radians(SITE[0]))
    return [(SITE[1] + radius_m * np.sin(2 * np.pi * i / n) / lon_m,
             SITE[0] + radius_m * np.cos(2 * np.pi * i / n) / lat_m)
            for i in range(n + 1)]


def test_loop_detected_on_closed_circle():
    """Окружность русла вокруг участка: петля, участок внутри."""
    pts = _circle_around_site(1500.0)
    xy = water.to_utm(pts, EPSG) - _site_xy()
    water._detect_loop(xy)
    site = _site_xy()
    f = water.MergedLine("osm-loop", "Loop River", "river", pts, 1, False, 0.0)
    water.measure_feature(f, site_xy=site, lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)


def test_loop_on_ring_away_from_site():
    """Излучина рядом, но участок снаружи её кольца: site_position — outside_*."""
    lat_m = 111320.0
    lon_m = 111320.0 * np.cos(np.radians(SITE[0]))
    center_lat = SITE[0] + 4000.0 / lat_m
    ring = [(SITE[1] + 1500.0 * np.sin(2 * np.pi * i / 240) / lon_m,
             center_lat + 1500.0 * np.cos(2 * np.pi * i / 240) / lat_m)
            for i in range(241)]
    xy = water.to_utm(ring, EPSG) - _site_xy()
    water._detect_loop(xy)
    site = _site_xy()
    f = water.MergedLine("osm-ring", "Ring River", "river", ring, 1, False, 0.0)
    water.measure_feature(f, site_xy=site, lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)


def test_open_arc_is_not_a_loop():
    """Открытая дуга без замыкания — не петля."""
    pts = _circle_around_site(1500.0)[:61]      # четверть окружности
    xy = water.to_utm(pts, EPSG) - _site_xy()
    water._detect_loop(xy)


class _Grid:
    def __init__(self, z, res=50.0):
        self.z = z
        self.res = res

    def point_value(self, x, y):
        i = int(round(x / self.res))
        j = int(round(y / self.res))
        if 0 <= i < self.z.shape[1] and 0 <= j < self.z.shape[0]:
            return float(self.z[j, i])
        return float("nan")


def test_mouth_flat_valley_and_one_capped_side():
    """Плоская сетка: оба борта упёрлись (flat_valley); ступенька на 1.5 км по одну
    сторону: один борт найден, второй упёрся (width_capped, low)."""
    n, res = 400, 50.0
    site = np.array([n * res / 2, n * res / 2])
    exit_pt = np.array([2000.0, 0.0])
    flow_pt = np.array([0.0, 0.0])
    water._water_mouth(_Grid(np.zeros((n, n), dtype="float32")), exit_pt, flow_pt, site)

    step = np.zeros((n, n), dtype="float32")
    y_edge = int((site[1] + 1500.0) / res)
    step[y_edge:, :] = 40.0
    water._water_mouth(_Grid(step), exit_pt, flow_pt, site)


def test_metric_hidden_visible_and_canal():
    """Поверхностная река с коротким тоннелем (0.10), скрытая линия (1.0), канал."""
    site = _site_xy()
    pts = _line([(SITE[1] + k * 0.002, SITE[0]) for k in range(10)])
    for line in (water.MergedLine("osm-a-river", "A", "river", pts, 1, False, 0.10),
                 water.MergedLine("osm-b-river", "B", "river", pts, 1, True, 1.0),
                 water.MergedLine("osm-c-canal", "C", "canal", pts, 1, False, 0.0)):
        water.measure_feature(line, site_xy=site, lat=SITE[0], lon=SITE[1],
                              crs=EPSG, grid=None)


def test_same_mountain_short_arc():
    """Короткая дуга внутри 2 км, оба конца в горе 未: причина «короткий кусок»,
    уверенность low."""
    site = _site_xy()
    lat_m = 111320.0
    lon_m = 111320.0 * np.cos(np.radians(SITE[0]))
    # дуга радиусом 300 м к югу от участка, азимуты концов 187.5°…202.5° (гора 未)
    arc = [(SITE[1] + 300.0 * np.sin(a) / lon_m,
            SITE[0] - 800.0 / lat_m + 300.0 * np.cos(a) / lat_m)
           for a in np.linspace(np.radians(187.5), np.radians(202.5), 12)]
    f = water.MergedLine("osm-arc", "Arc Brook", "stream", arc, 1, False, 0.0)
    water.measure_feature(f, site_xy=site, lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)


def test_same_mountain_outside_circle():
    """Русло целиком дальше 2 км, концы в одной горе 午: причина «вне круга выборки»,
    горы и направление не пишутся."""
    site = _site_xy()
    lat_m = 111320.0
    far = [(SITE[1] + (-0.001 + 0.0001 * k),
            SITE[0] - 3336.0 / lat_m) for k in range(21)]
    f = water.MergedLine("osm-far", "Far River", "river", far, 1, False, 0.0)
    water.measure_feature(f, site_xy=site, lat=SITE[0], lon=SITE[1], crs=EPSG, grid=None)


def test_measure_water_synthetic_rivers():
    """Две реки — петля вокруг участка и прямая: слияний между ними нет, по одной записи."""
    site = _site_xy()
    loop = _circle_around_site(1200.0)
    straight = _line([(SITE[1] - 0.01, SITE[0] - 0.005), (SITE[1] + 0.01, SITE[0] + 0.005)])
    payload = {
        "elements": [
            {"type": "way", "id": 1, "tags": {"name": "Loop River", "waterway": "river"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in loop]},
            {"type": "way", "id": 2, "tags": {"name": "Straight River", "waterway": "river"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in straight]},
        ]
    }
    water.measure_water(SITE[0], SITE[1], crs=EPSG, grid=None, site_xy=site,
                        payload=payload, radius_m=8000, allow_network=False)


def test_measure_water_tidal_by_tag_and_unmarked():
    """Река с тегом tidal=yes и река без тега и вне таблицы: tidal true / null."""
    site = _site_xy()
    tagged = _line([(SITE[1] - 0.003, SITE[0]), (SITE[1] + 0.003, SITE[0])])
    quiet = _line([(SITE[1] - 0.004, SITE[0] + 0.01), (SITE[1] + 0.004, SITE[0] + 0.01)])
    payload = {
        "elements": [
            {"type": "way", "id": 1,
             "tags": {"name": "Tidal River", "waterway": "river", "tidal": "yes"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in tagged]},
            {"type": "way", "id": 2,
             "tags": {"name": "Quiet Brook", "waterway": "river"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in quiet]},
        ]
    }
    water.measure_water(SITE[0], SITE[1], crs=EPSG, grid=None, site_xy=site,
                        payload=payload, radius_m=8000, allow_network=False)


def test_measure_water_with_waterbody_link():
    """Ручей, чей конец лежит внутри контура озера: вход в водоём — в waterbody_links,
    не в confluences."""
    site = _site_xy()
    lat_m = 111320.0
    lon_m = 111320.0 * np.cos(np.radians(SITE[0]))
    lake = [(SITE[1] + 0.01 + 800.0 * np.sin(2 * np.pi * i / 120) / lon_m,
             SITE[0] + 0.01 + 800.0 * np.cos(2 * np.pi * i / 120) / lat_m)
            for i in range(121)]
    end = lake[0]
    creek = _line([(SITE[1], SITE[0] - 0.005),
                   (SITE[1] + (end[0] - SITE[1]) * 0.5, SITE[0] + (end[1] - SITE[0]) * 0.5),
                   end])
    payload = {
        "elements": [
            {"type": "way", "id": 1,
             "tags": {"name": "Creek", "waterway": "stream"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in creek]},
            {"type": "way", "id": 2,
             "tags": {"natural": "water", "water": "lake", "name": "Blue Lake"},
             "geometry": [{"lat": la, "lon": lo} for la, lo in lake]},
        ]
    }
    water.measure_water(SITE[0], SITE[1], crs=EPSG, grid=None, site_xy=site,
                        payload=payload, radius_m=8000, allow_network=False)
>>>

<<<FILE bugs.json
{}
>>>
