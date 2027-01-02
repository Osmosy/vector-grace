<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 31434, "completion_tokens": 49315, "total_tokens": 80749, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 44981, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0343041, "allowance": 0.02058246, "tokens": {"input": 31434, "output": 49315, "reasoning": 44981, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации и пользовательских полей (без сети)."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import cli, geo, water
from geosite.dem import DemGrid
from geosite.water import Feature, MergedLine


def _site_xy(lat: float, lon: float) -> tuple[int, np.ndarray, Transformer]:
    epsg = geo.utm_epsg(lat, lon)
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xy = np.array(tr.transform(lon, lat), dtype=float)
    return epsg, xy, tr


def _coords_from_utm(site_xy: np.ndarray, xs: np.ndarray, ys: np.ndarray,
                     epsg: int) -> list[tuple[float, float]]:
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lons, lats = inv.transform(site_xy[0] + np.asarray(xs, dtype=float),
                               site_xy[1] + np.asarray(ys, dtype=float))
    return [(float(lon), float(lat)) for lon, lat in zip(lons, lats)]


def _profile_grid(profile, *, n: int = 141, res: float = 50.0):
    xs = (np.arange(n) + 0.5) * res - n * res / 2.0
    z = np.array([profile(float(x)) for x in xs], dtype="float32")
    data = np.tile(z, (n, 1))
    transform = Affine(res, 0, 0, 0, -res, n * res)
    grid = DemGrid(data, transform, "EPSG:32630", res)
    center = n * res / 2.0
    return grid, np.array([center, center], dtype=float)


def _way(osm_id: int, name: str, coords: list[tuple[float, float]],
         tags: dict | None = None) -> dict:
    all_tags = {"waterway": "river", "name": name}
    if tags:
        all_tags.update(tags)
    return {
        "type": "way",
        "id": osm_id,
        "tags": all_tags,
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
    }


def _grid_around_site(site_xy: np.ndarray, epsg: int, *, n: int = 201,
                      res: float = 50.0, z_of_col=None) -> DemGrid:
    origin_x = site_xy[0] - n * res / 2.0
    origin_y = site_xy[1] + n * res / 2.0
    if z_of_col is None:
        data = np.full((n, n), 100.0, dtype="float32")
    else:
        xs_abs = origin_x + (np.arange(n) + 0.5) * res
        cols = np.array([z_of_col(float(x - site_xy[0])) for x in xs_abs], dtype="float32")
        data = np.tile(cols, (n, 1))
    transform = Affine(res, 0, origin_x, 0, -res, origin_y)
    return DemGrid(data, transform, f"EPSG:{epsg}", res)


def test_water_mouth_uses_max_hill_and_documented_formula():
    # Требование: высота борта — максимум превышения по всему профилю до 3 км,
    # enclosure = mean(hills)/(width/2), closure = enclosure/(1+enclosure),
    # при найденных бортах width_capped=false, enclosure >= 0.2 даёт confidence high.
    def profile(x: float) -> float:
        if x <= -150:
            return 140.0
        if x <= -100:
            return 126.0
        if x <= -50:
            return 110.0
        if x < 50:
            return 100.0
        if x < 100:
            return 105.0
        if x < 150:
            return 110.0
        return 125.0

    grid, site_xy = _profile_grid(profile)
    mouth = water._water_mouth(
        grid,
        exit_pt=np.array([0.0, 0.0]),
        flow_pt=np.array([0.0, -100.0]),   # течение на север, профиль запад-восток
        site_xy=site_xy,
    )

    assert mouth is not None
    assert mouth["width_capped"] is False
    assert mouth["capped_sides"] == 0
    assert mouth["left_hill_m"] == pytest.approx(40.0)
    assert mouth["right_hill_m"] == pytest.approx(25.0)
    assert mouth["width_m"] == pytest.approx(250.0)
    assert mouth["enclosure"] == pytest.approx(0.26, abs=1e-3)
    assert mouth["closure_index"] == pytest.approx(0.206, abs=2e-3)
    assert mouth["closure_confidence"] == "high"


def test_water_mouth_small_enclosure_without_cap_is_low_confidence():
    # Требование: при enclosure < 0.05 уверенность принудительно low даже без упора в предел;
    # это число остаётся ради сравнения, но выводам по нему верить нельзя.
    def profile(x: float) -> float:
        return 121.0 if abs(x) >= 2500.0 - 1e-6 else 100.0

    grid, site_xy = _profile_grid(profile, n=161)
    mouth = water._water_mouth(
        grid,
        exit_pt=np.array([0.0, 0.0]),
        flow_pt=np.array([0.0, -100.0]),
        site_xy=site_xy,
    )

    assert mouth is not None
    assert mouth["width_capped"] is False
    assert mouth["capped_sides"] == 0
    assert mouth["closure_index"] is not None
    assert mouth["enclosure"] < 0.05
    assert mouth["closure_confidence"] == "low"


def test_outflow_visibility_starts_from_site_coordinates():
    # Требование: видимость ухода воды — прямая видимость по рельефу из точки участка
    # с глазом 2 м; на ровной местности выход воды должен быть виден (True).
    lat, lon = 51.5, -0.1
    epsg, site_xy, _ = _site_xy(lat, lon)
    grid = _grid_around_site(site_xy, epsg, n=481, res=50.0)

    xs = np.arange(-9000.0, 9001.0, 250.0)
    coords = _coords_from_utm(site_xy, xs, np.zeros_like(xs), epsg)
    line = MergedLine(
        key="osm-test-river",
        name="Test River",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
    )

    metric = water.measure_feature(
        line,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )

    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


def test_water_geometry_ids_match_pack(monkeypatch):
    # Требование: геометрия water.geojson хранится под тем же id, что объект в пакете;
    # конкретный id должен соответствовать именно этому водотоку.
    lat, lon = 51.5, -0.1
    epsg, site_xy, _ = _site_xy(lat, lon)

    far_lat = 51.5050
    near_lat = 51.5005
    far = {
        "type": "way", "id": 1,
        "tags": {"waterway": "river", "name": "Far"},
        "geometry": [{"lon": -0.101, "lat": far_lat}, {"lon": -0.099, "lat": far_lat}],
    }
    near = {
        "type": "way", "id": 2,
        "tags": {"waterway": "river", "name": "Near"},
        "geometry": [{"lon": -0.101, "lat": near_lat}, {"lon": -0.099, "lat": near_lat}],
    }
    payload = {"elements": [far, near]}

    monkeypatch.setattr(water, "fetch_raw", lambda *a, **k: payload)

    r = SimpleNamespace(lat=lat, lon=lon)
    measured = {"x0": float(site_xy[0]), "y0": float(site_xy[1]), "grid_macro": None}
    result = cli._measure_water(r, measured, epsg)

    near_obj = next(obj for obj in result["water"] if obj.name == "Near")
    coords = result["water_geometry"][near_obj.id]
    mean_lat = float(np.mean([pt[1] for pt in coords]))

    assert len(coords) >= 2
    assert mean_lat == pytest.approx(near_lat, abs=1e-4)


def test_cli_terrain_handles_dict_dragon_vein(monkeypatch):
    # Требование: команда `geosite terrain` печатает длину, перепад, изгибы и сёдла жилы;
    # замер рельефа представляет dragon_vein словарём с этими ключами.
    r = SimpleNamespace(place="x", input="x", display_name="X")
    measured = {
        "elev_m": 10.0,
        "point": {"slope_deg": 1.0, "aspect_deg": 90.0, "shape": "склон", "elev_m": 10.0},
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0}},
        "dragon_vein": {"length_km": 2.0, "drop_m": 30.0, "bends": 1, "saddles": 0},
        "sectors": [{"mountain": "子", "rings": [{}, {}, {"max_rel_elev_m": 10.0,
                                                           "horizon_deg": 1.0}]}],
    }

    monkeypatch.setattr(cli, "_resolve", lambda _text: r)
    monkeypatch.setattr(cli, "_measure", lambda _args, _r: measured)

    assert cli.cmd_terrain(SimpleNamespace(place="x")) == 0


def test_tidal_tag_uses_normalized_river_name():
    # Требование: приливность берётся по тегу OSM ближайшего куска той же реки;
    # «River Loddon» и «The Loddon» после нормализации — один водоток.
    lat, lon = 51.5, -0.1
    epsg, site_xy, _ = _site_xy(lat, lon)

    long_untagged = _way(
        11, "River Loddon",
        [(-0.1030, 51.5), (-0.1020, 51.5), (-0.1010, 51.5)],
        tags={},
    )
    near_tagged = _way(
        12, "The Loddon",
        [(-0.10099, 51.5), (-0.1000, 51.5)],
        tags={"tidal": "yes"},
    )
    payload = {"elements": [long_untagged, near_tagged]}

    metrics = water.measure_water(
        lat, lon,
        epsg=epsg,
        grid=None,
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
    )

    assert len(metrics) == 1
    assert metrics[0].name == "River Loddon"
    assert metrics[0].tidal is True


def test_flow_agree_stays_per_watercourse():
    # Требование: flow_agree у водотока показывает согласие OSM и рельефа именно для него;
    # глобальная доля согласных кусков хранится отдельно в flow_ways_share.
    lat, lon = 51.5, -0.1
    epsg, site_xy, _ = _site_xy(lat, lon)
    grid = _grid_around_site(
        site_xy, epsg, n=201, res=50.0,
        z_of_col=lambda dx: 100.0 - 0.01 * dx,   # восточнее ниже на 10 м/км
    )

    xs_east = np.arange(-2000.0, 2001.0, 100.0)
    y_up = np.full_like(xs_east, 500.0)
    y_down = np.full_like(xs_east, -500.0)

    agree_coords = _coords_from_utm(site_xy, xs_east, y_up, epsg)
    opposite_xs = xs_east[::-1]
    opposite_coords = _coords_from_utm(site_xy, opposite_xs, y_down, epsg)

    payload = {
        "elements": [
            _way(21, "Agree River", agree_coords),
            _way(22, "Opposite River", opposite_coords),
        ]
    }

    metrics = water.measure_water(
        lat, lon,
        epsg=epsg,
        grid=grid,
        site_xy=site_xy,
        payload=payload,
        allow_network=False,
    )
    agree = next(m for m in metrics if m.name == "Agree River")

    assert agree.flow_rule == 3
    assert agree.flow_ways_share == pytest.approx(0.5)
    assert agree.flow_agree is True


def test_anonymous_watercourse_has_no_name():
    # Требование: у анонимного водотока имя остаётся None; идентификатор OSM не
    # должен выдаваться пользователю за имя реки.
    feature = Feature(
        osm_id=7,
        osm_type="way",
        name=None,
        kind="river",
        tags={},
        coords=[(-0.1, 51.5), (-0.099, 51.5)],
        closed=False,
    )

    merged = water.merge_by_name([feature])

    assert len(merged) == 1
    assert merged[0].name is None


def test_tidal_water_uses_rule_two_and_medium_confidence(monkeypatch):
    # Требование: для приливной реки направление решает OSM (правило 2),
    # уверенность medium, выбранное направление — по порядку линии OSM.
    lat, lon = 51.5, -0.1
    epsg, site_xy, _ = _site_xy(lat, lon)
    xs = np.arange(-500.0, 501.0, 250.0)
    coords = _coords_from_utm(site_xy, xs, np.zeros_like(xs), epsg)
    line = MergedLine(
        key="osm-tidal-river",
        name="Tidal River",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
    )

    monkeypatch.setattr(
        water.tides, "status",
        lambda tags, name, n_lon, n_lat: {"tidal": True, "tidal_source": "osm_tag"},
    )

    metric = water.measure_feature(
        line,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )

    assert metric is not None
    assert metric.tidal is True
    assert metric.flow_rule == 2
    assert metric.flow_confidence == "medium"
    assert metric.flow_chosen == "downstream_toward_end"


def test_model_facing_is_opposite_main_meso_mountain():
    # Требование: без заданного фасада ось берётся по модели — спина к главной
    # возвышенности мезо-охвата (кольцо 2–8 км), фасад в противоположную сторону.
    sectors = [
        {"mountain": "子", "rings": [{}, {}, {"max_rel_elev_m": 123.0}]},
        {"mountain": "午", "rings": [{}, {}, {"max_rel_elev_m": 50.0}]},
    ]

    facing, why = cli._model_facing({"sectors": sectors})

    assert facing == pytest.approx(180.0)
    assert "子" in why
    assert "123" in why
<<<FILE bugs.json
{
  "test_outflow_visibility_starts_from_site_coordinates": "measure_feature начинает линию видимости из (0,0) в абсолютных координатах сетки вместо site_xy; на ровном рельефе outflow_visible получается None вместо True.",
  "test_water_geometry_ids_match_pack": "CLI сопоставляет отсортированный по расстоянию список метрик с неотсортированными merged-линиями через zip, поэтому water_geometry привязывается к чужим id.",
  "test_cli_terrain_handles_dict_dragon_vein": "cmd_terrain обращается к dragon_vein.length_km/drop_m/bends/saddles как к атрибутам, хотя замер возвращает словарь; команда geosite terrain падает.",
  "test_tidal_tag_uses_normalized_river_name": "_resolve_tidal_by_tags сравнивает имена точно, поэтому тег tidal на куске-синониме «The Loddon» не переносится на склеенную реку «River Loddon».",
  "test_flow_agree_stays_per_watercourse": "measure_water перезаписывает flow_agree каждого водотока глобальным значением flow_share >= 0.6; водоток, согласный с рельефом, получает false при общей доле 0.5.",
  "test_anonymous_watercourse_has_no_name": "merge_by_name подставляет анонимному водотоку фиктивное имя #osm_id вместо None."
}
>>>
