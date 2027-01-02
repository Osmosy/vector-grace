<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 51139, "completion_tokens": 57602, "total_tokens": 108741, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 50531}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04223205, "allowance": 0.02533923, "tokens": {"input": 51139, "output": 57602, "reasoning": 50531, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Море в кольце определяется согласием OSM-признаков (берег в 8 или 15 км, полигоны моря, прилив) и снимка; каждый признак попадает в evidence с числами; present принимает true/false/null, null означает «не знаю», а не «моря нет»; deprecated_sea_in_ring остаётся производным.",
    "source": "docs/calc/sea.md; src/geosite/sea.py (docstring и описание полей sea)",
    "claims": [
      {
        "id": "C1",
        "text": "Берег OSM в пределах 8 км даёт present=true, kind=ocean, confidence=high, evidence coastline и deprecated_sea_in_ring=true.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.coast_in_ring_case": true,
              "detail.coast_in_ring_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если OSM молчит, а снимок даёт не меньше 30 % воды, ответ — present=null, confidence=low и evidence satellite, а не false.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.sat_conflict_case": true,
              "detail.sat_conflict_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Берег только в расширенном круге (до 15 км) сам по себе даёт present=true, confidence=medium и evidence coastline_wide; старое sea_in_ring при этом false.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.wide_alone_case": true,
              "detail.wide_alone_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "При конфликте OSM и снимка (present=null из-за satellite) conflict_warning возвращает предупреждение, начинающееся с sea_conflict.",
        "expect": [
          {
            "match": {
              "event": "SEA.CONFLICT",
              "detail.present_is_none": true,
              "detail.warning_has_conflict": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C5",
        "text": "Берег, найденный в расширенном круге до 15 км, подтверждает полигон залива: present=true, kind=bay, в evidence есть polygon и coastline_wide.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.wide_bay_case": true,
              "detail.wide_bay_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C6",
        "text": "Приливная вода признаётся морским признаком, если берег найден в пределах 15 км, в том числе только в расширенном круге: в evidence должен появиться tidal.",
        "expect": [
          {
            "match": {
              "event": "SEA.DETECT",
              "detail.wide_tidal_case": true,
              "detail.wide_tidal_ok": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "В блоке algo пакета записана версия каждого модуля, чьи числа попали в пакет; версии берутся из констант модулей, ручных строк нет. Модуль sea выдаёт в пакет поля моря, значит его версия тоже должна быть в algo.",
    "source": "docs/calc/invariants.md, инвариант I-11; src/geosite/sea.py ALGO_VERSION",
    "claims": [
      {
        "id": "C1",
        "text": "В site_pack.json блок algo содержит ключ sea со значением sea.ALGO_VERSION.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILD",
              "detail.has_algo_sea": true,
              "detail.algo_sea_matches": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Явный null, который является ответом измерения, сохраняется в пакете: в частности sea.present=null означает «море не подтверждено и не опровергнуто» и не должен исчезать при чистке пустых полей.",
    "source": "src/geosite/pack.py _prune/KEEP_NULL (комментарий «null — это ответ»); docs/calc/sea.md правила согласия и поле sea.present",
    "claims": [
      {
        "id": "C1",
        "text": "После _prune у sea с исходным present=null ключ present остаётся и его значение остаётся null.",
        "expect": [
          {
            "match": {
              "event": "PACK.PRUNE",
              "detail.present_key_present": true,
              "detail.present_value_none": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "В пакет попадают значимые ближайшие водотоки: русло на расстоянии до 3000 м включительно сохраняется, дальше 3000 м — нет; нулевое расстояние до русла означает «русло у самого участка» и не должно приниматься за отсутствие расстояния.",
    "source": "src/geosite/pack.py RIVER_KEEP_M и trim_water; README, раздел о воде и ближайшем расстоянии",
    "claims": [
      {
        "id": "C1",
        "text": "Русло с nearest_m=0 сохраняется trim_water.",
        "expect": [
          {
            "match": {
              "event": "PACK.TRIM.ONE",
              "detail.kind": "river",
              "detail.nearest_m": {"eq": 0.0},
              "detail.kept": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Русло с nearest_m=500 сохраняется trim_water.",
        "expect": [
          {
            "match": {
              "event": "PACK.TRIM.ONE",
              "detail.kind": "river",
              "detail.nearest_m": {"eq": 500.0},
              "detail.kept": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Русло с nearest_m=3001 отбрасывается trim_water.",
        "expect": [
          {
            "match": {
              "event": "PACK.TRIM.ONE",
              "detail.kind": "river",
              "detail.nearest_m": {"eq": 3001.0},
              "detail.kept": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Поле dem_layer указывает фактический слой рельефа каждого поля. Если DTM подключён только в ближнем кольце до 8 км, то объект, выходящий за 8 км (драконья жила длиной больше 8 км), не может быть измерен по этому DTM и не должен помечаться слоем dtm.",
    "source": "README, таблица «Что именно считается» и строка о dem_layer; src/geosite/cli.py комментарии D3/near_ring; src/geosite/pack.py _with_layer",
    "claims": [
      {
        "id": "C1",
        "text": "При dtm_info.scope=near_ring и dragon_vein.length_km>8 поле dragon_vein.dem_layer равно dsm_smoothed, а не dtm.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILD",
              "detail.near_scope": true,
              "detail.vein_length_km": {"gt": 8},
              "detail.vein_dem_layer": "dsm_smoothed"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Если фасад не задан, ось участка определяется по модели: спина направлена к горе с наибольшим превышением в кольце 2–8 км, фасад — в противоположную сторону; если превышение в этом кольце не измерено, ось остаётся null, а не подменяется севером по умолчанию.",
    "source": "README, раздел «Использование»; src/geosite/cli.py _model_facing (описание E-029)",
    "claims": [
      {
        "id": "C1",
        "text": "При измеримом максимуме в кольце 2–8 км возвращённый фасад противоположен центру горы с этим максимумом.",
        "expect": [
          {
            "match": {
              "event": "CLI.MODEL_FACING",
              "detail.has_best": true,
              "detail.opposite_ok": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Если в кольце 2–8 км нет ни одного измеримого превышения, _model_facing возвращает None.",
        "expect": [
          {
            "match": {
              "event": "CLI.MODEL_FACING",
              "detail.has_best": false,
              "detail.is_null": true
            },
            "min": 1
          }
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проверки обещаний модулей geosite по готовым ответам вызовов."""

from __future__ import annotations

import json
from pathlib import Path

from probe import emit


def _arg(args, key, default=None):
    if isinstance(args, dict):
        return args.get(key, default)
    return default


def _item_get(item, key, default=None):
    if isinstance(item, dict):
        return item.get(key, default)
    return getattr(item, key, default)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def prove_sea_detect(args, result):
    if not isinstance(result, dict):
        return

    water = _arg(args, "water") or []
    coast_m = _arg(args, "coast_m")
    coast_wide_m = _arg(args, "coast_wide_m")
    wc_share = _arg(args, "wc_share")
    gsw_share = _arg(args, "gsw_share")

    has_bay_item = any(_item_get(w, "kind") == "sea" for w in water)
    has_tidal_item = any(_item_get(w, "tidal") is True for w in water)
    no_sat = wc_share is None and gsw_share is None

    evidence = result.get("evidence") or []
    kinds = {e.get("kind") for e in evidence if isinstance(e, dict)}

    coast_in_ring_case = (
        _is_number(coast_m)
        and coast_m <= 8000.0
        and coast_wide_m is None
        and not water
        and no_sat
    )
    coast_in_ring_ok = bool(
        coast_in_ring_case
        and result.get("present") is True
        and result.get("kind") == "ocean"
        and result.get("confidence") == "high"
        and result.get("deprecated_sea_in_ring") is True
        and "coastline" in kinds
        and "coastline_wide" not in kinds
    )

    wide_alone_case = (
        _is_number(coast_m)
        and coast_m > 8000.0
        and _is_number(coast_wide_m)
        and coast_wide_m <= 15000.0
        and not water
        and no_sat
    )
    wide_alone_ok = bool(
        wide_alone_case
        and result.get("present") is True
        and result.get("confidence") == "medium"
        and result.get("kind") == "ocean"
        and result.get("deprecated_sea_in_ring") is False
        and "coastline_wide" in kinds
    )

    sat_conflict_case = (
        coast_m is None
        and coast_wide_m is None
        and not water
        and wc_share is None
        and _is_number(gsw_share)
        and gsw_share >= 0.30
    )
    sat_conflict_ok = bool(
        sat_conflict_case
        and result.get("present") is None
        and result.get("confidence") == "low"
        and "satellite" in kinds
    )

    # Берег в расширенном круге должен работать как «берег в 15 км» и для
    # подтверждения залива, и для приливного признака.
    wide_bay_case = (
        coast_m is None
        and _is_number(coast_wide_m)
        and abs(float(coast_wide_m) - 12000.0) < 1e-6
        and has_bay_item
        and not has_tidal_item
        and no_sat
    )
    wide_bay_ok = bool(
        wide_bay_case
        and result.get("present") is True
        and result.get("kind") == "bay"
        and "polygon" in kinds
        and "coastline_wide" in kinds
    )

    wide_tidal_case = (
        coast_m is None
        and _is_number(coast_wide_m)
        and abs(float(coast_wide_m) - 12000.0) < 1e-6
        and has_tidal_item
        and not has_bay_item
        and no_sat
    )
    wide_tidal_ok = bool(
        wide_tidal_case
        and result.get("present") is True
        and "tidal" in kinds
        and "coastline_wide" in kinds
    )

    emit(
        "SEA.DETECT",
        req=["REQ-0001"],
        detail={
            "coast_in_ring_case": coast_in_ring_case,
            "coast_in_ring_ok": coast_in_ring_ok,
            "wide_alone_case": wide_alone_case,
            "wide_alone_ok": wide_alone_ok,
            "sat_conflict_case": sat_conflict_case,
            "sat_conflict_ok": sat_conflict_ok,
            "wide_bay_case": wide_bay_case,
            "wide_bay_ok": wide_bay_ok,
            "wide_tidal_case": wide_tidal_case,
            "wide_tidal_ok": wide_tidal_ok,
            "present": result.get("present"),
            "kind": result.get("kind"),
            "confidence": result.get("confidence"),
            "evidence_kinds": sorted(str(k) for k in kinds),
        },
    )


def prove_conflict_warning(args, result):
    sea = _arg(args, "sea") or {}
    present_is_none = isinstance(sea, dict) and sea.get("present") is None
    warning_has_conflict = isinstance(result, str) and result.startswith("sea_conflict")
    warning_is_none = result is None
    emit(
        "SEA.CONFLICT",
        req=["REQ-0001"],
        detail={
            "present_is_none": present_is_none,
            "warning_has_conflict": warning_has_conflict,
            "warning_is_none": warning_is_none,
        },
    )


def prove_prune(args, result):
    value = _arg(args, "value")
    if not isinstance(value, dict) or value.get("_probe_prune_sea") is not True:
        return
    out = result if isinstance(result, dict) else {}
    sea = out.get("sea") if isinstance(out.get("sea"), dict) else {}
    present_key_present = "present" in sea
    present_value_none = present_key_present and sea.get("present") is None
    emit(
        "PACK.PRUNE",
        req=["REQ-0003"],
        detail={
            "present_key_present": present_key_present,
            "present_value_none": present_value_none,
        },
    )


def prove_trim_water(args, result):
    objects = _arg(args, "objects") or []
    if len(objects) != 1:
        return
    item = objects[0]
    nearest = getattr(item, "nearest_m", None)
    if not _is_number(nearest):
        return
    kept = bool(result)
    emit(
        "PACK.TRIM.ONE",
        req=["REQ-0004"],
        detail={
            "kind": getattr(item, "kind", None),
            "nearest_m": float(nearest),
            "kept": kept,
        },
    )


def prove_model_facing(args, result):
    measured = _arg(args, "measured") or {}
    sectors = measured.get("sectors") if isinstance(measured, dict) else None
    sectors = sectors or []

    seen = []
    for sector in sectors:
        if not isinstance(sector, dict):
            continue
        rings = sector.get("rings") or []
        if len(rings) < 3 or not isinstance(rings[2], dict):
            continue
        value = rings[2].get("max_rel_elev_m")
        if _is_number(value):
            seen.append((sector.get("mountain"), value))

    if isinstance(result, (tuple, list)) and result:
        facing = result[0]
        why = result[1] if len(result) > 1 else None
    else:
        facing = None
        why = None

    has_best = bool(seen)
    expected = None
    opposite_ok = False
    if has_best:
        best_name, _ = max(seen, key=lambda pair: pair[1])
        try:
            from geosite import geo

            idx = geo.MOUNTAINS.index(best_name)
            expected = (idx * 15.0 + 180.0) % 360.0
            if _is_number(facing):
                diff = abs(((float(facing) - expected + 180.0) % 360.0) - 180.0)
                opposite_ok = diff < 1e-6
        except Exception:
            opposite_ok = False

    emit(
        "CLI.MODEL_FACING",
        req=["REQ-0006"],
        detail={
            "has_best": has_best,
            "is_null": facing is None,
            "facing": facing if _is_number(facing) else None,
            "expected": expected,
            "opposite_ok": opposite_ok,
            "why": str(why) if why is not None else None,
        },
    )


def prove_build_pack(args, result):
    out_dir = _arg(args, "out_dir")
    if out_dir is None:
        return
    pack_path = Path(out_dir) / "site_pack.json"
    if not pack_path.exists():
        return
    try:
        payload = json.loads(pack_path.read_text(encoding="utf-8"))
    except Exception:
        return

    algo = payload.get("algo") or {}
    sea_version = None
    try:
        from geosite import sea as sea_mod

        sea_version = sea_mod.ALGO_VERSION
    except Exception:
        pass

    measured = _arg(args, "measured") or {}
    dtm_info = measured.get("dtm_info") if isinstance(measured, dict) else None
    scope = dtm_info.get("scope") if isinstance(dtm_info, dict) else None

    vein = payload.get("dragon_vein") if isinstance(payload.get("dragon_vein"), dict) else {}
    vein_length = vein.get("length_km")
    vein_layer = vein.get("dem_layer")

    emit(
        "PACK.BUILD",
        req=["REQ-0002", "REQ-0005"],
        detail={
            "schema": payload.get("schema"),
            "has_algo_sea": "sea" in algo,
            "algo_sea_matches": "sea" in algo and sea_version is not None
            and algo.get("sea") == sea_version,
            "scope": scope,
            "near_scope": scope == "near_ring",
            "vein_length_km": float(vein_length) if _is_number(vein_length) else None,
            "vein_dem_layer": vein_layer,
        },
    )


PROVE = {
    "geosite.sea:detect": prove_sea_detect,
    "geosite.sea:conflict_warning": prove_conflict_warning,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.cli:_model_facing": prove_model_facing,
}
>>>

<<<FILE test_scenario.py
"""Дополнительные входы для проверки обещаний geosite (без assert)."""

from __future__ import annotations


def test_sea_wide_coast_corroborates_bay_and_tidal():
    from geosite import sea

    bay = {
        "kind": "sea",
        "name": "Wide Bay",
        "nearest_m": 500.0,
        "area_m2": 1.0e7,
        "nearest_mountain": "庚",
        "tags": {"natural": "bay"},
    }
    sea.detect(
        water=[bay],
        radius_km=8.0,
        coast_m=None,
        coast_wide_m=12000.0,
        wc_share=None,
        gsw_share=None,
        sea_polygons=None,
        osm_water_share=None,
    )

    tidal_river = {
        "kind": "river",
        "name": "Tidal River",
        "nearest_m": 400.0,
        "tidal": True,
    }
    sea.detect(
        water=[tidal_river],
        radius_km=8.0,
        coast_m=None,
        coast_wide_m=12000.0,
        wc_share=None,
        gsw_share=None,
        sea_polygons=None,
        osm_water_share=None,
    )


def test_prune_keeps_unknown_sea_present():
    from geosite import pack

    pack._prune(
        {
            "_probe_prune_sea": True,
            "sea": {"present": None, "confidence": "low"},
        }
    )


def test_trim_water_single_river_distances():
    from geosite import pack
    from geosite.water import WaterMetrics
    from geosite.water_pack import to_objects

    def river(distance: float):
        metric = WaterMetrics(
            id=f"probe-{distance}",
            name=f"probe-{distance}",
            kind="river",
            order=None,
            nearest_m=float(distance),
            in_mountain="坤",
            out_mountain="辰",
            bend="outer",
            bend_kind="bend",
            curvature_radius_m=2000.0,
            straight_at_site=False,
            confluences=[],
            water_mouth=None,
            outflow_visible=True,
            flow_osm_dir="downstream_toward_end",
            flow_dem_dir="downstream_toward_end",
            flow_chosen="downstream_toward_end",
            flow_rule=2,
            flow_confidence="medium",
            flow_agree=True,
            flow_ways_share=0.5,
            dem_slope_m_per_km=-0.1,
            dem_slope_snr=1.0,
            dem_reason=None,
            tidal=False,
            tidal_source=None,
            source="osm",
            loop=None,
            between_branches=False,
            crossings_2km=2,
            crossing_angle_deg=90.0,
        )
        return to_objects([metric])[0]

    for distance in (0.0, 500.0, 3001.0):
        pack.trim_water([river(distance)])


def test_model_facing_without_measured_relief():
    from geosite import cli, geo

    sectors = [
        {
            "mountain": name,
            "rings": [
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": 0.0},
                {"max_rel_elev_m": None, "void_share": 1.0},
            ],
        }
        for name in geo.MOUNTAINS
    ]
    cli._model_facing({"sectors": sectors})


def test_build_pack_with_near_ring_dtm_and_long_vein(tmp_path):
    import numpy as np
    from affine import Affine

    from geosite import pack, terrain
    from geosite.dem import DemGrid

    n, res = 101, 100.0
    data = np.zeros((n, n), dtype="float32")
    grid = DemGrid(data, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    frame = terrain.polar_frame(grid, 5000.0, 5000.0)

    measured = {
        "elev_m": 0.0,
        "elev_meso_m": 0.0,
        "sectors": [
            {"mountain": s.name, "rings": s.rings}
            for s in terrain.mountain_sectors(grid, frame, 0.0)
        ],
        "grid_macro": grid,
        "x0": 5000.0,
        "y0": 5000.0,
        "point": {
            "slope_deg": 0.0,
            "aspect_deg": 0.0,
            "shape": "плоско / уступ",
            "elev_m": 0.0,
        },
        "four_spirits": {
            "back": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "right": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left_vs_right": 0.0,
        },
        "dragon_vein": {
            "to_peak": None,
            "length_km": 20.0,
            "drop_m": 50.0,
            "bends": 2,
            "saddles": 1,
            "alive": True,
        },
        "dtm_info": {
            "source": "gedtm30",
            "name": "synthetic near DTM",
            "resolution_m": 30.0,
            "vertical_datum": "EGM2008",
            "scope": "near_ring",
        },
    }

    pack.build_pack(
        query={
            "input": "probe",
            "kind": "point",
            "resolved_by": "test",
            "alternatives": [],
        },
        site={
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 0.0,
            "precision": "point",
            "utm_epsg": 32630,
        },
        orientation={
            "facing_true_deg": 180.0,
            "declination_deg": None,
            "facing_mag_deg": None,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "user_compass",
            "confidence": "high",
            "near_boundary": False,
        },
        chart_year={"value": 2026, "source": "current_year"},
        measured=measured,
        warnings=["probe"],
        notes=[],
        dem_resolution_m=100.0,
        out_dir=tmp_path / "near-dtm-pack",
    )
>>>

<<<FILE bugs.json
{
  "REQ-0001#C5": "sea.detect() учитывает coast_wide_m только при добавлении evidence coastline_wide, но проверка близости берега для подтверждения полигона использует только coast_m. Поэтому при береге в 12 км и полигоне залива залив отбрасывается, а sea.kind становится ocean вместо bay.",
  "REQ-0001#C6": "sea.detect() проверяет близость берега для приливного признака только через coast_m, игнорируя coast_wide_m. При береге, найденном только в расширенном круге до 15 км, приливная вода не попадает в evidence как tidal, хотя по правилу берег в пределах 15 км должен её подтверждать.",
  "REQ-0002#C1": "В pack.ALGO отсутствует ключ sea, хотя модуль sea имеет ALGO_VERSION и его числа (sea) попадают в пакет. Это нарушает I-11: версия модуля, чьи числа есть в пакете, не записана.",
  "REQ-0003#C1": "KEEP_NULL в pack.py не содержит 'present'. Поэтому _prune удаляет sea.present, когда он равен null, и документированный ответ present:null (море не подтверждено и не опровергнуто) исчезает из site_pack.json.",
  "REQ-0004#C1": "trim_water вычисляет nearest = item.nearest_m or 1e9. При nearest_m=0 (русло проходит у самого участка) ноль подменяется на 1e9, и водоток ошибочно отбрасывается, хотя должен попадать в пакет как ближайший.",
  "REQ-0005#C1": "При dtm_info.scope=near_ring build_pack выбирает единый layer='dtm' и помечает им dragon_vein целиком, даже если жила длиннее 8 км и выходит за область ближнего DTM (то есть измерена по макро-DSM). Поле dem_layer должно быть dsm_smoothed, а не dtm."
}
>>>
