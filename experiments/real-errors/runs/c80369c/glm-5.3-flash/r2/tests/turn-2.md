<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 18605, "completion_tokens": 8521, "total_tokens": 27126, "prompt_tokens_details": {"cached_tokens": 13440}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00543845, "allowance": 0.00543845, "tokens": {"input": 5165, "output": 8521, "reasoning": 4096, "cache_read": 13440, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований модуля воды (water.py) по документации и смыслу полей.

Требования сформулированы из README, докстрингов и смысла полей WaterMetrics;
тесты не ходят в сеть и не зависят друг от друга.
"""

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def key_of(f):
    return getattr(f, "key", None) or f"osm-{f.osm_type}-{f.osm_id}"


def _fwd():
    from pyproj import Transformer
    return Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)


def _inv(tr, x, y):
    lon, lat = tr.transform(x, y, direction="INVERSE")
    return (lon, lat)


# --- Требование: скрытая вода (culvert/covered/underground) получает kind: culvert ---

def test_culvert_way_gets_culvert_kind():
    # Требование: вода с признаком скрытой (tunnel=culvert) должна получить kind "culvert"
    f = make("Fleet", [(-0.10, 51.51), (-0.099, 51.51)], tags={"tunnel": "culvert"})
    m = water.measure_feature(f, site_xy=np.zeros(2), lat=51.51, lon=-0.10,
                              epsg=32630, grid=None)
    assert m is not None
    assert m.kind == "culvert"


def test_open_river_keeps_river_kind():
    # Требование: обычная река без признаков скрытости не превращается в culvert
    f = make("R", [(-0.10, 51.51), (-0.099, 51.51)])
    m = water.measure_feature(f, site_xy=np.zeros(2), lat=51.51, lon=-0.10,
                              epsg=32630, grid=None)
    assert m.kind == "river"


# --- Требование: у канала и трубы течения нет (правило W4/П4, flow_rule 0) ---

def test_canal_has_no_flow_direction():
    # Требование: у канала течения нет — flow_chosen должен быть None
    f = make("C", [(-0.10, 51.51), (-0.099, 51.51)], kind="canal")
    m = water.measure_feature(f, site_xy=np.zeros(2), lat=51.51, lon=-0.10,
                              epsg=32630, grid=None)
    assert m.flow_chosen is None
    assert m.flow_rule == 0


# --- Требование: прямые линии не получают изгиб (bend) ---

def test_straight_line_no_bend():
    # Требование: если русло прямое (центр кривизны не определён), bend должен быть None
    f = make("S", [(0.0, 0.0), (0.0, 0.01), (0.0, 0.02)])  # строго прямая линия
    m = water.measure_feature(f, site_xy=np.zeros(2), lat=51.5, lon=0.0,
                              epsg=32630, grid=None)
    assert m.bend is None


# --- Требование: слияния ищутся только между разными водотоками ---

def test_no_confluence_with_itself():
    # Требование: одна линия не может иметь слияние сама с собой
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    res = water.find_confluences([a], site_xy=np.zeros(2), epsg=32630, radius_m=5000)
    assert res[key_of(a)] == []


# --- Требование: доля соглашения OSM ↔ рельеф — доля совпавших речных кусков ---

class NorthUpGrid:
    """Высота растёт к северу: 1 м на каждые 10 м по y (в UTM-метрах)."""
    def point_value(self, x, y):
        return float(y) / 10.0


def test_flow_convention_share_counts_only_river_pieces():
    # Требование: доля считается по кускам river/stream, у которых есть высоты обоих концов;
    # озеро и куски без высот не участвуют
    g = NorthUpGrid()
    good = make("R", [(0.0, 0.0), (0.0, 0.001)])      # конец ниже начала (юг ниже) — совпал
    bad = make("Q", [(0.001, 0.0), (0.001, 0.001)])   # конец выше — не совпал
    lake = make("L", [(0.002, 0.0), (0.002, 0.001)], kind="lake")
    share = water.flow_convention_share([good, bad, lake], g, 32630)
    assert share == 0.5


def test_flow_convention_share_none_without_rivers():
    # Требование: если проверять нечего (нет речных кусков с высотами) — None
    assert water.flow_convention_share([], NorthUpGrid(), 32630) is None


# --- Требование: 來水/去水 — азимуты входа и выхода из круга 2 км по течению ---

def test_in_out_mountains_opposite_sides():
    # Требование: река, входящая с запада и уходящая на восток,
    # даёт разные горы входа и выхода
    f = make("R", [(-0.02, 51.50), (0.02, 51.50)])
    m = water.measure_feature(f, site_xy=np.zeros(2), lat=51.50, lon=0.0,
                              epsg=32630, grid=None)
    assert m.in_mountain is not None and m.out_mountain is not None
    assert m.in_mountain != m.out_mountain


# --- Требование: обнимает/отворачивается — сторона относительно центра кривизны ---

def test_bend_inner_when_site_inside_curve():
    # Требование: участок внутри изгиба → bend "inner"; радиус кривизны ≈ радиусу дуги
    # дуга окружности радиусом 1000 м с центром в точке участка (участок внутри)
    tr = _fwd()
    ang = np.linspace(math.radians(200), math.radians(340), 30)
    pts_deg = [_inv(tr, 1000.0 * math.cos(a), 1000.0 * math.sin(a)) for a in ang]
    f = make("B", pts_deg)
    m = water.measure_feature(f, site_xy=np.zeros(2), lat=51.5, lon=0.0,
                              epsg=32630, grid=None)
    assert m.bend == "inner"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.1)


# --- Требование: водные врата — ширина долины до подъёма борта на 20 м ---

def test_mouth_width_measured_to_20m_rise():
    # Требование: ширина — расстояние до подъёма борта на 20 м над точкой выхода
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(45.0))  # борт 45°: 20 м на ~20 м от русла
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    # борт 45° → полширины ≈ 20–70 м (первый шаг 50 м уже выше порога)
    assert 0 < m["width_m"] <= 150
    assert m["width_capped"] is False


def test_mouth_closure_index_in_unit_range():
    # Требование: closure_index — монотонная мера в [0, 1]
    g = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["closure_index"] is not None
    assert 0.0 <= m["closure_index"] < 1.0


def _valley_grid(slope_deg: float = 30.0, n: int = 141, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


# --- Требование: видимость ухода воды — прямая видимость с глазом 2 м ---

class FlatGrid:
    def point_value(self, x, y):
        return 0.0


class WallGrid:
    """Стена высотой 100 м поперёк линии взгляда на расстоянии ~500 м."""
    def point_value(self, x, y):
        return 100.0 if 400.0 < x < 600.0 else 0.0


def test_los_visible_on_flat():
    # Требование: на плоской равнине точка выхода воды видна
    assert water._line_of_sight(FlatGrid(), np.zeros(2), np.array([1000.0, 0.0])) is True


def test_los_blocked_by_ridge():
    # Требование: гора выше линии взгляда (глаз 2 м) закрывает точку выхода
    assert water._line_of_sight(WallGrid(), np.zeros(2), np.array([2000.0, 0.0])) is False


# --- Требование: излучина — русло возвращается к себе; участок внутри петли ---

def test_loop_site_inside_flag():
    # Требование: у излучины сообщается, лежит ли участок внутри петли.
    # П-образная петля вокруг начала координат: ветви x=±500, дно y=-600, верх y=3000.
    left = np.array([[-500.0, y] for y in range(-600, 3001, 100)])
    top = np.array([[x, 3000.0] for x in range(-400, 501, 100)])
    right = np.array([[500.0, y] for y in range(3000, -601, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["site_inside"] is True


def test_loop_site_outside_flag():
    # Требование: если участок вне петли — site_inside False (петля сдвинута на восток)
    left = np.array([[2000.0, y] for y in range(-600, 3001, 100)])
    top = np.array([[2000.0 + x, 3000.0] for x in range(-400, 501, 100)])
    right = np.array([[3000.0, y] for y in range(3000, -601, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["site_inside"] is False


# --- Требование: merge_by_name не склеивает анонимные куски разных рек ---

def test_merge_anonymous_pieces_stay_apart():
    # Требование: анонимные (без имени) куски не склеиваются вовсе
    a = make(None, [(-0.10, 51.50), (-0.099, 51.50)], osm_id=101)
    b = make(None, [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=102)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2
    # и у разных линий должны быть разные id
    ids = {m.key for m in merged}
    assert len(ids) == 2


# --- Требование: ways у каждой склеенной линии — число кусков именно этой линии ---

def test_merge_ways_count_per_line():
    # Требование: поле ways отражает число склеенных кусков данной линии,
    # а сумма ways по всем линиям — число всех кусков
    a = make("R", [(-0.10, 51.50), (-0.0999, 51.50), (-0.0998, 51.50)])   # 3 точки
    b = make("R", [(-0.09981, 51.50), (-0.0997, 51.50)])                  # рядом с a
    c = make("R", [(-0.05, 51.50), (-0.049, 51.50), (-0.048, 51.50)])     # далеко: 3 точки
    merged = water.merge_by_name([a, b, c])
    assert sum(m.ways for m in merged) == 3
    by_len = sorted(merged, key=lambda m: len(m.coords))
    assert by_len[0].ways == 1   # одиночный дальний кусок
    assert by_len[-1].ways == 2  # склейка a+b


# --- Требование: прямая видимость пишется только когда есть водные врата ---

def test_outflow_visible_none_without_mouth():
    # Требование: без сетки рельефа (нет водных врат) outflow_visible не выдумывается
    f = make("R", [(-0.10, 51.51), (-0.099, 51.51)])
    m = water.measure_feature(f, site_xy=np.zeros(2), lat=51.51, lon=-0.10,
                              epsg=32630, grid=None)
    assert m.water_mouth is None
    assert m.outflow_visible is None


# --- Требование: ближайшее расстояние — до ломаной русла, метры ---

def test_nearest_distance_to_polyline_not_endpoints():
    # Требование: расстояние считается до ближайшей точки ломаной, а не до концов
    # река проходит в 100 м восточнее участка, концы далеко
    tr = _fwd()
    p1 = _inv(tr, 100.0, -3000.0)
    p2 = _inv(tr, 100.0, 3000.0)
    f = make("R", [p1, p2])
    m = water.measure_feature(f, site_xy=np.zeros(2), lat=51.5, lon=0.0,
                              epsg=32630, grid=None)
    assert m.nearest_m == pytest.approx(100.0, rel=0.15)


# --- Требование: вода дальше мезо-радиуса не измеряется ---

def test_far_water_filtered_out():
    # Требование: объект дальше 8 км от участка не попадает в результат
    tr = _fwd()
    p1 = _inv(tr, 0.0, 9000.0)
    p2 = _inv(tr, 0.0, 12000.0)
    f = make("R", [p1, p2])
    m = water.measure_feature(f, site_xy=np.zeros(2), lat=51.5, lon=0.0,
                              epsg=32630, grid=None)
    assert m is None
>>>

<<<FILE bugs.json
{
  "test_culvert_way_gets_culvert_kind": "measure_feature падает с AttributeError при любом входе: она вызывает tides.status(tags, name, lon, lat), но в модуле geosite.tides нет функции status (README прямо говорит, что приливность не реализована — «нужен отдельный источник, в OSM её нет»). Из-за этого не работает измерение вообще никакой воды, включая скрытую: kind 'culvert' не вычисляется",
  "test_open_river_keeps_river_kind": "measure_feature падает с AttributeError: обращение к несуществующей geosite.tides.status ломает измерение любой воды, обычная река не получает kind 'river'",
  "test_canal_has_no_flow_direction": "measure_feature падает с AttributeError: обращение к несуществующей geosite.tides.status; правило W4 «у канала течения нет» недостижимо, потому что измерение падает раньше",
  "test_straight_line_no_bend": "measure_feature падает с AttributeError: обращение к несуществующей geosite.tides.status; bend для прямой линии не вычисляется",
  "test_in_out_mountains_opposite_sides": "measure_feature падает с AttributeError: обращение к несуществующей geosite.tides.status; поля 來水/去水 (in_mountain/out_mountain) не вычисляются",
  "test_outflow_visible_none_without_mouth": "measure_feature падает с AttributeError: обращение к несуществующей geosite.tides.status; outflow_visible не вычисляется",
  "test_merge_ways_count_per_line": "merge_by_name: ways считается как len(items) - len(rest) на момент разрыва цепочки, а не как число кусков данной линии; для последней линии группы в неё попадают все оставшиеся куски, поэтому одиночный кусок после склейки других получает завышенное ways (3 вместо 1), и сумма ways по линиям больше числа кусков",
  "test_merge_anonymous_pieces_stay_apart": "merge_by_name: анонимные куски группируются по ключу (\"#<osm_id>\", kind), но id/key итоговой MergedLine строится как \"osm--<kind>\" (имя None → пустая строка), поэтому разные анонимные водотоки одного вида получают одинаковый идентификатор — слияния (confluences) и результаты смешиваются между разными безымянными реками"
}
>>>
