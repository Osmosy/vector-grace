<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 83317, "completion_tokens": 41286, "total_tokens": 124603, "prompt_cache_hit_tokens": 0, "prompt_cache_miss_tokens": 83317, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 38135}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03726915, "allowance": 0.02236149, "tokens": {"input": 83317, "output": 41286, "reasoning": 38135, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модулей воды, не повторяющая существующие тесты."""

from __future__ import annotations

import math
import urllib.error

import numpy as np
import pytest
from pyproj import Transformer

from geosite import geo, water


class _FlatGrid:
    def point_value(self, x, y):
        return 0.0


class _BarrierOnOriginRay:
    """Ровная земля вдоль участка, но высокий барьер на луче из начала координат UTM."""

    def __init__(self, site_x: float, site_y: float, mouth_dy: float = 8000.0):
        self.dx = float(site_x)
        self.dy = float(site_y + mouth_dy)
        self.denom = self.dx * self.dx + self.dy * self.dy

    def point_value(self, x, y):
        t = (x * self.dx + y * self.dy) / self.denom
        if 0.1 < t < 0.9:
            px, py = t * self.dx, t * self.dy
            if math.hypot(x - px, y - py) < 2000.0:
                return 1000.0
        return 0.0


def _site_and_lonlat(lat: float, lon: float, epsg: int,
                     offsets: list[tuple[float, float]]):
    """Точка участка в UTM и точки lon/lat на заданных смещениях в метрах от него."""
    fwd = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = fwd.transform(lon, lat)
    coords = []
    for dx, dy in offsets:
        lo, la = inv.transform(x0 + dx, y0 + dy)
        coords.append((float(lo), float(la)))
    return np.array([x0, y0], dtype=float), coords


def _way_feature(coords, *, name="Test", kind="river", tags=None, geom="line",
                 holes=None, osm_id=1, closed=False):
    return water.Feature(
        osm_id=osm_id, osm_type="way", name=name, kind=kind, tags=tags or {},
        coords=coords, closed=closed, geom=geom, holes=holes or [],
        source="osm_way",
    )


def test_ask_empty_requires_all_mirrors(monkeypatch):
    """Требование `_ask`: пустой ответ принимается только после того, как его дали все зеркала."""
    class _EmptyResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return b'{"elements": []}'

    def fake_urlopen(req, timeout=None):
        if req.full_url == "https://empty":
            return _EmptyResponse()
        raise urllib.error.URLError("зеркало недоступно")

    monkeypatch.setattr(water, "MIRRORS",
                        ["https://bad-1", "https://bad-2", "https://empty"])
    monkeypatch.setattr(water.time, "sleep", lambda *_: None)
    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)

    with pytest.raises(RuntimeError):
        water._ask("query", retries=1, timeout=1)


def test_geom_of_open_natural_water_is_line():
    """Требование `_geom_of`: площадью является только ЗАМКНУТЫЙ natural=water, остальное — линия."""
    assert water._geom_of({"natural": "water"}, closed=True) == "area"
    assert water._geom_of({"natural": "water"}, closed=False) == "line"


def test_coverage_2km_counts_only_inside_circle():
    """Требование поля `length_2km_m`: это длина русла внутри круга 2 км, а не сумма сегментов с серединой внутри."""
    lat, lon, epsg = 51.5138, -0.0984, 32630
    site_xy, coords = _site_and_lonlat(lat, lon, epsg, [(-3000.0, 0.0), (3000.0, 0.0)])

    length_inside = water._coverage_m(coords, site_xy, epsg, 2000.0)

    # Отрезок идёт от -3000 до +3000 м через участок: внутри круга ровно 2000 + 2000 м.
    assert abs(length_inside - 4000.0) < 5.0


def test_nearest_coast_distance_uses_polyline():
    """Требование `nearest_coast_m`: расстояние до береговой ЛИНИИ, а не только до её вершин."""
    payload = {
        "elements": [{
            "type": "way", "id": 1,
            "geometry": [
                {"lon": -0.1, "lat": 0.001},
                {"lon": 0.1, "lat": 0.001},
            ],
        }]
    }
    dist = water.nearest_coast_m(payload, 0.0, 0.0)
    assert dist is not None
    # Горизонтальный отрезок проходит примерно в 111 м севернее участка.
    assert 100.0 < dist < 125.0


def test_nearest_azimuth_points_to_closest_segment_point():
    """Требование полей ближайшей воды: азимут/гора относятся к ближайшей точке ломаной, а не к вершине сегмента."""
    lat, lon, epsg = 51.5138, -0.0984, 32630
    # Единственный сегмент проходит в 500 м севернее участка; его первая вершина — далеко на востоке.
    site_xy, coords = _site_and_lonlat(
        lat, lon, epsg, [(5000.0, 500.0), (-5000.0, 500.0)]
    )
    feature = _way_feature(coords, name="Test", tags={"waterway": "river"})
    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, crs=epsg, grid=None
    )
    assert metric is not None
    assert abs(metric.nearest_m - 500.0) < 1.0
    assert geo.angle_distance(metric.nearest_azimuth_deg, 0.0) < 5.0


def test_waterbody_link_not_inside_island_hole():
    """Требование «остров внутри озера — суша»: русло внутри дыры водоёма не входит в водоём."""
    lat, lon, epsg = 51.5138, -0.0984, 32630
    outer_offsets = [
        (-1000.0, -1000.0), (1000.0, -1000.0),
        (1000.0, 1000.0), (-1000.0, 1000.0), (-1000.0, -1000.0),
    ]
    hole_offsets = [
        (-200.0, -200.0), (200.0, -200.0),
        (200.0, 200.0), (-200.0, 200.0), (-200.0, -200.0),
    ]
    line_offsets = [(-100.0, 0.0), (0.0, 0.0)]   # целиком внутри острова-дыры

    site_xy, outer = _site_and_lonlat(lat, lon, epsg, outer_offsets)
    _, hole = _site_and_lonlat(lat, lon, epsg, hole_offsets)
    _, line = _site_and_lonlat(lat, lon, epsg, line_offsets)

    lake = _way_feature(
        outer, name="Lake", kind="lake", tags={"natural": "water"},
        geom="area", holes=[hole], osm_id=1, closed=True,
    )
    river = _way_feature(
        line, name="River", kind="river", tags={"waterway": "river"},
        geom="line", osm_id=2,
    )

    links = water.find_waterbody_links([lake, river], site_xy=site_xy, crs=epsg,
                                       radius_m=8000.0)
    assert not any(links.values()), links


def test_single_crossing_is_not_outflow_mouth():
    """Требование водных врат: это место, где вода УХОДИТ из круга 8 км; при единственном входе врат нет."""
    lat, lon, epsg = 0.0, 3.0, 32631
    site_xy, coords = _site_and_lonlat(
        lat, lon, epsg, [(0.0, -9000.0), (0.0, 100.0)]
    )
    feature = _way_feature(
        coords, name="Inflow", tags={"waterway": "river", "oneway": "yes"}
    )
    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, crs=epsg,
        grid=_FlatGrid(), meso_radius_m=8000.0,
    )
    assert metric is not None
    assert metric.water_mouth is None


def test_outflow_visibility_starts_at_site():
    """Требование `outflow_visible`: прямая видимость из точки участка до точки выхода воды."""
    lat, lon, epsg = 0.0, 3.0, 32631
    site_xy, coords = _site_and_lonlat(
        lat, lon, epsg, [(0.0, -9000.0), (0.0, 9000.0)]
    )
    grid = _BarrierOnOriginRay(site_xy[0], site_xy[1])
    feature = _way_feature(
        coords, name="Test", tags={"waterway": "river", "oneway": "yes"}
    )
    metric = water.measure_feature(
        feature, site_xy=site_xy, lat=lat, lon=lon, crs=epsg,
        grid=grid, meso_radius_m=8000.0,
    )
    assert metric is not None
    assert metric.water_mouth is not None
    # От участка на север до выхода — ровно; барьер стоит только на диагонали из (0, 0) UTM.
    assert metric.outflow_visible is True


def test_flat_valley_has_no_closure_index():
    """Требование `water_mouth`: при упоре в предел с обеих сторон closure_index null, причина flat_valley."""
    mouth = water._water_mouth(
        _FlatGrid(),
        exit_pt=np.array([0.0, 0.0]),
        flow_pt=np.array([0.0, -100.0]),
        site_xy=np.array([0.0, 0.0]),
    )
    assert mouth is not None
    assert mouth["capped_sides"] == 2
    assert mouth["width_capped"] is True
    assert mouth["width_m"] == 6000.0
    assert mouth["closure_index"] is None
    assert mouth["closure_reason"] == "flat_valley"
    assert mouth["closure_confidence"] == "low"
<<<FILE bugs.json
{
  "test_ask_empty_requires_all_mirrors": "_ask принимает пустой ответ, если его вернуло хотя бы одно зеркало, даже когда остальные недоступны; по описанию пустой ответ допустим только после подтверждения всеми зеркалами.",
  "test_geom_of_open_natural_water_is_line": "_geom_of считает незамкнутый way с natural=water площадью, хотя по описанию площадью является только замкнутый natural=water, а всё остальное — линия.",
  "test_coverage_2km_counts_only_inside_circle": "_coverage_m проверяет только середину сегмента и при попадании внутрь круга добавляет сегмент целиком; length_2km_m не равен длине русла в круге 2 км.",
  "test_nearest_coast_distance_uses_polyline": "_coast_distance_m измеряет расстояние только до прореженных вершин береговой линии, а не до её отрезков; близкий берег между вершинами теряется.",
  "test_nearest_azimuth_points_to_closest_segment_point": "measure_feature берёт первую вершину ближайшего сегмента вместо проекции ближайшей точки на сегмент, поэтому nearest_azimuth_deg и nearest_mountain указывают не на ближайшую воду.",
  "test_waterbody_link_not_inside_island_hole": "find_waterbody_links строит Polygon без holes и считает входом в водоём точку внутри острова-дыры; остров по требованию — суша.",
  "test_single_crossing_is_not_outflow_mouth": "measure_feature создаёт water_mouth при единственном пересечении круга 8 км независимо от направления: вода втекает в круг, но врата ухода всё равно записываются.",
  "test_outflow_visibility_starts_at_site": "measure_feature/_line_of_sight передаёт началом луча (0, 0) вместо site_xy, поэтому outflow_visible считается из начала координат UTM, а не из точки участка."
}
>>>
