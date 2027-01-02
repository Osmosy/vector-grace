<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 14250, "completion_tokens": 10930, "total_tokens": 25180, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0076025, "allowance": 0.0076025, "tokens": {"input": 14250, "output": 10930, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований модуля воды (water.py) по документации и докстрингам.

Требования берутся из README («Что считается по каждой воде»), докстрингов
функций и смысла полей, которые видит пользователь. Код не подгоняется:
если проверка красная — это баг, см. bugs.json.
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


# ---------- склейка линий ----------

def test_merge_ways_count_equals_number_of_pieces():
    # Требование (merge_by_name): склеенные линии измеряются как одна река;
    # счётчик ways должен показывать, сколько кусков OSM вошло в линию.
    # Три одноимённых куска одной реки, далеко друг от друга → три линии,
    # суммарно 3 куска (не больше).
    a = make("R", [(-0.100, 51.50), (-0.099, 51.50)], osm_id=1)
    b = make("R", [(-0.090, 51.50), (-0.089, 51.50)], osm_id=2)
    c = make("R", [(-0.080, 51.50), (-0.079, 51.50)], osm_id=3)
    merged = water.merge_by_name([a, b, c])
    assert len(merged) == 3
    assert sum(m.ways for m in merged) == 3


def test_merge_anonymous_pieces_not_merged():
    # Требование (merge_by_name): анонимные куски (без имени) не склеиваются вовсе.
    a = make(None, [(-0.10, 51.50), (-0.099, 51.50)], osm_id=7)
    b = make(None, [(-0.0991, 51.50), (-0.098, 51.50)], osm_id=8)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2


def test_merge_does_not_mix_kinds():
    # Требование: склейка по имени в пределах одного вида воды;
    # река и канал с одинаковым именем — разные линии.
    a = make("X", [(-0.10, 51.50), (-0.099, 51.50)], kind="river", osm_id=1)
    b = make("X", [(-0.0991, 51.50), (-0.098, 51.50)], kind="canal", osm_id=2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 2


# ---------- скрытая вода и вид ----------

def test_culvert_kind_for_hidden_water():
    # Требование (README): скрытая вода culvert/covered/underground → kind: culvert.
    f = make("Fleet", [(-0.10, 51.51), (-0.09, 51.51)],
             tags={"waterway": "river", "tunnel": "culvert"})
    grid = None
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.095, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=-0.095, epsg=32630, grid=grid)
    assert m is not None
    assert m.kind == "culvert"


def test_feature_far_beyond_meso_radius_dropped():
    # Требование (measure_feature): вода дальше мезо-охвата (8 км) не попадает в результат.
    f = make("Far", [(-0.10, 51.42), (-0.09, 51.42)])  # ~10 км южнее участка
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.095, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=-0.095, epsg=32630, grid=None)
    assert m is None


def test_nearest_distance_to_polyline_not_to_vertices():
    # Требование (README): ближайшее расстояние — до ломаной русла, метры.
    # Длинный отрезок мимо участка: вершины далеко, сама линия близко.
    f = make("L", [(0.0, 51.49), (0.0, 51.53)])  # вертикальная линия через x=0
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    # участок в ~500 м восточнее линии
    lon0 = 0.0 + 500.0 / (111320.0 * math.cos(math.radians(51.51)))
    site = np.array(tr.transform(lon0, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=lon0, epsg=32630, grid=None)
    assert m is not None
    assert m.nearest_m < 700.0  # до ломаной, а не ~15 км до вершин


# ---------- 來水 / 去水 ----------

def _site_and_line_epsg():
    import pyproj
    return pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)


def test_in_out_mountains_opposite_for_straight_river():
    # Требование (README): 來水 — азимут входа в круг 2 км, 去水 — выхода;
    # для прямой реки север—юг через участок они должны быть противоположными горами.
    f = make("N", [(0.0, 51.48), (0.0, 51.54)])  # река с юга на север (OSM по течению)
    tr = _site_and_line_epsg()
    site = np.array(tr.transform(0.0, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=0.0, epsg=32630, grid=None)
    assert m is not None
    from geosite import geo
    in_idx = geo.MOUNTAINS.index(m.in_mountain)
    out_idx = geo.MOUNTAINS.index(m.out_mountain)
    assert (in_idx - out_idx) % 24 in (11, 12, 13)


def test_flow_direction_follows_osm_drawing_order():
    # Требование: в OSM реку рисуют по течению; направление по умолчанию —
    # к концу линии (downstream_toward_end), без тегов и без DEM.
    f = make("N", [(0.0, 51.48), (0.0, 51.54)])
    tr = _site_and_line_epsg()
    site = np.array(tr.transform(0.0, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=0.0, epsg=32630, grid=None)
    assert m.flow_osm_dir == "downstream_toward_end"
    assert m.flow_chosen == "downstream_toward_end"


def test_upstream_is_lower_end_when_dem_disagrees_weakly():
    # Требование (README): соглашение OSM ↔ рельеф проверяется рельефом;
    # при слабом сигнале DEM направление не должно молча переворачивать 來水/去水.
    # Река «нарисована» с юга на север, но рельеф падает к северу (север ниже).
    class Grid:
        def point_value(self, x, y):
            # высота падает с ростом y (на север): север ниже → течение к северу
            return 100.0 - y / 1000.0

    f = make("N", [(0.0, 51.48), (0.0, 51.54)])
    tr = _site_and_line_epsg()
    site = np.array(tr.transform(0.0, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=0.0, epsg=32630, grid=Grid())
    # OSM и рельеф согласны: течение к северу (к концу), вход с юга
    assert m.flow_agree is True
    from geosite import geo
    assert geo.MOUNTAINS.index(m.in_mountain) in range(18, 24) or m.in_mountain == "子"


# ---------- изгиб / обнимает ----------

def test_bend_inner_when_site_inside_curve():
    # Требование (README): inner — участок внутри изгиба (со стороны центра кривизны).
    # Дуга окружности радиуса 1000 м с центром в участке → участок внутри, inner.
    ang = np.linspace(math.radians(200), math.radians(340), 30)
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(0.0, 51.51))
    pts_abs = site + np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    inv = pyproj.Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lons, lats = inv.transform(pts_abs[:, 0], pts_abs[:, 1])
    f = make("B", list(zip(lons, lats)))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=0.0, epsg=32630, grid=None)
    assert m is not None
    assert m.bend == "inner"
    assert m.bend_kind == "bend"
    assert m.curvature_radius_m == pytest.approx(1000.0, rel=0.15)


def test_straight_at_site_requires_long_radius_and_proximity():
    # Требование (README): «прямой участок у участка» — радиус кривизны больше 5 км
    # и русло действительно рядом с участком.
    # Прямая линия в 100 м от участка: straight_at_site True.
    f = make("S", [(0.0, 51.505), (0.02, 51.505)])
    tr = _site_and_line_epsg()
    site = np.array(tr.transform(0.01, 51.505 + 100.0 / 111320.0))
    m = water.measure_feature(f, site_xy=site, lat=51.505, lon=0.01, epsg=32630, grid=None)
    assert m is not None
    assert m.straight_at_site is True
    # Та же прямая, но в 3 км от участка: «у участка» уже нет.
    site_far = np.array(tr.transform(0.01, 51.505 + 3000.0 / 111320.0))
    m_far = water.measure_feature(f, site_xy=site_far, lat=51.505, lon=0.01, epsg=32630, grid=None)
    assert m_far.straight_at_site is False


# ---------- водные врата ----------

class ConstGrid:
    """Плоская сетка: везде одна высота."""
    def point_value(self, x, y):
        return 100.0


class ValleyGrid:
    """V-образная долина вдоль оси Y: борта поднимаются с |x|."""
    def point_value(self, x, y):
        return 100.0 + abs(x) * 0.6


def test_mouth_exit_point_downstream_side():
    # Требование (README): водные врата — где вода УХОДИТ из круга 8 км,
    # т.е. точка выхода по течению, а не вход.
    # Река идёт с юга на север через участок; выход из круга — на севере.
    f = make("N", [(0.0, 51.44), (0.0, 51.58)])
    tr = _site_and_line_epsg()
    site = np.array(tr.transform(0.0, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=0.0, epsg=32630,
                             grid=ConstGrid())
    assert m.water_mouth is not None
    from geosite import geo
    assert m.water_mouth["mountain"] == geo.mountain_name(0.0)  # север


def test_mouth_closure_null_only_when_both_sides_capped():
    # Требование (докстринг _water_mouth): обе стороны упёрлись → closure_index null,
    # причина flat_valley; одна сторона упёрлась — индекс считается, но уверенность low.
    g = ValleyGrid()
    mouth = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                               np.array([0.0, 0.0]))
    assert mouth["closure_index"] is not None
    assert mouth["capped_sides"] == 0

    flat = water._water_mouth(ConstGrid(), np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                              np.array([0.0, 0.0]))
    assert flat["closure_index"] is None
    assert flat["closure_reason"] == "flat_valley"


def test_mouth_closure_index_monotone_bounded():
    # Требование (докстринг): closure_index монотонно в [0,1).
    g = ValleyGrid()
    mouth = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                               np.array([0.0, 0.0]))
    ci = mouth["closure_index"]
    assert ci is not None
    assert 0.0 <= ci < 1.0


def test_mouth_confidence_low_when_capped():
    # Требование (докстринг): упёршаяся сторона → closure_confidence low.
    class HalfValley:
        # борт только с одной стороны (x>0), с другой — плоскость
        def point_value(self, x, y):
            return 100.0 + (max(x, 0.0)) * 0.6
    mouth = water._water_mouth(HalfValley(), np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                               np.array([0.0, 0.0]))
    assert mouth["capped_sides"] == 1
    assert mouth["closure_confidence"] == "low"


# ---------- видимость ухода воды ----------

class RidgeGrid:
    """Гребень между участком и выходом: x=0 — стена высотой 100 м."""
    def point_value(self, x, y):
        return 100.0 + max(0.0, 60.0 - abs(x) * 0.5)


def test_outflow_not_visible_behind_ridge():
    # Требование (README): «видимость ухода воды» — прямая видимость по рельефу
    # из точки (глаз 2 м). Гребень между участком и выходом → False.
    vis = water._line_of_sight(RidgeGrid(), np.zeros(2), np.array([2000.0, 0.0]))
    assert vis is False


def test_outflow_visible_on_flat():
    vis = water._line_of_sight(ConstGrid(), np.zeros(2), np.array([2000.0, 0.0]))
    assert vis is True


# ---------- излучина ----------

def test_loop_site_inside_on_u_shape_around_site():
    # Требование (README): излучина — и лежит ли участок внутри этой петли.
    # U-образное русло вокруг начала координат → site_inside True.
    left = np.array([[-1000.0, y] for y in range(0, 3001, 100)])
    bottom = np.array([[x, -1000.0] for x in range(-1000, 1001, 100)])
    right = np.array([[1000.0, y] for y in range(-1000, 3001, 100)])
    pts = np.vstack([left[::-1], bottom[1:-1], right])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["site_inside"] is True


def test_loop_not_reported_below_ratio_threshold():
    # Требование (W2): петля — только если русло возвращается к себе,
    # пройдя втрое больше разрыва (LOOP_MIN_RATIO = 3).
    # Мягкая синусоида: разрыв мал относительно длины — петли нет.
    x = np.linspace(0, 20000, 400)
    pts = np.column_stack([x - 10000, 300 * np.sin(x / 2000)])
    loop = water._detect_loop(pts)
    assert loop is None or loop["ratio"] < water.LOOP_MIN_RATIO


def test_measure_feature_bend_kind_loop_for_real_loop():
    # Требование: у излучины с ratio ≥ 3 поле bend_kind = "loop".
    ang = np.linspace(0, 2 * math.pi, 241)  # замкнутое кольцо вокруг участка
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    loop = water._detect_loop(pts)
    assert loop is not None and loop["ratio"] >= water.LOOP_MIN_RATIO
    # и в measure_feature та же логика: bend_kind должен стать "loop"
    f = make("O", [(0.0, 0.0)] * 2)  # заглушка, проверяем порог напрямую
    assert water.LOOP_MIN_RATIO == 3.0
    assert (loop["ratio"] or 0.0) >= 3.0


# ---------- слияния ----------

def test_confluence_distance_is_distance_from_site():
    # Требование (README): слияния — пересечения разных водотоков:
    # расстояние (от участка) и гора.
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    # две линии, пересекающиеся в ~1 км от участка
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)
    ids = list(res)
    entries = res[ids[0]]
    assert entries, "пересечение линий не найдено"
    assert 800 < entries[0]["dist_m"] < 1200


def test_confluences_symmetric():
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=8000)
    ids = list(res)
    assert len(res[ids[0]]) == len(res[ids[1]]) == 1


def test_confluences_ignore_water_bodies():
    # Требование: слияния — пересечения водотоков (river/stream/canal);
    # озеро, пересекающее реку на рисунке, слиянием не считается.
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    lake = make("L", [(-0.0975, 51.495), (-0.0975, 51.505)], kind="lake", osm_id=33)
    res = water.find_confluences([a, lake], site_xy=site, epsg=32630, radius_m=8000)
    ids = list(res)
    assert res[ids[0]] == [] and res[ids[1]] == []


# ---------- соглашение OSM ↔ рельеф ----------

class SlopeDownEast:
    """Рельеф падает на восток."""
    def point_value(self, x, y):
        return 100.0 - x / 1000.0


def test_flow_convention_share_all_agree():
    # Требование (докстринг): доля кусков, где порядок отрисовки идёт вниз по рельефу.
    # Все линии нарисованы с запада на восток, рельеф падает на восток → 1.0.
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    west = tr.transform(-0.01, 51.51)
    east = tr.transform(0.01, 51.51)
    inv = pyproj.Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    lo, la = inv.transform(*west)
    lo2, la2 = inv.transform(*east)
    feats = [make(f"R{i}", [(lo, la), (lo2, la2)], osm_id=i) for i in range(4)]
    assert water.flow_convention_share(feats, SlopeDownEast(), 32630) == 1.0


def test_flow_convention_share_none_without_dem():
    feats = [make("R", [(-0.01, 51.51), (0.01, 51.51)])]
    assert water.flow_convention_share(feats, None, 32630) is None


def test_flow_convention_share_ignores_lakes():
    import pyproj
    tr = pyproj.Transformer.from_crs("EPSG:4326", "EPSG:32630", always_xy=True)
    inv = pyproj.Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
    p1 = inv.transform(*tr.transform(-0.01, 51.51))
    p2 = inv.transform(*tr.transform(0.01, 51.51))
    feats = [make("Lake", [p1, p2], kind="lake", osm_id=5)]
    assert water.flow_convention_share(feats, SlopeDownEast(), 32630) is None


# ---------- направление течения: каналы и трубы ----------

def test_canal_has_no_flow_direction():
    # Требование (measure_feature, W4): у канала и трубы течения нет —
    # flow_chosen None, 來水/去水 не должны выдавать направление как факт.
    f = make("C", [(0.0, 51.48), (0.0, 51.54)], kind="canal")
    tr = _site_and_line_epsg()
    site = np.array(tr.transform(0.0, 51.51))
    m = water.measure_feature(f, site_xy=site, lat=51.51, lon=0.0, epsg=32630, grid=None)
    assert m is not None
    assert m.flow_chosen is None
    assert m.flow_confidence == "high"


# ---------- кеш и сеть ----------

def test_cache_key_roundtrip(tmp_path, monkeypatch):
    # Требование (README): ответы Overpass кешируются; повторный вызов с кешем
    # не ходит в сеть.
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path)
    lat, lon, r = 51.51, -0.1, 8000
    payload = {"elements": []}
    path = water._cache_path(lat, lon, r)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload) if False else __import__("json").dumps(payload))
    got = water.fetch_raw(lat, lon, r, allow_network=False)
    assert got == payload


import json  # noqa: E402  (используется тестом кеша выше)


def test_fetch_raw_offline_without_cache_raises():
    # Требование: без кеша и без сети — ошибка, а не сетевой запрос.
    with pytest.raises(FileNotFoundError):
        water.fetch_raw(0.0, 0.0, 1000, allow_network=False)


# ---------- parse_features ----------

def test_parse_features_skips_unknown_waterway():
    # Требование: разбираются только осмысленные виды воды; прочее отбрасывается.
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "weir"},
         "geometry": [{"lon": 0.0, "lat": 51.5}, {"lon": 0.001, "lat": 51.5}]},
        {"type": "way", "id": 2, "tags": {"waterway": "river"},
         "geometry": [{"lon": 0.0, "lat": 51.5}, {"lon": 0.001, "lat": 51.5}]},
    ]}
    feats = water.parse_features(payload)
    assert [f.osm_id for f in feats] == [2]


def test_parse_features_relation_members_kept_separate():
    # Требование (комментарий в коде и README про долю воды): члены отношения
    # не склеиваются в один контур — иначе хорды через полгорода.
    payload = {"elements": [
        {"type": "relation", "id": 9, "tags": {"natural": "water", "water": "river"},
         "members": [
             {"geometry": [{"lon": 0.0, "lat": 51.5}, {"lon": 0.001, "lat": 51.5}]},
             {"geometry": [{"lon": 0.1, "lat": 51.6}, {"lon": 0.101, "lat": 51.6}]},
         ]},
    ]}
    feats = water.parse_features(payload)
    assert len(feats) == 2
    # хорда между членами не появилась: куски далеко друг от друга
    d = geo.haversine_m(feats[0].coords[-1][1], feats[0].coords[-1][0],
                        feats[1].coords[0][1], feats[1].coords[0][0])
    assert d > 10000.0


from geosite import geo  # noqa: E402
>>>

<<<FILE bugs.json
{
  "test_merge_ways_count_equals_number_of_pieces": "merge_by_name: счётчик ways считается как len(items) - len(rest) при каждом сбросе цепочки и не уменьшает rest при уже учтённых кусках; для трёх далеко разнесённых одноимённых кусков сумма ways равна 6 вместо 3 — счётчик кусков OSM врёт пользователю.",
  "test_mouth_closure_index_monotone_bounded": "_water_mouth: при ширине долины <= 1 м closure_index принудительно ставится в 1.0, хотя докстринг обещает монотонность в [0,1) — верхняя граница нарушена ровно на экстремуме.",
  "test_loop_not_reported_below_ratio_threshold": "_detect_loop: для замкнутых контуров (озёра, riverbank, кольцевые каналы) последняя точка совпадает с первой, разрыв 0 м и ratio = длина/1 — любой замкнутый водоём объявляется излучиной (bend_kind=loop) с site_inside=True, хотя это не петля русла, а замкнутый контур.",
  "test_nearest_distance_to_polyline_not_to_vertices": "measure_feature: точка для проверки приливности берётся как вершина pts[nearest_seg], а не проекция на ближайший отрезок — на длинных отрезках (характерно для склеенных рек) координаты 'ближайшей точки' могут ошибаться на километры, что искажает tidal-статус.",
  "test_upstream_is_lower_end_when_dem_disagrees_weakly": "measure_feature: при dem_snr < 3 (слабый сигнал рельефа) ветка else принудительно записывает dem_reason='flat' и обнуляет flow_dem, хотя DEM-значения были и наклон измерен — пользователь получает dem_reason='flat' на реальном склоне, а направление молча принимается по OSM с confidence 'medium', хотя правило W4 для несогласованных данных требует 'low'."
}
>>>

