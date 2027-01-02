<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 75991, "completion_tokens": 83230, "total_tokens": 159221, "prompt_tokens_details": {"cached_tokens": 2816}, "completion_tokens_details": {"reasoning_tokens": 78876}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0609227, "allowance": 0.03655362, "tokens": {"input": 73175, "output": 83230, "reasoning": 78876, "cache_read": 2816, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверки обещаний модулей геоданных, не повторяющие штатные тесты."""

from __future__ import annotations

import json
import math
import urllib.error
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import cli, water
from geosite.dem import DemGrid


def _transformer_xy(lat: float, lon: float, epsg: int) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y])


def _inverse(lat: float, lon: float, epsg: int) -> Transformer:
    return Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)


def _way_payload(name: str, points_latlon: list[tuple[float, float]], osm_id: int = 1) -> dict:
    return {
        "type": "way",
        "id": osm_id,
        "tags": {"name": name, "waterway": "river"},
        "geometry": [{"lat": la, "lon": lo} for la, lo in points_latlon],
    }


def test_outflow_visible_starts_from_site_not_origin():
    # Требование: видимость ухода воды — прямая видимость по рельефу из точки участка
    # с глазом 2 м; отсчёт не должен начинаться в начале координат UTM.
    lat, lon, epsg = 51.5, -0.1, 32630
    site = _transformer_xy(lat, lon, epsg)
    x0, y0 = float(site[0]), float(site[1])
    inv = _inverse(lat, lon, epsg)

    res, n = 200.0, 121
    x_min, y_max = x0 - 12000.0, y0 + 12000.0
    grid = DemGrid(
        np.zeros((n, n), dtype="float32"),
        Affine(res, 0, x_min, 0, -res, y_max),
        f"EPSG:{epsg}",
        res,
    )

    left = inv.transform(x0 - 1500.0, y0)
    right = inv.transform(x0 + 9000.0, y0)
    line = water.MergedLine(
        "osm-visible-river", "VisibleTest", "river", [left, right], 1, False, None,
        uid="osm-visible-river#0", tags={"waterway": "river"},
    )
    metric = water.measure_feature(line, site_xy=site, lat=lat, lon=lon,
                                   epsg=epsg, grid=grid)
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


def test_tidal_resolved_from_wide_uses_osm_rule():
    # Требование: приливная река — направление решает OSM, уверенность medium,
    # в пакете должно стоять правило 2, а не «рельеф молчит».
    lat, lon, epsg = 51.5138, -0.0984, 32630
    site_xy = _transformer_xy(lat, lon, epsg)
    limit = (51.431, -0.308)
    site = (lat, lon)
    between = [
        (limit[0] + (site[0] - limit[0]) * k / 6,
         limit[1] + (site[1] - limit[1]) * k / 6)
        for k in range(1, 6)
    ]
    narrow = {"elements": [_way_payload("River Thames", between[3:] + [site])]}
    wide = {"elements": [_way_payload("River Thames", [limit] + between + [site])]}

    metrics = water.measure_water(
        lat, lon, epsg=epsg, grid=None, site_xy=site_xy, radius_m=8000,
        payload=narrow, wide_payload=wide, allow_network=False,
    )
    thames = [m for m in metrics if m.name == "River Thames"]
    assert thames, "River Thames не найден"
    assert thames[0].tidal is True
    assert thames[0].flow_rule == 2
    assert thames[0].flow_confidence == "medium"


def test_overpass_empty_answer_requires_all_mirrors(monkeypatch):
    # Требование: пустой ответ Overpass принимается только тогда, когда его дали
    # все зеркала; ошибка полного зеркала не должна превращать пустой ответ частичного
    # зеркала в результат.
    class Resp:
        def __init__(self, payload):
            self.payload = payload

        def read(self):
            return json.dumps(self.payload).encode("utf-8")

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_urlopen(req, timeout=None):
        if "full" in req.full_url:
            raise urllib.error.URLError("полное зеркало недоступно")
        return Resp({"elements": []})

    monkeypatch.setattr(water, "MIRRORS", ["https://full.example/api", "https://partial.example/api"])
    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_: None)

    with pytest.raises(RuntimeError):
        water._ask("dummy", retries=1, timeout=1)


def test_osm_query_requests_way_reservoirs_and_basins():
    # Требование: доля воды берётся по замкнутым полигонам water=*, natural=water,
    # landuse=reservoir и landuse=basin; запрос OSM обязан выбирать и way-полигоны.
    q = water._query(51.5, -0.1, 8000)
    assert 'way(around:8000,51.5,-0.1)["landuse"~"^(reservoir|basin)$"];' in q


def test_open_water_way_is_not_polygon():
    # Требование: площадью считается только замкнутый контур; незамкнутая линия
    # natural=water или landuse=reservoir не должна становиться полигоном.
    assert water._geom_of({"natural": "water"}, False) == "line"
    assert water._geom_of({"landuse": "reservoir"}, False) == "line"


def test_length_in_two_km_circle_is_exact_length():
    # Требование: length_2km_m — длина русла внутри круга 2 км, а не число отрезков,
    # чья середина попала в круг.
    lat, lon, epsg = 51.5, -0.1, 32630
    site = _transformer_xy(lat, lon, epsg)
    x0, y0 = float(site[0]), float(site[1])
    inv = _inverse(lat, lon, epsg)

    a = inv.transform(x0 + 1400.0, y0)
    b = inv.transform(x0 + 3000.0, y0)
    length = water._coverage_m([a, b], site, epsg, 2000.0)
    assert length == pytest.approx(600.0, abs=2.0)


def test_no_water_in_two_km_clears_in_out_mountains():
    # Требование: если length_2km_m = 0, внутри круга 2 км русла нет вовсе и
    # in_mountain / out_mountain не пишутся, независимо от направлений концов.
    lat, lon, epsg = 51.5, -0.1, 32630
    site = _transformer_xy(lat, lon, epsg)
    x0, y0 = float(site[0]), float(site[1])
    inv = _inverse(lat, lon, epsg)

    coords = [
        inv.transform(x0 + 3000.0, y0),
        inv.transform(x0, y0 + 3000.0),
    ]
    line = water.MergedLine(
        "osm-outside-river", "OutsideTest", "river", coords, 1, False, None,
        uid="osm-outside-river#0", tags={"waterway": "river"},
    )
    metric = water.measure_feature(line, site_xy=site, lat=lat, lon=lon,
                                   epsg=epsg, grid=None)
    assert metric is not None
    assert metric.length_2km_m == 0.0
    assert metric.in_mountain is None
    assert metric.out_mountain is None


def test_merge_tags_come_from_geometrically_nearest_piece():
    # Требование: теги склейки берутся у куска, ближайшего к участку по геометрии;
    # длинный кусок, проходящий через участок без промежуточной вершины, ближе
    # короткого куска в 100 м, даже если его вершины дальше.
    lat, lon, epsg = 51.5, -0.1, 32630
    site = _transformer_xy(lat, lon, epsg)
    x0, y0 = float(site[0]), float(site[1])
    inv = _inverse(lat, lon, epsg)

    a_coords = [
        inv.transform(x0 - 1400.0, y0),
        inv.transform(x0 + 1400.0, y0),
    ]
    b_coords = [
        inv.transform(x0 - 100.0, y0 + 100.0),
        inv.transform(x0 + 100.0, y0 + 100.0),
    ]
    a = water.Feature(1, "way", "Test River", "river",
                      {"waterway": "river"}, a_coords, False)
    b = water.Feature(2, "way", "Test River", "river",
                      {"waterway": "river", "tidal": "yes"}, b_coords, False)

    merged = water.merge_by_name([a, b], near=(lat, lon))
    assert len(merged) == 2
    through_site = max(
        merged,
        key=lambda m: max(c[0] for c in m.coords) - min(c[0] for c in m.coords),
    )
    assert through_site.tags.get("tidal") is None


def test_cli_online_allows_wide_tidal_fetch(monkeypatch):
    # Требование: при разрешённой сети приливность по таблице должна определяться
    # широкой 30-км выгрузкой; после загрузки узкого ответа CLI не должен отключать сеть.
    class R:
        lat = 51.5138
        lon = -0.0984
        precision = "district"

    r = R()
    epsg = 32630
    site_xy = _transformer_xy(r.lat, r.lon, epsg)
    limit = (51.431, -0.308)
    site = (r.lat, r.lon)
    between = [
        (limit[0] + (site[0] - limit[0]) * k / 6,
         limit[1] + (site[1] - limit[1]) * k / 6)
        for k in range(1, 6)
    ]
    narrow = {"elements": [_way_payload("River Thames", between[3:] + [site])]}
    wide = {"elements": [_way_payload("River Thames", [limit] + between + [site])]}

    calls: list[tuple[int, bool]] = []

    def fake_fetch(lat, lon_, radius_m=8000, *, allow_network=True, retries=3):
        calls.append((radius_m, allow_network))
        if radius_m >= 30000:
            if not allow_network:
                raise FileNotFoundError("широкая выгрузка запрещена")
            return wide
        return narrow

    monkeypatch.setattr(cli.water, "fetch_raw", fake_fetch)
    monkeypatch.setattr(cli.hydro, "site_reach", lambda *a, **k: None)
    monkeypatch.setattr(cli.hydro, "assign", lambda metrics, reach: [])
    monkeypatch.setattr(cli.landcover, "measure", lambda *a, **k: None)

    def fake_share(features, **kwargs):
        return {"area_km2": 0.0, "ring_km2": 1.0, "by_mountain": {}, "linear_km": {}}

    monkeypatch.setattr(cli.water_pack, "sector_water_share", fake_share)

    measured = {
        "x0": float(site_xy[0]),
        "y0": float(site_xy[1]),
        "grid_macro": None,
    }
    args = SimpleNamespace(osm_file_wide=None, offline=False, worldcover_file=None)
    out = cli._measure_water(r, measured, epsg, payload=None, args=args)

    assert any(radius >= 30000 and allow for radius, allow in calls), calls
    thames = [o for o in out.get("water", []) if o.name == "River Thames"]
    assert thames and thames[0].tidal is True


def test_mouth_profile_uses_local_flow_direction():
    # Требование: профиль водных врат проводится поперёк течения в точке выхода воды.
    # На повороте русла хорда от ближайшей к участку точки до выхода — не касательная.
    lat, lon, epsg = 51.5, -0.1, 32630
    site = _transformer_xy(lat, lon, epsg)
    x0, y0 = float(site[0]), float(site[1])
    inv = _inverse(lat, lon, epsg)

    res, n = 100.0, 241
    x_min, y_max = x0 - 12000.0, y0 + 12000.0
    xs = x_min + (np.arange(n) + 0.5) * res
    exit_x = x0 + 7999.0
    slope = math.tan(math.radians(30.0))
    zx = 100.0 + np.abs(xs - exit_x) * slope
    data = np.tile(zx.astype("float32"), (n, 1))
    grid = DemGrid(data, Affine(res, 0, x_min, 0, -res, y_max), f"EPSG:{epsg}", res)

    # Русло идёт почти на восток, затем в точке выхода (7999, ~126) поворачивает на север.
    local = [(0.0, 0.0), (4000.0, -50.0), (7999.0, -50.0), (7999.0, 500.0)]
    coords = [inv.transform(x0 + dx, y0 + dy) for dx, dy in local]
    line = water.MergedLine(
        "osm-bend-river", "BendTest", "river", coords, 1, False, None,
        uid="osm-bend-river#0", tags={"waterway": "river"},
    )
    metric = water.measure_feature(line, site_xy=site, lat=lat, lon=lon,
                                   epsg=epsg, grid=grid)
    assert metric is not None
    assert metric.water_mouth is not None
    closure = metric.water_mouth["closure_index"]
    assert closure is not None
    assert closure > 0.5
>>>
<<<FILE bugs.json
{
  "test_outflow_visible_starts_from_site_not_origin": "В measure_feature видимость ухода воды считается от локального (0,0), а не от site_xy; _line_of_sight читает DEM вне сетки и возвращает None вместо видимости из точки участка.",
  "test_tidal_resolved_from_wide_uses_osm_rule": "После определения приливности по широкой выгрузке tidal/flow_* не пересчитываются: приливная река остаётся с flow_rule 5, а не с правилом 2 OSM.",
  "test_overpass_empty_answer_requires_all_mirrors": "_ask принимает пустой ответ хотя бы от одного зеркала, даже если остальные упали; по обещанию пустой ответ допустим только если его дали все зеркала.",
  "test_osm_query_requests_way_reservoirs_and_basins": "Запрос Overpass не выбирает way с landuse=reservoir|basin, поэтому такие полигоны OSM не попадают в долю воды; запрос есть только для relation.",
  "test_open_water_way_is_not_polygon": "_geom_of классифицирует незамкнутые natural=water и landuse=reservoir как площадь, хотя площадью должен быть только замкнутый контур.",
  "test_length_in_two_km_circle_is_exact_length": "_coverage_m оценивает длину русла по попаданию середины отрезка в круг, а не по фактической длине внутри круга: отрезок 1400–3000 м даёт 0 вместо 600 м.",
  "test_no_water_in_two_km_clears_in_out_mountains": "При length_2km_m=0 очистка in_mountain/out_mountain выполняется только при совпадении гор; если концы вне круга смотрят в разные горы, невычисленные горы остаются в полях вопреки требованию «вне круга — не пишутся».",
  "test_merge_tags_come_from_geometrically_nearest_piece": "merge_by_name выбирает кусок для тегов по ближайшей вершине, а не по расстоянию до геометрии, и раздаёт эти теги всем компонентам имени: линия, проходящая через участок, получает tidal от соседней короткой ветви.",
  "test_cli_online_allows_wide_tidal_fetch": "cli._measure_water после загрузки узкого ответа всегда передаёт allow_network=False в measure_water, поэтому онлайн никогда не загружает широкую 30-км выгрузку для приливности по таблице.",
  "test_mouth_profile_uses_local_flow_direction": "_water_mouth считает «поперёк течения» по хорде от ближайшей к участку точки до выхода из круга, а не по локальной касательной русла в точке выхода: на повороте профиль и closure_index измеряются не поперёк течения."
}
>>>
