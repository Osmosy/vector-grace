<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 50638, "completion_tokens": 61957, "total_tokens": 112595, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 57078, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0447699, "allowance": 0.02686194, "tokens": {"input": 50638, "output": 61957, "reasoning": 57078, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверки обещаний модулей воды и CLI на собственных офлайн-входах."""

from __future__ import annotations

import json
import math
import urllib.error

import numpy as np
import pytest
from pyproj import Transformer

from geosite import cli, geo, water
from geosite.water import Feature, MergedLine, WaterMetrics

LAT, LON, EPSG = 51.5138, -0.0984, 32630


class _Resolved:
    lat = LAT
    lon = LON
    precision = "district"


def _site_xy() -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    x, y = tr.transform(LON, LAT)
    return np.array([x, y], dtype=float)


def _lonlat(rel_points: list[tuple[float, float]] | np.ndarray,
            site_xy: np.ndarray | None = None) -> list[tuple[float, float]]:
    site = _site_xy() if site_xy is None else site_xy
    inv = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    out = []
    for dx, dy in rel_points:
        lon, lat = inv.transform(site[0] + float(dx), site[1] + float(dy))
        out.append((float(lon), float(lat)))
    return out


def _way(osm_id: int, name: str | None, rel_points: list[tuple[float, float]],
         site_xy: np.ndarray, tags: dict | None = None) -> dict:
    coords = _lonlat(rel_points, site_xy)
    tags = dict(tags or {})
    tags.setdefault("waterway", "river")
    if name is not None:
        tags["name"] = name
    return {
        "type": "way",
        "id": osm_id,
        "tags": tags,
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
    }


def _payload(*elements: dict) -> dict:
    return {"version": 0.6, "generator": "test", "elements": list(elements)}


class _Grid:
    def __init__(self, site_xy: np.ndarray, value_fn, radius_m: float | None = None):
        self.site = np.asarray(site_xy, dtype=float)
        self.value_fn = value_fn
        self.radius_m = radius_m

    def point_value(self, x: float, y: float) -> float:
        dx, dy = float(x) - self.site[0], float(y) - self.site[1]
        if self.radius_m is not None and math.hypot(dx, dy) > self.radius_m:
            return float("nan")
        return float(self.value_fn(dx, dy))


def _metric(name: str, kind: str, nearest_m: float) -> WaterMetrics:
    return WaterMetrics(
        id=f"id-{name}-{kind}", name=name, kind=kind, order=None, nearest_m=nearest_m,
        in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
        curvature_radius_m=None, straight_at_site=False, confluences=[],
        water_mouth=None, outflow_visible=None, flow_dem_dir=None, flow_osm_dir=None,
        flow_agree=None, flow_chosen=None, flow_rule=None, flow_confidence=None,
        dem_slope_m_per_km=None, dem_slope_snr=None, dem_reason=None,
        tidal=None, tidal_source=None, source="test",
    )


# Требование: водоток, пересекающий круг 2 км хордой без вершин внутри круга,
# всё равно имеет две точки пересечения и crossings_2km == 2.
def test_circle_intersections_include_chord_with_endpoints_outside():
    site = _site_xy()
    coords = _lonlat([(-3000.0, 1000.0), (3000.0, 1000.0)], site)
    feature = MergedLine(
        key="osm-test-river", name="Test", kind="river", coords=coords,
        ways=1, hidden=False, hidden_share=0.0, uid="test-crossing", tags={},
    )
    metric = water.measure_feature(
        feature, site_xy=site, lat=LAT, lon=LON, epsg=EPSG, grid=None,
    )
    assert metric is not None
    assert metric.crossings_2km == 2


# Требование: обрезка ломаной окном сохраняет её участок внутри круга,
# в том числе когда оба конца исходного отрезка лежат вне окна.
def test_clip_near_keeps_segment_crossing_window_without_vertices_inside():
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)
    pieces = water.clip_near(pts, 12000.0)
    assert len(pieces) == 1
    assert abs(float(np.hypot(*pieces[0][0])) - 12000.0) < 1.0
    assert abs(float(np.hypot(*pieces[0][-1])) - 12000.0) < 1.0


# Требование: видимость ухода воды считается из точки участка с глазом 2 м,
# а не из начала координат UTM; на ровной местности выход воды виден.
def test_outflow_visibility_starts_from_site_not_utm_origin():
    site = _site_xy()
    xs = [-1000, -500, 0, 500, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 9000]
    coords = _lonlat([(x, 0.0) for x in xs], site)
    feature = MergedLine(
        key="osm-test-river", name="Test", kind="river", coords=coords,
        ways=1, hidden=False, hidden_share=0.0, uid="test-visibility", tags={},
    )
    grid = _Grid(site, lambda dx, dy: 100.0, radius_m=30000.0)
    metric = water.measure_feature(
        feature, site_xy=site, lat=LAT, lon=LON, epsg=EPSG, grid=grid,
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


# Требование: профиль водных врат строится поперёк течения в точке выхода воды
# из круга 8 км; локальное направление русла там может не совпадать с хордой
# от ближайшей к участку точки.
def test_mouth_profile_is_across_local_flow_at_circle_exit():
    site = _site_xy()
    rel = [
        (500.0, 0.0), (1500.0, 0.0), (3000.0, 0.0), (5000.0, 0.0),
        (7000.0, 0.0), (7980.0, -1500.0), (7980.0, 0.0), (7980.0, 1500.0),
    ]
    coords = _lonlat(rel, site)
    feature = MergedLine(
        key="osm-test-river", name="Test", kind="river", coords=coords,
        ways=1, hidden=False, hidden_share=0.0, uid="test-profile", tags={},
    )
    # В точке последнего выхода русло идёт почти по меридиану, поэтому поперечный
    # профиль должен быть почти широтным; там рельеф ровный.
    grid = _Grid(site, lambda dx, dy: 100.0 + 0.5 * abs(dy))
    metric = water.measure_feature(
        feature, site_xy=site, lat=LAT, lon=LON, epsg=EPSG, grid=grid,
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.water_mouth["closure_index"] is None
    assert metric.water_mouth["closure_reason"] == "flat_valley"


# Требование: анонимный водоток не получает выдуманного пользовательского имени;
# только именованная вода может попадать в поля с именами вод.
def test_anonymous_water_keeps_null_name():
    site = _site_xy()
    feature = Feature(
        777, "way", None, "river", {"waterway": "river"},
        _lonlat([(-100.0, 0.0), (100.0, 0.0)], site), False,
    )
    merged = water.merge_by_name([feature])
    assert len(merged) == 1
    assert merged[0].name is None


# Требование: одна запись на водоток группируется по нормализованному имени И типу;
# река и озеро с одинаковым именем остаются разными объектами.
def test_one_entry_per_name_separates_different_kind():
    river = _metric("Shared Water", "river", 100.0)
    lake = _metric("Shared Water", "lake", 200.0)
    kept = water._one_entry_per_name([river, lake])
    assert {m.kind for m in kept} == {"river", "lake"}


# Требование: петля определяется по ratio >= 3, повороту >= 180° и площади >= 0.05*gap²;
# дополнительного скрытого предела разрыва в 2 км быть не должно, если по документированным
# условиям русло образует петлю (здесь разрыв 2.5 км, ratio > 3).
def test_loop_with_large_neck_is_detected_by_ratio_turn_area():
    radius = 2000.0
    neck = 2500.0
    missing_angle = 2.0 * math.asin(neck / (2.0 * radius))
    start = missing_angle / 2.0
    angles = np.linspace(start, 2.0 * math.pi - start, 401)
    pts = np.column_stack([radius * np.cos(angles), radius * np.sin(angles)])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["is_loop"] is True


# Требование: площадные полигоны landuse=reservoir и landuse=basin входят в выборку
# и разбор OSM как замкнутая вода, а не отбрасываются.
def test_reservoir_and_basin_polygons_are_fetched_and_parsed():
    query = water._query(LAT, LON, 8000)
    assert "reservoir" in query and "basin" in query and "landuse" in query

    square = [
        (-0.100, 51.500), (-0.099, 51.500), (-0.099, 51.501),
        (-0.100, 51.501), (-0.100, 51.500),
    ]
    geometry = [{"lon": lon, "lat": lat} for lon, lat in square]
    payload = _payload(
        {"type": "way", "id": 1, "tags": {"landuse": "reservoir"}, "geometry": geometry},
        {"type": "way", "id": 2, "tags": {"landuse": "basin"}, "geometry": geometry},
    )
    features = water.parse_features(payload)
    assert len(features) == 2
    assert all(f.closed for f in features)


# Требование: sectors[].water содержит именованную воду в секторе в 2 км,
# даже если ближайшая к участку точка лежит на отрезке русла, а не в вершине OSM.
def test_sector_water_name_uses_nearest_point_on_polyline(monkeypatch):
    site = _site_xy()
    payload = _payload(
        _way(10, "R", [(-3000.0, 500.0), (3000.0, 500.0)], site),
    )
    measured = {"x0": site[0], "y0": site[1], "grid_macro": None}
    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)

    out = cli._measure_water(_Resolved(), measured, EPSG, payload=payload)
    expected_sector = geo.mountain_name(0.0)  # ближайшая точка русла — строго на север
    assert "R" in out.get("water_names", {}).get(expected_sector, [])


# Требование: слияния собираются в радиусе воды 8 км; предварительный фильтр
# не должен выбрасывать пересечение двух водотоков только потому, что их вершины
# лежат дальше 3 км от участка.
def test_confluence_at_4km_inside_radius_is_preserved():
    site = _site_xy()
    payload = _payload(
        _way(20, "Alpha", [(3200.0, 0.0), (5000.0, 0.0)], site),
        _way(21, "Beta", [(4000.0, -1000.0), (4000.0, 1000.0)], site),
    )
    metrics = water.measure_water(
        LAT, LON, epsg=EPSG, grid=None, site_xy=site, radius_m=8000,
        payload=payload, allow_network=False,
    )
    by_name = {m.name: m for m in metrics}
    assert "Alpha" in by_name and "Beta" in by_name
    assert by_name["Alpha"].confluences
    assert by_name["Beta"].confluences


# Требование: если приливная река решается по OSM, а уклон DEM указывает
# противоположное направление, расхождение попадает в flow_conflict.
def test_tidal_dem_conflict_becomes_flow_conflict_warning(monkeypatch):
    site = _site_xy()
    xs = [-1000.0 + 200.0 * i for i in range(11)]
    payload = _payload(
        _way(
            30, "Tidal Test", [(x, 0.0) for x in xs], site,
            tags={"waterway": "river", "tidal": "yes"},
        ),
    )
    grid = _Grid(site, lambda dx, dy: 100.0 + dx)
    measured = {"x0": site[0], "y0": site[1], "grid_macro": grid}
    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)

    out = cli._measure_water(_Resolved(), measured, EPSG, payload=payload)
    assert out.get("water_error") is None
    assert "Tidal Test" in out.get("flow_conflict", [])


# Требование: пустой ответ Overpass нельзя принимать как факт о местности,
# пока не все зеркала дали пустой ответ; ошибка остальных зеркал не равна пустоте.
def test_overpass_empty_not_accepted_while_mirrors_fail(monkeypatch):
    class _Resp:
        def __init__(self, payload: dict):
            self._body = json.dumps(payload).encode()

        def read(self) -> bytes:
            return self._body

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def fake_urlopen(req, timeout=0):
        if "m1" in req.full_url:
            return _Resp({"elements": []})
        raise urllib.error.URLError("mirror unavailable")

    monkeypatch.setattr(
        water, "MIRRORS",
        ["https://m1.invalid/interpreter", "https://m2.invalid/interpreter",
         "https://m3.invalid/interpreter"],
    )
    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda _: None)

    with pytest.raises(RuntimeError):
        water._ask("[out:json];", retries=1)


# Требование: общий узел OSM у концов двух разных водотоков считается слиянием,
# даже если геометрические отрезки не образуют выраженного пересечения.
def test_confluence_common_osm_node_is_counted():
    site = _site_xy()
    a = Feature(
        41, "way", "A", "river", {"waterway": "river"},
        _lonlat([(-1000.0, 0.0), (0.0, 0.0)], site), False,
    )
    b = Feature(
        42, "way", "B", "river", {"waterway": "river"},
        _lonlat([(0.0, 0.0), (0.0, 1000.0)], site), False,
    )
    result = water.find_confluences([a, b], site_xy=site, epsg=EPSG, radius_m=8000)
    assert len(result) == 2
    assert all(len(items) == 1 for items in result.values())
    assert all(items[0]["kind"] == "confluence" for items in result.values())
>>>
<<<FILE bugs.json
{
  "test_circle_intersections_include_chord_with_endpoints_outside": "_crossings_with_circle пропускает отрезок, у которого оба конца вне окружности, хотя отрезок пересекает её хордой; crossings_2km получается 0 вместо 2.",
  "test_clip_near_keeps_segment_crossing_window_without_vertices_inside": "clip_near не сохраняет пересекающий окно отрезок, если ни одна вершина ломаной не попала внутрь круга; возвращается пустой список.",
  "test_outflow_visibility_starts_from_site_not_utm_origin": "Для outflow_visible _line_of_sight вызывается от (0, 0) в абсолютных координатах UTM вместо точки участка; на корректной ровной сетке видимость получается null вместо true.",
  "test_mouth_profile_is_across_local_flow_at_circle_exit": "Профиль водных врат строится перпендикулярно хорде от ближайшей к участку точки до выхода из круга, а не перпендикулярно локальному направлению русла в точке выхода.",
  "test_anonymous_water_keeps_null_name": "merge_by_name присваивает анонимному водотоку синтетическое имя '#<osm_id>' в поле name вместо null; оно затем может попадать в пользовательские списки именованной воды.",
  "test_one_entry_per_name_separates_different_kind": "_one_entry_per_name группирует записи только по нормализованному имени, игнорируя тип, вопреки описанию; река и озеро с одинаковым именем схлопываются в одну запись.",
  "test_loop_with_large_neck_is_detected_by_ratio_turn_area": "_detect_loop имеет скрытый предел разрыва near_m=2000 м и возвращает None для петли с разрывом 2.5 км, хотя ratio > 3, поворот > 180° и площадь кольца достаточны по документированному правилу.",
  "test_reservoir_and_basin_polygons_are_fetched_and_parsed": "_query не запрашивает landuse=reservoir и landuse=basin, а _kind_of/parse_features отбрасывают такие замкнутые полигоны как other, хотя они должны входить в расчёт доли воды.",
  "test_sector_water_name_uses_nearest_point_on_polyline": "При выборе sectors[].water расстояние считается только до вершин OSM, а не до ближайшей точки ломаной; река, проходящая в 500 м от участка отрезком с вершинами дальше 2 км, пропадает из именованной воды сектора.",
  "test_confluence_at_4km_inside_radius_is_preserved": "measure_water предварительно оставляет для поиска слияний только водотоки с вершиной ближе 3 км, хотя слияния ищутся и публикуются в радиусе 8 км; пересечение на 4 км теряется.",
  "test_tidal_dem_conflict_becomes_flow_conflict_warning": "При приливной реке (правило 2) расхождение направления DEM и OSM не попадает в flow_conflict: CLI собирает конфликты только из flow_rule == 4.",
  "test_overpass_empty_not_accepted_while_mirrors_fail": "_ask возвращает пустой ответ, если хотя бы одно зеркало вернуло elements: [], даже когда остальные зеркала завершились ошибкой; пустой ответ принимается не после всех зеркал."
}
>>>
