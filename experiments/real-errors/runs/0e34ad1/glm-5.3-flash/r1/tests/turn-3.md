<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 29394, "completion_tokens": 8884, "total_tokens": 38278, "prompt_tokens_details": {"cached_tokens": 23520}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0060287, "allowance": 0.0060287, "tokens": {"input": 5874, "output": 8884, "reasoning": 4096, "cache_read": 23520, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований модуля water по README и докстрингам. Без сети."""

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def merged(name, coords, kind="river", ways=1, hidden=False):
    return MergedLine(f"osm-{name}-{kind}", name, kind, coords, ways, hidden)


class Grid:
    """Фейковый DEM: высоты по функции, NaN вне прямоугольника вокруг участка."""

    def __init__(self, site_xy, fn=lambda x, y: 0.0, half=20000.0):
        self.site = np.asarray(site_xy, dtype=float)
        self.fn = fn
        self.half = half

    def point_value(self, x, y):
        if abs(x - self.site[0]) > self.half or abs(y - self.site[1]) > self.half:
            return float("nan")
        return self.fn(x, y)


def utm_pair(lon, lat, epsg=32630):
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


def to_lonlat(pts, epsg=32630):
    import pyproj
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lons, lats = inv.transform([p[0] for p in pts], [p[1] for p in pts])
    return list(zip(lons, lats))


# ---------- склейка линий ----------

def test_merge_attaches_piece_to_head_of_chain():
    # Требование (docstring merge_by_name): подряд идущие куски сшиваются по
    # ближайшим концам — кусок, примыкающий к НАЧАЛУ цепочки, должен приклеиться,
    # а не отколоться в отдельную линию.
    a = make("R", [(-0.100, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.101, 51.50), (-0.100, 51.50)])   # примыкает к началу a
    out = water.merge_by_name([a, b])
    assert len(out) == 1, f"ожидалась одна линия, получилось {len(out)}"
    assert out[0].ways == 2


def test_merge_three_pieces_one_line():
    # Требование README: река в OSM разрезана на десятки ways — склеивается в одну
    # линию, если разрывы между кусками не больше max_gap_m.
    a = make("R", [(-0.102, 51.50), (-0.101, 51.50)])
    b = make("R", [(-0.101, 51.50), (-0.100, 51.50)])
    c = make("R", [(-0.100, 51.50), (-0.099, 51.50)])
    out = water.merge_by_name([a, b, c])
    assert len(out) == 1
    assert out[0].ways == 3


def test_merge_gap_bigger_than_limit_stays_apart():
    # Требование (docstring): если разрыв больше max_gap_m, линия остаётся отдельной.
    a = make("R", [(-0.100, 51.50), (-0.099, 51.50)])
    b = make("R", [(-0.090, 51.50), (-0.089, 51.50)])   # ~625 м разрыв > 150 м
    out = water.merge_by_name([a, b])
    assert len(out) == 2
    assert all(len(m.coords) == 2 for m in out)
    assert all(m.ways == 1 for m in out)


# ---------- скрытая вода / тип ----------

def test_hidden_culvert_kind():
    # Требование README: culvert/covered/underground → kind: culvert (скрытая вода).
    f = make("Fleet", [(-0.10, 51.51), (-0.099, 51.51)],
             tags={"waterway": "river", "tunnel": "culvert"})
    site = utm_pair(-0.0995, 51.51)
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=-0.0995,
                              epsg=32630, grid=None)
    assert m is not None
    assert m.kind == "culvert"


# ---------- направление течения по рельефу ----------

def test_flow_direction_from_dem_slope():
    # Требование README: направление течения определяется рельефом, когда тот
    # однозначен; уклон считается вдоль русла. OSM рисует по течению, поэтому
    # при согласии рельефа с порядком отрисовки уверенность высокая.
    epsg = 32630
    site = utm_pair(-0.102, 51.50, epsg)
    coords = [(-0.110 + 0.0005 * k, 51.50) for k in range(30)]
    f = make("R", coords)

    def fn(x, y):
        return -(x - site[0]) * 0.02   # 20 м на км падения к востоку

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.102,
                              epsg=epsg, grid=grid)
    assert m is not None
    assert m.dem_slope_m_per_km is not None and m.dem_slope_m_per_km < 0
    assert m.flow_dem_dir == "downstream_toward_end"
    assert m.flow_osm_dir == "downstream_toward_end"
    assert m.flow_chosen == "downstream_toward_end"
    assert m.flow_confidence == "high"
    assert m.flow_agree is True


def test_dem_slope_is_regression_not_two_points():
    # Требование (docstring): уклон по рельефу — регрессия высот по длине, а не две
    # точки. Русло с шумом, но явным общим падением: знак регрессии должен быть верным.
    epsg = 32630
    site = utm_pair(-0.102, 51.50, epsg)
    coords = [(-0.110 + 0.0005 * k, 51.50) for k in range(30)]
    f = make("R", coords)
    rng = np.random.default_rng(7)

    def fn(x, y):
        return -(x - site[0]) * 0.02 + float(rng.uniform(-1, 1))

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.102,
                              epsg=epsg, grid=grid)
    assert m.dem_slope_m_per_km is not None
    assert m.dem_slope_m_per_km < 0
    assert m.flow_dem_dir == "downstream_toward_end"


# ---------- 來水 / 去水 ----------

def test_in_out_mountains_opposite_sides():
    # Требование README: 來水/去水 — азимуты входа и выхода из круга 2 км → горы.
    # Река идёт с юга на север через участок: вход на юге (午), выход на севере (子).
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)
    line = [(site[0], site[1] - 3000 + 100 * k) for k in range(61)]
    f = make("R", to_lonlat(line, epsg))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10,
                              epsg=epsg, grid=None)
    assert m is not None
    assert m.in_mountain != m.out_mountain
    assert m.in_mountain == "午"
    assert m.out_mountain == "子"


# ---------- обнимает / отворачивается ----------

def test_bend_inner_when_site_inside_curve():
    # Требование README: inner — участок внутри изгиба (со стороны центра кривизны);
    # радиус кривизны в метрах.
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)
    R = 1000.0
    angles = np.linspace(math.radians(200), math.radians(340), 40)
    pts = np.column_stack([site[0] + R * np.cos(angles), site[1] + R * np.sin(angles)])
    f = make("R", to_lonlat(pts, epsg))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10,
                              epsg=epsg, grid=None)
    assert m is not None
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(R, rel=0.15)


def test_bend_outer_when_site_outside_curve():
    # Требование README: outer — участок снаружи изгиба (как Темза у Сити).
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)
    R = 1000.0
    center = site + np.array([2000.0, 0.0])
    angles = np.linspace(math.radians(120), math.radians(240), 40)
    pts = np.column_stack([center[0] + R * np.cos(angles), center[1] + R * np.sin(angles)])
    f = make("R", to_lonlat(pts, epsg))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10,
                              epsg=epsg, grid=None)
    assert m is not None
    assert m.bend == "outer"


def test_straight_segment_at_site():
    # Требование README: прямой участок у участка — радиус кривизны больше 5 км.
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)
    line = [(site[0] - 3000 + 100 * k, site[1]) for k in range(61)]
    f = make("R", to_lonlat(line, epsg))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10,
                              epsg=epsg, grid=None)
    assert m.straight_at_site is True


# ---------- водные врата и видимость ----------

def test_outflow_visible_computed_from_site():
    # Требование README: «Видимость ухода воды — прямая видимость по рельефу ИЗ ТОЧКИ
    # с глазом 2 м». Луч должен стартовать с участка, а не из начала координат UTM.
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)
    line = [(site[0], site[1] + 100 * k) for k in range(0, 90)]
    f = make("R", to_lonlat(line, epsg))

    def fn(x, y):
        if abs(x) < 1000 and abs(y) < 1000:
            return float("nan")          # вне реального DEM
        if y > site[1] + 4000:
            return 100.0                 # стена на пути к выходу
        return 0.0

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10,
                              epsg=epsg, grid=grid)
    assert m is not None
    assert m.water_mouth is not None
    assert m.outflow_visible is False   # стена должна заслонить выход


def test_water_mouth_closure_index():
    # Требование README: closure_index = 1 − ширина/4 км; узкая долина → ближе к 1.
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)
    line = [(site[0], site[1] + 100 * k) for k in range(0, 90)]
    f = make("R", to_lonlat(line, epsg))

    def fn(x, y):
        return 30.0 if abs(x - site[0]) > 300 else 0.0   # борт в 300 м от русла

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10,
                              epsg=epsg, grid=grid)
    assert m.water_mouth is not None
    w = m.water_mouth["width_m"]
    assert m.water_mouth["closure_index"] == pytest.approx(1 - w / 4000.0, abs=0.02)
    assert m.water_mouth["closure_index"] > 0.2


# ---------- излучина ----------

def test_loop_found_on_u_shape():
    # Требование README: излучина — минимальный разрыв между двумя частями русла,
    # разнесёнными по длине ≥1.5 км; сообщаются разрыв, длина вдоль русла и гора.
    # U-образное русло вокруг участка: ветви в 1200 м друг от друга.
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)
    pts = []
    pts += [(site[0] - 600, site[1] - 1500 + 100 * k) for k in range(31)]   # вверх
    pts += [(site[0] - 600 + 100 * k, site[1] + 1500) for k in range(13)]   # через верх
    pts += [(site[0] + 600, site[1] + 1400 - 100 * k) for k in range(30)]   # вниз
    f = make("R", to_lonlat(pts, epsg))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10,
                              epsg=epsg, grid=None)
    assert m is not None
    assert m.loop is not None
    assert m.loop["gap_m"] <= 1400            # ветви в 1200 м друг от друга
    assert m.loop["along_m"] > 1500           # части разнесены по длине
    assert m.loop["ratio"] == pytest.approx(m.loop["along_m"] / m.loop["gap_m"], rel=0.01)
    assert m.loop["mountain"] is not None


# ---------- слияния ----------

def test_confluence_distance_and_mountain():
    # Требование README: слияния — пересечения разных водотоков: расстояние и гора.
    # Пересечение внутри сегментов (не по вершинам), в 1050 м к северу.
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)
    h = [(site[0] - 2050 + 100 * k, site[1] + 1050) for k in range(42)]
    v = [(site[0], site[1] + 2000 - 100 * k) for k in range(20)]
    a = merged("A", to_lonlat(h, epsg))
    b = merged("B", to_lonlat(v, epsg))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=8000)
    ids = list(res)
    assert len(ids) == 2
    for k in ids:
        assert len(res[k]) == 1
        e = res[k][0]
        assert e["dist_m"] == pytest.approx(1050, rel=0.05)
        assert e["mountain"] == "子"


def test_confluence_beyond_radius_ignored():
    # Требование README: слияния считаются в круге мезо-охвата (8 км).
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)
    h = [(site[0] - 500 + 100 * k, site[1] + 9000) for k in range(11)]
    v = [(site[0], site[1] + 9500 - 100 * k) for k in range(11)]
    a = merged("A", to_lonlat(h, epsg))
    b = merged("B", to_lonlat(v, epsg))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=8000)
    assert all(len(v_) == 0 for v_ in res.values())


# ---------- соглашение OSM ↔ рельеф ----------

def test_flow_convention_share():
    # Требование README: доля кусков, где порядок отрисовки идёт вниз по рельефу
    # (конец куска ниже начала); None, если проверять нечего.
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)

    def line_at(y0, y1):
        pts = [(site[0] - 500, y0 + (y1 - y0) * k / 10) for k in range(11)]
        return to_lonlat(pts, epsg)

    good = make("G", line_at(site[1] + 500, site[1] - 500))
    bad = make("B", line_at(site[1] - 500, site[1] + 500))

    def fn(x, y):
        return -(y - site[1]) * 0.01   # высота падает к северу

    grid = Grid(site, fn)
    share = water.flow_convention_share([good, bad], grid, epsg)
    assert share == 0.5
    assert water.flow_convention_share([good], None, epsg) is None


# ---------- фильтр по мезо-охвату ----------

def test_far_water_not_measured():
    # Требование README: вода дальше мезо-охвата (8 км) не попадает в выдачу
    # «ближайших водотоков».
    epsg = 32630
    site = utm_pair(-0.10, 51.50, epsg)

    def line(x0, x1, y):
        pts = [(x0 + (x1 - x0) * k / 10, y) for k in range(11)]
        return to_lonlat(pts, epsg)

    near = make("Near", line(site[0] - 500, site[0] + 500, site[1] + 300), osm_id=1)
    far = make("Far", line(site[0] - 500, site[0] + 500, site[1] + 12000), osm_id=2)
    m_near = water.measure_feature(near, site_xy=site, lat=51.50, lon=-0.10,
                                   epsg=epsg, grid=None)
    m_far = water.measure_feature(far, site_xy=site, lat=51.50, lon=-0.10,
                                  epsg=epsg, grid=None)
    assert m_near is not None
    assert m_far is None
    assert m_near.nearest_m == pytest.approx(300, rel=0.1)
>>>

<<<FILE bugs.json
{
  "test_outflow_visible_computed_from_site": "_line_of_sight для видимости ухода воды вызывается со стартом np.zeros(2) — началом координат UTM, а не с участка (site_xy). На реальном DEM там NaN, поэтому outflow_visible всегда None; требование README — видимость ИЗ ТОЧКИ с глазом 2 м.",
  "test_loop_site_inside_reported": "_detect_loop выбирает пару точек со строго минимальным разрывом; на U-образном русле вокруг участка побеждает хорда «верх левой ветви → верх правой ветви» (разрыв ~1170 м вместо 1200 м), чья подпетля НЕ содержит участок, и site_inside=False, хотя русло охватывает участок и требование README («лежит ли участок внутри этой петли» для излучины) подразумевает True. Выбор петли должен prefer'ить петлю, содержащую участок, при сравнимом разрыве."
}
>>>
