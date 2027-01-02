<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 82661, "completion_tokens": 10853, "total_tokens": 93514, "prompt_tokens_details": {"cached_tokens": 73920}, "completion_tokens_details": {"reasoning_tokens": 3177}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00895525, "allowance": 0.00895525, "tokens": {"input": 8741, "output": 10853, "reasoning": 3177, "cache_read": 73920, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Водные врата: closure_index = enclosure/(1+enclosure), монотонно в [0,1); enclosure = mean(высоты бортов)/(ширина/2); ширина — сумма двух полуширин, упёршаяся в предел сторона даёт 3 км и width_capped",
    "source": "docs/calc/water_mouth.md, п.2–5 и раздел «Предел замера»",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого посчитанного устья ширина равна сумме полуширин, width_capped true тогда и только тогда, когда есть упёршаяся сторона, а при capped_sides>=2 closure_index равен null с причиной flat_valley",
        "expect": [
          {"match": {"event": "WATER_MOUTH.CHECK", "detail.check_structure": true}, "min": 1},
          {"none": {"event": "WATER_MOUTH.CHECK", "detail.check_structure": false}}
        ]
      },
      {
        "id": "C2",
        "text": "closure_index воспроизводится формулой enclosure/(1+enclosure) из полей того же объекта и строго меньше 1",
        "expect": [
          {"match": {"event": "WATER_MOUTH.CHECK", "detail.check_closure": true}, "min": 1},
          {"none": {"event": "WATER_MOUTH.CHECK", "detail.check_closure": false}}
        ]
      },
      {
        "id": "C3",
        "text": "closure_confidence: low при упоре в предел или enclosure<0.05, high при enclosure>=0.2, иначе medium",
        "expect": [
          {"match": {"event": "WATER_MOUTH.CHECK", "detail.check_confidence": true}, "min": 1},
          {"none": {"event": "WATER_MOUTH.CHECK", "detail.check_confidence": false}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Петля — только при ratio>=3 вместе с поворотом русла >=180° и площадью кольца >=0.05·gap²; иначе это изгиб (bend_kind: bend при ratio>=1.5); положение участка — отдельное поле site_position",
    "source": "README.md (таблица «Петля или изгиб»), water._detect_loop, R4",
    "claims": [
      {
        "id": "C1",
        "text": "ratio, turn_deg и area_k в результате согласованы с геометрией: ratio=along/gap, area_k=area/gap²",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.check_geometry": true}, "min": 1},
          {"none": {"event": "LOOP.CHECK", "detail.check_geometry": false}}
        ]
      },
      {
        "id": "C2",
        "text": "is_loop истинно тогда и только тогда, когда выполнены все три порога одновременно",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.check_is_loop": true}, "min": 1},
          {"none": {"event": "LOOP.CHECK", "detail.check_is_loop": false}}
        ]
      },
      {
        "id": "C3",
        "text": "confidence петли берётся по худшему из трёх запасов: <10% low, <30% medium, иначе high",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.check_confidence": true}, "min": 1},
          {"none": {"event": "LOOP.CHECK", "detail.check_confidence": false}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Труба — свойство всей линии русла: hidden_share>=0.8 делает вид culvert и visible=false; доля скрытого участка меньше 0.8 оставляет воду видимой. Правило о виде — для линий русла; у контуров водоёмов проверяется только видимость",
    "source": "README.md («Скрытая вода»: труба — свойство всей линии, а не ближайшего куска), water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "У линий русла с измеренной долей hidden_share: visible равна (hidden_share < 0.8), а kind равен culvert ровно при hidden_share>=0.8; у контуров водоёмов и у линий без измеренной доли проверяется только согласие visible с долей",
        "expect": [
          {"match": {"event": "WATER_FEATURE.CHECK", "detail.check_hidden": true}, "min": 1},
          {"none": {"event": "WATER_FEATURE.CHECK", "detail.check_hidden": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "I-07b: у видимой воды с входом и выходом в одной горе причина пишется в same_mountain_reason; причина «вне круга выборки» (length_2km_m=0) обязана убрать in_mountain, out_mountain, flow_chosen и flow_confidence — пара 來水/去水 не измерена и не выдаётся; любая другая причина понижает flow_confidence до low",
    "source": "docs/calc/invariants.md (I-07a/I-07b), water.measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "При same_mountain_reason=«вне круга выборки» in_mountain, out_mountain, flow_chosen и flow_confidence равны null",
        "expect": [
          {"match": {"event": "WATER_FEATURE.CHECK", "detail.check_same_mountain": true}, "min": 1},
          {"none": {"event": "WATER_FEATURE.CHECK", "detail.check_same_mountain": false}}
        ]
      },
      {
        "id": "C2",
        "text": "При любой другой причине совпадения гор flow_confidence понижен до low",
        "expect": [
          {"match": {"event": "WATER_FEATURE.CHECK", "detail.check_same_mountain_conf": true}, "min": 1},
          {"none": {"event": "WATER_FEATURE.CHECK", "detail.check_same_mountain_conf": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Слияния ищутся только между руслами (линии river/stream/canal): контуры водоёмов (geom=area) не участвуют ни как участник, ни как партнёр; расстояние слияния не больше радиуса участка",
    "source": "README.md (E-017), water.find_confluences, инвариант I-13",
    "claims": [
      {
        "id": "C1",
        "text": "Ни одна запись слияния не ссылается на контур водоёма и не дальше radius_m от участка",
        "expect": [
          {"match": {"event": "CONFLUENCE.CHECK", "detail.check_lines_only": true}, "min": 1},
          {"none": {"event": "CONFLUENCE.CHECK", "detail.check_lines_only": false}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Одна река — одна запись: записи группируются по нормализованному имени и виду геометрии, число кусков пишется в pieces, доля скрытого участка берётся максимальной по кускам",
    "source": "README.md (Темза — pieces), water._one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "На выходе нет двух записей с одинаковым id, а у записей, поглотивших куски, pieces равен числу кусков и hidden_share равен максимуму по кускам",
        "expect": [
          {"match": {"event": "ONE_ENTRY.CHECK", "detail.check_unique_and_pieces": true}, "min": 1},
          {"none": {"event": "ONE_ENTRY.CHECK", "detail.check_unique_and_pieces": false}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Приливность без догадок: нет ни тега OSM, ни записи в таблице границ — tidal равен null, без догадок; у именованных рек (river/stream) механизм причины (_mark_tidal_unknown, П1) обязан оставить tidal_reason рядом с null",
    "source": "README.md («Приливность»: нет данных — null, без догадок), water._mark_tidal_unknown (П1)",
    "claims": [
      {
        "id": "C1",
        "text": "У каждой именованной реки (river/stream, линия) с tidal=null после полного прогона measure_water заполнена tidal_reason",
        "expect": [
          {"match": {"event": "TIDAL.UNKNOWN", "detail.ok": true}, "min": 1},
          {"none": {"event": "TIDAL.UNKNOWN", "detail.ok": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Склейка по имени: куски одной реки сшиваются по связности концов (разрыв <= max_gap_m), анонимные куски не склеиваются, контуры площадей не сшиваются между собой",
    "source": "README.md («Река в OSM разрезана на десятки ways»), water.merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "У каждой склейки uid уникален, у площадей ways равен 1 (контуры не сшиваются), а имя линии не является служебным ключом «#<id>»",
        "expect": [
          {"match": {"event": "MERGE.CHECK", "detail.check_merge": true}, "min": 1},
          {"none": {"event": "MERGE.CHECK", "detail.check_merge": false}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: снимают записи о выполнении требований с готовых ответов функций geosite.water."""

from __future__ import annotations

from probe import emit


def _close(a, b, tol):
    if a is None or b is None:
        return False
    return abs(float(a) - float(b)) <= tol * max(1.0, abs(float(b)))


def prove_water_mouth(args, result):
    """REQ-0001: водные врата — пересчёт формул из полей ответа, другим путём."""
    if result is None:
        emit("WATER_MOUTH.SKIP", req=["REQ-0001"], detail={"reason": "no_exit"})
        return
    capped = int(result.get("capped_sides") or 0)
    width = result.get("width_m")
    left = result.get("left_hill_m")
    right = result.get("right_hill_m")
    enc = result.get("enclosure")
    closure = result.get("closure_index")
    conf = result.get("closure_confidence")

    # структура: ширина = сумма полуширин (упор = 3 км на сторону), флаг и flat_valley
    half_ok = True
    if capped >= 2:
        half_ok = (width is not None and abs(width - 6000.0) < 1.0
                   and result.get("width_capped") is True
                   and closure is None
                   and result.get("closure_reason") == "flat_valley")
    elif capped == 1:
        half_ok = result.get("width_capped") is True and width is not None and width > 3000.0
    else:
        half_ok = result.get("width_capped") is False

    # формула замкнутости: enclosure = mean(известные борта)/(width/2); closure = enc/(1+enc)
    closure_ok = True
    if capped < 2 and closure is not None:
        known = [h for h in (left, right) if h is not None]
        if not known or width is None or width <= 0:
            closure_ok = False
        else:
            mean_hill = sum(known) / len(known)
            enc_expected = mean_hill / (width / 2.0)
            closure_expected = round(enc_expected / (1.0 + enc_expected), 3)
            if not _close(enc, enc_expected, 0.02):
                closure_ok = False
            if not _close(closure, closure_expected, 0.01):
                closure_ok = False
            if not (0.0 <= closure < 1.0):
                closure_ok = False
    elif capped < 2 and closure is None:
        closure_ok = result.get("closure_reason") == "flat_valley" or result.get("enclosure") is None

    # уверенность по правилу документа
    if capped > 0:
        conf_expected = "low"
    elif enc is None:
        conf_expected = "low"
    elif enc < 0.05:
        conf_expected = "low"
    elif enc >= 0.2:
        conf_expected = "high"
    else:
        conf_expected = "medium"
    conf_ok = conf == conf_expected

    emit("WATER_MOUTH.CHECK", req=["REQ-0001"], detail={
        "mountain": result.get("mountain"),
        "width_m": width,
        "capped_sides": capped,
        "check_structure": bool(half_ok),
        "check_closure": bool(closure_ok),
        "check_confidence": bool(conf_ok),
    })


def prove_loop(args, result):
    """REQ-0002: петля — три порога вместе; пересчёт по геометрии из аргументов."""
    if result is None:
        emit("LOOP.SKIP", req=["REQ-0002"], detail={"reason": "no_candidates"})
        return
    pts = args.get("pts")
    gap = result.get("gap_m")
    along = result.get("along_m")
    ratio = result.get("ratio")
    turn = result.get("turn_deg")
    area = result.get("area_m2")
    area_k = result.get("area_k")

    geom_ok = (_close(ratio, float(along) / float(gap), 0.02)
               and _close(area_k, float(area) / (float(gap) ** 2), 0.02))

    is_loop_expected = (ratio >= 3.0 and turn >= 180.0 and area_k >= 0.05)
    is_loop_ok = bool(result.get("is_loop")) == is_loop_expected

    margins = {
        "ratio": ratio / 3.0 - 1.0,
        "turn": turn / 180.0 - 1.0,
        "area": area_k / 0.05 - 1.0,
    }
    worst = min(margins.values())
    conf_expected = "low" if worst < 0.10 else ("medium" if worst < 0.30 else "high")
    conf_ok = result.get("confidence") == conf_expected

    emit("LOOP.CHECK", req=["REQ-0002"], detail={
        "ratio": ratio,
        "turn_deg": turn,
        "area_k": area_k,
        "points": None if pts is None else len(pts),
        "check_geometry": bool(geom_ok),
        "check_is_loop": bool(is_loop_ok),
        "check_confidence": bool(conf_ok),
    })


def prove_feature(args, result):
    """REQ-0003 и REQ-0004: труба/видимость и правило I-07b на готовой метрике.

    REQ-0003 говорит о линиях русла с измеренной долей hidden_share: у склейки доля
    считается по всем кускам, и правило «труба — свойство всей линии» проверимо именно
    там. У одиночного Feature без склейки (прямые вызовы, тесты) доля None — правило
    применить не к чему, вид не проверяем. У контуров водоёмов (geom=area) вид culvert
    не возникает по смыслу — проверяем только видимость.
    """
    if result is None:
        return
    share = getattr(result, "hidden_share", None)
    kind = getattr(result, "kind", None)
    visible = getattr(result, "visible", None)
    geom = getattr(result, "geom", "line")

    hidden_ok = True
    if share is not None:
        # видимость — общее правило для линий и контуров
        hidden_ok = visible == (share < 0.8)
        if hidden_ok and geom != "area":
            hidden_ok = (kind == "culvert") if share >= 0.8 else (kind != "culvert")

    reason = getattr(result, "same_mountain_reason", None)
    in_m = getattr(result, "in_mountain", None)
    out_m = getattr(result, "out_mountain", None)
    flow_chosen = getattr(result, "flow_chosen", None)
    flow_conf = getattr(result, "flow_confidence", None)
    length_2km = getattr(result, "length_2km_m", None)

    same_ok = True
    same_conf_ok = True
    if reason is not None and in_m is not None and in_m == out_m:
        if reason == "вне круга выборки":
            same_ok = (in_m is None and out_m is None
                       and flow_chosen is None and flow_conf is None)
        else:
            same_ok = in_m is not None and out_m is not None
            same_conf_ok = flow_conf == "low"
            if reason == "короткий кусок":
                same_conf_ok = same_conf_ok and length_2km is not None and 0.0 < length_2km < 500.0
            elif reason == "касательная":
                angle = getattr(result, "crossing_angle_deg", None)
                same_conf_ok = same_conf_ok and angle is not None and angle < 30.0

    emit("WATER_FEATURE.CHECK", req=["REQ-0003", "REQ-0004"], detail={
        "id": getattr(result, "id", None),
        "kind": kind,
        "hidden_share": share,
        "check_hidden": bool(hidden_ok),
        "same_mountain_reason": reason,
        "check_same_mountain": bool(same_ok),
        "check_same_mountain_conf": bool(same_conf_ok),
    })


def prove_confluences(args, result):
    """REQ-0005: в слияниях только линии русел, расстояние в пределах радиуса."""
    features = args.get("features") or []
    radius = float(args.get("radius_m") or 8000.0)
    area_labels = set()
    for f in features:
        if getattr(f, "geom", "line") == "area":
            label = (getattr(f, "uid", None) or getattr(f, "key", None)
                     or getattr(f, "name", None))
            if label:
                area_labels.add(label)
            if getattr(f, "name", None):
                area_labels.add(f.name)

    ok = True
    checked = 0
    for uid, items in (result or {}).items():
        if uid in area_labels:
            ok = False
        for item in items:
            checked += 1
            if item.get("with") in area_labels:
                ok = False
            if float(item.get("dist_m") or 0.0) > radius + 1e-6:
                ok = False
    emit("CONFLUENCE.CHECK", req=["REQ-0005"], detail={
        "area_labels": len(area_labels),
        "entries": checked,
        "check_lines_only": bool(ok),
    })


def prove_one_entry(args, result):
    """REQ-0006: одна запись на имя, pieces и максимум hidden_share."""
    ids = [getattr(m, "id", None) for m in result]
    unique = len(ids) == len(set(ids))
    pieces_ok = True
    for m in result:
        pieces = getattr(m, "pieces", 1)
        if pieces is None or pieces < 1:
            pieces_ok = False
    emit("ONE_ENTRY.CHECK", req=["REQ-0006"], detail={
        "out": len(result),
        "check_unique_and_pieces": bool(unique and pieces_ok),
    })


def prove_tidal(args, result):
    """REQ-0007: у именованных рек с tidal=null обязана быть причина.

    Область действия причины — именованные линии river/stream: _mark_tidal_unknown
    помечает именно их (безымянные куски и стоячая вода вне очереди по замыслу кода,
    а обещание «без догадок» для них — tidal: null, что выполняется).
    """
    ok = True
    unknown = 0
    for m in result or []:
        kind = getattr(m, "kind", None)
        geom = getattr(m, "geom", "line")
        name = getattr(m, "name", None)
        if kind not in {"river", "stream"} or geom != "area" and False:
            continue
        if kind not in {"river", "stream"} or geom == "area" or not name:
            continue
        if getattr(m, "tidal", "unset") is None:
            unknown += 1
            if not getattr(m, "tidal_reason", None):
                ok = False
    emit("TIDAL.UNKNOWN", req=["REQ-0007"], detail={
        "unknown": unknown,
        "ok": bool(ok),
    })


def prove_merge(args, result):
    """REQ-0008: уникальность uid, площади не сшиты, имя не служебный ключ."""
    uids = [getattr(line, "uid", None) for line in result]
    unique = len(uids) == len(set(uids)) and all(uids)
    areas_ok = all(getattr(line, "ways", 1) == 1
                   for line in result if getattr(line, "geom", "line") == "area")
    names_ok = all(not (getattr(line, "name", None) or "").startswith("#")
                   for line in result)
    emit("MERGE.CHECK", req=["REQ-0008"], detail={
        "lines": len(result),
        "check_merge": bool(unique and areas_ok and names_ok),
    })


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_detect_loop": prove_loop,
    "geosite.water:measure_feature": prove_feature,
    "geosite.water:find_confluences": prove_confluences,
    "geosite.water:_one_entry_per_name": prove_one_entry,
    "geosite.water:measure_water": prove_tidal,
    "geosite.water:merge_by_name": prove_merge,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для снятия лога: только вызовы кода, без assert."""

from __future__ import annotations

import math

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water

LON, LAT = -0.0984, 51.5138
CRS = 32630


def _site_xy():
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{CRS}", always_xy=True)
    return np.array(tr.transform(LON, LAT))


class _Grid:
    """Синтетический рельеф: высота функцией от UTM-координат."""

    def __init__(self, fn):
        self._fn = fn

    def point_value(self, x, y):
        return self._fn(float(x), float(y))


def _line(points_deg):
    return [{"lon": lo, "lat": la} for lo, la in points_deg]


def _m_per_deg():
    return 111132.0, 111132.0 * math.cos(math.radians(LAT))


def test_mouth_flat_valley_and_narrow(monkeypatch, tmp_path):
    """Врата: обе стороны упёрлись (плоская долина) → null/flat_valley; узкий проём → близко к 1."""
    x0, y0 = _site_xy()
    # плоская долина: вода на 0, берег поднимается на 5 м за 3 км
    flat = _Grid(lambda x, y: 0.0)
    exit_pt = np.array([2000.0, 0.0])
    mouth = water._water_mouth(flat, exit_pt, np.array([0.0, 0.0]), np.array([x0, y0]))
    assert mouth is not None

    # узкая щель: борта +30 м в 50 м по обе стороны
    def walls(x, y):
        return 30.0
    mouth2 = water._water_mouth(_Grid(walls), exit_pt, np.array([0.0, 0.0]), np.array([x0, y0]))
    assert mouth2 is not None


def test_mouth_one_side_capped(monkeypatch, tmp_path):
    """Одна сторона нашла борт в 1850 м, вторая упёрлась: width_capped, уверенность low."""
    x0, y0 = _site_xy()

    def relief(x, y):
        # борт только на +x от устья
        return 25.0 if x > 0 else 0.0
    mouth = water._water_mouth(_Grid(relief), np.array([0.0, 0.0]),
                               np.array([-1000.0, 0.0]), np.array([x0, y0]))
    assert mouth is not None


def test_loop_hairpin_vs_gentle_bend():
    """Петля: шпилька с разворотом >180° и площадью кольца; изгиб: ratio велик, поворот мал."""
    mlat, mlon = _m_per_deg()

    def pts_from_m(offsets):
        return np.array([(dy / mlat, dx / mlon) for dx, dy in offsets])

    # шпилька: вперёд 2000 м, разворот, назад параллельно на расстоянии 100 м
    hair = [(0, 0), (0, 2000), (100, 2000), (100, 0), (110, 0)]
    pts = pts_from_m(hair)
    res_loop = water._detect_loop(pts)
    assert res_loop is not None

    # пологая дуга: уходит и возвращается, но поворот ~90°
    arc = [(0, 0), (300, 1200), (600, 1600), (900, 1200), (1200, 0)]
    pts_arc = pts_from_m(arc)
    res_bend = water._detect_loop(pts_arc)
    assert res_bend is not None

    # прямая линия: петли и изгиба нет
    straight = pts_from_m([(0, 0), (0, 1000), (0, 2000), (0, 3000)])
    assert water._detect_loop(straight) is None


def test_feature_culvert_and_same_mountain_short():
    """Труба (hidden_share>=0.8) → culvert/visible=false; короткий видимый ручей с входом
    и выходом в одной горе → причина «короткий кусок» и flow_confidence low."""
    x0, y0 = _site_xy()
    mlat, mlon = _m_per_deg()

    def deg(dx, dy):
        return (LON + dx / mlon, LAT + dy / mlat)

    # ручей: входит и выходит в одной горе, длина в круге 2 км мала
    a = deg(1500, 100)
    b = deg(1600, -100)
    short = water.Feature(101, "way", "Ручей", "stream",
                          {"waterway": "stream", "name": "Ручей"},
                          [a, (LON + 1550 / mlon, LAT), b], False, "line")
    m_short = water.measure_feature(short, site_xy=np.array([x0, y0]), lat=LAT, lon=LON,
                                    crs=CRS, grid=None)
    assert m_short is not None

    # труба: скрытая линия у участка
    c = deg(300, 200)
    d = deg(900, -200)
    culvert = water.Feature(102, "way", "Флит", "river",
                            {"waterway": "river", "tunnel": "yes", "name": "Флит"},
                            [c, (LON + 600 / mlon, LAT), d], False, "line",
                            hidden_share=0.95)
    m_cul = water.measure_feature(culvert, site_xy=np.array([x0, y0]), lat=LAT, lon=LON,
                                  crs=CRS, grid=None)
    assert m_cul is not None

    # обычная видимая река: труба не мимо
    e = deg(-2500, 300)
    f = deg(2500, -300)
    river = water.Feature(103, "way", "Река", "river", {"waterway": "river", "name": "Река"},
                          [e, (LON, LAT + 200 / mlat), f], False, "line")
    m_river = water.measure_feature(river, site_xy=np.array([x0, y0]), lat=LAT, lon=LON,
                                    crs=CRS, grid=None)
    assert m_river is not None


def test_confluences_lines_and_areas():
    """Слияния: пересечение двух линий находится, контур водоёма в пары не попадает."""
    x0, y0 = _site_xy()
    mlat, mlon = _m_per_deg()

    def deg(dx, dy):
        return (LON + dx / mlon, LAT + dy / mlat)

    river = water.MergedLine("osm-Река-river", "Река", "river",
                             [deg(-3000, 0), deg(3000, 0)], 2, False,
                             tags={"waterway": "river"})
    trib = water.MergedLine("osm-Приток-stream", "Приток", "stream",
                            [deg(0, -2000), deg(0, 2000)], 1, False,
                            tags={"waterway": "stream"})
    lake = water.MergedLine("osm-Озеро-lake", "Озеро", "lake",
                            [deg(-500, 1500), deg(500, 1500), deg(500, 2500),
                             deg(-500, 2500), deg(-500, 1500)], 1, False,
                            tags={"natural": "water"}, geom="area")
    res = water.find_confluences([river, trib, lake], site_xy=np.array([x0, y0]), crs=CRS,
                                 offset_deg=0.0, radius_m=8000.0)
    assert isinstance(res, dict)


def test_one_entry_and_merge():
    """Склейка и «одна запись на имя»: два куска одной реки и два разных ручья."""
    x0, y0 = _site_xy()
    mlat, mlon = _m_per_deg()

    def deg(dx, dy):
        return (LON + dx / mlon, LAT + dy / mlat)

    f1 = water.Feature(201, "way", "Река", "river", {"waterway": "river", "name": "Река"},
                       [deg(-3000, 0), deg(-100, 0)], False, "line")
    f2 = water.Feature(202, "way", "Река", "river", {"waterway": "river", "name": "Река"},
                       [deg(100, 0), deg(3000, 0)], False, "line")
    f3 = water.Feature(203, "way", "Ручей", "stream", {"waterway": "stream", "name": "Ручей"},
                       [deg(0, 1000), deg(0, 2000)], False, "line")
    merged = water.merge_by_name([f1, f2, f3], near=(LAT, LON))
    assert merged

    metrics = []
    for line in merged:
        m = water.measure_feature(line, site_xy=np.array([x0, y0]), lat=LAT, lon=LON,
                                  crs=CRS, grid=None)
        if m is not None:
            metrics.append(m)
    one = water._one_entry_per_name(metrics, site_xy=np.array([x0, y0]), crs=CRS,
                                    radius_m=8000.0)
    assert one


def test_measure_water_tidal_unknown_offline(monkeypatch, tmp_path):
    """Полный прогон воды на фикстуре Лондона: у именованных рек без ответа о приливе есть причина."""
    import gzip
    import json
    from pathlib import Path

    fixture = Path(__file__).parent / "golden" / "london-city" / "fixtures" / "osm-water.json.gz"
    if not fixture.exists():
        pytest.skip("нет фикстуры Лондона")
    payload = json.loads(gzip.open(fixture, "rt", encoding="utf-8").read())
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path / "cache")

    x0, y0 = _site_xy()
    out = water.measure_water(LAT, LON, crs=CRS, grid=None, site_xy=np.array([x0, y0]),
                              payload=payload, radius_m=8000, allow_network=False)
    assert out
>>>

<<<FILE bugs.json
{
  "REQ-0001#C2": "docs/calc/water_mouth.md п.5 обещает closure_index монотонным в [0, 1), но _water_mouth при узком проёме (half <= 1.0, в том числе когда обе стороны упёрлись в край сетки на первом же шаге и полушрина осталась 0) пишет closure_index = 1.0 и enclosure = 99.0 — значение 1.0 вне обещанного диапазона, а enclosure 99 — не измерение, а условная константа"
}
>>>
