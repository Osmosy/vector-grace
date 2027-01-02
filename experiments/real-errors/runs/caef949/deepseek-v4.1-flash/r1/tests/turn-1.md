<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 81939, "completion_tokens": 36408, "total_tokens": 118347, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 33706}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03413565, "allowance": 0.02048139, "tokens": {"input": 81939, "output": 36408, "reasoning": 33706, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модулей воды и видимости вода-рельеф.

Каждый тест синтетический: сеть не используется, тесты независимы друг от друга.
"""

from __future__ import annotations

import math

import numpy as np
from pyproj import Transformer

from geosite import geo, water

LAT = 51.5
LON = 0.0
CRS = geo.utm_epsg(LAT, LON)

_TO_UTM = Transformer.from_crs("EPSG:4326", geo.crs_str(CRS), always_xy=True)
_FROM_UTM = Transformer.from_crs(geo.crs_str(CRS), "EPSG:4326", always_xy=True)
_X0, _Y0 = _TO_UTM.transform(LON, LAT)


def _lonlat(dx_m: float, dy_m: float) -> tuple[float, float]:
    """Точка в метрах от участка → (lon, lat) в UTM-зоне участка."""
    return _FROM_UTM.transform(_X0 + dx_m, _Y0 + dy_m)


def _line_feature(osm_id: int, name: str, points_m: list[tuple[float, float]], *,
                  kind: str = "river", tags: dict | None = None) -> water.Feature:
    coords = [_lonlat(dx, dy) for dx, dy in points_m]
    return water.Feature(
        osm_id=osm_id,
        osm_type="way",
        name=name,
        kind=kind,
        tags=tags or {},
        coords=coords,
        closed=False,
        geom="line",
    )


def _square_ring(half_m: float) -> list[tuple[float, float]]:
    points = [(-half_m, -half_m), (half_m, -half_m), (half_m, half_m),
              (-half_m, half_m), (-half_m, -half_m)]
    return [_lonlat(dx, dy) for dx, dy in points]


def test_length_2km_is_true_length_inside_circle():
    # Требование: length_2km_m — длина русла внутри круга 2 км вокруг участка;
    # для отрезка от участка на 5 км внутрь круга попадает ровно 2 км, и это должно быть измерено.
    feature = _line_feature(1, "Пробный ручей", [(0.0, 0.0), (5000.0, 0.0)])
    metric = water.measure_feature(
        feature,
        site_xy=np.array([_X0, _Y0]),
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )
    assert metric is not None
    assert metric.length_2km_m is not None
    assert 1950.0 <= metric.length_2km_m <= 2050.0


def test_nearest_coast_is_distance_to_segment_not_vertices():
    # Требование: nearest_coast_m — ближайшее расстояние до береговой линии (ломаной),
    # а не до её вершин. Участок в 111 м от середины длинного прямого отрезка берега
    # должен получить расстояние около 111 м, а не километры до концов отрезка.
    coast_lat = LAT + 0.001
    payload = {
        "elements": [{
            "type": "way",
            "id": 1,
            "geometry": [
                {"lat": coast_lat, "lon": LON - 0.05},
                {"lat": coast_lat, "lon": LON + 0.05},
            ],
        }]
    }
    distance = water.nearest_coast_m(payload, LAT, LON)
    assert distance is not None
    assert distance < 300.0


def test_flow_agree_stays_per_river():
    # Требование: flow_agree у конкретной реки — согласие направления по рельефу с OSM
    # для этой реки; общая доля согласных кусков — отдельное поле flow_ways_share.
    # Если одна река течёт по рельефу в ту же сторону, что OSM, её flow_agree должен быть True,
    # даже если другая река даёт противоположный результат и общая доля равна 0.5.
    class TwoBandGrid:
        def __init__(self, x0: float, y0: float) -> None:
            self.x0 = x0
            self.y0 = y0

        def point_value(self, x: float, y: float) -> float:
            dx = x - self.x0
            # Северная река понижается к востоку, южная — повышается.
            return -0.02 * dx if y > self.y0 else 0.02 * dx

    def osm_way(osm_id: int, name: str, y_m: float) -> dict:
        xs = [-1500.0, -900.0, -300.0, 300.0, 900.0, 1500.0]
        geometry = []
        for x_m in xs:
            lon, lat = _lonlat(x_m, y_m)
            geometry.append({"lat": lat, "lon": lon})
        return {
            "type": "way",
            "id": osm_id,
            "tags": {"name": name, "waterway": "river"},
            "geometry": geometry,
        }

    payload = {"elements": [
        osm_way(101, "Северная", 700.0),
        osm_way(102, "Южная", -700.0),
    ]}
    metrics = water.measure_water(
        LAT,
        LON,
        crs=CRS,
        grid=TwoBandGrid(_X0, _Y0),
        site_xy=np.array([_X0, _Y0]),
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )
    by_name = {m.name: m for m in metrics}
    assert "Северная" in by_name and "Южная" in by_name
    assert by_name["Северная"].flow_agree is True


def test_site_inside_respects_island_hole():
    # Требование: остров внутри озера — суша; site_inside означает, что участок находится
    # именно в воде водоёма. Участок в центре острова внутри дыры мультиполигона — не в воде.
    outer = _square_ring(200.0)
    hole = _square_ring(50.0)
    lake = water.Feature(
        osm_id=201,
        osm_type="relation",
        name="Озеро с островом",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[hole],
    )
    metric = water.measure_feature(
        lake,
        site_xy=np.array([_X0, _Y0]),
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=None,
    )
    assert metric is not None
    assert metric.site_inside is False


def test_waterbody_link_does_not_enter_island_hole():
    # Требование: waterbody_link ставится, когда русло входит в воду водоёма;
    # русло, целиком лежащее на острове внутри озера, в воду не входит —
    # дыра мультиполигона должна учитываться.
    outer = _square_ring(200.0)
    hole = _square_ring(50.0)
    lake = water.Feature(
        osm_id=301,
        osm_type="relation",
        name="Озеро",
        kind="lake",
        tags={"natural": "water"},
        coords=outer,
        closed=True,
        geom="area",
        holes=[hole],
    )
    stream_on_island = _line_feature(
        302,
        "Островной ручей",
        [(-20.0, 0.0), (20.0, 0.0)],
        kind="stream",
    )
    links = water.find_waterbody_links(
        [lake, stream_on_island],
        site_xy=np.array([_X0, _Y0]),
        crs=CRS,
        radius_m=8000.0,
    )
    assert links == {}


def test_outflow_visibility_line_starts_at_site():
    # Требование: outflow_visible — прямая видимость ухода воды по рельефу из точки участка
    # с глазом 2 м. При ровном рельефе вдоль всей линии от участка до выхода воды видимость
    # должна быть True; линия визирования не может начинаться в координатах (0, 0).
    class CorridorGrid:
        def __init__(self, x0: float, y0: float) -> None:
            self.x0 = x0
            self.y0 = y0

        def point_value(self, x: float, y: float) -> float:
            if (x < self.x0 - 5000.0 or x > self.x0 + 14000.0
                    or abs(y - self.y0) > 5000.0):
                return math.nan
            return 0.0

    river = _line_feature(
        401,
        "Ровная река",
        [(0.0, 0.0), (2000.0, 0.0), (4000.0, 0.0),
         (6000.0, 0.0), (9000.0, 0.0)],
    )
    metric = water.measure_feature(
        river,
        site_xy=np.array([_X0, _Y0]),
        lat=LAT,
        lon=LON,
        crs=CRS,
        grid=CorridorGrid(_X0, _Y0),
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True
>>>

<<<FILE bugs.json
{
  "test_length_2km_is_true_length_inside_circle": "Длина в круге 2 км считается приблизительно по серединам исходных отрезков без обрезки по окружности: отрезок 0–5000 м даёт length_2km_m = 0 вместо 2000 м.",
  "test_nearest_coast_is_distance_to_segment_not_vertices": "Расстояние до береговой линии считается только до выбранных вершин ломаной, без проекции на её отрезки: середина прямого отрезка берега в 111 м считается лежащей в километрах.",
  "test_flow_agree_stays_per_river": "measure_water перезаписывает поприродное согласие flow_agree глобальным условием flow_share >= 0.6, поэтому согласная с рельефом река получает flow_agree = False при общем согласии 0.5.",
  "test_site_inside_respects_island_hole": "_measure_waterbody проверяет site_inside только по внешнему кольцу и игнорирует holes: участок на острове внутри озера считается находящимся в воде.",
  "test_waterbody_link_does_not_enter_island_hole": "find_waterbody_links строит Polygon только по внешнему кольцу без дыр: русло, целиком лежащее на острове внутри озера, засчитывается как вошедшее в водоём.",
  "test_outflow_visibility_line_starts_at_site": "Видимость ухода воды вызывается из (0, 0), тогда как координаты устья абсолютные в UTM: видимость считается не от участка и возвращает None вместо результата от точки участка."
}
>>>
