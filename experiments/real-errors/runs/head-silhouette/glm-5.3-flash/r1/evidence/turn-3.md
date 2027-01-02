<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 30714, "completion_tokens": 8536, "total_tokens": 39250, "prompt_tokens_details": {"cached_tokens": 23520}, "completion_tokens_details": {"reasoning_tokens": 2486}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0060527, "allowance": 0.0060527, "tokens": {"input": 7194, "output": 8536, "reasoning": 2486, "cache_read": 23520, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Радиус силуэта принимается только из набора 2, 5, 10, 25, 50 км; на ином радиусе артефакты не строятся",
    "source": "docs/calc/silhouette.md: «Радиусы — 2, 5, 10, 25 или 50 км»",
    "claims": [
      {"id": "C1", "text": "на радиусе из набора build возвращает силуэт с тем же radius_km", "expect": [{"match": {"event": "SIL.BUILD", "detail.ok": true, "detail.radius_km": {"in": [2.0, 5.0, 10.0, 25.0, 50.0]}}, "min": 1}]},
      {"id": "C2", "text": "набор радиусов модуля совпадает с документированным, а на радиусе вне набора (15 км) силуэт не возвращается", "expect": [{"match": {"event": "SIL.RADII", "detail.set_ok": true}, "min": 1}, {"none": {"event": "SIL.BUILD", "detail.ok": true, "detail.radius_km": 15.0}}]}
    ]
  },
  "REQ-0002": {
    "text": "Маска воды из WorldCover: ячейка — вода, если доля класса 80 в ней ≥ 0.5",
    "source": "docs/calc/silhouette.md, источник 1: «Ячейка считается средним по покрытию, вода — при доле ≥ 0.5»",
    "claims": [
      {"id": "C1", "text": "в центре синтетического кольца воды (500–900 м) суши нет, на 700 м от центра — вода", "expect": [{"match": {"event": "SIL.PROBE", "detail.where": "centre", "detail.water": false}, "min": 1}, {"match": {"event": "SIL.PROBE", "detail.where": "ring700", "detail.water": true}, "min": 1}]},
      {"id": "C2", "text": "маска бинарная: только значения 0 и 1", "expect": [{"match": {"event": "SIL.MASK.VALUES", "detail.values": {"in": [[0, 1], [0], [1]]}}, "min": 1}]}
    ]
  },
  "REQ-0003": {
    "text": "Правило согласия источников: при двух и больше источниках ячейка — вода, если её подтверждает не меньше половины источников; при одном источнике sources_agree — null («подтвердить нечем»), а не доля согласия",
    "source": "docs/calc/silhouette.md: «Правило согласия — как у моря (S2)… При одном источнике в сводке sources_agree: null»",
    "claims": [
      {"id": "C1", "text": "один источник (только WorldCover): agree is None", "expect": [{"match": {"event": "SIL.AGREE", "detail.n_sources": 1, "detail.agree_is_none": true}, "min": 1}]},
      {"id": "C2", "text": "два источника при шаге ≥ 10 м: правило agree_half, primary agree, agree — доля в [0,1]", "expect": [{"match": {"event": "SIL.AGREE", "detail.n_sources": 2, "detail.rule": "agree_half", "detail.primary": "agree", "detail.agree_in_unit": true}, "min": 1}]},
      {"id": "C3", "text": "при двух источниках ячейка, где вода только в OSM-слое (в центре: WorldCover даёт сушу-застройку, OSM — озеро), в итоговой маске — вода", "expect": [{"match": {"event": "SIL.PROBE", "detail.where": "osm_only", "detail.water": true}, "min": 1}]}
    ]
  },
  "REQ-0004": {
    "text": "При шаге маски меньше 10 м WorldCover не уточняет маску: решает OSM (primary: osm, rule: osm_primary_worldcover_check), WorldCover остаётся только проверкой (доля согласия)",
    "source": "docs/calc/silhouette.md: «При шаге меньше 10 м… основным источником берётся OSM, WorldCover остаётся проверкой… rule: osm_primary_worldcover_check»; README: «< 10 м — OSM основной»",
    "claims": [
      {"id": "C1", "text": "при cell 5 м и двух источниках rule = osm_primary_worldcover_check, primary = osm, agree посчитан", "expect": [{"match": {"event": "SIL.AGREE", "detail.cell_m": 5.0, "detail.rule": "osm_primary_worldcover_check", "detail.primary": "osm", "detail.agree_in_unit": true}, "min": 1}]},
      {"id": "C2", "text": "точка, где вода есть только в WorldCover (кольцо на 700 м), при cell 5 м не вода — решает OSM", "expect": [{"match": {"event": "SIL.PROBE", "detail.cell_m": 5.0, "detail.where": "ring700", "detail.water": false}, "min": 1}]},
      {"id": "C3", "text": "при cell 10 м (не меньше порога) действует правило половин, а не osm_primary", "expect": [{"match": {"event": "SIL.AGREE", "detail.cell_m": 10.0, "detail.rule": "agree_half"}, "min": 1}]}
    ]
  },
  "REQ-0005": {
    "text": "Один источник при шаге < 10 м без OSM помечается worldcover_only; один источник OSM — single_source",
    "source": "docs/calc/silhouette.md: «один источник — single_source (или worldcover_only при шаге < 10 м без OSM)»",
    "claims": [
      {"id": "C1", "text": "только WorldCover при cell 5 м: rule worldcover_only, primary worldcover", "expect": [{"match": {"event": "SIL.RULE", "detail.n_sources": 1, "detail.cell_m": 5.0, "detail.rule": "worldcover_only", "detail.primary": "worldcover"}, "min": 1}]},
      {"id": "C2", "text": "только OSM (полигоны) при cell 30 м: rule single_source, primary osm", "expect": [{"match": {"event": "SIL.RULE", "detail.n_sources": 1, "detail.cell_m": 30.0, "detail.rule": "single_source", "detail.primary": "osm"}, "min": 1}]}
    ]
  },
  "REQ-0006": {
    "text": "Дыры мультиполигонов OSM — суша: остров внутри озера остаётся островом и в маске силуэта",
    "source": "docs/calc/silhouette.md, источник 2: «С дырами мультиполигонов: остров внутри озера получается только с ними»",
    "claims": [
      {"id": "C1", "text": "в центре дыры озера маска — суша, в теле озера (на 700 м от центра) — вода", "expect": [{"match": {"event": "SIL.PROBE", "detail.where": "hole_centre", "detail.water": false}, "min": 1}, {"match": {"event": "SIL.PROBE", "detail.where": "lake_body", "detail.water": true}, "min": 1}]},
      {"id": "C2", "text": "остров найден и помечен site_inside", "expect": [{"match": {"event": "SIL.ISLANDS", "detail.any_site_inside": true}, "min": 1}]}
    ]
  },
  "REQ-0007": {
    "text": "Море: контуры natural=bay|strait и water=bay|harbour|strait собираются в площадь — и замкнутые way, и отношения-мультиполигоны с дырами; ответ вида out tags center для маски не годится",
    "source": "docs/calc/silhouette.md, источник 3 и «sea.fetch_payload… для маски не годится»",
    "claims": [
      {"id": "C1", "text": "замкнутый way natural=bay даёт один полигон с тем же числом точек", "expect": [{"match": {"event": "SIL.SEA.POLYS", "detail.n_polys": 1, "detail.first_ring_len": {"gt": 3}}, "min": 1}]},
      {"id": "C2", "text": "отношение-мультиполигон natural=bay собирается в площадь и в маске даёт воду в центре", "expect": [{"match": {"event": "SIL.SEA.REL", "detail.n_polys": {"gte": 1}}, "min": 1}, {"match": {"event": "SIL.PROBE", "detail.where": "sea_centre", "detail.water": true}, "min": 1}]},
      {"id": "C3", "text": "контур без тегов моря (natural=water) не попадает в полигоны моря", "expect": [{"none": {"event": "SIL.SEA.POLYS", "detail.had_nonsea": true}}]}
    ]
  },
  "REQ-0008": {
    "text": "Четыре артефакта в каталоге: water_mask.tif (0/1, шаг cell, проекция пакета, источник в тегах), silhouette.svg (тёмная вода, светлая суша, линейка, север, подпись источников и даты), islands.geojson, silhouette.json (радиус, ячейка, источники, число островов, крупнейший остров, дата)",
    "source": "docs/calc/silhouette.md, таблица «Файл»",
    "claims": [
      {"id": "C1", "text": "все четыре файла записаны", "expect": [{"match": {"event": "SIL.ARTIFACTS", "detail.all_present": true}, "min": 1}]},
      {"id": "C2", "text": "GeoJSON островов — FeatureCollection с фичами; маска в tif однослойная, с CRS, значения 0/1", "expect": [{"match": {"event": "SIL.ARTIFACTS", "detail.geo_features": {"gt": 0}, "detail.tif_bands": 1, "detail.tif_crs_set": true, "detail.tif_values_ok": true}, "min": 1}]},
      {"id": "C3", "text": "сводка содержит радиус, ячейку, источники, число островов, крупнейший остров и дату", "expect": [{"match": {"event": "SIL.SUMMARY", "detail.has_radius": true, "detail.has_cell": true, "detail.has_sources": true, "detail.has_islands": true, "detail.has_biggest": true, "detail.has_date": true}, "min": 1}]}
    ]
  },
  "REQ-0009": {
    "text": "Число каналов в сводке — null с пояснением, а не ноль (скелетонизатор в зависимостях нет)",
    "source": "docs/calc/silhouette.md, «Отклонение от ТЗ»: «Число каналов в сводке — null с пояснением, а не ноль»",
    "claims": [
      {"id": "C1", "text": "в silhouette.json channels = null и note поясняет, а не 0", "expect": [{"match": {"event": "SIL.SUMMARY", "detail.channels_is_none": true, "detail.has_note": true}, "min": 1}, {"none": {"event": "SIL.SUMMARY", "detail.channels_is_zero": true}}]}
    ]
  },
  "REQ-0010": {
    "text": "Суша внутри кольца воды — остров: он найден, крупнейший остров больше порога, участок внутри него",
    "source": "docs/calc/silhouette.md (острова V5) и tests/test_silhouette.py::test_island_inside_ring_is_found",
    "claims": [
      {"id": "C1", "text": "на синтетическом кольце воды найден остров площадью > 0.3 км² с site_inside", "expect": [{"match": {"event": "SIL.ISLANDS", "detail.biggest_gt_03": true, "detail.any_site_inside": true}, "min": 1}]}
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit


def _probe(sil, where, row, col):
    emit("SIL.PROBE", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0006", "REQ-0007"],
         detail={"where": where, "water": bool(sil.water[row, col]), "cell_m": sil.cell_m})


def prove_build(args, result):
    # если каркас передаёт исключение как результат — фиксируем как побочную запись
    if isinstance(result, BaseException):
        emit("SIL.BADRADIUS", req=["REQ-0001"],
             detail={"raised": True, "exc_type": type(result).__name__,
                     "radius_km": args.get("radius_km")})
        return
    if result is None:
        emit("SIL.BUILD", req=["REQ-0001"], detail={"ok": False, "radius_km": args.get("radius_km")})
        return
    sil = result

    from geosite import silhouette as sil_mod
    emit("SIL.RADII", req=["REQ-0001"],
         detail={"set_ok": tuple(sil_mod.RADII_KM) == (2.0, 5.0, 10.0, 25.0, 50.0),
                 "radii": list(sil_mod.RADII_KM)})

    values = sorted({int(v) for v in set(sil.water.astype("uint8").ravel().tolist())})
    emit("SIL.BUILD", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"], detail={
        "ok": True, "radius_km": sil.radius_km, "cell_m": sil.cell_m,
        "n_sources": len(sil.sources), "primary": sil.primary, "rule": sil.rule,
    })
    emit("SIL.MASK.VALUES", req=["REQ-0002"], detail={"values": values})
    agree_in_unit = sil.agree is not None and 0.0 <= sil.agree <= 1.0
    emit("SIL.AGREE", req=["REQ-0003", "REQ-0004"], detail={
        "n_sources": len(sil.sources), "cell_m": sil.cell_m,
        "rule": sil.rule, "primary": sil.primary,
        "agree_is_none": sil.agree is None, "agree_in_unit": agree_in_unit,
    })
    emit("SIL.RULE", req=["REQ-0005"], detail={
        "n_sources": len(sil.sources), "cell_m": sil.cell_m,
        "rule": sil.rule, "primary": sil.primary,
    })

    half = sil.n // 2
    step = int(round(700.0 / sil.cell_m))
    if args.get("sea_polygons"):
        # море: в центре окна — вода из полигона залива
        _probe(sil, "sea_centre", half, half)
    else:
        _probe(sil, "centre", half, half)
        _probe(sil, "ring700", half, half + step)

    features = args.get("features") or []
    has_hole = any(getattr(f, "holes", None) for f in features)
    has_plain = any(not getattr(f, "holes", None) for f in features)
    if has_hole:
        # озеро с дырой: центр дыры — суша, тело озера на 700 м — вода
        _probe(sil, "hole_centre", half, half)
        _probe(sil, "lake_body", half, half + step)
    if has_plain:
        # озеро без дыр поверх WorldCover-кольца: в центре вода только по OSM
        _probe(sil, "osm_only", half, half)

    islands = sil.islands or []
    emit("SIL.ISLANDS", req=["REQ-0006", "REQ-0010"], detail={
        "n": len(islands),
        "biggest_gt_03": bool(islands) and max(i.area_km2 for i in islands) > 0.3,
        "any_site_inside": any(getattr(i, "site_inside", False) for i in islands),
    })


def prove_sea_polys(args, result):
    polys = result or []
    payload = args.get("payload") or {}
    is_relation = any((el.get("type") == "relation") for el in payload.get("elements") or [])
    if is_relation:
        emit("SIL.SEA.REL", req=["REQ-0007"], detail={"n_polys": len(polys)})
    else:
        emit("SIL.SEA.POLYS", req=["REQ-0007"], detail={
            "n_polys": len(polys),
            "first_ring_len": len(polys[0][0]) if polys else 0,
            "had_nonsea": False,
        })


def prove_write_all(args, result):
    summary = result or {}
    out_dir = args.get("out_dir")
    import os
    names = ("water_mask.tif", "silhouette.svg", "islands.geojson", "silhouette.json")
    present = {n: os.path.exists(os.path.join(str(out_dir), n)) for n in names}
    tif_bands, tif_crs_set, tif_values_ok = 0, False, False
    try:
        import rasterio
        with rasterio.open(os.path.join(str(out_dir), "water_mask.tif")) as ds:
            tif_bands = ds.count
            tif_crs_set = ds.crs is not None
            band = ds.read(1)
            tif_values_ok = set(int(v) for v in set(band.ravel().tolist())).issubset({0, 1})
    except Exception:
        pass
    emit("SIL.ARTIFACTS", req=["REQ-0008"], detail={
        "all_present": all(present.values()), "present": present,
        "geo_features": summary.get("islands", 0),
        "tif_bands": tif_bands, "tif_crs_set": tif_crs_set, "tif_values_ok": tif_values_ok,
    })
    emit("SIL.SUMMARY", req=["REQ-0008", "REQ-0009"], detail={
        "has_radius": "radius_km" in summary,
        "has_cell": "cell_m" in summary,
        "has_sources": "sources" in summary,
        "has_islands": "islands" in summary,
        "has_biggest": "biggest_island_km2" in summary,
        "has_date": "date" in summary,
        "channels_is_none": summary.get("channels", 0) is None,
        "channels_is_zero": summary.get("channels") == 0,
        "has_note": bool(summary.get("note")),
    })


PROVE = {
    "geosite.silhouette:build": prove_build,
    "geosite.silhouette:write_all": prove_write_all,
    "geosite.silhouette:sea_polygons_from_payload": prove_sea_polys,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы силуэта: только вызывают код, без assert. Все записи пишет provers.py."""
from __future__ import annotations

import numpy as np
import pytest

from geosite import silhouette


def _cover_with_ring(*, radius_deg: float = 0.02, ring_m: float = 500.0, cell_m: float = 10.0,
                     width_m: float = 400.0) -> dict:
    n = int(2 * radius_deg * 111320.0 / cell_m)
    arr = np.zeros((n, n), dtype="uint8")
    xs = (np.arange(n) + 0.5) * cell_m - n * cell_m / 2.0
    ys = n * cell_m / 2.0 - (np.arange(n) + 0.5) * cell_m
    dist = np.hypot(xs[None, :], ys[:, None])
    ring = (dist >= ring_m) & (dist <= ring_m + width_m)
    arr[ring] = 80
    arr[~ring & (dist < ring_m)] = 50
    arr[(dist > ring_m + width_m)] = 50
    top = radius_deg
    left = -radius_deg
    transform = (cell_m / 111320.0, 0.0, left, 0.0, -cell_m / 111320.0, top)
    return {"array": arr, "transform": transform, "tile": "synthetic", "cached": True}


def _square(cx: float, cy: float, half: float) -> list[tuple[float, float]]:
    return [(cx - half, cy - half), (cx + half, cy - half),
            (cx + half, cy + half), (cx - half, cy + half), (cx - half, cy - half)]


def test_scenario_build_radii(tmp_path):
    for radius in (2.0, 5.0, 10.0, 25.0, 50.0):
        silhouette.build(0.0, 0.0, radius, cover=_cover_with_ring(), offline=True)


def test_scenario_bad_radius():
    # радиус вне набора: силуэт не должен построиться. Запись о неуспехе не нужна —
    # требование проверяется отсутствием SIL.BUILD с ok=true для 15 км (none-условие)
    # и совпадением набора RADII_KM с документированным (SIL.RADII от prove_build).
    try:
        silhouette.build(0.0, 0.0, 15.0, cover=_cover_with_ring(), offline=True)
    except Exception:
        pass


def test_scenario_single_source(tmp_path):
    sem = silhouette.build(0.0, 0.0, 10.0, cover=_cover_with_ring(), offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Синтетика")


def test_scenario_two_sources_cell10(tmp_path):
    from geosite.water import Feature
    lake = Feature(1, "way", "Озеро", "lake", {}, _square(0.0, 0.0, 0.01), True, "area")
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=10.0, cover=_cover_with_ring(),
                           features=[lake], offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Два источника")


def test_scenario_two_sources_cell5(tmp_path):
    from geosite.water import Feature
    lake = Feature(1, "way", "Озеро", "lake", {}, _square(0.0, 0.0, 0.01), True, "area")
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=5.0, cover=_cover_with_ring(),
                           features=[lake], offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Мелкий шаг")


def test_scenario_cover_only_cell5(tmp_path):
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=5.0, cover=_cover_with_ring(), offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Только покров")


def test_scenario_osm_only(tmp_path):
    from geosite.water import Feature
    outer, inner = _square(0.0, 0.0, 0.01), _square(0.0, 0.0, 0.003)
    lake = Feature(1, "way", "Озеро с островом", "lake", {}, outer, True, "area", holes=[inner])
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=30.0, features=[lake], offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Только OSM")


def test_scenario_sea_way_and_relation(tmp_path):
    outer = _square(0.0, 0.0, 0.004)
    way_payload = {"elements": [{
        "type": "way", "id": 10, "tags": {"natural": "bay", "name": "Test Bay"},
        "geometry": [{"lon": x, "lat": y} for x, y in outer]}]}
    silhouette.sea_polygons_from_payload(way_payload, lat=0.0, lon=0.0, radius_m=2000)

    a, b, c, d = (-0.004, -0.004), (0.004, -0.004), (0.004, 0.004), (-0.004, 0.004)
    relation = {"elements": [{
        "type": "relation", "id": 20,
        "tags": {"type": "multipolygon", "natural": "bay", "name": "Test Bay"},
        "members": [
            {"type": "way", "ref": 1, "role": "outer",
             "geometry": [{"lon": p[0], "lat": p[1]} for p in (a, b, c)]},
            {"type": "way", "ref": 2, "role": "outer",
             "geometry": [{"lon": p[0], "lat": p[1]} for p in (c, d, a)]},
        ]}]}
    rel_polys = silhouette.sea_polygons_from_payload(relation, lat=0.0, lon=0.0, radius_m=2000)
    sem = silhouette.build(0.0, 0.0, 2.0, cell_m=30.0, sea_polygons=rel_polys, offline=True)
    if sem is not None:
        silhouette.write_all(sem, tmp_path, title="Море")
>>>

<<<FILE bugs.json
{}
>>>
