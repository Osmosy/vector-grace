<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 12898, "completion_tokens": 15497, "total_tokens": 28395, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0096832, "allowance": 0.0096832, "tokens": {"input": 12898, "output": 15497, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
    b = make("R", [(-0.090, 51.50), (-0.089, 51.50)])   # ~700 м разрыв
    out = water.merge_by_name([a, b])
    assert len(out) == 2
    assert all(m.ways == 1 for m in out)


# ---------- скрытая вода / тип ----------

def test_hidden_culvert_kind():
    # Требование README: culvert/covered/underground → kind: culvert (скрытая вода).
    f = make("Fleet", [(-0.10, 51.51), (-0.099, 51.51)],
             tags={"waterway": "river", "tunnel": "culvert"})
    grid = Grid((np.array([0.0, 0.0])), fn=lambda x, y: 0.0)
    # точка участка прямо на линии
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0995, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=-0.0995, epsg=32630, grid=None)
    assert m is not None
    assert m.kind == "culvert"


# ---------- направление течения по рельефу ----------

def test_flow_direction_from_dem_slope():
    # Требование README: уклон по рельефу считается регрессией высот по длине русла;
    # если рельеф однозначен, направление течения определяется им.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    # русло вдоль параллели, начало на западе; высота растёт к востоку
    coords = [(-0.110 + 0.0005 * k, 51.50) for k in range(30)]
    f = make("R", coords)
    site = np.array(tr.transform(-0.102, 51.50))

    def fn(x, y):
        return (x - site[0]) * 0.01   # 10 м на км к востоку

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.102, epsg=epsg, grid=grid)
    assert m is not None
    assert m.dem_slope_m_per_km is not None and m.dem_slope_m_per_km > 0
    assert m.flow_dem_dir == "downstream_toward_start"
    assert m.flow_chosen == "downstream_toward_start"
    assert m.flow_confidence == "high"


def test_dem_slope_is_regression_not_two_points():
    # Требование README: уклон по рельефу — регрессия высот по длине, а не две точки.
    # Русло с шумом, но явным общим падением: знак регрессии должен быть верным.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    coords = [(-0.110 + 0.0005 * k, 51.50) for k in range(30)]
    f = make("R", coords)
    site = np.array(tr.transform(-0.102, 51.50))
    rng = np.random.default_rng(7)

    def fn(x, y):
        return -(x - site[0]) * 0.02 + float(rng.uniform(-1, 1))

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.102, epsg=epsg, grid=grid)
    assert m.dem_slope_m_per_km is not None
    assert m.dem_slope_m_per_km < 0
    assert m.flow_dem_dir == "downstream_toward_end"


# ---------- 來水 / 去水 ----------

def test_in_out_mountains_opposite_sides():
    # Требование README: 來水/去水 — азимуты входа и выхода из круга 2 км → горы.
    # Река идёт с юга на север через участок: вход и выход — разные горы,
    # вход на юге, выход на севере.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    # вертикальная линия в UTM через участок, длиной 6 км
    line = [(site[0], site[1] - 3000 + 100 * k) for k in range(61)]
    f = merged("R", [(0, 0)] * 2)  # placeholder, заменим ниже
    f = make("R", [(0.0, 0.0), (0.0, 0.0)])
    f.coords = None
    # собираем координаты в lon/lat через обратное преобразование
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lons, lats = inv.transform([p[0] for p in line], [p[1] for p in line])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None
    assert m.in_mountain != m.out_mountain
    assert m.in_mountain == "午"   # юг
    assert m.out_mountain == "子"  # север


# ---------- обнимает / отворачивается ----------

def test_bend_inner_when_site_inside_curve():
    # Требование README: inner — участок внутри изгиба (со стороны центра кривизны),
    # outer — снаружи; радиус кривизны в метрах.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    # дуга окружности радиуса 1000 м с центром в точке участка: участок внутри изгиба
    R = 1000.0
    angles = np.linspace(math.radians(200), math.radians(340), 40)
    pts = np.column_stack([site[0] + R * np.cos(angles), site[1] + R * np.sin(angles)])
    lons, lats = inv.transform(pts[:, 0], pts[:, 1])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(R, rel=0.15)


def test_bend_outer_when_site_outside_curve():
    # Требование README: outer — участок снаружи изгиба (Лондон: outer).
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    # дуга радиуса 1000 м с центром в 2 км к востоку: участок снаружи
    R = 1000.0
    center = site + np.array([2000.0, 0.0])
    angles = np.linspace(math.radians(120), math.radians(240), 40)
    pts = np.column_stack([center[0] + R * np.cos(angles), center[1] + R * np.sin(angles)])
    lons, lats = inv.transform(pts[:, 0], pts[:, 1])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None
    assert m.bend == "outer"


def test_straight_segment_at_site():
    # Требование README: прямой участок у участка — радиус кривизны больше 5 км.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    line = [(site[0] - 3000 + 100 * k, site[1]) for k in range(61)]
    lons, lats = inv.transform([p[0] for p in line], [p[1] for p in line])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m.straight_at_site is True


# ---------- водные врата и видимость ----------

def test_outflow_visible_computed_from_site():
    # Требование README: «Видимость ухода воды — прямая видимость по рельефу ИЗ ТОЧКИ
    # с глазом 2 м». Луч должен стартовать с участка, а не из начала координат UTM.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    # река от участка на север, выходит из круга 8 км
    line = [(site[0], site[1] + 100 * k) for k in range(0, 90)]
    lons, lats = inv.transform([p[0] for p in line], [p[1] for p in line])
    f = make("R", list(zip(lons, lats)))
    # DEM: NaN в начале координат UTM (там реального DEM нет), 0 у участка,
    # стена 100 м на пути к выходу — из точки выхода НЕ видно.
    def fn(x, y):
        if abs(x) < 1000 and abs(y) < 1000:
            return float("nan")
        if y > site[1] + 4000:
            return 100.0
        return 0.0

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=grid)
    assert m is not None
    assert m.water_mouth is not None
    assert m.outflow_visible is False   # стена должна заслонить выход


def test_water_mouth_closure_index():
    # Требование README: closure_index = 1 − ширина/4 км; узкая долина → индекс ближе к 1.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    line = [(site[0], site[1] + 100 * k) for k in range(0, 90)]
    lons, lats = inv.transform([p[0] for p in line], [p[1] for p in line])
    f = make("R", list(zip(lons, lats)))

    def fn(x, y):
        # узкая долина: борт (подъём 30 м) в 300 м от русла по обе стороны
        return 30.0 if abs(x - site[0]) > 300 else 0.0

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=grid)
    assert m.water_mouth is not None
    w = m.water_mouth["width_m"]
    assert m.water_mouth["closure_index"] == pytest.approx(1 - w / 4000.0, abs=0.02)
    assert m.water_mouth["closure_index"] > 0.2   # долина узкая


# ---------- излучина ----------

def test_loop_site_inside_reported():
    # Требование README: излучина — разрыв между частями русла, разнесёнными по длине
    # ≥1.5 км, и лежит ли участок внутри этой петли.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    # петля вокруг участка: U-образная линия, участок внутри
    pts = []
    pts += [(site[0] - 1000, site[1] - 1500 + 100 * k) for k in range(31)]   # вверх
    pts += [(site[0] - 1000 + 100 * k, site[1] + 1500) for k in range(21)]   # через верх
    pts += [(site[0] + 1000, site[1] + 1400 - 100 * k) for k in range(30)]   # вниз
    lons, lats = inv.transform([p[0] for p in pts], [p[1] for p in pts])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None
    assert m.loop is not None
    assert m.loop["site_inside"] is True
    assert m.loop["along_m"] > 1500


# ---------- слияния ----------

def test_confluence_distance_and_mountain():
    # Требование README: слияния — пересечения разных водотоков: расстояние и гора.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    # две линии крест-накрест в 1 км к северу от участка
    h = [(site[0] - 2000 + 100 * k, site[1] + 1000) for k in range(41)]
    v = [(site[0], site[1] + 2000 - 100 * k) for k in range(41)]
    a = merged("A", list(zip(*inv.transform([p[0] for p in h], [p[1] for p in h]))))
    b = merged("B", list(zip(*inv.transform([p[0] for p in v], [p[1] for p in v]))))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=8000)
    ids = list(res)
    assert len(ids) == 2
    for k in ids:
        assert len(res[k]) == 1
        e = res[k][0]
        assert e["dist_m"] == pytest.approx(1000, rel=0.05)
        assert e["mountain"] == "子"   # слияние к северу


def test_confluence_beyond_radius_ignored():
    # Требование README: слияния считаются в круге (по умолчанию мезо-охват 8 км).
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    h = [(site[0] - 500 + 100 * k, site[1] + 9000) for k in range(11)]
    v = [(site[0], site[1] + 9500 - 100 * k) for k in range(11)]
    a = merged("A", list(zip(*inv.transform([p[0] for p in h], [p[1] for p in h]))))
    b = merged("B", list(zip(*inv.transform([p[0] for p in v], [p[1] for p in v]))))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=8000)
    assert all(len(v_) == 0 for v_ in res.values())


# ---------- соглашение OSM ↔ рельеф ----------

def test_flow_convention_share():
    # Требование README: доля кусков, где порядок отрисовки идёт вниз по рельефу
    # (конец куска ниже начала); None, если проверять нечего.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    def line_at(y0, y1):
        pts = [(site[0] - 500, y0 + (y1 - y0) * k / 10) for k in range(11)]
        return list(zip(*inv.transform([p[0] for p in pts], [p[1] for p in pts])))

    good = make("G", line_at(site[1] + 500, site[1] - 500))    # вниз по рельефу
    bad = make("B", line_at(site[1] - 500, site[1] + 500))     # против

    def fn(x, y):
        return -(y - site[1]) * 0.01   # высота падает к северу

    grid = Grid(site, fn)
    share = water.flow_convention_share([good, bad], grid, epsg)
    assert share == 0.5

    assert water.flow_convention_share([good], None, epsg) is None   # нет DEM


# ---------- measure_water: сортировка и фильтр ----------

def test_measure_water_sorts_by_distance_and_filters_far():
    # Требование README: «ближайшие водотоки» — результат по расстоянию;
    # вода дальше мезо-охвата (8 км) не попадает в выдачу.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    def line(x0, x1, y):
        pts = [(x0 + (x1 - x0) * k / 10, y) for k in range(11)]
        return list(zip(*inv.transform([p[0] for p in pts], [p[1] for p in pts])))

    near = make("Near", line(site[0] - 500, site[0] + 500, site[1] + 300), osm_id=1)
    far = make("Far", line(site[0] - 500, site[0] + 500, site[1] + 12000), osm_id=2)
    payload = {"elements": []}   # пусто: подаём линии напрямую нельзя, поэтому
    # используем merge-путь: собираем фичи и меряем вручную через measure_water нельзя
    # без payload — проверяем через measure_feature фильтр по мезо-радиусу.
    m_near = water.measure_feature(near, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    m_far = water.measure_feature(far, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m_near is not None
    assert m_far is None          # дальше 8 км — не измеряется
    assert m_near.nearest_m == pytest.approx(300, rel=0.1)
>>>

<<<FILE bugs.json
{
  "test_merge_attaches_piece_to_head_of_chain": "merge_by_name пришивает куски только к хвосту цепочки (сравнивает tail с cand[0]/cand[-1]); кусок, примыкающий к НАЧАЛУ цепочки, не приклеивается и откалывается в отдельную линию, хотя docstring обещает сшивку «по ближайшим концам».",
  "test_outflow_visible_computed_from_site": "_line_of_sight для видимости ухода воды вызывается со стартом np.zeros(2) — началом координат UTM, а не с участка (site_xy). На реальном DEM там NaN, поэтому outflow_visible всегда None; требование README — видимость ИЗ ТОЧКИ с глазом 2 м."
}
>>>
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
    b = make("R", [(-0.090, 51.50), (-0.089, 51.50)])   # ~700 м разрыв
    out = water.merge_by_name([a, b])
    assert len(out) == 2
    assert all(m.ways == 1 for m in out)


# ---------- скрытая вода / тип ----------

def test_hidden_culvert_kind():
    # Требование README: culvert/covered/underground → kind: culvert (скрытая вода).
    f = make("Fleet", [(-0.10, 51.51), (-0.099, 51.51)],
             tags={"waterway": "river", "tunnel": "culvert"})
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0995, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=-0.0995, epsg=32630, grid=None)
    assert m is not None
    assert m.kind == "culvert"


# ---------- направление течения по рельефу ----------

def test_flow_direction_from_dem_slope():
    # Требование README: направление течения определяется рельефом, когда тот
    # однозначен; уклон считается вдоль русла.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    coords = [(-0.110 + 0.0005 * k, 51.50) for k in range(30)]
    f = make("R", coords)
    site = np.array(tr.transform(-0.102, 51.50))

    def fn(x, y):
        return (x - site[0]) * 0.01   # 10 м на км к востоку

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.102, epsg=epsg, grid=grid)
    assert m is not None
    assert m.dem_slope_m_per_km is not None and m.dem_slope_m_per_km > 0
    assert m.flow_dem_dir == "downstream_toward_start"
    assert m.flow_chosen == "downstream_toward_start"
    assert m.flow_confidence == "high"


def test_dem_slope_is_regression_not_two_points():
    # Требование (docstring): уклон по рельефу — регрессия высот по длине, а не две
    # точки. Русло с шумом, но явным общим падением: знак регрессии должен быть верным.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    coords = [(-0.110 + 0.0005 * k, 51.50) for k in range(30)]
    f = make("R", coords)
    site = np.array(tr.transform(-0.102, 51.50))
    rng = np.random.default_rng(7)

    def fn(x, y):
        return -(x - site[0]) * 0.02 + float(rng.uniform(-1, 1))

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.102, epsg=epsg, grid=grid)
    assert m.dem_slope_m_per_km is not None
    assert m.dem_slope_m_per_km < 0
    assert m.flow_dem_dir == "downstream_toward_end"


# ---------- 來水 / 去水 ----------

def test_in_out_mountains_opposite_sides():
    # Требование README: 來水/去水 — азимуты входа и выхода из круга 2 км → горы.
    # Река идёт с юга на север через участок: вход на юге (午), выход на севере (子).
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    line = [(site[0], site[1] - 3000 + 100 * k) for k in range(61)]
    lons, lats = inv.transform([p[0] for p in line], [p[1] for p in line])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None
    assert m.in_mountain != m.out_mountain
    assert m.in_mountain == "午"
    assert m.out_mountain == "子"


# ---------- обнимает / отворачивается ----------

def test_bend_inner_when_site_inside_curve():
    # Требование README: inner — участок внутри изгиба (со стороны центра кривизны);
    # радиус кривизны в метрах.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    R = 1000.0
    angles = np.linspace(math.radians(200), math.radians(340), 40)
    pts = np.column_stack([site[0] + R * np.cos(angles), site[1] + R * np.sin(angles)])
    lons, lats = inv.transform(pts[:, 0], pts[:, 1])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(R, rel=0.15)


def test_bend_outer_when_site_outside_curve():
    # Требование README: outer — участок снаружи изгиба (как Темза у Сити).
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    R = 1000.0
    center = site + np.array([2000.0, 0.0])
    angles = np.linspace(math.radians(120), math.radians(240), 40)
    pts = np.column_stack([center[0] + R * np.cos(angles), center[1] + R * np.sin(angles)])
    lons, lats = inv.transform(pts[:, 0], pts[:, 1])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None
    assert m.bend == "outer"


def test_straight_segment_at_site():
    # Требование README: прямой участок у участка — радиус кривизны больше 5 км.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    line = [(site[0] - 3000 + 100 * k, site[1]) for k in range(61)]
    lons, lats = inv.transform([p[0] for p in line], [p[1] for p in line])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m.straight_at_site is True


# ---------- водные врата и видимость ----------

def test_outflow_visible_computed_from_site():
    # Требование README: «Видимость ухода воды — прямая видимость по рельефу ИЗ ТОЧКИ
    # с глазом 2 м». Луч должен стартовать с участка, а не из начала координат UTM.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    line = [(site[0], site[1] + 100 * k) for k in range(0, 90)]
    lons, lats = inv.transform([p[0] for p in line], [p[1] for p in line])
    f = make("R", list(zip(lons, lats)))

    def fn(x, y):
        if abs(x) < 1000 and abs(y) < 1000:
            return float("nan")          # вне реального DEM
        if y > site[1] + 4000:
            return 100.0                 # стена на пути к выходу
        return 0.0

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=grid)
    assert m is not None
    assert m.water_mouth is not None
    assert m.outflow_visible is False   # стена должна заслонить выход


def test_water_mouth_closure_index():
    # Требование README: closure_index = 1 − ширина/4 км; узкая долина → ближе к 1.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    line = [(site[0], site[1] + 100 * k) for k in range(0, 90)]
    lons, lats = inv.transform([p[0] for p in line], [p[1] for p in line])
    f = make("R", list(zip(lons, lats)))

    def fn(x, y):
        return 30.0 if abs(x - site[0]) > 300 else 0.0   # борт в 300 м от русла

    grid = Grid(site, fn)
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=grid)
    assert m.water_mouth is not None
    w = m.water_mouth["width_m"]
    assert m.water_mouth["closure_index"] == pytest.approx(1 - w / 4000.0, abs=0.02)
    assert m.water_mouth["closure_index"] > 0.2


# ---------- излучина ----------

def test_loop_site_inside_reported():
    # Требование README: излучина — разрыв между частями русла, разнесёнными по длине
    # ≥1.5 км, и лежит ли участок внутри этой петли.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    pts = []
    pts += [(site[0] - 1000, site[1] - 1500 + 100 * k) for k in range(31)]
    pts += [(site[0] - 1000 + 100 * k, site[1] + 1500) for k in range(21)]
    pts += [(site[0] + 1000, site[1] + 1400 - 100 * k) for k in range(30)]
    lons, lats = inv.transform([p[0] for p in pts], [p[1] for p in pts])
    f = make("R", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m is not None
    assert m.loop is not None
    assert m.loop["site_inside"] is True
    assert m.loop["along_m"] > 1500


# ---------- слияния ----------

def test_confluence_distance_and_mountain():
    # Требование README: слияния — пересечения разных водотоков: расстояние и гора.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    h = [(site[0] - 2000 + 100 * k, site[1] + 1000) for k in range(41)]
    v = [(site[0], site[1] + 2000 - 100 * k) for k in range(41)]
    a = merged("A", list(zip(*inv.transform([p[0] for p in h], [p[1] for p in h]))))
    b = merged("B", list(zip(*inv.transform([p[0] for p in v], [p[1] for p in v]))))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=8000)
    ids = list(res)
    assert len(ids) == 2
    for k in ids:
        assert len(res[k]) == 1
        e = res[k][0]
        assert e["dist_m"] == pytest.approx(1000, rel=0.05)
        assert e["mountain"] == "子"


def test_confluence_beyond_radius_ignored():
    # Требование README: слияния считаются в круге мезо-охвата (8 км).
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    h = [(site[0] - 500 + 100 * k, site[1] + 9000) for k in range(11)]
    v = [(site[0], site[1] + 9500 - 100 * k) for k in range(11)]
    a = merged("A", list(zip(*inv.transform([p[0] for p in h], [p[1] for p in h]))))
    b = merged("B", list(zip(*inv.transform([p[0] for p in v], [p[1] for p in v]))))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=8000)
    assert all(len(v_) == 0 for v_ in res.values())


# ---------- соглашение OSM ↔ рельеф ----------

def test_flow_convention_share():
    # Требование README: доля кусков, где порядок отрисовки идёт вниз по рельефу
    # (конец куска ниже начала); None, если проверять нечего.
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    def line_at(y0, y1):
        pts = [(site[0] - 500, y0 + (y1 - y0) * k / 10) for k in range(11)]
        return list(zip(*inv.transform([p[0] for p in pts], [p[1] for p in pts])))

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
    import pyproj
    epsg = 32630
    tr = pyproj.Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    inv = pyproj.Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    def line(x0, x1, y):
        pts = [(x0 + (x1 - x0) * k / 10, y) for k in range(11)]
        return list(zip(*inv.transform([p[0] for p in pts], [p[1] for p in pts])))

    near = make("Near", line(site[0] - 500, site[0] + 500, site[1] + 300), osm_id=1)
    far = make("Far", line(site[0] - 500, site[0] + 500, site[1] + 12000), osm_id=2)
    m_near = water.measure_feature(near, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    m_far = water.measure_feature(far, site_xy=site, lat=51.50, lon=-0.10, epsg=epsg, grid=None)
    assert m_near is not None
    assert m_far is None
    assert m_near.nearest_m == pytest.approx(300, rel=0.1)
>>>

<<<FILE bugs.json
{
  "test_merge_attaches_piece_to_head_of_chain": "merge_by_name пришивает куски только к хвосту цепочки: сравнивается tail с cand[0]/cand[-1], а кусок, примыкающий к НАЧАЛУ цепочки, не приклеивается и откалывается в отдельную линию, хотя docstring обещает сшивку «по ближайшим концам».",
  "test_outflow_visible_computed_from_site": "_line_of_sight для видимости ухода воды вызывается со стартом np.zeros(2) — началом координат UTM, а не с участка (site_xy). На реальном DEM там NaN, поэтому outflow_visible всегда None; требование README — видимость ИЗ ТОЧКИ с глазом 2 м."
}
>>>
