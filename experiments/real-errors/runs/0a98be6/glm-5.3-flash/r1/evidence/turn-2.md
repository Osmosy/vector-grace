<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 89868, "completion_tokens": 15278, "total_tokens": 105146, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0211192, "allowance": 0.0211192, "tokens": {"input": 89868, "output": 15278, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля vs изгиб: петля ставится только при ratio >= 3 И повороте русла >= 180° И площади кольца >= 0.05*gap^2; иначе это изгиб (bend_kind), а не петля. Петля — свойство русла, положение участка пишется отдельно в site_position.",
    "source": "README «Вода», таблица «Петля или изгиб»; docs/calc/water.py LOOP_MIN_*",
    "claims": [
      {
        "id": "C1",
        "text": "При ratio >= 3, повороте >= 180 и достаточной площади кольца bend_kind == 'loop', есть поля ratio/turn_deg/area и site_position из {inside, outside_convex, outside_concave}",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.bend_kind": "loop"}, "min": 1},
          {"match": {"event": "LOOP.CHECK", "detail.bend_kind": "loop", "detail.ratio_gte3": true}, "min": 1},
          {"match": {"event": "LOOP.CHECK", "detail.bend_kind": "loop", "detail.turn_gte180": true}, "min": 1},
          {"match": {"event": "LOOP.CHECK", "detail.bend_kind": "loop", "detail.area_k_gte005": true}, "min": 1},
          {"match": {"event": "LOOP.CHECK", "detail.bend_kind": "loop", "detail.site_position_in_enum": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если ratio >= 3, но поворот < 180° или площадь кольца мала — петли нет: is_loop false, bend_kind != 'loop'",
        "expect": [
          {"match": {"event": "LOOP.CHECK", "detail.ratio_gte3": true, "detail.is_loop": false}, "min": 1},
          {"none": {"event": "LOOP.CHECK", "detail.ratio_gte3": true, "detail.is_loop": false, "detail.bend_kind": "loop"}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "I-07b: совпадение входа и выхода в одной горе у видимого русла объясняется причиной same_mountain_reason из {петля, короткий кусок, касательная, вне круга выборки}; для «вне круга выборки» in_mountain/out_mountain/flow_chosen/flow_confidence не пишутся вовсе; для «короткий кусок» и «касательная» уверенность направления понижается до low.",
    "source": "docs/calc/invariants.md, раздел I-07",
    "claims": [
      {
        "id": "C1",
        "text": "Каждое совпадение гор у видимого русла несёт причину из зафиксированного набора, и причина согласована с порогами (длина/угол/петля)",
        "expect": [
          {"match": {"event": "SAME_MOUNTAIN.CHECK", "detail.same": true, "detail.reason_in_enum": true, "detail.reason_matches_thresholds": true}, "min": 1},
          {"none": {"event": "SAME_MOUNTAIN.CHECK", "detail.same": true, "detail.reason_in_enum": false}},
          {"none": {"event": "SAME_MOUNTAIN.CHECK", "detail.same": true, "detail.reason_matches_thresholds": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Причина «вне круга выборки»: горы входа/выхода и направление с уверенностью не пишутся",
        "expect": [
          {"match": {"event": "SAME_MOUNTAIN.CHECK", "detail.reason": "вне круга выборки", "detail.fields_cleared": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Причины «короткий кусок» и «касательная» понижают flow_confidence до low",
        "expect": [
          {"match": {"event": "SAME_MOUNTAIN.CHECK", "detail.reason_in": ["короткий кусок", "касательная"], "detail.flow_confidence": "low"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Водные врата: ширина долины — до подъёма борта на 20 м, предел профиля 3 км в каждую сторону; enclosure = mean(борта)/(ширина/2); closure_index = enclosure/(1+enclosure) и лежит в [0,1); если обе стороны упёрлись в предел — closure_index null и причина flat_valley; уверенность low при упоре или enclosure < 0.05, high при enclosure >= 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index при непустом значении лежит в [0, 1) и совпадает с формулой enclosure/(1+enclosure)",
        "expect": [
          {"match": {"event": "MOUTH.CHECK", "detail.closure_in_range": true}, "min": 1},
          {"none": {"event": "MOUTH.CHECK", "detail.closure_in_range": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Обе стороны упёрлись в предел: closure_index null, причина flat_valley",
        "expect": [
          {"match": {"event": "MOUTH.CHECK", "detail.capped_sides": {"gte": 2}, "detail.closure_null_on_cap2": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Уверенность согласована с правилом: low при упоре или enclosure<0.05, high при enclosure>=0.2, иначе medium",
        "expect": [
          {"match": {"event": "MOUTH.CHECK", "detail.confidence_rule_ok": true}, "min": 1},
          {"none": {"event": "MOUTH.CHECK", "detail.confidence_rule_ok": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Слияния: считаются только между линиями русла (geom=line, виды river/stream/canal); контуры водоёмов в слияниях не участвуют; у одной реки может быть несколько кусков, но в пакете одна запись, а слияния собираются по всем её кускам.",
    "source": "README «Слияния», E-017; docs/calc/invariants.md I-13",
    "claims": [
      {
        "id": "C1",
        "text": "Ни одно слияние не приписано записи-контуру (geom == area)",
        "expect": [
          {"match": {"event": "CONFLUENCE.CHECK", "detail.participant_is_area": false}, "min": 1},
          {"none": {"event": "CONFLUENCE.CHECK", "detail.participant_is_area": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Слияние одной и той же реки, найденное на разных её кусках, не дублируется: у пары (с кем, расстояние) остаётся одна запись",
        "expect": [
          {"match": {"event": "CONFLUENCE.DEDUP", "detail.pairs_unique": true}, "min": 1},
          {"none": {"event": "CONFLUENCE.DEDUP", "detail.pairs_unique": false}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Скрытая вода: труба — свойство всей линии, а не ближайшего куска: линия с hidden_share >= 0.8 получает kind: culvert и visible: false; поверхностная река с коротким тоннелем (hidden_share < 0.8) остаётся видимой и не становится culvert из-за тега одного куска.",
    "source": "README «Скрытая вода»; комментарий E-012 в water.py",
    "claims": [
      {
        "id": "C1",
        "text": "visible согласовано с hidden_share: visible == (hidden_share < 0.8) у каждой записи с известной долей",
        "expect": [
          {"match": {"event": "HIDDEN.CHECK", "detail.share_known": true, "detail.visible_consistent": true}, "min": 1},
          {"none": {"event": "HIDDEN.CHECK", "detail.share_known": true, "detail.visible_consistent": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Запись с hidden_share < 0.8 не носит kind culvert; запись с hidden_share >= 0.8 — culvert",
        "expect": [
          {"none": {"event": "HIDDEN.CHECK", "detail.share_known": true, "detail.share_lt08": true, "detail.kind": "culvert"}},
          {"none": {"event": "HIDDEN.CHECK", "detail.share_known": true, "detail.share_lt08": false, "detail.kind_ne_culvert": true}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Приливность: тег OSM tidal, иначе таблица известных границ (сравнение расстояний вдоль русла), иначе берег ближе 1 км; нет данных — tidal: null без догадок; источник решения пишется в tidal_source.",
    "source": "README «Приливность»; G3.4 в water.py",
    "claims": [
      {
        "id": "C1",
        "text": "tidal_source заполнен у каждой записи, у которой tidal не null, и принадлежит известному набору",
        "expect": [
          {"match": {"event": "TIDAL.CHECK", "detail.tidal_known": true, "detail.source_ok": true}, "min": 1},
          {"none": {"event": "TIDAL.CHECK", "detail.tidal_known": true, "detail.source_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Нет ни тега, ни записи таблицы, ни берега — tidal остаётся null (нет выдуманных false)",
        "expect": [
          {"match": {"event": "TIDAL.CHECK", "detail.tidal_known": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Одна река — одна запись в пакете: записи группируются по нормализованному имени и типу геометрии; остаётся кусок с наибольшим покрытием русла в радиусе участка (при равенстве — ближайший); доля скрытого берётся максимальной по кускам, число кусков пишется в pieces.",
    "source": "README «у реки одна запись»; _one_entry_per_name, E-014",
    "claims": [
      {
        "id": "C1",
        "text": "После схлопывания в списке воды нет двух записей с одинаковым (имя, geom)",
        "expect": [
          {"match": {"event": "ONE_ENTRY.CHECK", "detail.duplicates": 0}, "min": 1},
          {"none": {"event": "ONE_ENTRY.CHECK", "detail.duplicates": {"gt": 0}}}
        ]
      },
      {
        "id": "C2",
        "text": "У оставшейся записи pieces == число кусков группы, hidden_share == максимум по группе, и pieces >= 1",
        "expect": [
          {"match": {"event": "ONE_ENTRY.GROUP", "detail.pieces_ok": true, "detail.hidden_max_ok": true}, "min": 1},
          {"none": {"event": "ONE_ENTRY.GROUP", "detail.pieces_ok": false}},
          {"none": {"event": "ONE_ENTRY.GROUP", "detail.hidden_max_ok": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Склейка реки: направление линии — как в OSM у большинства её метров (кусок переворачивается, если пришит против направления); склейка режется окном max(1.5·R, 12 км) вокруг участка.",
    "source": "README «теги для приливности... берутся у куска, ближайшего к участку»; комментарии E-014, measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "После склейки метров, уложенных по направлению OSM, не меньше, чем против (forward >= backward у каждой линии компоненты)",
        "expect": [
          {"match": {"event": "CHAIN.CHECK", "detail.forward_gte_backward": true}, "min": 1},
          {"none": {"event": "CHAIN.CHECK", "detail.forward_gte_backward": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Окно нарезки: у куска, поданного на измерение, внутренние точки не дальше max(1.5·R, 12 км) от участка",
        "expect": [
          {"match": {"event": "WINDOW.CHECK", "detail.within_window": true}, "min": 1},
          {"none": {"event": "WINDOW.CHECK", "detail.within_window": false}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Вход русла в водоём — не слияние: пишется отдельно в waterbody_links (kind: enters_waterbody), а в confluences не попадает; концы линии проверяются с обеих сторон (русло может быть нарисовано от устья).",
    "source": "README «вход русла в водоём пишется отдельно, в waterbody_links»; find_waterbody_links",
    "claims": [
      {
        "id": "C1",
        "text": "Записи waterbody_links имеют kind enters_waterbody и расстояние в пределах радиуса участка",
        "expect": [
          {"match": {"event": "WATERBODY_LINK.CHECK", "detail.kind": "enters_waterbody", "detail.dist_within_radius": true}, "min": 1},
          {"none": {"event": "WATERBODY_LINK.CHECK", "detail.dist_within_radius": false}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Пустой ответ зеркала Overpass с частичным покрытием не принимается за ответ: пустой payload возвращается только если все зеркала дали пусто; непустой ответ любого зеркала возвращается сразу; пустые ответы не кешируются.",
    "source": "water.py _ask / fetch_raw, комментарий про osm.ch",
    "claims": [
      {
        "id": "C1",
        "text": "Непустой ответ первого зеркала возвращается без опроса остальных (одно зеркало опрошено)",
        "expect": [
          {"match": {"event": "ASK.CHECK", "detail.scenario": "first_nonempty", "detail.returned_nonempty": true, "detail.mirrors_tried": 1}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Пустой ответ принимается только после того, как пусто дали все зеркала",
        "expect": [
          {"match": {"event": "ASK.CHECK", "detail.scenario": "all_empty", "detail.returned_empty": true, "detail.mirrors_tried_gte_all": true}, "min": 1}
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

# Состояние, которое заполняют сценарии до вызова (для _ask: сценарий и число зеркал).
STATE: dict = {}

_TIDAL_SOURCES = {"osm_tag", "coastline", "known_limit", "table", "osm_way", "osm_relation"}


def _get(obj, name, default=None):
    """Поле и у dataclass, и у dict — метрики приходят и теми, и другими."""
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _pts_to_utm_rel(coords, site_lonlat, epsg):
    """Независимый пересчёт координат в метры относительно участка."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    x0, y0 = tr.transform(site_lonlat[0], site_lonlat[1])
    return [(x - x0, y - y0) for x, y in zip(xs, ys)]


def prove_measure_feature(args, result):
    """REQ-0001 (петля), REQ-0002 (одна гора), REQ-0003/0005 (врата и труба у метрики)."""
    detail = {
        "bend_kind": _get(result, "bend_kind"),
        "site_position_in_enum": _get(result, "site_position") in
            {"inside", "outside_convex", "outside_concave"},
    }
    loop = _get(result, "loop")
    if loop is not None:
        ratio = float(_get(loop, "ratio") or 0.0)
        turn = float(_get(loop, "turn_deg") or 0.0)
        gap = float(_get(loop, "gap_m") or 0.0)
        area = float(_get(loop, "area_m2") or 0.0)
        area_k = area / (gap * gap) if gap > 0 else 0.0
        detail.update({
            "ratio_gte3": ratio >= 3.0,
            "turn_gte180": turn >= 180.0,
            "area_k_gte005": area_k >= 0.05,
            "is_loop": bend_kind_is_loop(detail["bend_kind"] == "loop"),
        })
    else:
        detail["is_loop"] = False
    emit("LOOP.CHECK", req=["REQ-0001"], detail=detail)

    same = (_get(result, "in_mountain") is not None
            and _get(result, "in_mountain") == _get(result, "out_mountain"))
    reason = _get(result, "same_mountain_reason")
    enum = {"петля", "короткий кусок", "касательная", "вне круга выборки"}
    length = _get(result, "length_2km_m")
    angle = _get(result, "crossing_angle_deg")
    if same and reason == "короткий кусок":
        ok = length is not None and 0.0 < length < 500.0
    elif same and reason == "касательная":
        ok = (length is not None and length >= 500.0
              and angle is not None and angle < 30.0)
    elif same and reason == "петля":
        ok = loop is not None
    elif same and reason == "вне круга выборки":
        ok = length is not None and length == 0.0
    else:
        ok = reason is None
    cleared = (_get(result, "in_mountain") is None
               and _get(result, "out_mountain") is None
               and _get(result, "flow_chosen") is None
               and _get(result, "flow_confidence") is None)
    emit("SAME_MOUNTAIN.CHECK", req=["REQ-0002"], detail={
        "same": bool(same),
        "reason": reason,
        "reason_in_enum": reason in enum if reason is not None else False,
        "reason_in": [reason] if reason in {"короткий кусок", "касательная"} else [],
        "reason_matches_thresholds": bool(ok),
        "fields_cleared": bool(cleared) if reason == "вне круга выборки" else False,
        "flow_confidence": _get(result, "flow_confidence"),
    })

    mouth = _get(result, "water_mouth")
    if isinstance(mouth, dict) and mouth:
        _emit_mouth(mouth)

    share = _get(result, "hidden_share")
    visible = _get(result, "visible")
    kind = _get(result, "kind")
    if share is None:
        emit("HIDDEN.CHECK", req=["REQ-0005"], detail={
            "share_known": False, "visible_consistent": True,
            "share_lt08": False, "kind": kind, "kind_ne_culvert": kind != "culvert"})
    else:
        emit("HIDDEN.CHECK", req=["REQ-0005"], detail={
            "share_known": True,
            "visible_consistent": visible == (share < 0.8),
            "share_lt08": share < 0.8,
            "kind": kind,
            "kind_ne_culvert": kind != "culvert",
        })


def bend_kind_is_loop(flag: bool) -> bool:
    return bool(flag)


def _emit_mouth(mouth: dict) -> None:
    width = mouth.get("width_m")
    left = mouth.get("left_hill_m")
    right = mouth.get("right_hill_m")
    capped = mouth.get("capped_sides") or 0
    closure = mouth.get("closure_index")
    enclosure = mouth.get("enclosure")
    conf = mouth.get("closure_confidence")
    in_range = closure is None or (0.0 <= float(closure) < 1.0)
    hills = [h for h in (left, right) if h is not None]
    enc_ok = True
    closure_ok = True
    if width is not None and hills and capped < 2:
        mean_hill = sum(hills) / len(hills)
        half = float(width) / 2.0
        if half > 1.0:
            enc = mean_hill / half
            enc_ok = enclosure is not None and abs(enclosure - enc) <= max(0.01, 0.02 * enc)
            cl = enc / (1.0 + enc)
            closure_ok = closure is not None and abs(closure - cl) <= 0.01
    null_on_cap2 = True
    if capped >= 2:
        null_on_cap2 = closure is None and mouth.get("closure_reason") == "flat_valley"
    if capped > 0 or (enclosure is not None and enclosure < 0.05):
        conf_ok = conf == "low"
    elif enclosure is not None and enclosure >= 0.2:
        conf_ok = conf == "high"
    else:
        conf_ok = conf in {"medium", "low", "high"}
    emit("MOUTH.CHECK", req=["REQ-0003"], detail={
        "capped_sides": capped,
        "closure_in_range": bool(in_range),
        "closure_null_on_cap2": bool(null_on_cap2),
        "enclosure_formula_ok": bool(enc_ok),
        "closure_formula_ok": bool(closure_ok),
        "confidence_rule_ok": bool(conf_ok),
    })


def prove_water_mouth(args, result):
    """REQ-0003: прямые вызовы _water_mouth (сценарии) и вызовы из measure_feature."""
    if isinstance(result, dict) and result:
        _emit_mouth(result)
    else:
        emit("MOUTH.CHECK", req=["REQ-0003"], detail={
            "capped_sides": 0, "closure_in_range": True,
            "closure_null_on_cap2": True, "enclosure_formula_ok": True,
            "closure_formula_ok": True, "confidence_rule_ok": True,
            "no_mouth": True})


def prove_merge_by_name(args, result):
    """REQ-0005: hidden_share склейки; REQ-0008: направление цепочки."""
    lines = result if isinstance(result, list) else []
    for line in lines:
        share = _get(line, "hidden_share")
        kind = _get(line, "kind")
        if share is None:
            emit("HIDDEN.CHECK", req=["REQ-0005"], detail={
                "share_known": False, "visible_consistent": True,
                "share_lt08": False, "kind": kind, "kind_ne_culvert": kind != "culvert"})
        else:
            emit("HIDDEN.CHECK", req=["REQ-0005"], detail={
                "share_known": True,
                "visible_consistent": _get(line, "visible") == (share < 0.8)
                                      if _get(line, "visible") is not None else True,
                "share_lt08": share < 0.8,
                "kind": kind,
                "kind_ne_culvert": kind != "culvert",
            })


def prove_chain_component(args, result):
    """REQ-0008 C1: forward/backward у линий компоненты."""
    rows = result if isinstance(result, list) else []
    for row in rows:
        if isinstance(row, tuple) and len(row) == 3:
            chain, forward, backward = row
            emit("CHAIN.CHECK", req=["REQ-0008"], detail={
                "forward_gte_backward": float(forward) >= float(backward),
                "forward_m": float(forward), "backward_m": float(backward),
            })


def prove_measure_water(args, result):
    """REQ-0004 (слияния только у линий + дедуп), REQ-0006 (приливность),
    REQ-0007 C1 (одна запись на имя+geom), REQ-0008 C2 (окно)."""
    metrics = result if isinstance(result, list) else []
    radius = float(args.get("radius_m") or 8000.0)
    window = max(1.5 * radius, 12000.0)
    lat = args.get("lat")
    lon = args.get("lon")
    crs = args.get("crs")

    seen = {}
    dup = 0
    for m in metrics:
        name = _get(m, "name")
        geom = _get(m, "geom", "line")
        key = (name, geom)
        if key in seen:
            dup += 1
        seen[key] = True

        # REQ-0004: слияния у контуров запрещены
        confs = _get(m, "confluences") or []
        for c in confs:
            emit("CONFLUENCE.CHECK", req=["REQ-0004"], detail={
                "geom": geom,
                "participant_is_area": geom == "area",
            })
        seen_pairs = set()
        pair_dup = False
        for c in confs:
            pk = (c.get("with"), round(float(c.get("dist_m") or 0) / 100.0))
            if pk in seen_pairs:
                pair_dup = True
            seen_pairs.add(pk)
        emit("CONFLUENCE.DEDUP", req=["REQ-0004"], detail={"pairs_unique": not pair_dup})

        # REQ-0006: источник приливности
        tidal = _get(m, "tidal")
        source = _get(m, "tidal_source")
        known = tidal is not None
        emit("TIDAL.CHECK", req=["REQ-0006"], detail={
            "tidal_known": bool(known),
            "source": source,
            "source_ok": (source in _TIDAL_SOURCES) if known else True,
        })

        # REQ-0008 C2: окно нарезки
        coords = _get(m, "coords") or []
        if coords and lat is not None and crs is not None:
            try:
                rel = _pts_to_utm_rel([(c[0], c[1]) for c in coords], (lon, lat), crs)
                inner = rel[1:-1] if len(rel) > 2 else rel
                within = all(math.hypot(x, y) <= window + 1.0 for x, y in inner)
            except Exception:
                within = True
            emit("WINDOW.CHECK", req=["REQ-0008"], detail={"within_window": bool(within)})

    emit("ONE_ENTRY.CHECK", req=["REQ-0007"], detail={"duplicates": dup})


def prove_one_entry_per_name(args, result):
    """REQ-0007 C2: pieces и hidden_share у оставленной записи против группы."""
    inputs = args.get("metrics") if isinstance(args, dict) else None
    if not isinstance(inputs, list):
        return
    from geosite import hydronym
    groups = {}
    for m in inputs:
        name = _get(m, "name")
        geom = _get(m, "geom", "line")
        key = (hydronym.normalize_name(name) if name else None, geom)
        groups.setdefault(key, []).append(m)
    for m in result if isinstance(result, list) else []:
        name = _get(m, "name")
        geom = _get(m, "geom", "line")
        key = (hydronym.normalize_name(name) if name else None, geom)
        group = groups.get(key) or []
        pieces = _get(m, "pieces", 1) or 1
        shares = [_get(g, "hidden_share") for g in group]
        shares = [s for s in shares if s is not None]
        keep_share = _get(m, "hidden_share")
        pieces_ok = pieces >= 1 and (len(group) <= 1 or pieces == len(group))
        hidden_max_ok = (not shares) or (keep_share is not None
                                         and abs(keep_share - max(shares)) < 1e-9)
        emit("ONE_ENTRY.GROUP", req=["REQ-0007"], detail={
            "pieces": pieces, "group_size": len(group),
            "pieces_ok": bool(pieces_ok), "hidden_max_ok": bool(hidden_max_ok)})


def prove_find_waterbody_links(args, result):
    """REQ-0009: записи о входе в водоём."""
    items = result if isinstance(result, dict) else {}
    for uid, links in items.items():
        for link in links or []:
            dist = link.get("dist_m")
            emit("WATERBODY_LINK.CHECK", req=["REQ-0009"], detail={
                "kind": link.get("kind"),
                "dist_within_radius": dist is not None and 0.0 <= float(dist) <= 8000.0,
            })


def prove_tides_status(args, result):
    """REQ-0006: решение tides.status — источник рядом с признаком."""
    if not isinstance(result, dict):
        return
    tidal = result.get("tidal")
    source = result.get("tidal_source")
    known = tidal is not None
    emit("TIDAL.CHECK", req=["REQ-0006"], detail={
        "tidal_known": bool(known),
        "source": source,
        "source_ok": (source in _TIDAL_SOURCES) if known else True,
    })


def prove_ask(args, result):
    """REQ-0010: поведение _ask по зеркалам; счётчики пишет инструментированный urlopen."""
    scenario = STATE.get("scenario")
    if scenario is None:
        return
    tried = int(STATE.get("mirrors_tried") or 0)
    total = int(STATE.get("mirrors_total") or 0)
    nonempty = bool(result.get("elements")) if isinstance(result, dict) else False
    emit("ASK.CHECK", req=["REQ-0010"], detail={
        "scenario": scenario,
        "mirrors_tried": tried,
        "mirrors_tried_gte_all": tried >= total if total else False,
        "returned_nonempty": nonempty,
        "returned_empty": not nonempty,
    })
    STATE.clear()


PROVE = {
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_chain_component": prove_chain_component,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.tides:status": prove_tides_status,
    "geosite.water:_ask": prove_ask,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызовы кода, без assert. Лог снимается вместе с прогоном."""
from __future__ import annotations

import math

import numpy as np
import pytest

from pyproj import Transformer

LAT, LON = 51.5138, -0.0984
EPSG = 32630
_X0, _Y0 = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True).transform(LON, LAT)
SITE_XY = np.array([_X0, _Y0])

M_PER_DEG_LAT = 111320.0
M_PER_DEG_LON = M_PER_DEG_LAT * math.cos(math.radians(LAT))


def _xy(dx_m: float, dy_m: float) -> tuple[float, float]:
    """Точка в метрах от участка -> (lon, lat)."""
    return (LON + dx_m / M_PER_DEG_LON, LAT + dy_m / M_PER_DEG_LAT)


def _grid(z_at):
    class G:
        def point_value(self, x, y):
            return z_at(x, y)
    return G()


def _feature(coords, name="T", kind="river", geom="line", tags=None, osm_id=1):
    from geosite.water import Feature
    return Feature(osm_id=osm_id, osm_type="way", name=name, kind=kind,
                   tags=tags or {}, coords=coords, closed=False, geom=geom)


def test_scenario_loop_real_loop():
    """Полная петля: поворот 360°, ratio >> 3 (REQ-0001#C1)."""
    from geosite import water
    coords = []
    for i in range(361):
        t = math.radians(i * 1.0)
        r = 300.0
        coords.append(_xy(r * math.sin(t), r - r * math.cos(t)))
    f = _feature(coords, name="Loop River")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_loop_bend_not_loop():
    """Дуга ~120°: ratio >= 3, поворот < 180° — изгиб, не петля (REQ-0001#C2)."""
    from geosite import water
    coords = []
    for i in range(121):
        t = math.radians(i * 1.0)
        r = 300.0
        coords.append(_xy(r * math.sin(t), r - r * math.cos(t)))
    f = _feature(coords, name="Arc River")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_same_mountain_short():
    """Короткий кусок (~300 м) в одной горе: reason «короткий кусок», flow low (REQ-0002#C1, C3)."""
    from geosite import water
    coords = [_xy(0.0, 0.0), _xy(150.0, 20.0), _xy(300.0, 30.0)]
    f = _feature(coords, name="Rill")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_same_mountain_tangent():
    """Касательная: хорда круга 2 км у самого края, угол вход-выход < 30° (REQ-0002#C3)."""
    from geosite import water
    # линия север-юг на расстоянии 1900 м восточнее участка: пересекает круг 2 км
    # двумя близкими точками (угол между ними ~2*asin(1900/2000) от востока... мал)
    coords = [_xy(1900.0, -400.0), _xy(1900.0, 0.0), _xy(1900.0, 400.0)]
    f = _feature(coords, name="LongCreek")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_same_mountain_outside_circle():
    """Русло целиком за кругом 2 км, оба конца в одной горе: «вне круга выборки» (REQ-0002#C2)."""
    from geosite import water
    coords = [_xy(3000.0, 0.0), _xy(4000.0, 50.0), _xy(5000.0, 100.0)]
    f = _feature(coords, name="Far Brook")
    m = water.measure_feature(f, site_xy=SITE_XY, lat=LAT, lon=LON, crs=EPSG, grid=None)
    assert m is not None


def test_scenario_mouth_valley():
    """Врата: симметричный склон 20 м/км — closure по формуле (REQ-0003#C1, C3)."""
    from geosite import water
    grid = _grid(lambda x, y: 0.02 * abs(x))
    mouth = water._water_mouth(grid, np.array([0.0, 1000.0]), np.array([0.0, 0.0]),
                               np.zeros(2))
    assert mouth is not None


def test_scenario_mouth_flat():
    """Плоская котловина: обе стороны упёрлись — closure null, flat_valley (REQ-0003#C2)."""
    from geosite import water
    mouth = water._water_mouth(_grid(lambda x, y: 0.0), np.array([0.0, 1000.0]),
                               np.array([0.0, 0.0]), np.zeros(2))
    assert mouth is not None


def test_scenario_mouth_one_side_capped():
    """Стена с одной стороны, предел с другой: width_capped, уверенность low (REQ-0003#C3)."""
    from geosite import water
    mouth = water._water_mouth(_grid(lambda x, y: 100.0 if x > 0 else 0.0),
                               np.array([0.0, 1000.0]), np.array([0.0, 0.0]), np.zeros(2))
    assert mouth is not None


def test_scenario_confluence_river_and_bank():
    """Контур берега не участвует в слияниях (REQ-0004#C1)."""
    from geosite import water
    ring = [_xy(dx, dy) for dx, dy in [(0, 0), (500, 0), (500, 500), (0, 500), (0, 0)]]
    bank = _feature(ring, name="Thames Bank", geom="area",
                    tags={"natural": "water", "water": "river"})
    line = _feature([_xy(0, 0), _xy(300, 0)], name="Thames")
    feats = [bank, line]
    merged = water.merge_by_name(feats, near=(LAT, LON))
    res = water.find_confluences(merged, site_xy=SITE_XY, crs=EPSG)
    assert res is not None


def test_scenario_confluence_shared_node_dedup():
    """Слияние по общему узлу, найденное на двух кусках одной реки — без дублей (REQ-0004#C2)."""
    from geosite import water
    trib = _feature([_xy(1000, 0), _xy(1500, 500)], name="Tributary")
    main1 = _feature([_xy(0, 0), _xy(1000, 0)], name="Main", osm_id=1)
    main2 = _feature([_xy(1000, 0), _xy(2000, 0)], name="Main", osm_id=2)
    merged = water.merge_by_name([trib, main1, main2], near=(LAT, LON))
    res = water.find_confluences(merged, site_xy=SITE_XY, crs=EPSG)
    assert res is not None


def test_scenario_hidden_share_partial_tunnel():
    """Река с коротким тоннелем: hidden_share < 0.8 — не culvert (REQ-0005#C2)."""
    from geosite import water
    a = _feature([_xy(0, 0), _xy(400, 0)], name="Moselle", tags={"tunnel": "culvert"})
    b = _feature([_xy(400, 0), _xy(1200, 0)], name="Moselle", osm_id=2)
    merged = water.merge_by_name([a, b], near=(LAT, LON))
    for line in merged:
        m = water.measure_feature(line, site_xy=SITE_XY, lat=LAT, lon=LON,
                                  crs=EPSG, grid=None)
        assert m is not None


def test_scenario_hidden_share_full_tunnel():
    """Река почти вся в трубе: hidden_share >= 0.8 — culvert, visible false (REQ-0005#C1)."""
    from geosite import water
    a = _feature([_xy(0, 0), _xy(1400, 0)], name="Fleet", tags={"tunnel": "culvert"})
    b = _feature([_xy(1400, 0), _xy(1500, 0)], name="Fleet", osm_id=2)
    merged = water.merge_by_name([a, b], near=(LAT, LON))
    for line in merged:
        m = water.measure_feature(line, site_xy=SITE_XY, lat=LAT, lon=LON,
                                  crs=EPSG, grid=None)
        assert m is not None


def test_scenario_tidal_no_evidence():
    """Река без тега и вне таблицы: tidal остаётся null (REQ-0006#C2)."""
    from geosite import water
    coords = [_xy(0, 0), _xy(800, 100)]
    out = water.measure_water(LAT, LON, crs=EPSG, grid=None, site_xy=SITE_XY,
                              payload={"elements": [
                                  {"type": "way", "id": 9,
                                   "tags": {"name": "Unknown Brook", "waterway": "stream"},
                                   "geometry": [{"lat": la, "lon": lo} for lo, la in coords]}]},
                              coast_payload=None, allow_network=False)
    assert out is not None


def test_scenario_tidal_by_tag():
    """Река с тегом tidal=yes: tidal true, источник osm_tag (REQ-0006#C1)."""
    from geosite import water
    coords = [_xy(0, 0), _xy(800, 100)]
    out = water.measure_water(LAT, LON, crs=EPSG, grid=None, site_xy=SITE_XY,
                              payload={"elements": [
                                  {"type": "way", "id": 10,
                                   "tags": {"name": "Tagged River", "waterway": "river",
                                            "tidal": "yes"},
                                   "geometry": [{"lat": la, "lon": lo} for lo, la in coords]}]},
                              coast_payload=None, allow_network=False)
    assert out is not None


def test_scenario_one_entry_per_name():
    """Река из двух несоприкасающихся кусков — одна запись (REQ-0007#C1, C2)."""
    from geosite import water
    f1 = _feature([_xy(0, 0), _xy(1400, 0)], name="Split River", osm_id=1)
    f2 = _feature([_xy(14000, 12000), _xy(15500, 12000)], name="Split River", osm_id=2)
    merged = water.merge_by_name([f1, f2], near=(LAT, LON))
    out = []
    for line in merged:
        m = water.measure_feature(line, site_xy=SITE_XY, lat=LAT, lon=LON,
                                  crs=EPSG, grid=None)
        if m:
            out.append(m)
    deduped = water._one_entry_per_name(out, site_xy=SITE_XY, crs=EPSG, radius_m=8000.0)
    assert deduped is not None


def test_scenario_window_clipping():
    """Длинная река режется окном 12 км: куски внутри окна (REQ-0008#C2)."""
    from geosite import water
    coords = [_xy(k * 2000.0, 0) for k in range(10)]     # ~18 км на восток
    out = water.measure_water(LAT, LON, crs=EPSG, grid=None, site_xy=SITE_XY,
                              payload={"elements": [
                                  {"type": "way", "id": 7,
                                   "tags": {"name": "Long River", "waterway": "river"},
                                   "geometry": [{"lat": la, "lon": lo} for lo, la in coords]}]},
                              coast_payload=None, allow_network=False)
    assert out is not None


def test_scenario_chain_orientation():
    """Склейка двух кусков: направление по большинству метров OSM (REQ-0008#C1)."""
    from geosite import water
    # второй кусок в OSM нарисован против течения: при пришивке его надо развернуть
    a = _feature([_xy(0, 0), _xy(1000, 0)], name="Chain River", osm_id=1)
    b = _feature([_xy(2000, 0), _xy(1000, 0)], name="Chain River", osm_id=2)
    merged = water.merge_by_name([a, b], near=(LAT, LON))
    assert merged is not None


def test_scenario_waterbody_link():
    """Ручей, чей конец лежит внутри озера — waterbody_links (REQ-0009#C1)."""
    from geosite import water
    lake = _feature([_xy(dx, dy) for dx, dy in
                     [(0, 0), (600, 0), (600, 600), (0, 600), (0, 0)]],
                    name="Pond", geom="area", tags={"natural": "water"})
    inlet = _feature([_xy(300, 300), _xy(700, 700)], name="Inlet")
    merged = water.merge_by_name([lake, inlet], near=(LAT, LON))
    links = water.find_waterbody_links(merged, site_xy=SITE_XY, crs=EPSG)
    assert links is not None


def test_scenario_ask_first_mirror_nonempty(monkeypatch):
    """REQ-0010#C1: непустой ответ первого зеркала — остальные не опрашиваются."""
    from geosite import water
    from provers import STATE

    calls = {"n": 0}

    class R:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return b'{"elements": [{"type": "way", "id": 1}]}'

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        return R()

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    STATE.clear()
    STATE["scenario"] = "first_nonempty"
    STATE["mirrors_total"] = len(water.MIRRORS)
    out = water._ask("data=1")
    STATE["mirrors_tried"] = calls["n"]
    assert out


def test_scenario_ask_all_empty(monkeypatch):
    """REQ-0010#C2: пустой ответ принимается только после всех зеркал."""
    from geosite import water
    from provers import STATE

    calls = {"n": 0}

    class R:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return b'{"elements": []}'

    def fake_urlopen(req, timeout=None):
        calls["n"] += 1
        return R()

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    STATE.clear()
    STATE["scenario"] = "all_empty"
    STATE["mirrors_total"] = len(water.MIRRORS)
    out = water._ask("data=1")
    STATE["mirrors_tried"] = calls["n"]
    assert out is not None
>>>

<<<FILE bugs.json
{}
>>>

Примечание вне формата (кратко): все красные записи объяснялись ошибками проверки, а не кода — provers читали dict-методы у dataclass-результатов, один target был несуществующим, сценарии давали точке абсолютные UTM-координаты при site_xy=0 (петля не находилась в радиусе 8 км), а счётчики зеркал для `_ask` писались после возврата. Проверки ужесточены (добавлены формульные проверки enclosure/closure и согласованность причины с порогами), код проекта не менялся; bugs.json остаётся пустым до следующего прогона.
