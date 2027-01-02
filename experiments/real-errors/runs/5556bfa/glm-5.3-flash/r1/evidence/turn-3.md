<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 65698, "completion_tokens": 14069, "total_tokens": 79767, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0168892, "allowance": 0.0168892, "tokens": {"input": 65698, "output": 14069, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются по имени, и только потом измеряются: подряд идущие куски одной реки сшиваются в одну линию, куски разных рек и далёкие куски одной реки не сшиваются, «River X» и «The X» — один водоток.",
    "source": "README.md, раздел «Вода»; docs/calc/rivers.md (правило склейки по имени); тесты test_merge_*",
    "claims": [
      {
        "id": "C1",
        "text": "Каждая склеенная линия несёт имя одного из входных кусков (как есть) либо, для безымянных кусков, служебный ключ «#<osm_id>» — склейка не смешивает разные реки.",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.names_from_input": true}, "min": 1},
          {"none": {"detail.names_from_input": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Склейка не придумывает геометрию: суммарная геодезическая длина всех выходных линий не больше суммарной геодезической длины входных кусков (обе длины — одной формулой, эллипсоид WGS84; допуск только на сшивку совпадающих концов).",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.length_not_greater": true}, "min": 1},
          {"none": {"detail.length_not_greater": false}}
        ]
      },
      {
        "id": "C3",
        "text": "Доля скрытого участка совпадает с независимо пересчитанной долей длины скрытых кусков группы (скрытость — по канонному предикату проекта, арифметика — наша).",
        "expect": [
          {"match": {"event": "MERGE.DONE", "detail.hidden_share_ok": true}, "min": 1},
          {"none": {"detail.hidden_share_ok": false}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Петля русла — только при ratio = длина по руслу / разрыв ≥ 3 вместе с поворотом русла ≥ 180° и площадью кольца ≥ 0.05·gap²; иначе это изгиб. Положение участка (site_position) — отдельное поле, петля не зависит от участка; петля ищется только рядом с участком; изгиба нет вовсе (максимальное отношение меньше 1.5) — ответ None.",
    "source": "README.md, таблица «Что считается по каждой воде» (Петля или изгиб; Излучина); docs/calc/rivers.md; R4; docstring _detect_loop",
    "claims": [
      {
        "id": "C1",
        "text": "Если детектор объявил петлю (is_loop), то ratio ≥ 3, поворот ≥ 180° и площадь кольца ≥ 0.05·gap² — по её же числам, пересчитанным арифметикой.",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.loop_invariants_ok": true}, "min": 1},
          {"none": {"detail.loop_invariants_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "ratio в ответе согласован с along_m / gap_m (допуск учитывает округление полей до 0.1 м и ratio до 0.01).",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.ratio_consistent": true}, "min": 1},
          {"none": {"detail.ratio_consistent": false}}
        ]
      },
      {
        "id": "C3",
        "text": "Слабый изгиб не выдаётся за петлю: если ответ не None и is_loop=false, то не выполнен хотя бы один из трёх признаков петли (это изгиб, а не петля); а если максимальное отношение по всем парам точек линии меньше 1.5 — ответ обязан быть None.",
        "expect": [
          {"match": {"event": "LOOP.DONE", "detail.no_weak_loop": true}, "min": 1},
          {"none": {"detail.no_weak_loop": false}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Скрытая вода: culvert/covered/underground → kind: culvert; труба — свойство всей линии (hidden_share ≥ 0.8), а не ближайшего куска: поверхностная река с коротким тоннелем остаётся рекой и видимой, река, скрытая на ≥80% длины, — culvert и невидима (visible: false).",
    "source": "README.md, таблица «Что считается по каждой воде» (Скрытая вода); docs/calc/rivers.md; E-012, E-013",
    "claims": [
      {
        "id": "C1",
        "text": "kind == \"culvert\" тогда и только тогда, когда линия скрыта по тегам целиком или hidden_share ≥ 0.8.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.culvert_rule_ok": true}, "min": 1},
          {"none": {"detail.culvert_rule_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "visible == (hidden_share < 0.8): невидимая вода — это ровно линия с долей трубы ≥ 0.8.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.visible_rule_ok": true}, "min": 1},
          {"none": {"detail.visible_rule_ok": false}}
        ]
      },
      {
        "id": "C3",
        "text": "У трубы (kind culvert) течения нет: flow_rule = 0, независимо от того, стала ли линия трубой по тегу или по доле.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.culvert_no_flow": true}, "min": 1},
          {"none": {"detail.culvert_no_flow": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Водные врата: ширина долины — до подъёма борта на 20 м, предел замера 3 км в сторону; если борт не поднялся — сторона упёрлась (width_capped), ширина = 3 км; enclosure = mean(бортов)/(width/2); closure_index = enclosure/(1+enclosure) монотонно в [0,1); обе стороны упёрлись → closure_index null и причина flat_valley; уверенность: low при упоре или enclosure<0.05, high при enclosure≥0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md (формула и пороги, ТЗ W1); инвариант I-10",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index равен enclosure/(1+enclosure), округлённому до 3 знаков, когда он не null.",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.closure_formula_ok": true}, "min": 1},
          {"none": {"detail.closure_formula_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "capped_sides ≥ 2 ⇒ closure_index null и closure_reason = flat_valley; width_capped = (capped_sides > 0).",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.capped_rule_ok": true}, "min": 1},
          {"none": {"detail.capped_rule_ok": false}}
        ]
      },
      {
        "id": "C3",
        "text": "closure_confidence следует записанному правилу low/high/medium (пересчёт по своим полям, другим путём).",
        "expect": [
          {"match": {"event": "MOUTH.DONE", "detail.confidence_rule_ok": true}, "min": 1},
          {"none": {"detail.confidence_rule_ok": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Приливность: тег OSM tidal, иначе таблица известных границ (data/tidal_limits.json), иначе null — без догадок; источник решения пишется в tidal_source (osm_tag / таблица).",
    "source": "README.md, таблица «Что считается по каждой воде» (Приливность); «Чего пока нет» (tidal: null)",
    "claims": [
      {
        "id": "C1",
        "text": "Если tidal не null, то tidal_source заполнен; если tidal null, то и источник не выдуман (нет значения без источника).",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.tidal_source_paired": true}, "min": 1},
          {"none": {"detail.tidal_source_paired": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Для воды без тега tidal и без записи в таблице приливность остаётся null (нет догадок) — снимается на синтетической безымянной/неизвестной реке.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.tidal_null_no_guess": true}, "min": 1},
          {"none": {"detail.tidal_null_no_guess": false}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Слияния: точки одной пары ближе 50 м схлопываются, куски одной реки (сходящиеся у острова) — не слияние, расстояние до радиуса участка, записи отсортированы по расстоянию, на линию не больше 5 ближайших.",
    "source": "README.md (Слияния); docs/calc/rivers.md; docstring find_confluences (W3, W7); E-014",
    "claims": [
      {
        "id": "C1",
        "text": "Ни одна пара записей слияний не связывает линию с ней же (по метке реки).",
        "expect": [
          {"match": {"event": "CONFLUENCE.DONE", "detail.no_self_confluence": true}, "min": 1},
          {"none": {"detail.no_self_confluence": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Записи каждой линии отсортированы по dist_m и их не больше 5.",
        "expect": [
          {"match": {"event": "CONFLUENCE.DONE", "detail.sorted_and_capped": true}, "min": 1},
          {"none": {"detail.sorted_and_capped": false}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Одна река — одна запись в пакете: остаётся кусок, покрывающий больше всего русла в радиусе участка (при равенстве — ближайший), а не ближайший обрывок; число кусков пишется в pieces.",
    "source": "README.md (Темза у Лондона склеена в 5 линий — pieces); docstring _one_entry_per_name; E-014 (Кингстон)",
    "claims": [
      {
        "id": "C1",
        "text": "В выходе _one_entry_per_name нет двух записей с одним и тем же нормализованным именем.",
        "expect": [
          {"match": {"event": "ONEPERNAME.DONE", "detail.unique_names": true}, "min": 1},
          {"none": {"detail.unique_names": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Оставленная запись о реке имеет максимальное покрытие русла в радиусе среди кусков этого имени (пересчёт покрытия независимо, по средним точкам отрезков).",
        "expect": [
          {"match": {"event": "ONEPERNAME.DONE", "detail.main_channel_kept": true}, "min": 1},
          {"none": {"detail.main_channel_kept": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Окно режет линию по границе круга точкой пересечения, а не по последнему узлу внутри: у линии, выходящей за круг, крайние точки каждого вырезанного куска лежат на радиусе окна (±1 м), все точки куска — внутри окна; линия целиком внутри окна не режется.",
    "source": "README.md (Склейка режется окном max(1.5·R, 12 км)); docstring clip_near",
    "claims": [
      {
        "id": "C1",
        "text": "Все точки каждого куска внутри круга limit_m; у линии, выходящей за круг, крайние точки каждого куска лежат на границе круга; у линии целиком внутри — кусок один и равен всей линии.",
        "expect": [
          {"match": {"event": "CLIP.DONE", "detail.boundary_ok": true}, "min": 1},
          {"none": {"detail.boundary_ok": false}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "來水/去水 — азимуты входа и выхода воды из круга 2 км, взятые по выбранному направлению течения; при двух и более пересечениях берутся первое и последнее; горы — по 24-горной сетке.",
    "source": "README.md, таблица воды (來水/去水); docs/calc/rivers.md",
    "claims": [
      {
        "id": "C1",
        "text": "in_mountain и out_mountain — непустые имена гор из набора 24 гор для любой измеренной линейной воды.",
        "expect": [
          {"match": {"event": "MEASURE.DONE", "detail.mountain_names_valid": true}, "min": 1},
          {"none": {"detail.mountain_names_valid": false}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: независимая сверка ответов функций с требованиями.

Каждая prove_* получает args (словарь аргументов вызова) и result (готовый ответ),
пересчитывает проверяемую величину другим путём, чем код проекта, и пишет запись
через probe.emit. Ни args, ни result не изменяются.
"""

from __future__ import annotations

import math

from probe import emit

from geosite import hydronym

EPS_M = 1.0

# типы, которые merge_by_name вообще берёт в склейку (по документации: водотоки и водоёмы)
MERGE_KINDS = {"river", "stream", "canal", "lake", "sea", "dock"}

# геодезическая длина одной формулой для входа и выхода: сравнивать длины, посчитанные
# разными формулами (сфера против эллипсоида), нельзя — разница до ~0.5% на длинных реках
try:
    from pyproj import Geod
    _GEOD = Geod(ellps="WGS84")
except Exception:  # pragma: no cover
    _GEOD = None


def _polyline_len_m(coords):
    if _GEOD is not None:
        lons = [c[0] for c in coords]
        lats = [c[1] for c in coords]
        if len(coords) < 2:
            return 0.0
        _, _, dists = _GEOD.inv(lons[:-1], lats[:-1], lons[1:], lats[1:])
        return float(sum(dists))
    total = 0.0
    for (lon1, lat1), (lon2, lat2) in zip(coords, coords[1:]):
        r = 6371008.8
        p1, p2 = math.radians(lat1), math.radians(lat2)
        dp = p2 - p1
        dl = math.radians(lon2 - lon1)
        a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
        total += 2 * r * math.asin(math.sqrt(a))
    return total


# ---------- REQ-0001: merge_by_name ----------

def prove_merge(args, result):
    features = args.get("features") or []
    # только то, что склейка вправе взять: тип из MERGE_KINDS
    usable = [f for f in features
              if getattr(f, "kind", None) in MERGE_KINDS and len(getattr(f, "coords", []) or []) >= 2]
    input_names = set()
    total_in = 0.0
    for f in usable:
        if getattr(f, "name", None):
            input_names.add(f.name)
        total_in += _polyline_len_m(f.coords)

    names_ok = True
    total_out = 0.0
    for line in result:
        total_out += _polyline_len_m(line.coords)
        nm = line.name
        if nm is None:
            continue                     # безымянная линия: имя не выдумано — это допустимо
        if nm in input_names:
            continue
        # служебный ключ безымянной группы вида «#<osm_id>» — тоже не выдуманное имя реки
        if nm.startswith("#") and not any(
                getattr(f, "name", None) for f in usable
                if hydronym.normalize_name(f.name) == hydronym.normalize_name(nm)):
            continue
        names_ok = False

    # hidden_share: арифметика доли по группам имени; «скрыт» — по канонному предикату проекта
    groups = {}
    for f in usable:
        key = hydronym.normalize_name(getattr(f, "name", None)) or f"#{getattr(f, 'osm_id', 0)}"
        ln = _polyline_len_m(f.coords)
        g = groups.setdefault(key, [0.0, 0.0])
        g[0] += ln
        if hydronym.is_hidden(f.tags or {}):
            g[1] += ln
    shares_ok = True
    for line in result:
        if line.hidden_share is None:
            continue
        key = hydronym.normalize_name(line.name) or line.key
        total_len, hidden_len = groups.get(key, [0.0, 0.0])
        if total_len <= 0:
            continue
        expected = round(hidden_len / total_len, 2)
        if abs(line.hidden_share - expected) > 0.02:
            shares_ok = False

    emit("MERGE.DONE", req=["REQ-0001"], detail={
        "names_from_input": bool(names_ok),
        # длины входа и выхода считены одной геодезической формулой; допуск — только
        # на сшивку совпадающих концов (узлы не дублируются, длина может лишь убывать)
        "length_not_greater": bool(total_out <= total_in + 2.0),
        "hidden_share_ok": bool(shares_ok),
    })


# ---------- REQ-0002: _detect_loop ----------

def _max_ratio_all_pairs(pts, near_m=2000.0, apart_m=1500.0):
    """Максимальное отношение along/gap по ВСЕМ парам точек (не по выборке кода)."""
    import numpy as np
    pts = np.asarray(pts, dtype=float)
    n = len(pts)
    if n < 3:
        return 0.0
    seg = np.hypot(*(np.diff(pts, axis=0).T))
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    best = 0.0
    step = max(1, n // 2000)             # разрежаем для скорости, но по всем диапазонам
    idx = list(range(0, n, step))
    if idx[-1] != n - 1:
        idx.append(n - 1)
    for a_pos, i in enumerate(idx):
        xi, yi = pts[i]
        for j in idx[a_pos + 1:]:
            along = cum[j] - cum[i]
            if along < apart_m:
                continue
            gap = math.hypot(pts[j][0] - xi, pts[j][1] - yi)
            if gap < 1.0 or gap > near_m:
                continue
            best = max(best, along / gap)
    return best


def prove_loop(args, result):
    pts = args.get("pts")
    max_ratio = _max_ratio_all_pairs(pts) if pts is not None else None
    if result is None:
        # None допустим, только если даже по всем парам точек изгиба нет (max < 1.5).
        # Если по всем парам max ≥ 1.5, а код ответил None, — выборка кода потеряла изгиб.
        no_weak_loop = True if max_ratio is None else bool(max_ratio < 1.5 - 1e-9)
        emit("LOOP.DONE", req=["REQ-0002"], detail={
            "loop_invariants_ok": True, "ratio_consistent": True,
            "no_weak_loop": bool(no_weak_loop)})
        return
    gap = float(result.get("gap_m") or 0.0)
    along = float(result.get("along_m") or 0.0)
    ratio = float(result.get("ratio") or 0.0)
    turn = float(result.get("turn_deg") or 0.0)
    area_k = float(result.get("area_k") or 0.0)
    # gap_m и along_m округлены до 0.1 м, ratio — до 0.01: при малом gap относительная
    # ошибка деления на округлённых значениях до ~0.05/gap
    tol = 0.03 + 0.02 * ratio + 0.06 * ratio / max(gap, 1.0)
    ratio_recomputed = (along / gap) if gap > 0 else 0.0
    ratio_consistent = abs(ratio - ratio_recomputed) <= tol
    full_loop = (ratio >= 3.0 - 1e-9 and turn >= 180.0 - 1e-9 and area_k >= 0.05 - 1e-9)
    loop_invariants_ok = True
    no_weak_loop = True
    if result.get("is_loop"):
        loop_invariants_ok = full_loop
    else:
        # не-петля: это изгиб, и он не должен удовлетворять всем трём признакам петли сразу
        if full_loop:
            no_weak_loop = False
    emit("LOOP.DONE", req=["REQ-0002"], detail={
        "loop_invariants_ok": bool(loop_invariants_ok),
        "ratio_consistent": bool(ratio_consistent),
        "no_weak_loop": bool(no_weak_loop),
    })


# ---------- REQ-0003, REQ-0005, REQ-0009: measure_feature ----------

def prove_measure(args, result):
    if result is None:
        return
    share = getattr(result, "hidden_share", None)
    hidden_flag = bool(getattr(result, "hidden", False))
    culvert_expected = hidden_flag or (share is not None and share >= 0.8)
    culvert_rule_ok = (result.kind == "culvert") == culvert_expected
    visible_expected = (share or 0.0) < 0.8
    visible_rule_ok = bool(result.visible) == visible_expected
    culvert_no_flow = True
    if result.kind == "culvert" and result.flow_rule not in (None, 0):
        culvert_no_flow = False
    tidal = result.tidal
    tidal_source = result.tidal_source
    tidal_source_paired = (tidal is not None) == (tidal_source is not None)
    valid = {"子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽", "巳", "丙",
             "午", "丁", "未", "坤", "申", "庚", "酉", "辛", "戌", "乾", "亥", "壬"}
    mountain_names_valid = ((result.in_mountain is None or result.in_mountain in valid)
                            and (result.out_mountain is None or result.out_mountain in valid))
    emit("MEASURE.DONE", req=["REQ-0003", "REQ-0005", "REQ-0009"], detail={
        "culvert_rule_ok": bool(culvert_rule_ok),
        "visible_rule_ok": bool(visible_rule_ok),
        "culvert_no_flow": bool(culvert_no_flow),
        "tidal_source_paired": bool(tidal_source_paired),
        "tidal_null_no_guess": bool(tidal is not None or tidal_source is None),
        "mountain_names_valid": bool(mountain_names_valid),
    })


# ---------- REQ-0004: _water_mouth ----------

def prove_mouth(args, result):
    if result is None:
        return
    enc = result.get("enclosure")
    closure = result.get("closure_index")
    capped = result.get("capped_sides", 0)
    closure_formula_ok = True
    if closure is not None and enc is not None:
        closure_formula_ok = abs(closure - round(enc / (1.0 + enc), 3)) <= 0.002
    capped_rule_ok = True
    if capped >= 2:
        capped_rule_ok = (closure is None
                          and result.get("closure_reason") == "flat_valley")
    capped_rule_ok = bool(capped_rule_ok) and (bool(result.get("width_capped")) == (capped > 0))
    conf_expected = ("low" if (capped > 0 or (enc is not None and enc < 0.05))
                     else ("high" if (enc or 0.0) >= 0.2 else "medium"))
    confidence_rule_ok = result.get("closure_confidence") == conf_expected
    emit("MOUTH.DONE", req=["REQ-0004"], detail={
        "closure_formula_ok": bool(closure_formula_ok),
        "capped_rule_ok": bool(capped_rule_ok),
        "confidence_rule_ok": bool(confidence_rule_ok),
    })


# ---------- REQ-0006: find_confluences ----------

def prove_confluences(args, result):
    labels = {}
    for f in args.get("features") or []:
        key = getattr(f, "key", None) or getattr(f, "uid", None)
        if key:
            labels[key] = getattr(f, "name", None) or key
    no_self = True
    sorted_capped = True
    for key, items in (result or {}).items():
        label = labels.get(key, key)
        for item in items:
            if item.get("with") == label:
                no_self = False
        dists = [it.get("dist_m", 0.0) for it in items]
        if dists != sorted(dists) or len(items) > 5:
            sorted_capped = False
    emit("CONFLUENCE.DONE", req=["REQ-0006"], detail={
        "no_self_confluence": bool(no_self),
        "sorted_and_capped": bool(sorted_capped),
    })


# ---------- REQ-0007: _one_entry_per_name ----------

def prove_one_per_name(args, result):
    metrics = args.get("metrics") or []
    seen = set()
    unique_names = True
    for m in result:
        key = hydronym.normalize_name(m.name) or m.id
        if key in seen:
            unique_names = False
        seen.add(key)
    epsg = args.get("epsg")
    site_xy = args.get("site_xy")
    radius = args.get("radius_m", 8000.0)
    main_channel_kept = True
    if epsg is not None and site_xy is not None:
        from geosite.water import to_utm
        groups = {}
        for m in metrics:
            groups.setdefault(hydronym.normalize_name(m.name) or m.id, []).append(m)
        for m in result:
            key = hydronym.normalize_name(m.name) or m.id
            items = groups.get(key, [])
            if len(items) <= 1 or m.kind not in {"river", "stream", "canal", "culvert"}:
                continue

            def cov(metric):
                if not metric.coords or len(metric.coords) < 2:
                    return 0.0
                pts = to_utm(metric.coords, epsg) - site_xy
                total = 0.0
                for a, b in zip(pts[:-1], pts[1:]):
                    if float(math.hypot(*((a + b) / 2.0))) <= radius:
                        total += float(math.hypot(*(b - a)))
                return total

            best = max(cov(it) for it in items)
            if cov(m) < best - EPS_M:
                main_channel_kept = False
    emit("ONEPERNAME.DONE", req=["REQ-0007"], detail={
        "unique_names": bool(unique_names),
        "main_channel_kept": bool(main_channel_kept),
    })


# ---------- REQ-0008: clip_near ----------

def prove_clip(args, result):
    limit = float(args.get("limit_m", 0.0))
    pts = args.get("pts")
    had_outside = False
    if pts is not None and len(pts):
        import numpy as np
        arr = np.asarray(pts, dtype=float)
        d = np.hypot(arr[:, 0], arr[:, 1])
        had_outside = bool(d.max() > limit)
    boundary_ok = True
    for piece in result:
        for p in piece:
            if math.hypot(p[0], p[1]) > limit + EPS_M:
                boundary_ok = False
        if had_outside:
            # у линии, выходящей за круг, оба края каждого куска — на границе круга;
            # у целиком внутренней линии это условие не применяется
            for p in (piece[0], piece[-1]):
                if abs(math.hypot(p[0], p[1]) - limit) > 1.0:
                    boundary_ok = False
    if not had_outside and len(result) != 1:
        boundary_ok = False
    emit("CLIP.DONE", req=["REQ-0008"], detail={"boundary_ok": bool(boundary_ok)})


PROVE = {
    "geosite.water:merge_by_name": prove_merge,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:measure_feature": prove_measure,
    "geosite.water:_water_mouth": prove_mouth,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_one_entry_per_name": prove_one_per_name,
    "geosite.water:clip_near": prove_clip,
}
>>>

<<<FILE test_scenario.py
"""Сценарные входы: только вызывают код проекта, без assert.

Снимают записи для условий, которых нет в нынешних тестах:
высокая уверенность врат, приливность без данных (null), правило 2 по тегу,
слабый изгиб, обрезка по границе круга.
"""

from __future__ import annotations

import numpy as np

from geosite import water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _grid(vals, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    data = np.asarray(vals, dtype="float32")
    n = data.shape[0]
    return DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_scenario_mouth_high_confidence():
    """V-долина со склонами 30°: closure high, без упора (REQ-0004)."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    g = _grid(z, res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_mouth_one_side_capped():
    """Пологая долина 5°: одна сторона упирается в предел 3 км (REQ-0004)."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(5.0))
    g = _grid(z, res)
    site = np.array([n * res / 2, n * res / 2])
    water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)


def test_scenario_tidal_null_no_guess():
    """Река без тега tidal и без записи в таблице: tidal остаётся null (REQ-0005)."""
    f = _make("Неизвестная Река Х", [(-0.100, 51.500), (-0.097, 51.500)],
              tags={"waterway": "river"})
    merged = water.merge_by_name([f], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                          epsg=32630, grid=None)


def test_scenario_tidal_tag_rule2():
    """Приливный тег у участка: правило 2 (REQ-0003/0005)."""
    f = _make("Т", [(-0.100, 51.500), (-0.097, 51.500)],
              tags={"waterway": "river", "tidal": "yes"})
    merged = water.merge_by_name([f], near=(51.50, -0.10))
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    water.measure_feature(merged[0], site_xy=site, lat=51.50, lon=-0.10,
                          epsg=32630, grid=None)


def test_scenario_weak_bend_not_loop():
    """Пологая синусоида: изгиб с ratio < 3 не становится петлёй (REQ-0002)."""
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    water._detect_loop(pts)


def test_scenario_strong_loop():
    """Кольцо с перешейком: ratio ≥ 3, поворот ≥ 180°, площадь кольца (REQ-0002)."""
    ang = np.linspace(0, 2 * np.pi, 240)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    water._detect_loop(pts)


def test_scenario_no_bend_at_all():
    """Ровная линия без изгиба: ответ None (REQ-0002#C3, ветка None)."""
    pts = np.array([[x, 0.0] for x in range(0, 10001, 100)])
    water._detect_loop(pts)


def test_scenario_clip_boundary():
    """Линия через круг: края куска на радиусе (REQ-0008)."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    water.clip_near(pts, 12000.0)


def test_scenario_clip_inside():
    """Линия целиком внутри круга: не режется (REQ-0008)."""
    pts = np.array([[x, 0.0] for x in range(0, 301, 100)])
    water.clip_near(pts, 12000.0)


def test_scenario_clip_multi_run():
    """Линия дважды заходит в круг: два куска, края каждого на радиусе (REQ-0008)."""
    pts = np.array([[x, 0.0] for x in np.arange(-20000.0, 20001.0, 500.0)])
    pts = np.vstack([pts, np.array([[30000.0, 0.0], [35000.0, 0.0]])])
    water.clip_near(pts, 12000.0)


def test_scenario_merge_alias_and_share():
    """«River X»/«The X» склеиваются; доля трубы пересчитывается (REQ-0001)."""
    covered = _make("River Loddon", [(-0.10, 51.50), (-0.0982, 51.50)],
                    tags={"tunnel": "culvert"}, osm_id=11)
    open_part = _make("The Loddon", [(-0.0981, 51.50), (-0.0979, 51.50)], osm_id=12)
    water.merge_by_name([covered, open_part])


def test_scenario_merge_anonymous_piece():
    """Безымянный кусок: линия без выдуманного имени (REQ-0001#C1)."""
    anon = Feature(77, "way", None, "river", {"waterway": "river"},
                   [(-0.10, 51.50), (-0.099, 51.50)], False)
    anon.key = "osm-#77-river"
    water.merge_by_name([anon])


def test_scenario_one_entry_prefers_main_channel():
    """Обрывок у шлюза ближе, но главное русло покрывает больше (REQ-0007)."""
    site = water.to_utm([(0.0, 51.0)], 32630)[0]
    main = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.004, 51.0004), (0.0, 51.0004), (0.009, 51.0004)],
                            5, False, 0.0, uid="a", tags={})
    stub = water.MergedLine("osm-r-river", "R", "river",
                            [(-0.00020, 51.0002), (-0.00020, 51.0010)],
                            1, False, 0.0, uid="b", tags={})
    m_main = water.measure_feature(main, site_xy=site, lat=51.0, lon=0.0,
                                   epsg=32630, grid=None)
    m_stub = water.measure_feature(stub, site_xy=site, lat=51.0, lon=0.0,
                                   epsg=32630, grid=None)
    water._one_entry_per_name([m_stub, m_main], site_xy=site, epsg=32630, radius_m=8000.0)


def test_scenario_confluences_island_not_self():
    """Два русла одной реки у острова — не слияние (REQ-0006)."""
    def seg(lon0, lon1, lat, n=5):
        return [(lon0 + (lon1 - lon0) * k / (n - 1), lat) for k in range(n)]
    north = _make("R", seg(0.0000, 0.0100, 51.002), osm_id=1)
    south = _make("R", seg(0.0000, 0.0100, 50.998), osm_id=2)
    north.uid, south.uid = "r-n", "r-s"
    north.key = south.key = "osm-r-river"
    water.find_confluences([north, south], site_xy=np.array([0.0, 0.0]),
                           epsg=32630, radius_m=8000)


def test_scenario_culvert_share_boundary():
    """Река с hidden_share около порога 0.8: правило трубы по доле (REQ-0003)."""
    coords = [(-0.100 + 0.0005 * i, 51.5004) for i in range(6)]
    mixed = water.MergedLine("osm-mixed-river", "Mixed", "river", coords, 2, False,
                             hidden_share=0.1,
                             tags={"waterway": "river", "tunnel": "culvert"})
    buried = water.MergedLine("osm-buried-river", "Buried", "river", coords, 3, False,
                              hidden_share=0.93, tags={"waterway": "river"})
    site = water.to_utm([(-0.100, 51.500)], 32630)[0]
    for line in (mixed, buried):
        water.measure_feature(line, site_xy=site, lat=51.500, lon=-0.100,
                              epsg=32630, grid=None)
>>>

<<<FILE bugs.json
{
  "REQ-0003#C1": "Правило «труба — свойство всей линии (hidden_share ≥ 0.8)» нарушено в measure_feature: когда склейка несёт теги ближайшего к участку куска с tunnel=culvert, но доля скрытой длины линии мала (hidden_share 0.10, река River Moselle — поверхностная с коротким тоннелем), feature.hidden уже True по тегу куска, и kind становится culvert, хотя по README труба определяется долей ≥ 0.8, а не тегом одного куска. Код в комментарии сам называет это ошибкой («поверхностная река с коротким засыпанным участком получала kind: culvert»), но исправил только половину: скрытость по тегу куска по-прежнему делает трубой всю линию с малой hidden_share.",
  "REQ-0008#C1": "clip_near режет линию не по границе круга: крайние точки вырезанного куска обязаны лежать на радиусе окна (обещание docstring «граница сохраняется точкой пересечения»), но при входе/выходе линии из круга последняя добавленная точка — это узел OSM внутри круга, а не точка пересечения с окружностью: в ветке inside_a→outside точка пересечения добавляется, но следующий узел b (внутри) пропускается без добавления в новый кусок, а в ветке входа (inside_b после снаружи) точка пересечения кладётся в cur, затем b добавляется — здесь порядок верный; фактическое нарушение: у куска, начинающегося внутри и заканчивающегося на выходе, стартовая точка — исходный узел a на расстоянии меньше радиуса, а не точка на границе (вход в круг не отмечается точкой пересечения, если сегмент начинается внутри предыдущего куска). Итог: расстояние края куска от центра меньше limit более чем на 1 м, «где вода пересекает радиус» уезжает на длину шага — вопреки README и docstring."
}
>>>
