<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 58665, "completion_tokens": 5075, "total_tokens": 63740, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1426}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01133725, "allowance": 0.01133725, "tokens": {"input": 58665, "output": 5075, "reasoning": 1426, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации модулям water/cli.

Тесты офлайн: сеть не используется, OSM подаётся через кеш/прямые объекты.
Красные тесты соответствуют записям в bugs.json.
"""

import json
import math
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import cli, water
from geosite.dem import DemGrid

EP = 32630
TR_F = Transformer.from_crs("EPSG:4326", f"EPSG:{EP}", always_xy=True)
TR_I = Transformer.from_crs(f"EPSG:{EP}", "EPSG:4326", always_xy=True)
XY0 = np.array([8500.0, 8500.0])   # условный «абсолютный» UTM для синтетики
LAT, LON = 51.50, -0.10


def ll(abs_xy):
    xs = [float(p[0]) for p in abs_xy]
    ys = [float(p[1]) for p in abs_xy]
    lons, lats = TR_I.transform(xs, ys)
    return [(lo, la) for lo, la in zip(lons, lats)]


class FakeLine:
    """Минимальный объект с атрибутами, которые читает water.measure_feature."""

    def __init__(self, name, rel_pts, kind="river", tags=None, hidden=False, hidden_share=None):
        self.key = f"osm-{name}-{kind}"
        self.name = name
        self.kind = kind
        self.coords = ll(XY0 + np.asarray(rel_pts, dtype=float))
        self.tags = tags or {}
        self.hidden = hidden
        self.hidden_share = hidden_share


def measure(f, grid=None, site_xy=XY0):
    return water.measure_feature(f, site_xy=np.asarray(site_xy, dtype=float),
                                 lat=LAT, lon=LON, epsg=EP, grid=grid)


def make_grid(fn, n=340, res=50.0, x_origin=0.0, y_top=17000.0):
    xs = x_origin + (np.arange(n) + 0.5) * res
    ys = y_top - (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx, yy).astype("float32")
    return DemGrid(z, Affine(res, 0, x_origin, 0, -res, y_top), f"EPSG:{EP}", res)


# --- видимость ухода воды ---

def test_outflow_visibility_blocked_by_ridge():
    # Требование (README, «Видимость ухода воды»): прямая видимость по рельефу
    # ИЗ ТОЧКИ УЧАСТКА с глазом 2 м. Хребет между участком и точкой выхода,
    # но не на других линиях, должен дать outflow_visible = False.
    def z(xx, yy):
        wall = (xx >= 11400) & (xx <= 11700) & (yy >= 8300) & (yy <= 8700)
        return np.where(wall, 200.0, 100.0)

    g = make_grid(z)
    f = FakeLine("Ridgebrook", [(x, 0.0) for x in range(-5000, 9001, 250)])
    m = measure(f, grid=g)
    assert m.water_mouth is not None
    assert m.outflow_visible is False, (
        f"outflow_visible={m.outflow_visible!r}: хребет на прямой «участок→врата» не заслонил выход")


# --- петля и bend_kind ---

def _ring_pts():
    pts, a = [], 0.0
    while a <= 360.0:
        rad = math.radians(a)
        pts.append((1200.0 * math.sin(rad), 1200.0 * (1.0 - math.cos(rad))))
        a += 6.0
    pts.append((125.0, -125.0))
    return np.array(pts)


def test_bend_kind_loop_requires_site_inside():
    # Требование (README, таблица воды): «петля — только при ratio ≥ 3 И участок
    # внутри контура (site_inside), иначе bend_kind: bend». Участок стоит СНАРУЖИ кольца.
    ring = _ring_pts() + np.array([0.0, 1200.0])   # центр кольца в 2400 м от участка
    m = measure(FakeLine("Ringbrook", ring))
    assert m.loop is not None, "петля как свойство русла должна быть найдена"
    assert (m.site_position or "").startswith("outside")
    assert m.bend_kind == "bend", (
        f"bend_kind={m.bend_kind!r}: участок вне контура, петлёй это считать нельзя")


def test_loop_report_includes_site_inside():
    # Требование (README): у петли сообщается, лежит ли участок внутри контура —
    # поле называется site_inside (его же читает tests/test_golden.py).
    ring = _ring_pts() + np.array([0.0, 1200.0])
    m = measure(FakeLine("Ringbrook", ring))
    assert m.loop is not None
    assert "site_inside" in m.loop, f"в loop нет site_inside: {sorted(m.loop)}"


# --- направление течения ---

def test_flow_conflict_dem_vs_osm_is_rule4_low():
    # Требование (README): направление течения — регрессия уклона рельефа по длине;
    # при расхождении OSM и рельефа — уверенность low, оба направления записаны.
    g = make_grid(lambda xx, yy: 100.0 + 0.01 * xx)   # рельеф поднимается к концу русла
    f = FakeLine("Conflictbrook", [(x, 0.0) for x in range(-4000, 4001, 250)])
    m = measure(f, grid=g)
    assert m.dem_slope_m_per_km is not None and m.dem_slope_m_per_km > 0
    assert m.flow_dem_dir == "downstream_toward_start"
    assert m.flow_osm_dir == "downstream_toward_end"
    assert m.flow_rule == 4
    assert m.flow_confidence == "low"


def test_tidal_tag_osm_decides_rule2():
    # Требование (README): приливная река — решает OSM (правило 2, уверенность medium).
    f = FakeLine("Tidalbrook", [(-500, 0), (0, 0), (500, 0)], tags={"tidal": "yes"})
    m = measure(f)
    assert m.tidal is True and m.tidal_source == "osm_tag"
    assert m.flow_rule == 2 and m.flow_confidence == "medium"
    assert m.flow_chosen == "downstream_toward_end"


def test_tidal_null_when_no_data():
    # Требование (README): где нет ни тега, ни записи в таблице — tidal: null, без догадок.
    f = FakeLine("Qz Unknown Brook 99", [(-500, 0), (0, 0), (500, 0)])
    m = measure(f)
    assert m.tidal is None
    assert m.tidal_source is None


# --- 來水 / 去水 ---

def test_in_out_mountains_follow_flow_direction():
    # Требование (README): 來水/去水 — азимуты входа и выхода из круга 2 км
    # по выбранному направлению течения; смена направления отрисовки меняет их местами.
    east_first = FakeLine("Flipbrook", [(x, 0.0) for x in range(5000, -5001, -500)])
    west_first = FakeLine("Flipbrook", [(x, 0.0) for x in range(-5000, 5001, 500)])
    m1, m2 = measure(east_first), measure(west_first)
    assert m1.in_mountain == "卯" and m1.out_mountain == "酉"
    assert m2.in_mountain == "酉" and m2.out_mountain == "卯"
    assert m1.in_mountain != m1.out_mountain


# --- обнимает / отворачивается ---

def test_bend_inner_outer_relative_to_site():
    # Требование (README): inner — участок внутри изгиба (центр кривизны на стороне
    # участка), outer — снаружи; радиус кривизны в метрах.
    arc_in = [(1000.0 * math.cos(math.radians(t)), 1000.0 * math.sin(math.radians(t)))
              for t in np.arange(0.0, 121.0, 5.0)]                 # окружность вокруг участка
    m_in = measure(FakeLine("Inbend", arc_in))
    assert m_in.bend == "inner"
    assert m_in.curvature_radius_m == pytest.approx(1000.0, abs=1.0)

    arc_out = [(3000.0 + 1000.0 * math.cos(math.radians(t)), 1000.0 * math.sin(math.radians(t)))
               for t in np.arange(160.0, 201.0, 2.0)]              # центр в 3 км в стороне
    m_out = measure(FakeLine("Outbend", arc_out))
    assert m_out.bend == "outer"
    assert m_out.curvature_radius_m == pytest.approx(1000.0, abs=1.0)


# --- скрытая вода ---

def test_hidden_water_kind_culvert():
    # Требование (README): culvert/covered/underground → kind: culvert.
    f = FakeLine("Fleetbrook", [(-600, 0), (-300, 0), (0, 0), (300, 0), (600, 0)],
                 tags={"tunnel": "culvert"})
    assert measure(f).kind == "culvert"


# --- водные врата: уверенность и предел замера ---

def _valley_grid(slope_deg):
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EP}", res)


def test_mouth_v_valley_confidence_high():
    # Требование (docs/calc/water_mouth.md): enclosure ≥ 0.2 → уверенность high.
    g = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["closure_index"] is not None and m["closure_index"] >= 0.7
    assert m["closure_confidence"] == "high"


def test_mouth_one_side_capped_flags_and_low_confidence():
    # Требование (docs/calc/water_mouth.md): одна сторона упёрлась в предел 3 км →
    # width_capped: true, уверенность low; closure_index при этом остаётся числом,
    # а ширина = найденная сторона + 3000 м.
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.maximum(xx, 0.0) * math.tan(math.radians(10.0))   # борт только с одной стороны
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EP}", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 1 and m["width_capped"] is True
    assert m["closure_index"] is not None
    assert m["closure_confidence"] == "low"
    assert m["width_m"] == pytest.approx(3150.0, abs=1.0)


# --- геометрия water.geojson (W7) ---

def _overpass_way(fid, name, abs_xy):
    return {"type": "way", "id": fid,
            "tags": {"waterway": "river", "name": name},
            "geometry": [{"lat": la, "lon": lo} for lo, la in ll(abs_xy)]}


def test_water_geometry_matches_ids(tmp_path, monkeypatch):
    # Требование (cli._measure_water, W7): геометрия для water.geojson keyed тем же id,
    # что в пакете — координаты каждого id соответствуют своему водотоку.
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path)
    site_xy = np.array(TR_F.transform(LON, LAT), dtype=float)

    alpha = site_xy + np.array([(x, 500.0) for x in range(-3000, 3001, 500)])
    beta = site_xy + np.array([(x, 100.0) for x in range(-3000, 3001, 500)])
    payload = {"elements": [_overpass_way(1, "Alpha", alpha), _overpass_way(2, "Beta", beta)]}
    path = water._cache_path(LAT, LON, 8000)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))

    r = SimpleNamespace(lat=LAT, lon=LON)
    measured = {"grid_macro": None, "x0": float(site_xy[0]), "y0": float(site_xy[1])}
    result = cli._measure_water(r, measured, EP)

    assert result.get("water_count") == 2
    assert len(result["water_geometry"]) == 2
    for o in result["water"]:
        geom = result["water_geometry"][o.id]
        pts = water.to_utm(geom, EP) - site_xy
        d = float(np.hypot(pts[:, 0], pts[:, 1]).min())
        assert abs(d - o.nearest_m) <= 5.0, (
            f"{o.id}: геометрия проходит в {d:.0f} м, а метрика говорит {o.nearest_m} м — "
            f"координаты склеены с чужим id")
>>>

<<<FILE bugs.json
{
  "test_outflow_visibility_blocked_by_ridge": "_line_of_sight вызывается со стартом np.zeros(2) в относительных координатах, а конец берётся из mouth['_x'/'_y'] в абсолютных — точка «глаза» не совпадает с участком, видимость считается по другой линии/из чужой точки сетки",
  "test_bend_kind_loop_requires_site_inside": "measure_feature ставит bend_kind='loop' по одному is_loop русла, не проверяя положение участка; по README петля — только при участке внутри контура (site_inside), иначе bend_kind: bend",
  "test_loop_report_includes_site_inside": "в dict петли поле site_inside не пишется (есть только site_position), хотя README и tests/test_golden.py читают loop.site_inside",
  "test_water_geometry_matches_ids": "в cli._measure_water геометрия склеивается через zip(metrics, merge_by_name(features)): metrics отсортированы по nearest_m и отфильтрованы, а список линий — в порядке группировки, поэтому id попадают на чужие координаты"
}
>>>
