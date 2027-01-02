<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 57300, "completion_tokens": 28890, "total_tokens": 86190, "prompt_tokens_details": {"cached_tokens": 50432}, "completion_tokens_details": {"reasoning_tokens": 22229}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0185155, "allowance": 0.0111093, "tokens": {"input": 6868, "output": 28890, "reasoning": 22229, "cache_read": 50432, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований модулей воды и CLI, не покрытых прежними тестами."""

from __future__ import annotations

import math

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import cli, geo, water
from geosite.dem import DemGrid
from geosite.water import Feature

SITE_LAT = 51.5138
SITE_LON = -0.0984
EPSG = 32630

_TO_UTM = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_FROM_UTM = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
SITE_XY = np.array(_TO_UTM.transform(SITE_LON, SITE_LAT), dtype=float)


class _Resolved:
    lat = SITE_LAT
    lon = SITE_LON
    precision = "district"


def _xy_to_lonlat(dx: float, dy: float) -> tuple[float, float]:
    lon, lat = _FROM_UTM.transform(SITE_XY[0] + dx, SITE_XY[1] + dy)
    return float(lon), float(lat)


def _feature(osm_id: int, name: str | None, rel_pts: list[tuple[float, float]],
             *, kind: str = "river", tags: dict | None = None) -> Feature:
    coords = [_xy_to_lonlat(dx, dy) for dx, dy in rel_pts]
    return Feature(osm_id, "way", name, kind, dict(tags or {}), coords, False)


def _merged_line(name: str, rel_pts: list[tuple[float, float]],
                 *, kind: str = "river", tags: dict | None = None,
                 hidden: bool = False, hidden_share: float | None = None,
                 uid: str | None = None) -> water.MergedLine:
    coords = [_xy_to_lonlat(dx, dy) for dx, dy in rel_pts]
    return water.MergedLine(
        key=f"osm-{name}-{kind}",
        name=name,
        kind=kind,
        coords=coords,
        ways=1,
        hidden=hidden,
        hidden_share=hidden_share,
        uid=uid or f"test-{name}",
        tags=dict(tags or {"waterway": "river"}),
    )


def _way_element(osm_id: int, name: str | None, rel_pts: list[tuple[float, float]],
                 *, tags: dict | None = None) -> dict:
    merged_tags = {"waterway": "river", **dict(tags or {})}
    if name is not None:
        merged_tags["name"] = name
    geometry = []
    for dx, dy in rel_pts:
        lon, lat = _xy_to_lonlat(dx, dy)
        geometry.append({"lon": lon, "lat": lat})
    return {"type": "way", "id": osm_id, "tags": merged_tags, "geometry": geometry}


def _centered_grid(*, n: int = 161, res: float = 50.0,
                   values: np.ndarray | None = None) -> tuple[DemGrid, np.ndarray]:
    if values is None:
        values = np.full((n, n), 100.0, dtype="float32")
    transform = Affine(res, 0, 0, 0, -res, n * res)
    grid = DemGrid(values.astype("float32", copy=False), transform, f"EPSG:{EPSG}", res)
    center_col = n // 2
    center_xy = np.array([(center_col + 0.5) * res, n * res - (center_col + 0.5) * res])
    return grid, center_xy


class _SlopeGrid:
    def __init__(self, slope_m_per_m: float) -> None:
        self.slope = slope_m_per_m

    def point_value(self, x: float, y: float) -> float:
        return 100.0 + self.slope * (x - SITE_XY[0])


class _FlatNearSiteGrid:
    def point_value(self, x: float, y: float) -> float:
        if abs(x - SITE_XY[0]) <= 12000.0 and abs(y - SITE_XY[1]) <= 12000.0:
            return 0.0
        return float("nan")


# ---------------------------------------------------------------------------
# Требования к именам, разбору полигонов и источникам тегов
# ---------------------------------------------------------------------------

def test_anonymous_water_has_no_synthetic_name():
    # Требование: безымянный водоток остаётся безымянным; синтетический идентификатор
    # не должен выдаваться пользователю за имя воды.
    element = _way_element(710, None, [(-300.0, 200.0), (300.0, 200.0)])
    payload = {"elements": [element]}
    metrics = water.measure_water(
        SITE_LAT, SITE_LON, epsg=EPSG, grid=None, site_xy=SITE_XY,
        payload=payload, allow_network=False,
    )
    assert metrics
    assert metrics[0].name is None, f"безымянная вода получила имя {metrics[0].name!r}"


def test_water_polygons_from_landuse_reservoir_and_basin_are_parsed():
    # Требование: для доли воды берутся замкнутые полигоны water=*,
    # natural=water, landuse=reservoir и landuse=basin.
    def closed_way(osm_id: int, tag_key: str, tag_value: str) -> dict:
        coords = [
            {"lon": SITE_LON, "lat": SITE_LAT},
            {"lon": SITE_LON + 0.001, "lat": SITE_LAT},
            {"lon": SITE_LON + 0.001, "lat": SITE_LAT + 0.001},
            {"lon": SITE_LON, "lat": SITE_LAT + 0.001},
            {"lon": SITE_LON, "lat": SITE_LAT},
        ]
        return {"type": "way", "id": osm_id, "tags": {tag_key: tag_value}, "geometry": coords}

    payload = {"elements": [
        closed_way(801, "landuse", "reservoir"),
        closed_way(802, "landuse", "basin"),
    ]}
    features = water.parse_features(payload)
    assert len(features) == 2, "водные полигоны landuse=reservoir/basin отброшены"
    assert all(f.closed for f in features)
    assert all(f.kind != "other" for f in features)


def test_tags_come_from_geometrically_nearest_piece():
    # Требование: теги приливности и порядка отрисовки берутся у куска,
    # ближайшего к участку по геометрии русла, а не по расстоянию до его вершин.
    # Кусок A проходит в 10 м от участка, но его концы в ~150 м.
    # Кусок B присоединён к A, но его ближайшая вершина ~100 м.
    a = _feature(
        901, "Nearest Piece River", [(-150.0, 10.0), (150.0, 10.0)],
        tags={"waterway": "river", "tidal": "yes"},
    )
    b = _feature(
        902, "Nearest Piece River", [(120.0, 30.0), (90.0, 50.0)],
        tags={"waterway": "river"},
    )
    merged = water.merge_by_name([a, b], near=(SITE_LAT, SITE_LON))
    assert len(merged) == 1
    assert merged[0].tags.get("tidal") == "yes", (
        "теги взяты у куска с более близкой вершиной, хотя русло A геометрически ближе"
    )


def test_hidden_share_is_per_connected_line():
    # Требование: скрытость — свойство всей склеенной линии, а не совокупности
    # одноимённых, но несвязанных линий; у каждой линии своя доля скрытой длины.
    open_line = _feature(
        911, "Split Brook", [(-500.0, -3000.0), (500.0, -3000.0)],
        tags={"waterway": "river"},
    )
    buried_line = _feature(
        912, "Split Brook", [(-50.0, 3000.0), (50.0, 3000.0)],
        tags={"waterway": "river", "tunnel": "culvert"},
    )
    merged = water.merge_by_name([open_line, buried_line])
    assert len(merged) == 2
    merged.sort(key=lambda m: water._line_len(m.coords))
    buried, opened = merged[0], merged[1]
    assert opened.hidden_share is not None and opened.hidden_share < 0.2
    assert buried.hidden_share is not None and buried.hidden_share > 0.8, (
        f"целиком подземная линия получила hidden_share={buried.hidden_share}"
    )


def test_farther_tidal_tag_does_not_override_untagged_nearest_piece():
    # Требование: приливность берётся по тегу ближайшего к участку куска;
    # если у ближайшего тега нет и таблица молчит — tidal=null, без догадок
    # по более дальнему куску.
    near_piece = _way_element(
        921, "Zz Probe River",
        [(-100.0, 200.0), (0.0, 200.0), (100.0, 200.0)],
        tags={},
    )
    far_piece = _way_element(
        922, "Zz Probe River", [(110.0, 200.0), (300.0, 200.0)],
        tags={"tidal": "yes"},
    )
    payload = {"elements": [near_piece, far_piece]}
    metrics = water.measure_water(
        SITE_LAT, SITE_LON, epsg=EPSG, grid=None, site_xy=SITE_XY,
        payload=payload, allow_network=False,
    )
    probe = [m for m in metrics if m.name == "Zz Probe River"]
    assert probe
    assert probe[0].tidal is None, (
        f"тег дальней части сделал приливность {probe[0].tidal!r} вместо null"
    )


# ---------------------------------------------------------------------------
# Требования к слияниям, именам в секторах и течению
# ---------------------------------------------------------------------------

def test_confluence_between_three_and_eight_km_is_kept():
    # Требование: слияния собираются по всем кускам реки в пределах
    # восьмикилометрового охвата пакета, а не только в трёх километрах от точки.
    main = _way_element(931, "Main River", [(-1000.0, 200.0), (5000.0, 200.0)])
    side = _way_element(932, "Side River", [(4000.0, -500.0), (4000.0, 900.0)])
    payload = {"elements": [main, side]}
    metrics = water.measure_water(
        SITE_LAT, SITE_LON, epsg=EPSG, grid=None, site_xy=SITE_XY,
        payload=payload, allow_network=False,
    )
    main_metric = next(m for m in metrics if m.name == "Main River")
    assert any(3000.0 <= c["dist_m"] <= 8000.0 for c in main_metric.confluences), (
        f"слияние на 4 км потеряно: {main_metric.confluences}"
    )


def test_sector_water_names_use_nearest_point_of_line_not_only_vertices(monkeypatch):
    # Требование: sectors[].water перечисляет до четырёх ближайших именованных вод
    # в секторе в пределах 2 км; вода, чья линия проходит рядом, но вершины лежат дальше,
    # тоже должна попасть в свой сектор.
    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)
    monkeypatch.setattr(cli.hydro, "assign", lambda *a, **k: [])

    long_line = _way_element(941, "Long Brook", [(-2500.0, 300.0), (2500.0, 300.0)])
    payload = {"elements": [long_line]}
    measured = {"x0": SITE_XY[0], "y0": SITE_XY[1], "grid_macro": None}
    out = cli._measure_water(_Resolved(), measured, EPSG, payload=payload, args=None)
    names = {name for values in out.get("water_names", {}).values() for name in values}
    assert "Long Brook" in names, (
        f"линия проходит в 300 м, но в именах секторов её нет: {out.get('water_names')}"
    )


def test_tidal_dem_disagreement_is_reported_as_flow_conflict(monkeypatch):
    # Требование: у приливной реки направление решает OSM; если рельеф показывает
    # противоположное направление, это расхождение попадает в flow_conflict.
    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)
    monkeypatch.setattr(cli.hydro, "assign", lambda *a, **k: [])

    points = [(-1000.0 + i * 250.0, 200.0) for i in range(9)]
    way = _way_element(
        951, "Tidal Conflict River", points,
        tags={"tidal": "yes"},
    )
    payload = {"elements": [way]}
    # Высоты растут на восток, то есть по рельефу течение должно идти на запад,
    # а порядок OSM и приливный тег дают течение на восток.
    measured = {
        "x0": SITE_XY[0],
        "y0": SITE_XY[1],
        "grid_macro": _SlopeGrid(+0.01),
    }
    out = cli._measure_water(_Resolved(), measured, EPSG, payload=payload, args=None)
    assert "Tidal Conflict River" in (out.get("flow_conflict") or []), (
        f"расхождение приливного OSM и рельефа не записано: {out.get('flow_conflict')}"
    )


def test_flow_rules_three_and_four_from_dem_regression():
    # Требование: при уверенном уклоне рельефа (dem_slope_snr >= 3) совпадение с OSM
    # даёт правило 3 и high, расхождение — правило 4 и low с выбором OSM.
    points = [(-1000.0 + i * 250.0, 200.0) for i in range(9)]
    line = _merged_line(
        "Slope Test River", points, tags={"waterway": "river"},
    )

    downhill = water.measure_feature(
        line, site_xy=SITE_XY, lat=SITE_LAT, lon=SITE_LON, epsg=EPSG,
        grid=_SlopeGrid(-0.01),
    )
    assert downhill is not None
    assert downhill.dem_slope_snr is not None and downhill.dem_slope_snr >= 3.0
    assert downhill.flow_rule == 3
    assert downhill.flow_confidence == "high"
    assert downhill.flow_chosen == "downstream_toward_end"

    uphill = water.measure_feature(
        line, site_xy=SITE_XY, lat=SITE_LAT, lon=SITE_LON, epsg=EPSG,
        grid=_SlopeGrid(+0.01),
    )
    assert uphill is not None
    assert uphill.dem_slope_snr is not None and uphill.dem_slope_snr >= 3.0
    assert uphill.flow_rule == 4
    assert uphill.flow_confidence == "low"
    assert uphill.flow_chosen == "downstream_toward_end"
    assert uphill.flow_agree is False


# ---------------------------------------------------------------------------
# Требования к водным вратам, видимости и изгибу
# ---------------------------------------------------------------------------

def test_outflow_visibility_is_measured_from_site_not_grid_origin(monkeypatch):
    # Требование: видимость ухода воды считается прямой видимостью по рельефу
    # из точки участка (глаз 2 м) к водным вратам; на плоской покрытой сетке она true.
    # Линия начинается внутри круга 8 км и уходит из него, чтобы врата были найдены.
    straight = _merged_line("Straight River", [(-1000.0, 0.0), (9000.0, 0.0)])

    def fake_mouth(grid, exit_pt, flow_pt, site_xy, **kwargs):
        return {
            "mountain": "?",
            "_x": float(site_xy[0] + exit_pt[0]),
            "_y": float(site_xy[1] + exit_pt[1]),
        }

    monkeypatch.setattr(water, "_water_mouth", fake_mouth)
    metric = water.measure_feature(
        straight, site_xy=SITE_XY, lat=SITE_LAT, lon=SITE_LON, epsg=EPSG,
        grid=_FlatNearSiteGrid(),
    )
    assert metric is not None
    assert metric.outflow_visible is True, (
        f"на плоской сетке видимость из участка дала {metric.outflow_visible!r}"
    )


def test_water_mouth_profile_uses_local_flow_direction_at_exit(monkeypatch):
    # Требование: профиль водных врат проводится поперёк течения в точке выхода из
    # круга 8 км, то есть направление профиля должно определяться локальным ходом русла,
    # а не хордой от ближайшей к участку точки до выхода.
    rel_points = [
        (-1000.0, 0.0),
        (0.0, 100.0),
        (7000.0, 0.0),
        (7900.0, -500.0),
        (8050.0, 500.0),      # последний отрезок резко идёт на северо-восток
    ]
    line = _merged_line("Bent Exit River", rel_points)
    captured: dict[str, np.ndarray] = {}

    def fake_mouth(grid, exit_pt, flow_pt, site_xy, **kwargs):
        captured["exit"] = np.array(exit_pt, dtype=float, copy=True)
        captured["flow"] = np.array(flow_pt, dtype=float, copy=True)
        return {
            "mountain": "?",
            "_x": float(site_xy[0] + exit_pt[0]),
            "_y": float(site_xy[1] + exit_pt[1]),
        }

    monkeypatch.setattr(water, "_water_mouth", fake_mouth)
    monkeypatch.setattr(water, "_line_of_sight", lambda *a, **k: True)

    metric = water.measure_feature(
        line, site_xy=SITE_XY, lat=SITE_LAT, lon=SITE_LON, epsg=EPSG,
        grid=_SlopeGrid(0.0),
    )
    assert metric is not None
    used = captured["exit"] - captured["flow"]
    local = np.array([150.0, 1000.0])  # направление последнего отрезка перед выходом
    cos = float(np.dot(used, local) / (np.hypot(*used) * np.hypot(*local)))
    angle = math.degrees(math.acos(max(-1.0, min(1.0, cos))))
    assert angle <= 30.0, (
        f"профиль врат отклонён от локального течения на {angle:.1f}°"
    )


def test_water_mouth_bank_height_is_maximum_on_profile():
    # Требование: высота борта — максимум превышения над водой по всему профилю
    # до конца замера, а не значение в последней точке.
    n, res = 161, 50.0
    data = np.full((n, n), 100.0, dtype="float32")
    center = n // 2
    data[:, center - 1] = 150.0
    data[:, center + 1] = 150.0
    grid, center_xy = _centered_grid(n=n, res=res, values=data)

    mouth = water._water_mouth(
        grid, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center_xy,
    )
    assert mouth is not None
    assert 20.0 < mouth["left_hill_m"] <= 50.0
    assert 20.0 < mouth["right_hill_m"] <= 50.0
    assert mouth["width_m"] <= 200.0


def test_water_mouth_one_capped_side_adds_full_three_km():
    # Требование: если борт не поднялся за 3 км, сторона упёрлась в предел:
    # capped_sides увеличивается, ширина этой стороны равна 3 км, confidence=low.
    n, res = 161, 50.0
    data = np.full((n, n), 100.0, dtype="float32")
    center = n // 2
    data[:, center - 1] = 150.0   # подъём только на одной стороне
    grid, center_xy = _centered_grid(n=n, res=res, values=data)

    mouth = water._water_mouth(
        grid, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center_xy,
    )
    assert mouth is not None
    assert mouth["capped_sides"] == 1
    assert mouth["width_capped"] is True
    assert mouth["width_m"] == pytest.approx(3050.0)
    assert mouth["closure_confidence"] == "low"


def test_flat_valley_closure_confidence_is_low():
    # Требование: при обоих упёршихся бортах closure_index=null/flat_valley,
    # а парная уверенность всё равно публикуется и равна low.
    grid, center_xy = _centered_grid()
    mouth = water._water_mouth(
        grid, np.array([0.0, 0.0]), np.array([0.0, -100.0]), center_xy,
    )
    assert mouth is not None
    assert mouth["closure_index"] is None
    assert mouth["closure_reason"] == "flat_valley"
    assert mouth["closure_confidence"] == "low"


def test_shared_near_osm_node_counts_as_confluence():
    # Требование: общий узел OSM (совпадающие концы линий в пределах 0.5 м)
    # считается слиянием даже без геометрического пересечения отрезков.
    a = _feature(991, "A", [(-500.0, 0.0), (0.0, 0.0)])
    b = _feature(992, "B", [(0.3, 0.3), (500.0, 500.0)])
    result = water.find_confluences(
        [a, b], site_xy=SITE_XY, epsg=EPSG, radius_m=8000.0,
    )
    assert len(result) == 2
    assert all(len(items) == 1 for items in result.values())
    assert all(0.0 <= items[0]["dist_m"] < 1.0 for items in result.values())


def test_bend_radius_is_invariant_under_line_reversal():
    # Требование: радиус кривизны и сторона изгиба не зависят от направления обхода
    # склеенной линии; симметричное окно должно давать тот же результат.
    xs = np.linspace(-400.0, 400.0, 21)
    rel_points = [(float(x), float(100.0 + x * x / 4000.0)) for x in xs]
    forward = _merged_line("Curve River", rel_points, uid="curve-forward")
    backward = _merged_line(
        "Curve River", list(reversed(rel_points)), uid="curve-backward",
    )

    m1 = water.measure_feature(
        forward, site_xy=SITE_XY, lat=SITE_LAT, lon=SITE_LON, epsg=EPSG, grid=None,
    )
    m2 = water.measure_feature(
        backward, site_xy=SITE_XY, lat=SITE_LAT, lon=SITE_LON, epsg=EPSG, grid=None,
    )
    assert m1 is not None and m2 is not None
    assert m1.curvature_radius_m is not None
    assert m2.curvature_radius_m is not None
    assert m1.curvature_radius_m == pytest.approx(m2.curvature_radius_m, rel=0.1)
    assert m1.bend == m2.bend
    assert m1.bend is not None
    assert m1.straight_at_site is False
>>>

<<<FILE bugs.json
{
  "test_anonymous_water_has_no_synthetic_name": "merge_by_name подставляет безымянному куску имя вида '#osm_id', и оно попадает в пользовательское поле name вместо null.",
  "test_water_polygons_from_landuse_reservoir_and_basin_are_parsed": "_kind_of/parse_features не распознают замкнутые полигоны landuse=reservoir и landuse=basin: они получают kind='other' и отбрасываются, хотя обещаны для расчёта доли воды.",
  "test_outflow_visibility_is_measured_from_site_not_grid_origin": "measure_feature передаёт в _line_of_sight начало np.zeros(2) вместо абсолютных координат участка site_xy; сетка DEM работает в абсолютных UTM-координатах, поэтому на корректной сетке видимость получается None.",
  "test_confluence_between_three_and_eight_km_is_kept": "measure_water заранее оставляет для поиска слияний только линии ближе 3 км, хотя find_confluences и пакет рассчитаны на радиус 8 км; слияния на 3–8 км теряются.",
  "test_tags_come_from_geometrically_nearest_piece": "merge_by_name выбирает ближайший кусок по расстоянию до его вершин, а не до ломаной русла, поэтому теги (включая tidal) берутся у неправильного куска.",
  "test_sector_water_names_use_nearest_point_of_line_not_only_vertices": "_measure_water приписывает воду к сектору по ближайшей вершине metric.coords; длинная линия, проходящая в пределах 2 км, но с вершинами дальше 2 км, вообще не попадает в sectors[].water.",
  "test_hidden_share_is_per_connected_line": "merge_by_name считает hidden_share по всем одноимённым кускам до разбиения на связные компоненты, поэтому несвязанные линии получают одну и ту же долю скрытой длины; полностью подземная линия не становится culvert.",
  "test_farther_tidal_tag_does_not_override_untagged_nearest_piece": "_resolve_tidal_by_tags ищет ближайший кусок среди тех, у которых есть тег tidal, и дальний tidal=yes перекрывает отсутствие тега у ближайшего куска, давая true вместо null.",
  "test_tidal_dem_disagreement_is_reported_as_flow_conflict": "_measure_water собирает flow_conflict только для flow_rule==4; при приливной реке (rule 2) расхождение с противоположным уклоном DEM не попадает в предупреждения.",
  "test_water_mouth_profile_uses_local_flow_direction_at_exit": "measure_feature передаёт в _water_mouth как flow_pt ближайшую к участку точку русла, поэтому профиль врат строится поперёк хорды от участка к выходу, а не поперёк локального течения в точке выхода."
}
>>>
