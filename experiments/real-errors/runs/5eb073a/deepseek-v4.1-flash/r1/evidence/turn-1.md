<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 79182, "completion_tokens": 63801, "total_tokens": 142983, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 54378, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0501579, "allowance": 0.03009474, "tokens": {"input": 79182, "output": 63801, "reasoning": 54378, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Пересечения русла с кругом заданного радиуса должны находиться для всех отрезков ломаной, включая отрезок, оба конца которого лежат вне круга, но сам отрезок проходит через круг; от этого зависит вход и выход воды.",
    "source": "README.md, раздел «Вода» (вход/выход из круга 2 км → горы); docs/calc/invariants.md I-07; описание _crossings_with_circle в src/geosite/water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Для отрезка с обоими концами вне круга, проходящего через круг, найдены обе точки пересечения.",
        "expect": [
          {"match": {"event": "WATER.CROSS.CHECK"}, "min": 1},
          {"none": {"event": "WATER.CROSS.CHECK", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Обрезка ломаной по кругу должна сохранять часть линии внутри круга и точки пересечения с его границей, даже если оба конца исходного отрезка лежат вне круга.",
    "source": "Описание clip_near в src/geosite/water.py; README.md, раздел «Вода» (склейка режется окном)",
    "claims": [
      {
        "id": "C1",
        "text": "Отрезок, проходящий через круг при обоих внешних концах, после обрезки даёт кусок длиной, равной части отрезка внутри круга.",
        "expect": [
          {"match": {"event": "WATER.CLIP.CHECK"}, "min": 1},
          {"none": {"event": "WATER.CLIP.CHECK", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Длина русла в круге 2 км (length_2km_m) должна быть длиной именно той части русла, которая лежит внутри круга, а не суммой целых отрезков по положению их середины.",
    "source": "docs/calc/invariants.md I-07a/I-07b (length_2km_m); README.md, таблица воды и инварианты",
    "claims": [
      {
        "id": "C1",
        "text": "Для отрезка, пересекающего границу круга, вычисленная длина совпадает с длиной его части внутри круга.",
        "expect": [
          {"match": {"event": "WATER.COVERAGE.CHECK"}, "min": 1},
          {"none": {"event": "WATER.COVERAGE.CHECK", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Отношение OSM с площадью воды должно собираться целиком: все внешние контуры отношения внутри круга обрезки становятся полигонами; молчаливое ограничение числа полигонов недопустимо.",
    "source": "docs/calc/water_share.md, шаги 1–3 и E-022; README.md, описание поверхности Темзы как отношения из 88 полигонов",
    "claims": [
      {
        "id": "C1",
        "text": "Если отношение содержит несколько раздельных замкнутых внешних контуров, все они присутствуют в результате сборки.",
        "expect": [
          {"match": {"event": "WATER.RELATION.ASSEMBLE"}, "min": 1},
          {"none": {"event": "WATER.RELATION.ASSEMBLE", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Скрытость воды и признак трубы относятся ко всей склеенной линии: hidden_share должен считаться по этой линии, а водоток с hidden_share ≥ 0.8 обязан быть kind=culvert и visible=false.",
    "source": "README.md, таблица воды («Скрытая вода», «труба — свойство всей линии»); описание MergedLine и measure_feature в src/geosite/water.py",
    "claims": [
      {
        "id": "C1",
        "text": "У открытой линии, не соединённой с подземной одноимённой линией, hidden_share не превышает 0.8 из-за подземного участка другой линии.",
        "expect": [
          {"match": {"event": "WATER.HIDDEN.SPLIT"}, "min": 1},
          {"none": {"event": "WATER.HIDDEN.SPLIT", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Водоток с hidden_share ≥ 0.8 измеряется как culvert и невидим.",
        "expect": [
          {"match": {"event": "WATER.FEATURE.HIDDEN"}, "min": 1},
          {"none": {"event": "WATER.FEATURE.HIDDEN", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Пустой ответ Overpass допустимо принять только тогда, когда пустоту подтвердили все зеркала; если часть зеркал недоступна, пустой ответ одного зеркала не должен возвращаться как результат.",
    "source": "Описание _ask в src/geosite/water.py («Пустой ответ принимается только после того, как его дали все зеркала»)",
    "claims": [
      {
        "id": "C1",
        "text": "При пустом ответе одного зеркала и ошибках остальных функция не возвращает пустой payload.",
        "expect": [
          {"none": {"event": "WATER.ASK.PARTIAL_EMPTY", "detail.accepted_empty": true}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Водные врата должны подчиняться формулам и порогам: width_capped при любом упоре в лимит, при двух упёршихся сторонах closure_index=null и closure_reason=flat_valley, closure_index связан с enclosure формулой enclosure/(1+enclosure), а closure_confidence понижается при упоре или малом enclosure.",
    "source": "docs/calc/water_mouth.md, пункты 1–7; описание _water_mouth в src/geosite/water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Поля width_capped, enclosure, closure_index, closure_reason и closure_confidence согласованы с правилами.",
        "expect": [
          {"match": {"event": "WATER.MOUTH.CHECK"}, "min": 1},
          {"none": {"event": "WATER.MOUTH.CHECK", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Видимость ухода воды должна проверяться прямой видимостью по рельефу из самого участка с высотой глаза 2 м к точке выхода воды.",
    "source": "README.md, таблица воды («Видимость ухода воды»); описание _line_of_sight в src/geosite/water.py",
    "claims": [
      {
        "id": "C1",
        "text": "На ровной площадке, покрывающей участок и точку выхода, видимость выхода воды определяется как истинная.",
        "expect": [
          {"match": {"event": "WATER.FEATURE.LOS"}, "min": 1},
          {"none": {"event": "WATER.FEATURE.LOS", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Петлёй считается русло только при одновременном выполнении ratio ≥ 3, поворота ≥ 180° и площади кольца ≥ 0.05·gap²; положение участка относительно петли должно быть одним из inside/outside_convex/outside_concave.",
    "source": "README.md, таблица воды («Петля или изгиб», «Излучина»); описание _detect_loop и loop_confidence в src/geosite/water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Флаг is_loop согласован с тремя порогами, site_position имеет допустимое значение, а confidence согласована с margin при достаточном удалении от границ.",
        "expect": [
          {"match": {"event": "WATER.LOOP.CHECK"}, "min": 1},
          {"none": {"event": "WATER.LOOP.CHECK", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Слияния водотоков должны возвращаться с расстоянием, горой и типом, быть отсортированы по расстоянию и ограничены не более max_per_line на линию.",
    "source": "README.md, таблица воды («Слияния»); описание find_confluences в src/geosite/water.py",
    "claims": [
      {
        "id": "C1",
        "text": "Списки слияний у каждой линии отсортированы, не превышают лимит и содержат допустимые типы.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE.CHECK"}, "min": 1},
          {"none": {"event": "WATER.CONFLUENCE.CHECK", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Калибровка доли воды обязана: ставить причину при расхождении клина свыше 3 п.п., понижать уверенность до low при причине или расхождении сверх допуска и выбирать только одно из двух исходных значений, оставляя OSM при отсутствии причины и при tidal_flat, а при слепом OSM и подтверждающей причине axis_line/stale_osm — значение WorldCover.",
    "source": "docs/calc/water_share.md («Правило выбора значения», допуски, коды причин); docs/calc/invariants.md I-14; описания reason_for, confidence_for, choose в src/geosite/calibrate.py",
    "claims": [
      {
        "id": "C1",
        "text": "Причина отсутствует ровно при расхождении в пределах 3 п.п. и присутствует при расхождении свыше 3 п.п.",
        "expect": [
          {"match": {"event": "CALIB.REASON.CHECK"}, "min": 1},
          {"none": {"event": "CALIB.REASON.CHECK", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Уверенность low при причине или расхождении сверх допуска; иначе medium при выходе кольца за 1 п.п. и high в допуске.",
        "expect": [
          {"match": {"event": "CALIB.CONFIDENCE.CHECK"}, "min": 1},
          {"none": {"event": "CALIB.CONFIDENCE.CHECK", "detail.ok": false}}
        ]
      },
      {
        "id": "C3",
        "text": "Выбранное значение является OSM или WorldCover; без причины и при tidal_flat остаётся OSM, а при слепом OSM с axis_line/stale_osm выбирается WorldCover.",
        "expect": [
          {"match": {"event": "CALIB.CHOOSE.CHECK"}, "min": 1},
          {"none": {"event": "CALIB.CHOOSE.CHECK", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Сохранённый ответ Overpass в JSON, в том числе gzip, должен читаться в структуру с массивом elements; формат gzip определяется по магии файла.",
    "source": "README.md, раздел «Тесты» (широкая выгрузка gzip); описание _load_osm_file в src/geosite/cli.py",
    "claims": [
      {
        "id": "C1",
        "text": "Успешно прочитанный файл содержит массив elements.",
        "expect": [
          {"match": {"event": "CLI.OSM_FILE.CHECK"}, "min": 1},
          {"none": {"event": "CLI.OSM_FILE.CHECK", "detail.ok": false}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from __future__ import annotations

import math
from typing import Any

import numpy as np
from probe import emit


def _segment_inside_length(p0: np.ndarray, p1: np.ndarray, radius: float) -> float:
    """Длина части отрезка p0-p1 внутри круга с центром в нуле."""
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    a = float(np.dot(d, d))
    if a <= 0.0:
        return 0.0
    b = 2.0 * float(np.dot(p0, d))
    c = float(np.dot(p0, p0)) - radius * radius
    disc = b * b - 4.0 * a * c
    if disc <= 0.0:
        return math.sqrt(a) if (np.linalg.norm(p0) < radius and np.linalg.norm(p1) < radius) else 0.0
    root = math.sqrt(disc)
    r1 = (-b - root) / (2.0 * a)
    r2 = (-b + root) / (2.0 * a)
    lo = max(0.0, min(r1, r2))
    hi = min(1.0, max(r1, r2))
    if hi <= lo:
        return 0.0
    return (hi - lo) * math.sqrt(a)


def _segment_distance_to_origin(p0: np.ndarray, p1: np.ndarray) -> float:
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    d = p1 - p0
    den = float(np.dot(d, d))
    if den <= 0.0:
        return float(np.linalg.norm(p0))
    t = float(np.clip(-np.dot(p0, d) / den, 0.0, 1.0))
    return float(np.linalg.norm(p0 + d * t))


def _pieces_length(pieces: Any) -> float:
    total = 0.0
    for piece in pieces or []:
        arr = np.asarray(piece, dtype=float)
        if arr.ndim == 2 and len(arr) >= 2:
            total += float(np.hypot(*np.diff(arr, axis=0).T).sum())
    return total


def prove_crossings(args: dict, result: Any) -> None:
    pts = np.asarray(args.get("pts"), dtype=float)
    radius = float(args.get("radius"))
    if pts.ndim != 2 or len(pts) != 2:
        return
    p0, p1 = pts[0], pts[1]
    d0 = float(np.linalg.norm(p0))
    d1 = float(np.linalg.norm(p1))
    if d0 <= radius + 1e-6 or d1 <= radius + 1e-6:
        return
    if _segment_distance_to_origin(p0, p1) >= radius - 1e-6:
        return
    actual = len(result) if result is not None else -1
    emit(
        "WATER.CROSS.CHECK",
        req=["REQ-0001"],
        detail={"ok": actual == 2, "actual": int(actual), "expected": 2},
    )


def prove_clip_near(args: dict, result: Any) -> None:
    pts = np.asarray(args.get("pts"), dtype=float)
    limit = float(args.get("limit_m"))
    if pts.ndim != 2 or len(pts) != 2:
        return
    p0, p1 = pts[0], pts[1]
    if float(np.linalg.norm(p0)) <= limit + 1e-6 or float(np.linalg.norm(p1)) <= limit + 1e-6:
        return
    if _segment_distance_to_origin(p0, p1) >= limit - 1e-6:
        return
    expected = _segment_inside_length(p0, p1, limit)
    actual = _pieces_length(result)
    ok = abs(actual - expected) <= 0.5
    emit(
        "WATER.CLIP.CHECK",
        req=["REQ-0002"],
        detail={
            "ok": bool(ok),
            "actual_m": round(float(actual), 3),
            "expected_m": round(float(expected), 3),
        },
    )


def prove_coverage(args: dict, result: Any) -> None:
    coords = args.get("coords")
    if not coords or len(coords) != 2:
        return
    crs = args.get("crs")
    radius = float(args.get("radius_m"))
    site_xy = np.asarray(args.get("site_xy"), dtype=float)
    try:
        from pyproj import Transformer
        from geosite import geo

        tr = Transformer.from_crs("EPSG:4326", geo.crs_str(crs), always_xy=True)
        lons = [float(coords[0][0]), float(coords[1][0])]
        lats = [float(coords[0][1]), float(coords[1][1])]
        xs, ys = tr.transform(lons, lats)
        pts = np.column_stack([xs, ys]) - site_xy
    except Exception:
        return
    p0, p1 = pts[0], pts[1]
    total = float(np.linalg.norm(p1 - p0))
    expected = _segment_inside_length(p0, p1, radius)
    if expected <= 0.5 or expected >= total - 0.5:
        return
    actual = float(result) if result is not None else -1.0
    ok = abs(actual - expected) <= 1.0
    emit(
        "WATER.COVERAGE.CHECK",
        req=["REQ-0003"],
        detail={
            "ok": bool(ok),
            "actual_m": round(actual, 3),
            "expected_m": round(expected, 3),
        },
    )


def prove_assemble_relation(args: dict, result: Any) -> None:
    el = args.get("el") or {}
    tags = el.get("tags") or {}
    if el.get("id") != 999001 and tags.get("name") != "PROBE_REL":
        return
    members = el.get("members") or []
    expected = 0
    for member in members:
        if member.get("type") != "way":
            continue
        if (member.get("role") or "").lower() == "inner":
            continue
        geom = member.get("geometry") or []
        if len(geom) >= 4 and geom[0] == geom[-1]:
            expected += 1
    actual = len(result) if result is not None else -1
    ok = actual >= expected
    emit(
        "WATER.RELATION.ASSEMBLE",
        req=["REQ-0004"],
        detail={"ok": bool(ok), "actual": int(actual), "expected": int(expected)},
    )


def _is_open_feature(feature: Any) -> bool:
    tags = getattr(feature, "tags", None) or {}
    for key in ("tunnel", "covered", "location", "indoor"):
        value = str(tags.get(key) or "").lower()
        if value in {"culvert", "yes", "underground", "covered"}:
            return False
    return True


def _same_endpoints(line: Any, feature: Any) -> bool:
    try:
        lc = list(line.coords)
        fc = list(feature.coords)
        if not lc or not fc:
            return False
        a0, a1 = lc[0], lc[-1]
        b0, b1 = fc[0], fc[-1]
        return (abs(float(a0[0]) - float(b0[0])) < 1e-10
                and abs(float(a0[1]) - float(b0[1])) < 1e-10
                and abs(float(a1[0]) - float(b1[0])) < 1e-10
                and abs(float(a1[1]) - float(b1[1])) < 1e-10)
    except Exception:
        return False


def prove_merge_by_name(args: dict, result: Any) -> None:
    features = args.get("features") or []
    marker = [f for f in features if getattr(f, "name", None) == "PROBE_HIDDEN_SPLIT"]
    if not marker:
        return
    open_feature = next((f for f in marker if _is_open_feature(f)), None)
    if open_feature is None:
        return
    lines = [line for line in (result or []) if _same_endpoints(line, open_feature)]
    if not lines:
        emit(
            "WATER.HIDDEN.SPLIT",
            req=["REQ-0005"],
            detail={"ok": False, "open_share": None, "reason": "open line not found"},
        )
        return
    share = getattr(lines[0], "hidden_share", None)
    ok = share is not None and float(share) <= 0.01
    emit(
        "WATER.HIDDEN.SPLIT",
        req=["REQ-0005"],
        detail={"ok": bool(ok), "open_share": None if share is None else float(share)},
    )


def prove_ask(args: dict, result: Any) -> None:
    query = str(args.get("query") or "")
    if "PROBE_PARTIAL_EMPTY" not in query:
        return
    accepted = (
        isinstance(result, dict)
        and isinstance(result.get("elements"), list)
        and len(result.get("elements") or []) == 0
    )
    emit(
        "WATER.ASK.PARTIAL_EMPTY",
        req=["REQ-0006"],
        detail={"accepted_empty": bool(accepted)},
    )


def prove_water_mouth(args: dict, result: Any) -> None:
    if not isinstance(result, dict):
        return
    capped = int(result.get("capped_sides", 0))
    width_capped = bool(result.get("width_capped"))
    enclosure = result.get("enclosure")
    closure = result.get("closure_index")
    reason = result.get("closure_reason")
    confidence = result.get("closure_confidence")

    ok = width_capped == (capped > 0)
    if capped >= 2:
        ok = ok and closure is None and reason == "flat_valley"
    if reason == "flat_valley" and closure is not None:
        ok = False
    if closure is not None and enclosure is not None:
        expected_closure = float(enclosure) / (1.0 + float(enclosure))
        if abs(float(closure) - expected_closure) > 0.002:
            ok = False
    if capped > 0 or (enclosure is not None and float(enclosure) < 0.05):
        expected_conf = "low"
    elif enclosure is not None and float(enclosure) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    if confidence != expected_conf:
        ok = False

    emit(
        "WATER.MOUTH.CHECK",
        req=["REQ-0007"],
        detail={"ok": bool(ok), "capped_sides": capped, "confidence": str(confidence)},
    )


def prove_detect_loop(args: dict, result: Any) -> None:
    if result is None:
        emit("WATER.LOOP.CHECK", req=["REQ-0009"], detail={"ok": True, "kind": "none"})
        return
    if not isinstance(result, dict):
        return

    ratio = float(result.get("ratio", 0.0))
    turn = float(result.get("turn_deg", 0.0))
    area_k = float(result.get("area_k", 0.0))
    is_loop = bool(result.get("is_loop"))

    ok = True
    if is_loop:
        ok = ratio >= 2.999 and turn >= 179.999 and area_k >= 0.049
    else:
        if ratio >= 3.001 and turn >= 180.001 and area_k >= 0.0501:
            ok = False

    position = result.get("site_position")
    if position not in {"inside", "outside_convex", "outside_concave"}:
        ok = False

    margins = result.get("margin")
    confidence = result.get("confidence")
    if isinstance(margins, dict) and all(k in margins for k in ("ratio", "turn", "area")):
        worst = min(float(margins["ratio"]), float(margins["turn"]), float(margins["area"]))
        if worst < 0.09:
            if confidence != "low":
                ok = False
        elif 0.11 < worst < 0.29:
            if confidence != "medium":
                ok = False
        elif worst > 0.31:
            if confidence != "high":
                ok = False

    emit(
        "WATER.LOOP.CHECK",
        req=["REQ-0009"],
        detail={"ok": bool(ok), "is_loop": is_loop, "site_position": str(position)},
    )


def prove_measure_feature(args: dict, result: Any) -> None:
    feature = args.get("feature")
    name = getattr(feature, "name", None) if feature is not None else None

    if name == "PROBE_LOS":
        visible = getattr(result, "outflow_visible", None) if result is not None else None
        emit(
            "WATER.FEATURE.LOS",
            req=["REQ-0008"],
            detail={"ok": visible is True, "outflow_visible": visible},
        )

    share = getattr(feature, "hidden_share", None) if feature is not None else None
    geom = getattr(feature, "geom", "line") if feature is not None else "line"
    if result is not None and geom == "line" and share is not None and float(share) >= 0.8:
        ok = getattr(result, "kind", None) == "culvert" and getattr(result, "visible", None) is False
        emit(
            "WATER.FEATURE.HIDDEN",
            req=["REQ-0005"],
            detail={
                "ok": bool(ok),
                "kind": getattr(result, "kind", None),
                "visible": getattr(result, "visible", None),
            },
        )


def prove_find_confluences(args: dict, result: Any) -> None:
    if not isinstance(result, dict):
        return
    max_per_line = int(args.get("max_per_line", 5))
    ok = True
    allowed_kinds = {"confluence", "canal_junction", "culvert_outfall"}
    for items in result.values():
        if len(items) > max_per_line:
            ok = False
        previous = -1.0
        for item in items:
            if not all(key in item for key in ("with", "dist_m", "mountain", "kind")):
                ok = False
            dist = float(item.get("dist_m", -1.0))
            if dist < previous:
                ok = False
            previous = dist
            if item.get("kind") not in allowed_kinds:
                ok = False
    emit("WATER.CONFLUENCE.CHECK", req=["REQ-0010"], detail={"ok": bool(ok)})


def prove_reason_for(args: dict, result: Any) -> None:
    osm = args.get("osm")
    wc = args.get("wc")
    if osm is None or wc is None:
        return
    diff = abs(float(osm) - float(wc))
    if diff <= 0.03:
        ok = result is None
    else:
        ok = result is not None
    emit("CALIB.REASON.CHECK", req=["REQ-0011"], detail={"ok": bool(ok), "reason": result})


def prove_confidence_for(args: dict, result: Any) -> None:
    osm = args.get("osm")
    wc = args.get("wc")
    ring_diff = args.get("ring_diff")
    reason = args.get("reason")
    if osm is None or wc is None or ring_diff is None:
        return
    if abs(float(osm) - float(wc)) > 0.03 or reason is not None:
        expected = "low"
    elif abs(float(ring_diff)) > 0.01:
        expected = "medium"
    else:
        expected = "high"
    emit(
        "CALIB.CONFIDENCE.CHECK",
        req=["REQ-0011"],
        detail={"ok": result == expected, "got": result, "expected": expected},
    )


def prove_choose(args: dict, result: Any) -> None:
    osm = args.get("osm")
    wc = args.get("wc")
    if osm is None or wc is None:
        return
    osm_f = float(osm)
    wc_f = float(wc)
    reason = args.get("reason")
    osm_r = round(osm_f, 4)
    wc_r = round(wc_f, 4)
    ok = result == osm_r or result == wc_r
    if reason is None:
        ok = ok and result == osm_r
    if reason in {"axis_line", "stale_osm"}:
        blind = osm_f < 0.005 or osm_f < 0.25 * wc_f
        if blind and wc_f >= 0.01:
            ok = ok and result == wc_r
    if reason == "tidal_flat":
        ok = ok and result == osm_r
    emit(
        "CALIB.CHOOSE.CHECK",
        req=["REQ-0011"],
        detail={"ok": bool(ok), "reason": reason, "chosen": result},
    )


def prove_load_osm_file(args: dict, result: Any) -> None:
    path = args.get("path")
    if path is None or result is None:
        return
    ok = isinstance(result, dict) and isinstance(result.get("elements"), list)
    emit("CLI.OSM_FILE.CHECK", req=["REQ-0012"], detail={"ok": bool(ok)})


PROVE = {
    "geosite.water:_crossings_with_circle": prove_crossings,
    "geosite.water:clip_near": prove_clip_near,
    "geosite.water:_coverage_m": prove_coverage,
    "geosite.water:_assemble_relation": prove_assemble_relation,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_ask": prove_ask,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.calibrate:choose": prove_choose,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
}
>>>

<<<FILE test_scenario.py
from __future__ import annotations

import json
import urllib.error


def test_probe_crossings_and_clip_segment_through_circle():
    import numpy as np
    from geosite import water

    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]], dtype=float)
    water._crossings_with_circle(pts, 2000.0)
    water.clip_near(pts, 2000.0)


def test_probe_coverage_segment_crosses_circle():
    import numpy as np
    from pyproj import Transformer
    from geosite import water

    lat, lon = 51.5, -0.1
    forward = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    inverse = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    x0, y0 = forward.transform(lon, lat)
    coords = []
    for dx in (-100.0, 3000.0):
        lo, la = inverse.transform(x0 + dx, y0)
        coords.append((float(lo), float(la)))
    water._coverage_m(coords, np.array([x0, y0]), 32630, 2000.0)


def test_probe_relation_with_many_outer_rings():
    from geosite import water

    members = []
    for i in range(10):
        lon0 = -0.015 + i * 0.003
        lat0 = 0.0
        ring = [
            (lon0, lat0),
            (lon0 + 0.001, lat0),
            (lon0 + 0.001, lat0 + 0.001),
            (lon0, lat0 + 0.001),
            (lon0, lat0),
        ]
        geometry = [{"lon": float(lo), "lat": float(la)} for lo, la in ring]
        members.append({"type": "way", "role": "outer", "geometry": geometry})
    el = {
        "type": "relation",
        "id": 999001,
        "tags": {"natural": "water", "name": "PROBE_REL"},
        "members": members,
    }
    water._assemble_relation(el, lat=0.0, lon=0.0, radius_m=10000.0)


def test_probe_hidden_share_is_per_disconnected_line():
    from geosite import water
    from geosite.water import Feature

    lat = 51.5
    buried = Feature(
        999010,
        "way",
        "PROBE_HIDDEN_SPLIT",
        "river",
        {"waterway": "river", "tunnel": "culvert"},
        [(-0.100, lat), (-0.080, lat)],
        False,
        "line",
    )
    open_part = Feature(
        999011,
        "way",
        "PROBE_HIDDEN_SPLIT",
        "river",
        {"waterway": "river"},
        [(-0.050, lat), (-0.048, lat)],
        False,
        "line",
    )
    water.merge_by_name([buried, open_part], max_gap_m=150.0, near=None)


def test_probe_ask_empty_from_one_mirror(monkeypatch):
    from geosite import water

    class Response:
        def __init__(self, payload: bytes):
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return self.payload

    def fake_urlopen(req, timeout=None):
        url = getattr(req, "full_url", "")
        if "err1" in url or "err2" in url:
            raise urllib.error.URLError("offline")
        return Response(json.dumps({"elements": []}).encode("utf-8"))

    monkeypatch.setattr(water, "MIRRORS", ["https://err1", "https://empty", "https://err2"])
    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_: None)

    try:
        water._ask("PROBE_PARTIAL_EMPTY", retries=1, timeout=1)
    except RuntimeError:
        pass


def test_probe_line_of_sight_starts_at_site():
    import numpy as np
    from affine import Affine
    from pyproj import Transformer
    from geosite import water
    from geosite.dem import DemGrid
    from geosite.water import Feature

    lat, lon = 51.5, -0.1
    forward = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    inverse = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    x0, y0 = forward.transform(lon, lat)

    n = 501
    res = 50.0
    xmin = x0 - 12500.0
    ymax = y0 + 12500.0
    data = np.full((n, n), 100.0, dtype="float32")
    grid = DemGrid(data, Affine(res, 0.0, xmin, 0.0, -res, ymax), "EPSG:32630", res)

    xs = np.arange(x0 - 9000.0, x0 + 9000.0 + 1.0, 100.0)
    ys = np.full_like(xs, y0)
    lons, lats = inverse.transform(xs, ys)
    coords = [(float(lo), float(la)) for lo, la in zip(lons, lats)]

    feature = Feature(
        999012,
        "way",
        "PROBE_LOS",
        "river",
        {"waterway": "river"},
        coords,
        False,
        "line",
    )
    water.measure_feature(
        feature,
        site_xy=np.array([x0, y0]),
        lat=lat,
        lon=lon,
        crs=32630,
        grid=grid,
    )
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "Функция _crossings_with_circle пропускает отрезок, если оба его конца вне круга: условие (da-radius)*(db-radius) > 0 отбрасывает и случай, когда отрезок проходит через круг. Для отрезка (-3000,0)-(3000,0) радиуса 2000 возвращается 0 пересечений вместо 2.",
  "REQ-0002#C1": "clip_near отслеживает только переход «внутри/снаружи» между концами одного отрезка; отрезок с обоими концами вне круга, проходящий через него, полностью теряется, хотя по описанию должен быть обрезан по границе круга с сохранением точек пересечения.",
  "REQ-0003#C1": "_coverage_m относит весь отрезок к кругу по положению его середины, а не вычисляет длину части отрезка внутри круга. Для отрезка от -100 до 3000 м при радиусе 2000 м возвращается вся длина 3100 м вместо 2100 м, что искажает length_2km_m и пороги I-07.",
  "REQ-0004#C1": "_assemble_relation имеет скрытый предел limit=8 и прекращает сборку после восьми полигонов. Отношение с десятью раздельными внешними контурами даёт 8 объектов вместо 10; это противоречит сборке мультиполигона целиком и документации о 88 полигонах Темзы.",
  "REQ-0005#C1": "merge_by_name вычисляет hidden_share и hidden по всем одноимённым кускам до разбиения на связные компоненты и затем присваивает одно и то же значение каждой отдельной линии. Открытая несвязанная линия получает hidden_share подземной соседней линии (>0.8) и может быть ошибочно классифицирована как труба.",
  "REQ-0006#C1": "_ask возвращает пустой payload, если его вернуло хотя бы одно зеркало, даже когда остальные зеркала завершились ошибкой. По описанию пустой ответ допустим только после подтверждения пустоты всеми зеркалами.",
  "REQ-0008#C1": "measure_feature вызывает _line_of_sight с начальной точкой np.zeros(2), тогда как _water_mouth возвращает _x и _y в абсолютных координатах UTM. Проверка видимости считается из координаты (0,0), а не из участка; на ровной площадке с корректно измеренными вратами outflow_visible получается None вместо True."
}
>>>
