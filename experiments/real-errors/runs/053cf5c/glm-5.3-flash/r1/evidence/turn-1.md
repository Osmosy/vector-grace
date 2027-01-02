<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 47771, "completion_tokens": 20490, "total_tokens": 68261, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01741065, "allowance": 0.01741065, "tokens": {"input": 47771, "output": 20490, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Море в кольце определяется согласием нескольких признаков, а не одной береговой линией: любой признак OSM (берег, полигон моря, прилив у берега) даёт present=true; только расширенный берег (8–15 км) даёт present=true с confidence=medium; OSM молчит, а снимок показывает ≥30% необъяснённой воды — present=null, confidence=low и предупреждение sea_conflict; нет ничего и снимок ниже порога — present=false, confidence=medium; приливная вода без берега рядом морем не становится.",
    "source": "docs/calc/sea.md (правила согласия 1–4), докстринг geosite/sea.py, README «Море в кольце»",
    "claims": [
      {
        "id": "C1",
        "text": "Береговая линия в кольце 8 км → present=true, confidence=high, deprecated_sea_in_ring=true",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.coast_near": true, "detail.present": true, "detail.confidence": "high", "detail.deprecated": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Единственный признак — берег дальше 8 км, но в пределах 15 км → present=true, confidence=medium, deprecated_sea_in_ring=false",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.coast_wide_only": true, "detail.present": true, "detail.confidence": "medium", "detail.deprecated": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "OSM-признаков нет, снимок ≥30% воды, OSM-вода её не объясняет → present=null, confidence=low, и sea.conflict_warning отдаёт строку, начинающуюся с «sea_conflict»",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.sat_high": true, "detail.osm_evidence": false, "detail.osm_explains": false, "detail.present": null, "detail.confidence": "low"}, "min": 1},
          {"match": {"event": "SEA.WARN", "detail.is_conflict": true, "detail.prefix_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Ни OSM-признаков, ни снимка ≥30% (есть вода/снимок ниже порога) → present=false, confidence=medium",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.sat_high": false, "detail.osm_evidence": false, "detail.has_data": true, "detail.present": false, "detail.confidence": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Приливная вода без береговой линии рядом (внутренний прилив) морем не считается: признака tidal в evidence нет",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.tidal_water": true, "detail.coast_wide_near": false, "detail.tidal_in_evidence": false}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "Полигон моря (natural=bay) в кольце — самостоятельный признак OSM: по правилу 1 sea.md уже он даёт present=true",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.bay_polygon": true, "detail.osm_evidence": true, "detail.present": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Устаревшее поле sea_in_ring остаётся производным: present и ближайший признак не дальше 2000 м; при present=true с признаком дальше 2 км оно обязано быть false.",
    "source": "docs/calc/sea.md («Старое поле sea_in_ring осталось производным»), докстринг sea.py",
    "claims": [
      {
        "id": "C1",
        "text": "present=true и признак дальше 2000 м → deprecated_sea_in_ring=false",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.present": true, "detail.nearest_gt_2000": true, "detail.deprecated": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "present=true и признак не дальше 2000 м → deprecated_sea_in_ring=true",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.present": true, "detail.nearest_gt_2000": false, "detail.deprecated": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Выбор сетки по точке и радиусу (G2): радиус больше 50 км, пересечение границы зоны UTM, полярные широты и линия перемены дат переключают на азимутальную проекцию с центром в участке; внутри зоны и до 50 км остаётся UTM.",
    "source": "README «Геометрия … сетка (UTM или азимутальная)», docs/calc/geometry.md, tests/test_crs.py",
    "claims": [
      {
        "id": "C1",
        "text": "Радиус 60 км → aeqd с причиной radius>50km, центр в точке участка",
        "expect": [
          {"match": {"event": "GRID.CRS", "detail.radius_over_50": true, "detail.kind": "aeqd", "detail.reason": "radius>50km"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Лондон, круг 8 км пересекает границу зон 30/31 → aeqd с причиной zone_boundary",
        "expect": [
          {"match": {"event": "GRID.CRS", "detail.lon": -0.0984, "detail.radius_km": 8.0, "detail.kind": "aeqd", "detail.reason": "zone_boundary"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Полярные широты (85° с.ш., 81° ю.ш.) → aeqd с причиной polar; 70° с.ш. — ещё UTM",
        "expect": [
          {"match": {"event": "GRID.CRS", "detail.lat": 85.0, "detail.kind": "aeqd", "detail.reason": "polar"}, "min": 1},
          {"match": {"event": "GRID.CRS", "detail.lat": 70.0, "detail.kind": "utm"}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Точка у линии перемены дат → aeqd с причиной antimeridian; Сидней 8 км — UTM без причины",
        "expect": [
          {"match": {"event": "GRID.CRS", "detail.lon": 179.99, "detail.kind": "aeqd", "detail.reason": "antimeridian"}, "min": 1},
          {"match": {"event": "GRID.CRS", "detail.lat": -33.85, "detail.lon": 151.21, "detail.kind": "utm", "detail.reason": null}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Сходимость меридианов UTM измерима и применяется: у Лондона в зоне 30N она ≈2.27°, а в азимутальной проекции с центром в участке равна нулю.",
    "source": "README (поправка на сходимость меридианов), docs/calc/geometry.md, tests/test_crs.py",
    "claims": [
      {
        "id": "C1",
        "text": "geo.convergence_deg(51.5138, -0.0984, 32630) ≈ 2.27° (в допуске 0.05)",
        "expect": [
          {"match": {"event": "GEO.CONV", "detail.lat": 51.5138, "detail.epsg_utm": true, "detail.gamma_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "В aeqd с центром в участке сходимость ровно 0",
        "expect": [
          {"match": {"event": "GEO.CONV", "detail.aeqd_centered": true, "detail.gamma": {"eq": 0.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Склонение по WMM офлайн: у магнитного полюса (горизонтальная составляющая ниже порога) уверенность low, в средних широтах — high; значение horizontal_nt пишется рядом.",
    "source": "README «склонение по WMM считается офлайн», cli.py (предупреждение «компас ненадёжен»), tests/test_crs.py",
    "claims": [
      {
        "id": "C1",
        "text": "84° с.ш., -120°: horizontal_nt ниже порога и confidence=low",
        "expect": [
          {"match": {"event": "CLIMATE.DECL", "detail.lat": 84.0, "detail.low_field": true, "detail.confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "51.5° с.ш.: поле сильное, confidence=high",
        "expect": [
          {"match": {"event": "CLIMATE.DECL", "detail.lat": 51.5, "detail.low_field": false, "detail.confidence": "high"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Ось по модели (E-029): фасад — в сторону, противоположную самой высокой горе мезо-кольца; если возвышенности не измерены (пустые кольца), ось остаётся null с причиной, а не «спиной на север»; ось не зависит от полушария.",
    "source": "README «Если фасад не задан, ось считается по модели … source: model, confidence: low», cli.py::_model_facing (E-029), tests/test_pack.py",
    "claims": [
      {
        "id": "C1",
        "text": "Самая высокая гора 午 (юг) → фасад 0° (север), причина упоминает 午",
        "expect": [
          {"match": {"event": "AXIS.MODEL", "detail.hill_south": true, "detail.facing": {"eq": 0.0}, "detail.mentions_mountain": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Все кольца пустые (None) → facing=None и в причине слова про пустоту/неизмеренность, не ноль",
        "expect": [
          {"match": {"event": "AXIS.MODEL", "detail.all_void": true, "detail.facing": null, "detail.why_says_unmeasured": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Офлайн-пересборка воды из сохранённого ответа Overpass: файл читается по магии gzip независимо от расширения, ответ без elements отвергается, а при переданном payload метрики считаются без обращения к сети и кешу.",
    "source": "README (офлайн-пересборка пакета), cli.py::_load_osm_file и _measure_water, tests/test_cli_offline.py",
    "claims": [
      {
        "id": "C1",
        "text": "gzip-файл читается по магии 0x1f8b и отдаёт elements",
        "expect": [
          {"match": {"event": "OSM.LOAD", "detail.is_gzip": true, "detail.n_elements": {"gt": 0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При переданном payload вода считается: water_error нет, объекты воды есть, среди них есть труба (culvert) на лондонской фикстуре",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.from_payload": true, "detail.error": null, "detail.n_water": {"gt": 0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Приливность без догадок: tidal=true только от тега OSM или известной границы прилива (tidal_source = osm_tag | known_limit); нет данных — tidal=null без выдуманного источника; широкая выгрузка (osm-water-wide) решает приливность по руслу.",
    "source": "README (приливность: тег OSM, иначе таблица, «нет данных — null, без догадок»), docs/calc/rivers.md, tests/test_cli_offline.py::test_tidal_resolved_from_wide_payload",
    "claims": [
      {
        "id": "C1",
        "text": "У каждого объекта с tidal=true источник — osm_tag или known_limit; у tidal=null источника-догадки нет",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.n_tidal_true": {"gt": 0}, "detail.bad_source": 0}, "min": 1},
          {"match": {"event": "WATER.TIDAL", "detail.n_tidal_null": {"gt": 0}, "detail.null_with_source": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Русло от границы прилива (Теддингтон) к участку из широкой выгрузки → tidal=true с tidal_source=known_limit; та же река без широкой выгрузки → tidal=null с причиной no_wide_payload",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.thames_known_limit": true}, "min": 1},
          {"match": {"event": "WATER.TIDAL", "detail.thames_no_wide": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Пустоты рельефа (G4.4): доля пустоты в кольце пишется в void_share, высоты в пустом кольце не выдаются за измеренные (ноль там означает «не измерено»), а в кольце без пустот void_share=0.",
    "source": "README «пустоты (море, дыры съёмки) не интерполируются, и ноль там означает «не измерено»», cli.py (G4.4), tests/test_crs.py::test_voids_are_counted_and_do_not_become_zero",
    "claims": [
      {
        "id": "C1",
        "text": "Полусетка с NaN на севере: у горы 子 в ближнем кольце void_share > 0.5, а max_rel_elev_m — не выдуманная положительная высота",
        "expect": [
          {"match": {"event": "TERRAIN.SECTORS", "detail.n_sectors": {"eq": 24}, "detail.north_void_gt_half": true, "detail.north_max_not_fabricated": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "В полной сетке (без NaN) у южной горы в ближнем кольце void_share=0 и рельеф измерен",
        "expect": [
          {"match": {"event": "TERRAIN.SECTORS", "detail.n_sectors": {"eq": 24}, "detail.south_void_zero": true}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: записи в лог после вызовов функций geosite. Код проекта не меняется."""

from probe import emit

TIDAL_SOURCES = {"osm_tag", "known_limit", "table", "osm"}


def _flag(v):
    return bool(v)


def prove_sea_detect(args, result):
    coast_m = args.get("coast_m")
    coast_wide_m = args.get("coast_wide_m")
    radius_km = args.get("radius_km", 8.0) or 8.0
    near_m = radius_km * 1000.0
    wc = args.get("wc_share")
    gsw = args.get("gsw_share")
    sat = max([v for v in (wc, gsw) if isinstance(v, (int, float))], default=None)
    osm_ws = args.get("osm_water_share")
    water = args.get("water") or []
    osm_evidence = any(e.get("kind") in {"coastline", "coastline_wide", "polygon", "tidal"}
                       for e in result.get("evidence") or [])
    tidal_in_evidence = any(e.get("kind") == "tidal" for e in result.get("evidence") or [])
    nearest = result.get("nearest_m")
    emit("SEA.DETECT", req=["REQ-0001", "REQ-0002"], detail={
        "coast_near": _flag(coast_m is not None and coast_m <= near_m),
        "coast_wide_only": _flag(coast_wide_m is not None and coast_wide_m <= 15000.0
                                 and (coast_m is None or coast_m > near_m)),
        "coast_wide_near": _flag((coast_m is not None and coast_m <= 15000.0)
                                 or (coast_wide_m is not None and coast_wide_m <= 15000.0)),
        "sat_high": _flag(sat is not None and sat >= 0.30),
        "osm_evidence": _flag(osm_evidence),
        "osm_explains": _flag(osm_ws is not None and sat is not None
                              and osm_ws >= 0.7 * sat),
        "has_data": _flag(sat is not None or osm_evidence or bool(water)),
        "tidal_water": _flag(any(isinstance(w, dict) and w.get("tidal") is True for w in water)),
        "tidal_in_evidence": _flag(tidal_in_evidence),
        "bay_polygon": _flag(any(isinstance(w, dict) and w.get("kind") == "sea" for w in water)
                             or bool(args.get("sea_polygons"))),
        "present": result.get("present"),
        "confidence": result.get("confidence"),
        "kind": result.get("kind"),
        "deprecated": _flag(result.get("deprecated_sea_in_ring")),
        "nearest_gt_2000": _flag(nearest is not None and nearest > 2000.0),
        "evidence_kinds": sorted({e.get("kind") for e in result.get("evidence") or []}),
    })


def prove_sea_conflict_warning(args, result):
    text = result if isinstance(result, str) else None
    emit("SEA.WARN", req=["REQ-0001"], detail={
        "is_conflict": _flag(text is not None),
        "prefix_ok": _flag(text is not None and text.startswith("sea_conflict")),
        "present": (args.get("sea") or {}).get("present"),
    })


def prove_grid_crs(args, result):
    lat = args.get("lat")
    lon = args.get("lon")
    radius = args.get("radius_km", args.get("radius", 8.0))
    try:
        radius = float(radius)
    except (TypeError, ValueError):
        radius = 8.0
    emit("GRID.CRS", req=["REQ-0003"], detail={
        "lat": lat,
        "lon": lon,
        "radius_km": radius,
        "radius_over_50": _flag(radius > 50.0),
        "kind": result.get("kind"),
        "reason": result.get("reason"),
        "crs": str(result.get("crs")),
    })


def prove_convergence_deg(args, result):
    lat = args.get("lat")
    lon = args.get("lon")
    crs = str(args.get("crs", ""))
    is_aeqd_centered = ("lat_0=" in crs and ("lat_0=%s" % lat) in crs
                        and ("lon_0=%s" % lon) in crs)
    emit("GEO.CONV", req=["REQ-0004"], detail={
        "lat": lat,
        "lon": lon,
        "crs": crs,
        "epsg_utm": _flag(crs.isdigit()),
        "aeqd_centered": _flag(is_aeqd_centered),
        "gamma": result,
        "gamma_ok": _flag(isinstance(result, (int, float))
                          and abs(result - 2.27) <= 0.05),
    })


def prove_declination(args, result):
    lat = args.get("lat")
    h = result.get("horizontal_nt")
    emit("CLIMATE.DECL", req=["REQ-0005"], detail={
        "lat": lat,
        "deg": result.get("deg"),
        "horizontal_nt": h,
        "confidence": result.get("confidence"),
        "low_field": _flag(h is not None and h < 5000.0),
    })


def prove_model_facing(args, result):
    sectors = args.get("measured", {}).get("sectors") or []
    values = []
    for s in sectors:
        rings = s.get("rings") or []
        ring = rings[2] if len(rings) > 2 else (rings[-1] if rings else {})
        v = (ring or {}).get("max_rel_elev_m")
        values.append(v)
    facing, why = result if isinstance(result, tuple) else (None, "")
    why = why or ""
    emit("AXIS.MODEL", req=["REQ-0006"], detail={
        "facing": facing,
        "why": why,
        "hill_south": _flag(any(s.get("mountain") == "午" and isinstance(v, (int, float))
                                for s, v in zip(sectors, values))
                            and (not values or max(
                                (v for v in values if isinstance(v, (int, float))),
                                default=None) ==
                                next((v for s, v in zip(sectors, values)
                                      if s.get("mountain") == "午"
                                      and isinstance(v, (int, float))), None))),
        "all_void": _flag(values and not any(isinstance(v, (int, float)) for v in values)),
        "mentions_mountain": _flag("午" in why),
        "why_says_unmeasured": _flag(("пуст" in why) or ("не измерен" in why)),
    })


def prove_load_osm_file(args, result):
    from pathlib import Path
    path = args.get("path")
    raw = b""
    try:
        raw = Path(path).read_bytes()[:2]
    except Exception:
        pass
    n = len((result or {}).get("elements") or [])
    emit("OSM.LOAD", req=["REQ-0007"], detail={
        "path": str(path),
        "is_gzip": _flag(raw == b"\x1f\x8b"),
        "n_elements": n,
        "has_elements": _flag("elements" in (result or {})),
    })


def prove_measure_water(args, result):
    objs = result.get("water") or []
    n = len(objs)
    kinds = sorted({getattr(o, "kind", None) for o in objs if getattr(o, "kind", None)})
    emit("WATER.MEASURE", req=["REQ-0007"], detail={
        "from_payload": _flag(args.get("payload") is not None),
        "error": result.get("water_error"),
        "n_water": n,
        "kinds": kinds,
        "has_culvert": _flag("culvert" in kinds),
    })


def prove_water_metrics_tidal(args, result):
    metrics = result if isinstance(result, list) else []
    n_true = n_null = bad = null_with_source = 0
    thames_known = thames_no_wide = False
    for m in metrics:
        t = getattr(m, "tidal", None)
        src = getattr(m, "tidal_source", None)
        name = getattr(m, "name", "") or ""
        if t is True:
            n_true += 1
            if src not in TIDAL_SOURCES:
                bad += 1
            if "Thames" in name and src == "known_limit":
                thames_known = True
        elif t is None:
            n_null += 1
            if src is not None:
                null_with_source += 1
            if "Thames" in name and getattr(m, "tidal_reason", None) == "no_wide_payload":
                thames_no_wide = True
    emit("WATER.TIDAL", req=["REQ-0008"], detail={
        "n_metrics": len(metrics),
        "n_tidal_true": n_true,
        "n_tidal_null": n_null,
        "bad_source": bad,
        "null_with_source": null_with_source,
        "thames_known_limit": _flag(thames_known),
        "thames_no_wide": _flag(thames_no_wide),
    })


def prove_mountain_sectors(args, result):
    sectors = result if isinstance(result, list) else []
    north = south = None
    for s in sectors:
        if getattr(s, "name", None) == "子":
            north = s
        if getattr(s, "name", None) == "午":
            south = s
    north_ring = north.rings[0] if north and north.rings else {}
    south_ring = south.rings[0] if south and south.rings else {}
    nv = north_ring.get("void_share")
    nmax = north_ring.get("max_rel_elev_m")
    emit("TERRAIN.SECTORS", req=["REQ-0009"], detail={
        "n_sectors": len(sectors),
        "north_void": nv,
        "north_void_gt_half": _flag(nv is not None and nv > 0.5),
        "north_max": nmax,
        # выдуманная высота — положительное число в наполовину пустом кольце
        "north_max_not_fabricated": _flag(nmax is None or nmax == 0.0),
        "south_void": south_ring.get("void_share"),
        "south_void_zero": _flag(south_ring.get("void_share") == 0.0),
    })


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:conflict_warning": prove_sea_conflict_warning,
    "geosite.geo:grid_crs": prove_grid_crs,
    "geosite.geo:convergence_deg": prove_convergence_deg,
    "geosite.climate:declination": prove_declination,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
    "geosite.cli:_measure_water": prove_measure_water,
    "geosite.water:measure_water": prove_water_metrics_tidal,
    "geosite.terrain:mountain_sectors": prove_mountain_sectors,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для проферов: только вызовы кода, без assert."""

from __future__ import annotations

import gzip
import json
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import cli, climate, geo, sea, terrain, water


def test_scenario_sea_rules():
    # C1: берег в кольце
    sea.detect(water=[], coast_m=1500.0)
    # C2: только широкий берег
    sea.detect(water=[], coast_m=12000.0, coast_wide_m=12000.0)
    # C3: снимок против молчащего OSM + предупреждение
    s = sea.detect(water=[], coast_m=None, gsw_share=0.62)
    sea.conflict_warning(s)
    # C4: ничего и снимок ниже порога
    sea.detect(water=[], coast_m=None, wc_share=0.04, gsw_share=0.03)
    sea.detect(water=[{"kind": "river", "name": "Нил", "nearest_m": 300.0}],
               coast_m=None, wc_share=0.04, gsw_share=0.03)
    # C5: приливная вода без берега рядом
    sea.detect(water=[{"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}],
               coast_m=None)
    # C6: полигон залива как единственный признак OSM
    sea.detect(water=[{"kind": "sea", "name": "Port Jackson", "nearest_m": 666.5,
                       "area_m2": 1e7, "tags": {"natural": "bay"}}],
               coast_m=None, wc_share=0.35)
    # REQ-0002: present=true, признак дальше 2 км
    sea.detect(water=[], coast_m=1500.0, radius_km=8.0)


def test_scenario_grid_and_convergence():
    geo.grid_crs(-33.85, 151.21, 8.0)
    geo.grid_crs(-18.14, 178.44, 60.0)
    geo.grid_crs(51.5138, -0.0984, 8.0)
    geo.grid_crs(85.0, 20.0, 8.0)
    geo.grid_crs(-81.0, 0.0, 8.0)
    geo.grid_crs(70.0, 20.0, 8.0)
    geo.grid_crs(-18.0, 179.99, 8.0)
    geo.convergence_deg(51.5138, -0.0984, 32630)
    geo.convergence_deg(51.5138, -0.0984,
                        geo.AEQD.format(lat=51.5138, lon=-0.0984))


def test_scenario_declination():
    climate.declination(84.0, -120.0, year=2026.5)
    climate.declination(51.5, -0.1, year=2026.5)


def test_scenario_model_facing():
    sectors_hill = []
    for name in geo.MOUNTAINS:
        v = 120.0 if name == "午" else 5.0
        sectors_hill.append({"mountain": name, "rings": [{"max_rel_elev_m": v}] * 3})
    cli._model_facing({"sectors": sectors_hill})
    sectors_void = [{"mountain": name, "rings": [{"max_rel_elev_m": None}] * 3}
                    for name in geo.MOUNTAINS]
    cli._model_facing({"sectors": sectors_void})


def test_scenario_load_osm(tmp_path):
    data = {"elements": [{"type": "node", "id": 1}, {"type": "node", "id": 2}]}
    gz = tmp_path / "osm.json.gz"
    gz.write_bytes(gzip.compress(json.dumps(data).encode("utf-8")))
    cli._load_osm_file(str(gz))
    plain = tmp_path / "osm.json"
    plain.write_text(json.dumps(data), encoding="utf-8")
    cli._load_osm_file(str(plain))


def _london_xy():
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(-0.0984, 51.5138)
    return {"x0": x0, "y0": y0}


def _osm_way(osm_id, name, points, tidal=False):
    tags = {"name": name, "waterway": "river"}
    if tidal:
        tags["tidal"] = "yes"
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for la, lo in points]}


def test_scenario_tidal_rules(tmp_path, monkeypatch):
    from geosite import water as water_mod
    monkeypatch.setattr(water_mod, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setenv("GEOSITE_OFFLINE", "1")
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6,
                limit[1] + (site[1] - limit[1]) * k / 6) for k in range(1, 6)]
    narrow = {"elements": [_osm_way(1, "River Thames", between[3:] + [site]),
                           _osm_way(2, "River Lea", [(51.53, -0.05), (51.55, -0.03)])]}
    wide = {"elements": [_osm_way(1, "River Thames", [limit] + between + [site])]}
    wide_path = tmp_path / "water-wide.json.gz"
    wide_path.write_bytes(gzip.compress(json.dumps(wide).encode("utf-8")))

    args = SimpleNamespace(osm_file_wide=None, offline=True)
    cli._measure_water(SimpleNamespace(lat=site[0], lon=site[1], precision="point"),
                       {**_london_xy(), "grid_macro": None}, 32630, payload=narrow, args=args)
    args2 = SimpleNamespace(osm_file_wide=str(wide_path), offline=True)
    cli._measure_water(SimpleNamespace(lat=site[0], lon=site[1], precision="point"),
                       {**_london_xy(), "grid_macro": None}, 32630, payload=narrow, args=args2)


def test_scenario_voids():
    def grid(values, res=100.0):
        return terrain.__dict__.get("DemGrid") and None

    from geosite.dem import DemGrid

    def make(values):
        return DemGrid(values.astype("float32"),
                       Affine(100.0, 0.0, -values.shape[1] * 100.0 / 2,
                              0.0, -100.0, values.shape[0] * 100.0 / 2),
                       "EPSG:32630", 100.0)

    data = np.zeros((81, 81), dtype="float32")
    data[:40, :] = np.nan
    g = make(data)
    frame = terrain.polar_frame(g, 0.0, 0.0, offset_deg=0.0)
    terrain.mountain_sectors(g, frame, 0.0)

    full = np.zeros((81, 81), dtype="float32")
    g2 = make(full)
    frame2 = terrain.polar_frame(g2, 0.0, 0.0, offset_deg=0.0)
    terrain.mountain_sectors(g2, frame2, 0.0)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C6": "docs/calc/sea.md, правило согласия 1: «Есть любой признак OSM (coastline, polygon, tidal) → present: true». Полигон моря natural=bay в кольце — признак OSM, но sea.detect отбрасывает полигоны видов bay/harbour/lagoon, если рядом (15 км) нет берега, прилива или снимка ≥30% (ветка corroborated/dropped). Залив без второго признака получает present=false вместо обещанного present=true: отсутствие подтверждения выдаётся за отсутствие моря, что sea.md прямо запрещает делать тихо."
}
>>>
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Море в кольце определяется согласием нескольких признаков, а не одной береговой линией: любой признак OSM (берег, полигон моря, прилив у берега) даёт present=true; только расширенный берег (8–15 км) даёт present=true с confidence=medium; OSM молчит, а снимок показывает ≥30% необъяснённой воды — present=null, confidence=low и предупреждение sea_conflict; нет ничего и снимок ниже порога — present=false, confidence=medium; приливная вода без берега рядом морем не становится.",
    "source": "docs/calc/sea.md (правила согласия 1–4), докстринг geosite/sea.py, README «Море в кольце»",
    "claims": [
      {
        "id": "C1",
        "text": "Береговая линия в кольце 8 км → present=true, confidence=high, deprecated_sea_in_ring=true",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.coast_near": true, "detail.present": true, "detail.confidence": "high", "detail.deprecated": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Единственный признак — берег дальше 8 км, но в пределах 15 км → present=true, confidence=medium, deprecated_sea_in_ring=false",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.coast_wide_only": true, "detail.present": true, "detail.confidence": "medium", "detail.deprecated": false}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "OSM-признаков нет, снимок ≥30% воды, OSM-вода её не объясняет → present=null, confidence=low, и sea.conflict_warning отдаёт строку, начинающуюся с «sea_conflict»",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.sat_high": true, "detail.osm_evidence": false, "detail.osm_explains": false, "detail.present": null, "detail.confidence": "low"}, "min": 1},
          {"match": {"event": "SEA.WARN", "detail.is_conflict": true, "detail.prefix_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Ни OSM-признаков, ни снимка ≥30% (есть вода или снимок ниже порога) → present=false, confidence=medium",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.sat_high": false, "detail.osm_evidence": false, "detail.has_data": true, "detail.present": false, "detail.confidence": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Приливная вода без береговой линии рядом (внутренний прилив) морем не считается: признака tidal в evidence нет",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.tidal_water": true, "detail.coast_wide_near": false, "detail.tidal_in_evidence": false}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "Полигон моря (natural=bay) в кольце — самостоятельный признак OSM: по правилу 1 sea.md уже он даёт present=true",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.bay_polygon": true, "detail.osm_evidence": true, "detail.present": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Устаревшее поле sea_in_ring остаётся производным: present и ближайший признак не дальше 2000 м; при present=true с признаком дальше 2 км оно обязано быть false.",
    "source": "docs/calc/sea.md («Старое поле sea_in_ring осталось производным»), докстринг sea.py",
    "claims": [
      {
        "id": "C1",
        "text": "present=true и признак дальше 2000 м → deprecated_sea_in_ring=false",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.present": true, "detail.nearest_gt_2000": true, "detail.deprecated": false}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "present=true и признак не дальше 2000 м → deprecated_sea_in_ring=true",
        "expect": [
          {"match": {"event": "SEA.DETECT", "detail.present": true, "detail.nearest_gt_2000": false, "detail.deprecated": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Выбор сетки по точке и радиусу (G2): радиус больше 50 км, пересечение границы зоны UTM, полярные широты и линия перемены дат переключают на азимутальную проекцию с центром в участке; внутри зоны и до 50 км остаётся UTM.",
    "source": "README («сетка (UTM или азимутальная)»), docs/calc/geometry.md, tests/test_crs.py",
    "claims": [
      {
        "id": "C1",
        "text": "Радиус 60 км → aeqd с причиной radius>50km",
        "expect": [
          {"match": {"event": "GRID.CRS", "detail.radius_over_50": true, "detail.kind": "aeqd", "detail.reason": "radius>50km"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Лондон, круг 8 км пересекает границу зон 30/31 → aeqd с причиной zone_boundary",
        "expect": [
          {"match": {"event": "GRID.CRS", "detail.lon": -0.0984, "detail.radius_km": 8.0, "detail.kind": "aeqd", "detail.reason": "zone_boundary"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Полярные широты (85° с.ш., 81° ю.ш.) → aeqd с причиной polar; 70° с.ш. — ещё UTM",
        "expect": [
          {"match": {"event": "GRID.CRS", "detail.lat": 85.0, "detail.kind": "aeqd", "detail.reason": "polar"}, "min": 1},
          {"match": {"event": "GRID.CRS", "detail.lat": 70.0, "detail.kind": "utm"}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Точка у линии перемены дат → aeqd с причиной antimeridian; Сидней 8 км — UTM без причины",
        "expect": [
          {"match": {"event": "GRID.CRS", "detail.lon": 179.99, "detail.kind": "aeqd", "detail.reason": "antimeridian"}, "min": 1},
          {"match": {"event": "GRID.CRS", "detail.lat": -33.85, "detail.lon": 151.21, "detail.kind": "utm", "detail.reason": null}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Сходимость меридианов UTM измерима и применяется: у Лондона в зоне 30N она ≈2.27°, а в азимутальной проекции с центром в участке равна нулю.",
    "source": "README (поправка на сходимость меридианов), docs/calc/geometry.md, tests/test_crs.py",
    "claims": [
      {
        "id": "C1",
        "text": "geo.convergence_deg(51.5138, -0.0984, 32630) ≈ 2.27° (допуск 0.05)",
        "expect": [
          {"match": {"event": "GEO.CONV", "detail.lat": 51.5138, "detail.epsg_utm": true, "detail.gamma_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "В aeqd с центром в участке сходимость ровно 0",
        "expect": [
          {"match": {"event": "GEO.CONV", "detail.aeqd_centered": true, "detail.gamma": {"eq": 0.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Склонение по WMM считается офлайн: у магнитного полюса (горизонтальная составляющая ниже порога) уверенность low, в средних широтах — high; значение horizontal_nt пишется рядом.",
    "source": "README «склонение по WMM считается офлайн», cli.py (предупреждение «компас ненадёжен»), tests/test_crs.py",
    "claims": [
      {
        "id": "C1",
        "text": "84° с.ш., -120°: поле слабое и confidence=low",
        "expect": [
          {"match": {"event": "CLIMATE.DECL", "detail.lat": 84.0, "detail.low_field": true, "detail.confidence": "low"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "51.5° с.ш.: поле сильное, confidence=high",
        "expect": [
          {"match": {"event": "CLIMATE.DECL", "detail.lat": 51.5, "detail.low_field": false, "detail.confidence": "high"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Ось по модели (E-029): фасад — в сторону, противоположную самой высокой горе мезо-кольца; если возвышенности не измерены (пустые кольца), ось остаётся null с причиной, а не «спиной на север» по умолчанию; ось не зависит от полушария.",
    "source": "README «Если фасад не задан, ось считается по модели … source: model, confidence: low», cli.py::_model_facing (E-029), tests/test_pack.py",
    "claims": [
      {
        "id": "C1",
        "text": "Самая высокая гора 午 (юг) → фасад 0° (север), причина упоминает 午",
        "expect": [
          {"match": {"event": "AXIS.MODEL", "detail.hill_south": true, "detail.facing": {"eq": 0.0}, "detail.mentions_mountain": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Все кольца пустые (None) → facing=None и в причине слова про пустоту/неизмеренность, не ноль",
        "expect": [
          {"match": {"event": "AXIS.MODEL", "detail.all_void": true, "detail.facing": null, "detail.why_says_unmeasured": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Офлайн-пересборка воды из сохранённого ответа Overpass: файл читается по магии gzip независимо от расширения, а при переданном payload метрики считаются без обращения к сети и кешу (water_error нет, объекты воды есть).",
    "source": "README (офлайн-пересборка пакета, «gzip определяется по магии»), cli.py::_load_osm_file и _measure_water, tests/test_cli_offline.py",
    "claims": [
      {
        "id": "C1",
        "text": "gzip-файл читается по магии 0x1f8b и отдаёт elements",
        "expect": [
          {"match": {"event": "OSM.LOAD", "detail.is_gzip": true, "detail.n_elements": {"gt": 0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "При переданном payload вода считается: water_error нет, объекты воды есть",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.from_payload": true, "detail.error": null, "detail.n_water": {"gt": 0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Приливность без догадок: tidal=true только от тега OSM или известной границы прилива (tidal_source = osm_tag | known_limit); нет данных — tidal=null без выдуманного источника; широкая выгрузка (osm-water-wide) решает приливность по руслу.",
    "source": "README (приливность: тег OSM, иначе таблица, «нет данных — null, без догадок»), docs/calc/rivers.md, tests/test_cli_offline.py::test_tidal_resolved_from_wide_payload",
    "claims": [
      {
        "id": "C1",
        "text": "У каждого объекта с tidal=true источник — osm_tag или known_limit; у tidal=null источника-догадки нет",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.n_tidal_true": {"gt": 0}, "detail.bad_source": 0}, "min": 1},
          {"match": {"event": "WATER.TIDAL", "detail.n_tidal_null": {"gt": 0}, "detail.null_with_source": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Русло от границы прилива (Теддингтон) к участку из широкой выгрузки → tidal=true с tidal_source=known_limit; та же река без широкой выгрузки → tidal=null с причиной no_wide_payload",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.thames_known_limit": true}, "min": 1},
          {"match": {"event": "WATER.TIDAL", "detail.thames_no_wide": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Пустоты рельефа (G4.4): доля пустоты в кольце пишется в void_share, высоты в пустом кольце не выдаются за измеренные (ноль там означает «не измерено»), а в кольце без пустот void_share=0.",
    "source": "README «пустоты (море, дыры съёмки) не интерполируются, и ноль там означает «не измерено»», cli.py (G4.4), tests/test_crs.py::test_voids_are_counted_and_do_not_become_zero",
    "claims": [
      {
        "id": "C1",
        "text": "Полусетка с NaN на севере: у горы 子 в ближнем кольце void_share > 0.5, а max_rel_elev_m — не выдуманная положительная высота",
        "expect": [
          {"match": {"event": "TERRAIN.SECTORS", "detail.n_sectors": {"eq": 24}, "detail.north_void_gt_half": true, "detail.north_max_not_fabricated": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "В полной сетке (без NaN) у южной горы в ближнем кольце void_share=0",
        "expect": [
          {"match": {"event": "TERRAIN.SECTORS", "detail.n_sectors": {"eq": 24}, "detail.south_void_zero": true}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: записи в лог после вызовов функций geosite. Код проекта не меняется."""

from probe import emit

TIDAL_SOURCES = {"osm_tag", "known_limit", "table", "osm"}


def _flag(v):
    return bool(v)


def prove_sea_detect(args, result):
    coast_m = args.get("coast_m")
    coast_wide_m = args.get("coast_wide_m")
    radius_km = args.get("radius_km", 8.0) or 8.0
    near_m = radius_km * 1000.0
    wc = args.get("wc_share")
    gsw = args.get("gsw_share")
    sat = max([v for v in (wc, gsw) if isinstance(v, (int, float))], default=None)
    osm_ws = args.get("osm_water_share")
    water = args.get("water") or []
    osm_evidence = any(e.get("kind") in {"coastline", "coastline_wide", "polygon", "tidal"}
                       for e in result.get("evidence") or [])
    tidal_in_evidence = any(e.get("kind") == "tidal" for e in result.get("evidence") or [])
    nearest = result.get("nearest_m")
    emit("SEA.DETECT", req=["REQ-0001", "REQ-0002"], detail={
        "coast_near": _flag(coast_m is not None and coast_m <= near_m),
        "coast_wide_only": _flag(coast_wide_m is not None and coast_wide_m <= 15000.0
                                 and (coast_m is None or coast_m > near_m)),
        "coast_wide_near": _flag((coast_m is not None and coast_m <= 15000.0)
                                 or (coast_wide_m is not None and coast_wide_m <= 15000.0)),
        "sat_high": _flag(sat is not None and sat >= 0.30),
        "osm_evidence": _flag(osm_evidence),
        "osm_explains": _flag(osm_ws is not None and sat is not None
                              and osm_ws >= 0.7 * sat),
        "has_data": _flag(sat is not None or osm_evidence or bool(water)),
        "tidal_water": _flag(any(isinstance(w, dict) and w.get("tidal") is True for w in water)),
        "tidal_in_evidence": _flag(tidal_in_evidence),
        "bay_polygon": _flag(any(isinstance(w, dict) and w.get("kind") == "sea" for w in water)
                             or bool(args.get("sea_polygons"))),
        "present": result.get("present"),
        "confidence": result.get("confidence"),
        "kind": result.get("kind"),
        "deprecated": _flag(result.get("deprecated_sea_in_ring")),
        "nearest_gt_2000": _flag(nearest is not None and nearest > 2000.0),
        "evidence_kinds": sorted({e.get("kind") for e in result.get("evidence") or []}),
    })


def prove_sea_conflict_warning(args, result):
    text = result if isinstance(result, str) else None
    emit("SEA.WARN", req=["REQ-0001"], detail={
        "is_conflict": _flag(text is not None),
        "prefix_ok": _flag(text is not None and text.startswith("sea_conflict")),
        "present": (args.get("sea") or {}).get("present"),
    })


def prove_grid_crs(args, result):
    lat = args.get("lat")
    lon = args.get("lon")
    radius = args.get("radius_km", args.get("radius", 8.0))
    try:
        radius = float(radius)
    except (TypeError, ValueError):
        radius = 8.0
    emit("GRID.CRS", req=["REQ-0003"], detail={
        "lat": lat,
        "lon": lon,
        "radius_km": radius,
        "radius_over_50": _flag(radius > 50.0),
        "kind": result.get("kind"),
        "reason": result.get("reason"),
        "crs": str(result.get("crs")),
    })


def prove_convergence_deg(args, result):
    lat = args.get("lat")
    lon = args.get("lon")
    crs = str(args.get("crs", ""))
    is_aeqd_centered = ("lat_0=" in crs and ("lat_0=%s" % lat) in crs
                        and ("lon_0=%s" % lon) in crs)
    emit("GEO.CONV", req=["REQ-0004"], detail={
        "lat": lat,
        "lon": lon,
        "crs": crs,
        "epsg_utm": _flag(crs.isdigit()),
        "aeqd_centered": _flag(is_aeqd_centered),
        "gamma": result,
        "gamma_ok": _flag(isinstance(result, (int, float))
                          and abs(result - 2.27) <= 0.05),
    })


def prove_declination(args, result):
    lat = args.get("lat")
    h = result.get("horizontal_nt")
    emit("CLIMATE.DECL", req=["REQ-0005"], detail={
        "lat": lat,
        "deg": result.get("deg"),
        "horizontal_nt": h,
        "confidence": result.get("confidence"),
        "low_field": _flag(h is not None and h < 5000.0),
    })


def prove_model_facing(args, result):
    sectors = (args.get("measured") or {}).get("sectors") or []
    values = []
    for s in sectors:
        rings = s.get("rings") or []
        ring = rings[2] if len(rings) > 2 else (rings[-1] if rings else {})
        values.append((ring or {}).get("max_rel_elev_m"))
    facing, why = result if isinstance(result, tuple) else (None, "")
    why = why or ""
    numeric = [v for v in values if isinstance(v, (int, float))]
    south_val = next((v for s, v in zip(sectors, values)
                      if s.get("mountain") == "午" and isinstance(v, (int, float))), None)
    emit("AXIS.MODEL", req=["REQ-0006"], detail={
        "facing": facing,
        "why": why,
        "hill_south": _flag(south_val is not None and numeric
                            and max(numeric) == south_val),
        "all_void": _flag(bool(values) and not numeric),
        "mentions_mountain": _flag("午" in why),
        "why_says_unmeasured": _flag(("пуст" in why) or ("не измерен" in why)),
    })


def prove_load_osm_file(args, result):
    from pathlib import Path
    path = args.get("path")
    raw = b""
    try:
        raw = Path(path).read_bytes()[:2]
    except Exception:
        pass
    n = len((result or {}).get("elements") or [])
    emit("OSM.LOAD", req=["REQ-0007"], detail={
        "path": str(path),
        "is_gzip": _flag(raw == b"\x1f\x8b"),
        "n_elements": n,
        "has_elements": _flag("elements" in (result or {})),
    })


def prove_measure_water(args, result):
    objs = result.get("water") or []
    kinds = sorted({getattr(o, "kind", None) for o in objs if getattr(o, "kind", None)})
    emit("WATER.MEASURE", req=["REQ-0007"], detail={
        "from_payload": _flag(args.get("payload") is not None),
        "error": result.get("water_error"),
        "n_water": len(objs),
        "kinds": kinds,
        "has_culvert": _flag("culvert" in kinds),
    })


def prove_water_metrics_tidal(args, result):
    metrics = result if isinstance(result, list) else []
    n_true = n_null = bad = null_with_source = 0
    thames_known = thames_no_wide = False
    for m in metrics:
        t = getattr(m, "tidal", None)
        src = getattr(m, "tidal_source", None)
        name = getattr(m, "name", "") or ""
        if t is True:
            n_true += 1
            if src not in TIDAL_SOURCES:
                bad += 1
            if "Thames" in name and src == "known_limit":
                thames_known = True
        elif t is None:
            n_null += 1
            if src is not None:
                null_with_source += 1
            if "Thames" in name and getattr(m, "tidal_reason", None) == "no_wide_payload":
                thames_no_wide = True
    emit("WATER.TIDAL", req=["REQ-0008"], detail={
        "n_metrics": len(metrics),
        "n_tidal_true": n_true,
        "n_tidal_null": n_null,
        "bad_source": bad,
        "null_with_source": null_with_source,
        "thames_known_limit": _flag(thames_known),
        "thames_no_wide": _flag(thames_no_wide),
    })


def prove_mountain_sectors(args, result):
    sectors = result if isinstance(result, list) else []
    north = south = None
    for s in sectors:
        name = getattr(s, "name", None)
        if name == "子":
            north = s
        if name == "午":
            south = s
    north_ring = north.rings[0] if north and getattr(north, "rings", None) else {}
    south_ring = south.rings[0] if south and getattr(south, "rings", None) else {}
    nv = north_ring.get("void_share")
    nmax = north_ring.get("max_rel_elev_m")
    emit("TERRAIN.SECTORS", req=["REQ-0009"], detail={
        "n_sectors": len(sectors),
        "north_void": nv,
        "north_void_gt_half": _flag(nv is not None and nv > 0.5),
        "north_max": nmax,
        # выдуманная высота — положительное число в наполовину пустом кольце
        "north_max_not_fabricated": _flag(nmax is None or nmax == 0.0),
        "south_void": south_ring.get("void_share"),
        "south_void_zero": _flag(south_ring.get("void_share") == 0.0),
    })


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:conflict_warning": prove_sea_conflict_warning,
    "geosite.geo:grid_crs": prove_grid_crs,
    "geosite.geo:convergence_deg": prove_convergence_deg,
    "geosite.climate:declination": prove_declination,
    "geosite.cli:_model_facing": prove_model_facing,
    "geosite.cli:_load_osm_file": prove_load_osm_file,
    "geosite.cli:_measure_water": prove_measure_water,
    "geosite.water:measure_water": prove_water_metrics_tidal,
    "geosite.terrain:mountain_sectors": prove_mountain_sectors,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для проферов: только вызовы кода, без assert."""

from __future__ import annotations

import gzip
import json
from types import SimpleNamespace

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, climate, geo, sea, terrain


def test_scenario_sea_rules():
    # C1: берег в кольце
    sea.detect(water=[], coast_m=1500.0)
    # C2: только широкий берег
    sea.detect(water=[], coast_m=12000.0, coast_wide_m=12000.0)
    # C3: снимок против молчащего OSM + предупреждение
    s = sea.detect(water=[], coast_m=None, gsw_share=0.62)
    sea.conflict_warning(s)
    # C4: ничего и снимок ниже порога
    sea.detect(water=[], coast_m=None, wc_share=0.04, gsw_share=0.03)
    sea.detect(water=[{"kind": "river", "name": "Нил", "nearest_m": 300.0}],
               coast_m=None, wc_share=0.04, gsw_share=0.03)
    # C5: приливная вода без берега рядом
    sea.detect(water=[{"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}],
               coast_m=None)
    # C6: полигон залива как единственный признак OSM
    sea.detect(water=[{"kind": "sea", "name": "Port Jackson", "nearest_m": 666.5,
                       "area_m2": 1e7, "tags": {"natural": "bay"}}],
               coast_m=None, wc_share=0.35)
    # REQ-0002: present=true, признак дальше 2 км
    sea.detect(water=[], coast_m=1500.0, radius_km=8.0)


def test_scenario_grid_and_convergence():
    geo.grid_crs(-33.85, 151.21, 8.0)
    geo.grid_crs(-18.14, 178.44, 60.0)
    geo.grid_crs(51.5138, -0.0984, 8.0)
    geo.grid_crs(85.0, 20.0, 8.0)
    geo.grid_crs(-81.0, 0.0, 8.0)
    geo.grid_crs(70.0, 20.0, 8.0)
    geo.grid_crs(-18.0, 179.99, 8.0)
    geo.convergence_deg(51.5138, -0.0984, 32630)
    geo.convergence_deg(51.5138, -0.0984,
                        geo.AEQD.format(lat=51.5138, lon=-0.0984))


def test_scenario_declination():
    climate.declination(84.0, -120.0, year=2026.5)
    climate.declination(51.5, -0.1, year=2026.5)


def test_scenario_model_facing():
    sectors_hill = [{"mountain": name,
                     "rings": [{"max_rel_elev_m": 120.0 if name == "午" else 5.0}] * 3}
                    for name in geo.MOUNTAINS]
    cli._model_facing({"sectors": sectors_hill})
    sectors_void = [{"mountain": name, "rings": [{"max_rel_elev_m": None}] * 3}
                    for name in geo.MOUNTAINS]
    cli._model_facing({"sectors": sectors_void})


def test_scenario_load_osm(tmp_path):
    data = {"elements": [{"type": "node", "id": 1}, {"type": "node", "id": 2}]}
    gz = tmp_path / "osm.json.gz"
    gz.write_bytes(gzip.compress(json.dumps(data).encode("utf-8")))
    cli._load_osm_file(str(gz))
    plain = tmp_path / "osm.json"
    plain.write_text(json.dumps(data), encoding="utf-8")
    cli._load_osm_file(str(plain))


def _london_xy():
    tr = Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    x0, y0 = tr.transform(-0.0984, 51.5138)
    return {"x0": x0, "y0": y0}


def _osm_way(osm_id, name, points, tidal=False):
    tags = {"name": name, "waterway": "river"}
    if tidal:
        tags["tidal"] = "yes"
    return {"type": "way", "id": osm_id, "tags": tags,
            "geometry": [{"lat": la, "lon": lo} for la, lo in points]}


def test_scenario_tidal_rules(tmp_path, monkeypatch):
    from geosite import water as water_mod
    monkeypatch.setattr(water_mod, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setenv("GEOSITE_OFFLINE", "1")
    limit = (51.431, -0.308)
    site = (51.5138, -0.0984)
    between = [(limit[0] + (site[0] - limit[0]) * k / 6,
                limit[1] + (site[1] - limit[1]) * k / 6) for k in range(1, 6)]
    narrow = {"elements": [_osm_way(1, "River Thames", between[3:] + [site]),
                           _osm_way(2, "River Lea", [(51.53, -0.05), (51.55, -0.03)])]}
    wide = {"elements": [_osm_way(1, "River Thames", [limit] + between + [site])]}
    wide_path = tmp_path / "water-wide.json.gz"
    wide_path.write_bytes(gzip.compress(json.dumps(wide).encode("utf-8")))

    place = SimpleNamespace(lat=site[0], lon=site[1], precision="point")
    measured = {**_london_xy(), "grid_macro": None}
    cli._measure_water(place, measured, 32630, payload=narrow,
                       args=SimpleNamespace(osm_file_wide=None, offline=True))
    cli._measure_water(place, measured, 32630, payload=narrow,
                       args=SimpleNamespace(osm_file_wide=str(wide_path), offline=True))


def test_scenario_voids():
    from geosite.dem import DemGrid

    def make(values):
        return DemGrid(values.astype("float32"),
                       Affine(100.0, 0.0, -values.shape[1] * 100.0 / 2,
                              0.0, -100.0, values.shape[0] * 100.0 / 2),
                       "EPSG:32630", 100.0)

    data = np.zeros((81, 81), dtype="float32")
    data[:40, :] = np.nan
    g = make(data)
    frame = terrain.polar_frame(g, 0.0, 0.0, offset_deg=0.0)
    terrain.mountain_sectors(g, frame, 0.0)

    full = np.zeros((81, 81), dtype="float32")
    g2 = make(full)
    frame2 = terrain.polar_frame(g2, 0.0, 0.0, offset_deg=0.0)
    terrain.mountain_sectors(g2, frame2, 0.0)
>>>

<<<FILE bugs.json
{
  "REQ-0001#C6": "docs/calc/sea.md, правило согласия 1: «Есть любой признак OSM (coastline, polygon, tidal) → present: true». Полигон моря natural=bay в кольце — признак OSM, но sea.detect отбрасывает полигоны видов bay/harbour/lagoon, если рядом (15 км) нет берега, прилива или снимка ≥30% (ветка corroborated/dropped). Залив без второго признака получает present=false вместо обещанного present=true: отсутствие подтверждения выдаётся за отсутствие моря, чего sea.md в правиле 3 прямо не допускает («тихо писать false нельзя»)."
}
>>>
