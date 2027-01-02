<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 55464, "completion_tokens": 40916, "total_tokens": 96380, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 36375}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0328692, "allowance": 0.01972152, "tokens": {"input": 55464, "output": 40916, "reasoning": 36375, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к измерению воды, сборке WaterObject и обрезке пакета.

Тесты офлайн, не зависят друг от друга и не дублируют уже имеющиеся проверки.
"""

from __future__ import annotations

import json
import urllib.error
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import pack, water, water_pack
from geosite.dem import DemGrid

SITE_LAT = 51.5138
SITE_LON = -0.0984
EPSG = 32630

_FWD = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_INV = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
SITE_XY = np.array(_FWD.transform(SITE_LON, SITE_LAT), dtype=float)


def _ll(dx: float, dy: float) -> tuple[float, float]:
    """Точка в lon/lat, соответствующая смещению (dx, dy) в метрах UTM от участка."""
    lon, lat = _INV.transform(SITE_XY[0] + dx, SITE_XY[1] + dy)
    return float(lon), float(lat)


def _feature(coords, *, osm_id=1, name="Test", kind="river", tags=None,
             geom="line", closed=None):
    if closed is None:
        closed = (
            len(coords) > 3
            and abs(coords[0][0] - coords[-1][0]) < 1e-12
            and abs(coords[0][1] - coords[-1][1]) < 1e-12
        )
    return water.Feature(
        osm_id=osm_id,
        osm_type="way",
        name=name,
        kind=kind,
        tags=tags or {},
        coords=list(coords),
        closed=closed,
        geom=geom,
    )


def _metric(**overrides):
    values = {
        "id": "osm-test-river",
        "name": "Test River",
        "kind": "river",
        "order": None,
        "nearest_m": 250.0,
        "in_mountain": "子",
        "out_mountain": "午",
        "bend": "inner",
        "bend_kind": "loop",
        "curvature_radius_m": 400.0,
        "straight_at_site": False,
        "confluences": [],
        "water_mouth": None,
        "outflow_visible": True,
        "flow_dem_dir": "downstream_toward_end",
        "flow_osm_dir": "downstream_toward_end",
        "flow_agree": True,
        "flow_chosen": "downstream_toward_end",
        "flow_rule": 3,
        "flow_confidence": "high",
        "dem_slope_m_per_km": -1.5,
        "dem_slope_snr": 4.2,
        "dem_reason": None,
        "tidal": False,
        "tidal_source": "osm_tag",
        "source": "openstreetmap",
    }
    values.update(overrides)
    return water.WaterMetrics(**values)


# ---------- пакет и срез воды ----------

def test_trim_water_keeps_zero_distance_river():
    # Требование: в пакет попадают реки на расстоянии до 3 км включительно;
    # река, проходящая точно через участок (nearest_m == 0), не должна считаться далёкой.
    item = SimpleNamespace(kind="river", nearest_m=0.0, confluences=[])
    kept = pack.trim_water([item])
    assert kept == [item]


# ---------- преобразование измерений в объекты пакета ----------

def test_to_objects_keeps_bend_kind():
    # Требование: вид излучины (`bend_kind`: loop / bend / straight) — поле пакета,
    # по нему потребитель отличает петлю от обычного изгиба.
    obj = water_pack.to_objects([_metric(bend_kind="loop")])[0]
    assert getattr(obj, "bend_kind", None) == "loop"


def test_to_objects_keeps_confluence_kind():
    # Требование: у слияния в пакете сохраняются расстояние, гора и тип слияния.
    metric = _metric(confluences=[{
        "with": "osm-other-river",
        "dist_m": 150.0,
        "mountain": "子",
        "kind": "canal_junction",
    }])
    obj = water_pack.to_objects([metric])[0]
    conf = obj.confluences[0]
    kind = conf.get("kind") if isinstance(conf, dict) else getattr(conf, "kind", None)
    assert kind == "canal_junction"


def test_to_objects_keeps_dem_regression_fields():
    # Требование: уклон рельефа по руслу, его SNR и причина отсутствия DEM
    # сохраняются в объекте воды; `dem_reason` пишется, когда рельеф не дал измерения.
    measured = water_pack.to_objects([_metric(
        dem_slope_m_per_km=-1.5,
        dem_slope_snr=4.2,
        dem_reason=None,
    )])[0]
    assert getattr(measured, "dem_slope_m_per_km", None) == -1.5
    assert getattr(measured, "dem_slope_snr", None) == 4.2

    no_dem = water_pack.to_objects([_metric(
        dem_slope_m_per_km=None,
        dem_slope_snr=None,
        dem_reason="no_dem_values",
    )])[0]
    assert getattr(no_dem, "dem_reason", None) == "no_dem_values"


# ---------- видимость ухода воды ----------

def test_outflow_visible_uses_site_as_start():
    # Требование: видимость ухода воды считается прямой видимостью из самой точки участка
    # (глаз 2 м) к точке выхода русла. На ровной местности выход должен быть виден.
    half_m = 20000.0
    res_m = 200.0
    n = int(2 * half_m / res_m)
    data = np.zeros((n, n), dtype="float32")
    transform = Affine(
        res_m, 0.0, SITE_XY[0] - half_m,
        0.0, -res_m, SITE_XY[1] + half_m,
    )
    grid = DemGrid(data, transform, f"EPSG:{EPSG}", res_m)

    coords = [_ll(0.0, y) for y in range(-10000, 10001, 500)]
    river = water.MergedLine(
        key="osm-test-river",
        name="Test River",
        kind="river",
        coords=coords,
        ways=1,
        hidden=False,
        hidden_share=0.0,
        uid="osm-test-river#0",
        tags={},
        geom="line",
    )
    metric = water.measure_feature(
        river,
        site_xy=SITE_XY,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=grid,
    )
    assert metric is not None
    assert metric.outflow_visible is True


# ---------- доля и длина воды по секторам ----------

def test_water_share_counts_large_and_drops_small():
    # Требование: доля воды считается по замкнутым полигонам площадью не менее 2000 м²;
    # мелкий пруд отбрасывается, крупный водоём даёт ненулевую долю в своём секторе.
    small = _feature(
        [_ll(-15, 985), _ll(15, 985), _ll(15, 1015), _ll(-15, 1015), _ll(-15, 985)],
        tags={"natural": "water"},
        geom="area",
        closed=True,
        osm_id=1,
    )
    large = _feature(
        [_ll(-100, 900), _ll(100, 900), _ll(100, 1100), _ll(-100, 1100), _ll(-100, 900)],
        tags={"natural": "water"},
        geom="area",
        closed=True,
        osm_id=2,
    )
    result = water_pack.sector_water_share(
        [small, large],
        epsg=EPSG,
        site_xy=SITE_XY,
        ring_m=(500.0, 2000.0),
    )
    assert result["polygons"] == 1
    assert max(result["by_mountain"].values()) > 0.05


def test_linear_water_clips_segment_to_ring():
    # Требование: sectors[].water_km — длина линейной воды именно в кольце 0.5–2 км;
    # часть отрезка, лежащая внутри кольца, должна учитываться, даже если его середина
    # оказалась снаружи внутренней границы.
    line = _feature([_ll(0.0, 100.0), _ll(0.0, 800.0)])
    lengths = water_pack.linear_water_by_sector(
        [line],
        epsg=EPSG,
        site_xy=SITE_XY,
        ring_m=(500.0, 2000.0),
    )
    total_km = sum(lengths.values())
    assert total_km == pytest.approx(0.3, abs=0.03)


def test_linear_water_counts_closed_area_no_line():
    # Требование: замкнутый водоток с `area=no` остаётся линией русла
    # и его длина входит в sectors[].water_km.
    coords = [
        _ll(-100, 800), _ll(100, 800), _ll(100, 1200),
        _ll(-100, 1200), _ll(-100, 800),
    ]
    line = _feature(
        coords,
        tags={"waterway": "river", "area": "no"},
        geom="line",
        closed=True,
    )
    lengths = water_pack.linear_water_by_sector(
        [line],
        epsg=EPSG,
        site_xy=SITE_XY,
        ring_m=(500.0, 2000.0),
    )
    assert sum(lengths.values()) > 0.8


def test_water_area_ignores_closed_area_no_line():
    # Требование: площадь воды считается только по замкнутым полигонам водоёмов;
    # замкнутый way водотока с `area=no` — линия, а не водоём, и в долю воды не входит.
    coords = [
        _ll(-100, 800), _ll(100, 800), _ll(100, 1200),
        _ll(-100, 1200), _ll(-100, 800),
    ]
    line = _feature(
        coords,
        tags={"waterway": "river", "area": "no"},
        geom="line",
        closed=True,
    )
    result = water_pack.sector_water_share(
        [line],
        epsg=EPSG,
        site_xy=SITE_XY,
        ring_m=(500.0, 2000.0),
    )
    assert result["polygons"] == 0
    assert max(result["by_mountain"].values()) == 0.0


# ---------- обрезка линий и пересечения с кругом ----------

def test_circle_crossing_finds_segment_through_circle():
    # Требование: `_crossings_with_circle` возвращает все точки пересечения ломаной
    # с окружностью; прямой отрезок с концами снаружи, проходящий через круг, даёт две точки.
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)
    hits = water._crossings_with_circle(pts, 8000.0)
    assert len(hits) == 2


def test_clip_near_intersects_sparse_segment():
    # Требование: `clip_near` сохраняет кусок ломаной внутри круга и ставит границы
    # в точках пересечения, даже когда обе вершины исходного отрезка лежат снаружи.
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]], dtype=float)
    pieces = water.clip_near(pts, 12000.0)
    assert len(pieces) == 1
    assert np.allclose(pieces[0][0], [-12000.0, 0.0], atol=2.0)
    assert np.allclose(pieces[0][-1], [12000.0, 0.0], atol=2.0)


def test_clip_runs_keeps_single_inside_vertex():
    # Требование: `clip_runs_near` возвращает участок ломаной внутри круга вместе
    # с одной соседней точкой снаружи с каждой стороны; одной внутренней вершины достаточно.
    pts = np.array([[-30000.0, 0.0], [0.0, 0.0], [30000.0, 0.0]], dtype=float)
    runs = water.clip_runs_near(pts, 12000.0)
    assert runs == [(0, 2)]


def test_coverage_m_clips_to_radius():
    # Требование: `_coverage_m` измеряет длину русла, реально лежащую внутри радиуса;
    # часть отрезка за пределами радиуса в покрытие входить не должна.
    coords = [_ll(9000.0, 0.0), _ll(0.0, 0.0)]
    covered = water._coverage_m(coords, SITE_XY, EPSG, 8000.0)
    assert covered == pytest.approx(8000.0, abs=30.0)


# ---------- Overpass ----------

def test_ask_requires_all_mirrors_empty():
    # Требование: пустой ответ принимается только после того, как его дали все зеркала;
    # если одно зеркало ответило пустотой, а другое недоступно, это не доказательство
    # отсутствия воды и должно быть ошибкой.
    class _Resp:
        def __init__(self, payload):
            self._payload = json.dumps(payload).encode("utf-8")

        def read(self):
            return self._payload

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    monkeypatch = pytest.MonkeyPatch()
    try:
        monkeypatch.setattr(
            water,
            "MIRRORS",
            ["https://empty.invalid/api", "https://down.invalid/api"],
        )
        monkeypatch.setattr(water.time, "sleep", lambda _seconds: None)

        def fake_urlopen(req, timeout=240):
            if "empty.invalid" in req.full_url:
                return _Resp({"elements": []})
            raise urllib.error.URLError("mirror is down")

        monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
        with pytest.raises(RuntimeError):
            water._ask("[out:json];", retries=1)
    finally:
        monkeypatch.undo()


def test_query_requests_reservoir_and_basin_polygons():
    # Требование: доля воды считается в том числе по площадям
    # `landuse=reservoir` и `landuse=basin`, значит запрос OSM обязан их запрашивать.
    query = water._query(SITE_LAT, SITE_LON, 8000)
    assert "landuse" in query
    assert "reservoir" in query
    assert "basin" in query
<<<FILE bugs.json
{
  "test_trim_water_keeps_zero_distance_river": "trim_water использует `nearest_m or 1e9`, поэтому река ровно на участке (nearest_m == 0.0) ошибочно считается бесконечно далёкой и выбрасывается из пакета.",
  "test_to_objects_keeps_bend_kind": "to_objects не передаёт bend_kind из WaterMetrics в WaterObject, поэтому вид излучины (loop/bend/straight) теряется в пакете.",
  "test_to_objects_keeps_confluence_kind": "to_objects собирает слияние только из with/dist_m/mountain и отбрасывает поле kind, хотя тип слияния обещан пользователю.",
  "test_to_objects_keeps_dem_regression_fields": "to_objects не переносит dem_slope_m_per_km, dem_slope_snr и dem_reason из WaterMetrics в WaterObject, поэтому измеренный уклон и причина отсутствия DEM не попадают в пакет.",
  "test_outflow_visible_uses_site_as_start": "measure_feature вызывает _line_of_sight от np.zeros(2), а не от site_xy; при реальной UTM-сетке точка (0,0) вне сетки, и видимость ухода воды получается None вместо булева измерения.",
  "test_linear_water_clips_segment_to_ring": "linear_water_by_sector относит весь отрезок по одной средней точке и не отсекает его по границам кольца, поэтому часть русла внутри 0.5–2 км может не учитываться.",
  "test_linear_water_counts_closed_area_no_line": "linear_water_by_sector исключает замкнутый водоток с area=no, потому что polygon_features классифицирует воду только по замкнутости и не смотрит geom/tags.",
  "test_water_area_ignores_closed_area_no_line": "polygon_features и sector_water_share считают замкнутый водоток с area=no полигоном водоёма, хотя это линия русла; площадь воды получается завышенной.",
  "test_circle_crossing_finds_segment_through_circle": "_crossings_with_circle пропускает отрезок, у которого обе вершины снаружи окружности, даже если сам отрезок дважды пересекает круг.",
  "test_clip_near_intersects_sparse_segment": "clip_near не находит кусок разреженного отрезка внутри круга, когда обе его вершины лежат снаружи, и не ставит границы в точках пересечения.",
  "test_clip_runs_keeps_single_inside_vertex": "clip_runs_near требует минимум две внутренние вершины подряд и отбрасывает участок, где внутри круга находится только одна вершина между двумя внешними.",
  "test_coverage_m_clips_to_radius": "_coverage_m считает весь отрезок по его середине вместо пересечения с кругом, поэтому включает метры русла за пределами радиуса.",
  "test_ask_requires_all_mirrors_empty": "_ask возвращает пустой ответ, полученный хотя бы от одного зеркала, даже если остальные зеркала завершились ошибкой; это нарушает правило принимать пустоту только при подтверждении всеми зеркалами.",
  "test_query_requests_reservoir_and_basin_polygons": "_query не запрашивает way с landuse=reservoir и landuse=basin, хотя эти замкнутые полигоны должны участвовать в расчёте доли воды."
}
>>>
