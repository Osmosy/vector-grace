<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 44498, "completion_tokens": 59118, "total_tokens": 103616, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 54815, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0421455, "allowance": 0.0252873, "tokens": {"input": 44498, "output": 59118, "reasoning": 54815, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

import urllib.error
from types import SimpleNamespace

import numpy as np
import pytest
from pyproj import Transformer

from geosite import cli, water

LAT, LON, EPSG = 51.5138, -0.0984, 32630


def _site_xy(lat: float, lon: float, epsg: int) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y], dtype=float)


def _rel_to_lonlat(rel: np.ndarray, site: np.ndarray, epsg: int) -> list[tuple[float, float]]:
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    arr = np.asarray(rel, dtype=float)
    lons, lats = inv.transform(arr[:, 0] + site[0], arr[:, 1] + site[1])
    return [(float(lo), float(la)) for lo, la in zip(lons, lats)]


def _way_element(osm_id: int, name: str, rel: np.ndarray,
                 site: np.ndarray, epsg: int) -> dict:
    coords = _rel_to_lonlat(rel, site, epsg)
    return {
        "type": "way",
        "id": osm_id,
        "tags": {"waterway": "river", "name": name},
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in coords],
    }


def _grid_with_banks_along_x(site: np.ndarray, epsg: int,
                             slope_deg: float = 30.0,
                             n: int = 241, res: float = 100.0):
    from affine import Affine
    from geosite.dem import DemGrid

    half = n * res / 2.0
    x0 = site[0] - half
    y0 = site[1] + half
    x_abs = x0 + (np.arange(n) + 0.5) * res
    col_z = 100.0 + np.abs(x_abs - site[0]) * np.tan(np.radians(slope_deg))
    data = np.tile(col_z.astype("float32"), (n, 1))
    return DemGrid(data, Affine(res, 0, x0, 0, -res, y0), f"EPSG:{epsg}", res)


def test_cli_osm_file_payload_avoids_network_fetch(monkeypatch):
    # Требование: готовый ответ Overpass (--osm-file / payload) используется как вход
    # без повторного обращения к сети или кешу water.fetch_raw.
    r = SimpleNamespace(lat=LAT, lon=LON, precision="district")
    site = _site_xy(LAT, LON, EPSG)
    measured = {"x0": site[0], "y0": site[1], "grid_macro": None}

    def forbidden_fetch(*args, **kwargs):
        raise AssertionError("water.fetch_raw не должен вызываться, когда payload уже передан")

    monkeypatch.setattr(water, "fetch_raw", forbidden_fetch)
    cli._measure_water(r, measured, EPSG, payload={"elements": []})


def test_ask_does_not_accept_empty_from_partial_mirrors(monkeypatch):
    # Требование: пустой ответ Overpass принимается только после того, как его подтвердили
    # все зеркала; если часть зеркал недоступна, нельзя выдавать пустоту за отсутствие воды.
    class _Resp:
        def __init__(self, body: bytes):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return self.body

    def fake_urlopen(req, timeout=None):
        url = getattr(req, "full_url", str(req))
        if "overpass.osm.ch" in url:
            return _Resp(b'{"elements": []}')
        raise urllib.error.URLError("full-planet mirror is down")

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_: None)

    with pytest.raises(RuntimeError):
        water._ask("test", retries=1, timeout=1)


def test_landuse_reservoir_and_basin_polygons_are_water():
    # Требование: доля воды считается по замкнутым полигонам water=*, natural=water,
    # landuse=reservoir и landuse=basin; такие объекты должны попадать в выборку и разбираться.
    ring = [
        {"lon": -0.1000, "lat": 51.5000},
        {"lon": -0.0990, "lat": 51.5000},
        {"lon": -0.0990, "lat": 51.5010},
        {"lon": -0.1000, "lat": 51.5010},
        {"lon": -0.1000, "lat": 51.5000},
    ]
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"landuse": "reservoir"}, "geometry": ring},
        {"type": "way", "id": 2, "tags": {"landuse": "basin"}, "geometry": ring},
    ]}

    features = water.parse_features(payload)
    assert len(features) == 2
    assert all(f.closed for f in features)

    query = water._query(LAT, LON, 8000)
    assert "landuse" in query and "reservoir" in query and "basin" in query


def test_clip_near_keeps_chord_crossing_circle():
    # Требование: окно clip_near сохраняет части ломаной внутри круга, даже если оба конца
    # одного отрезка лежат снаружи, а сам отрезок пересекает круг.
    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]])
    pieces = water.clip_near(pts, 1000.0)

    assert pieces, "отрезок, пересекающий круг, потерян"
    assert len(pieces) == 1
    xs = sorted([float(pieces[0][0, 0]), float(pieces[0][-1, 0])])
    assert xs[0] == pytest.approx(-1000.0, abs=1.0)
    assert xs[1] == pytest.approx(1000.0, abs=1.0)


def test_clip_near_boundary_point_lies_on_circle():
    # Требование: граница обрезанной ломаной должна быть настоящей точкой пересечения
    # с кругом радиуса limit_m, а не результатом линейной интерполяции расстояния.
    pts = np.array([[-2000.0, 500.0], [0.0, 500.0]])
    pieces = water.clip_near(pts, 1000.0)

    assert len(pieces) == 1
    boundary = pieces[0][0]
    radius = float(np.hypot(boundary[0], boundary[1]))
    assert radius == pytest.approx(1000.0, abs=1.0)


def test_crossings_2km_counts_chord_with_outside_endpoints():
    # Требование: вход и выход воды из круга 2 км должны находиться для любого пересечения
    # ломаной с окружностью, в том числе когда оба конца одного отрезка лежат снаружи.
    site = _site_xy(LAT, LON, EPSG)
    coords = _rel_to_lonlat(np.array([[-3000.0, 0.0], [3000.0, 0.0]]), site, EPSG)
    line = water.MergedLine(
        "osm-test-river", "Test", "river", coords, 1, False, 0.0, "u"
    )
    metric = water.measure_feature(
        line, site_xy=site, lat=LAT, lon=LON, epsg=EPSG,
        grid=None, in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    assert metric is not None
    assert metric.crossings_2km == 2


def test_water_mouth_profile_is_perpendicular_to_local_flow_at_exit():
    # Требование: профиль водных врат проводится поперёк течения в точке выхода воды из
    # круга 8 км, а не поперёк хорды от ближайшей к участку точки русла до выхода.
    site = _site_xy(LAT, LON, EPSG)
    rel = np.array([
        [100.0, 0.0],
        [1000.0, 0.0],
        [2500.0, 1500.0],
        [-1000.0, 4000.0],
        [-300.0, 7990.0],
        [300.0, 7996.0],   # последний отрезок почти горизонтальный, выходит из круга 8 км
    ])
    coords = _rel_to_lonlat(rel, site, EPSG)
    line = water.MergedLine(
        "osm-curved-river", "Curved", "river", coords, 1, False, 0.0, "u"
    )
    grid = _grid_with_banks_along_x(site, EPSG)

    metric = water.measure_feature(
        line, site_xy=site, lat=LAT, lon=LON, epsg=EPSG, grid=grid
    )

    assert metric is not None
    mouth = metric.water_mouth
    assert mouth is not None
    assert mouth.get("closure_reason") == "flat_valley"


def test_find_confluences_keeps_short_clipped_piece():
    # Требование: слияния ищутся по всем частям русла внутри окна; короткий кусок,
    # попавший в окно, нельзя отбрасывать только потому, что другой кусок длиннее.
    site = _site_xy(LAT, LON, EPSG)

    a_rel = np.array([
        [-3000.0, 0.0],
        [-2500.0, 0.0],
        [-6000.0, 3000.0],
        [-4500.0, 3000.0],
        [-4000.0, 3200.0],
        [-3000.0, 3000.0],
        [-2500.0, 3100.0],
        [-2000.0, 3000.0],
        [-1500.0, 3100.0],
        [-1000.0, 2900.0],
        [-500.0, 3000.0],
        [0.0, 3100.0],
        [500.0, 3000.0],
        [1000.0, 3100.0],
        [1500.0, 3000.0],
        [2000.0, 3100.0],
        [2500.0, 3000.0],
        [3000.0, 3000.0],
    ])
    b_rel = np.array([[-2750.0, -200.0], [-2750.0, 200.0]])

    a = water.Feature(
        1, "way", "A", "river", {},
        _rel_to_lonlat(a_rel, site, EPSG), False
    )
    b = water.Feature(
        2, "way", "B", "river", {},
        _rel_to_lonlat(b_rel, site, EPSG), False
    )
    a.key = "osm-A-river-1"
    b.key = "osm-B-river-2"

    result = water.find_confluences(
        [a, b], site_xy=site, epsg=EPSG, radius_m=8000.0, clip_m=5000.0
    )

    assert result.get(a.key), "слияние на коротком куске внутри окна потеряно"
    assert any(item["with"] == b.key for item in result[a.key])


def test_measure_water_finds_confluence_at_four_km():
    # Требование: воды и их слияния измеряются в радиусе 8 км; слияние на 4 км от участка
    # должно попадать в запись реки, а не отбрасываться произвольным порогом 3 км.
    site = _site_xy(LAT, LON, EPSG)
    main_rel = np.array([[-1000.0, 4000.0], [1000.0, 4000.0]])
    trib_rel = np.array([[0.0, 3200.0], [0.0, 4800.0]])

    payload = {"elements": [
        _way_element(101, "Main", main_rel, site, EPSG),
        _way_element(102, "Trib", trib_rel, site, EPSG),
    ]}
    metrics = water.measure_water(
        LAT, LON, epsg=EPSG, grid=None, site_xy=site, radius_m=8000,
        allow_network=False, payload=payload,
    )

    main = next(m for m in metrics if m.name == "Main")
    assert main.nearest_m == pytest.approx(4000.0, abs=30.0)
    assert main.confluences, "слияние в 4 км от участка не найдено"


def test_one_entry_keeps_different_kinds_with_same_name():
    # Требование: при сведении воды в одну запись группировка идёт по нормализованному
    # имени и типу; разные типы воды с одинаковым именем не должны схлопываться.
    river = SimpleNamespace(
        id="river-1", name="Spring", kind="river", nearest_m=100.0,
        hidden_share=0.0, visible=True, pieces=1,
    )
    lake = SimpleNamespace(
        id="lake-2", name="Spring", kind="lake", nearest_m=200.0,
        hidden_share=0.0, visible=True, pieces=1,
    )

    out = water._one_entry_per_name([river, lake])
    assert len(out) == 2
    assert {item.kind for item in out} == {"river", "lake"}


def test_one_entry_sets_culvert_when_combined_hidden_share_reaches_threshold():
    # Требование: скрытая вода с hidden_share >= 0.8 должна иметь kind: culvert и
    # visible: false; это свойство всей сведённой записи водотока, а не только ближайшего куска.
    near = SimpleNamespace(
        id="near-1", name="Fleet", kind="river", nearest_m=100.0,
        hidden_share=0.1, visible=True, pieces=1,
    )
    buried = SimpleNamespace(
        id="far-2", name="Fleet", kind="culvert", nearest_m=500.0,
        hidden_share=0.93, visible=False, pieces=1,
    )

    out = water._one_entry_per_name([near, buried])
    assert len(out) == 1
    record = out[0]
    assert record.hidden_share >= 0.8
    assert record.visible is False
    assert record.kind == "culvert"
>>>

<<<FILE bugs.json
{
  "test_cli_osm_file_payload_avoids_network_fetch": "cli._measure_water принимает payload, но не передаёт его в water.measure_water; тот снова вызывает water.fetch_raw, поэтому --osm-file не исключает сеть/кеш.",
  "test_ask_does_not_accept_empty_from_partial_mirrors": "water._ask возвращает пустой ответ, даже если пустоту дало только одно частичное зеркало, а остальные были недоступны; это противоречит правилу принимать пустоту только после подтверждения всеми зеркалами.",
  "test_landuse_reservoir_and_basin_polygons_are_water": "Запрос Overpass не содержит landuse=reservoir|basin, а parse_features/ _kind_of отбрасывает такие замкнутые полигоны как 'other', хотя документация water_share требует их учитывать.",
  "test_clip_near_keeps_chord_crossing_circle": "clip_near пропускает отрезок, оба конца которого лежат вне круга, даже если сам отрезок проходит через круг.",
  "test_clip_near_boundary_point_lies_on_circle": "clip_near вычисляет границу через линейную интерполяцию радиального расстояния, а не через пересечение отрезка с окружностью; граничная точка не лежит на круге.",
  "test_crossings_2km_counts_chord_with_outside_endpoints": "_crossings_with_circle пропускает отрезок, оба конца которого вне радиуса, даже если отрезок пересекает окружность; crossings_2km теряет вход и выход.",
  "test_water_mouth_profile_is_perpendicular_to_local_flow_at_exit": "measure_feature передаёт в _water_mouth направление от ближайшей к участку точки русла до выхода, а не локальное направление течения в точке выхода; профиль бортов строится не поперёк течения.",
  "test_find_confluences_keeps_short_clipped_piece": "find_confluences после clip_near оставляет только самый длинный кусок (max(pieces, key=len)), теряя остальные куски внутри окна и слияния на них.",
  "test_measure_water_finds_confluence_at_four_km": "measure_water ищет слияния только среди линий, подходящих ближе 3 км к участку, хотя воды и слияния должны измеряться в радиусе 8 км.",
  "test_one_entry_keeps_different_kinds_with_same_name": "_one_entry_per_name группирует записи только по нормализованному имени, игнорируя тип, вопреки описанию «по имени и типу».",
  "test_one_entry_sets_culvert_when_combined_hidden_share_reaches_threshold": "_one_entry_per_name после объединения выставляет hidden_share >= 0.8 и visible=false, но не меняет kind на culvert, если ближайший кусок был поверхностным."
}
>>>
