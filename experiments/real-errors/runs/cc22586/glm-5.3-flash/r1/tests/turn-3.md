<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 50047, "completion_tokens": 5234, "total_tokens": 55281, "prompt_tokens_details": {"cached_tokens": 44800}, "completion_tokens_details": {"reasoning_tokens": 97}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00474805, "allowance": 0.00474805, "tokens": {"input": 5247, "output": 5234, "reasoning": 97, "cache_read": 44800, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к модулю воды (water.py) и валидации — по документации.

Требования взяты из README.md (таблица «Что считается по каждой воде»),
docs/calc/water_mouth.md и докстрингов модуля. Тесты офлайн и независимые.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import validate as V
from geosite import water
from geosite.water import Feature, MergedLine


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def merged(name, coords, kind="river", ways=1, hidden=False):
    # ключ как в merge_by_name: osm-<имя>-<kind> — у кусков одной реки он совпадает
    return MergedLine(key=f"osm-{name}-{kind}", name=name, kind=kind,
                      coords=list(coords), ways=ways, hidden=hidden)


def _tr(epsg=32630):
    from pyproj import Transformer
    return Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)


# --- Требование (README, W2): петля — только при ratio >= 3 И участок внутри контура;
# иначе это изгиб (bend), а не петля. ---

def test_loop_requires_site_inside_not_only_ratio():
    # U-образное русло, участок (0,0) — снаружи, ниже устья U
    left = np.array([[-500.0, 500.0 + y] for y in range(0, 3001, 100)])
    top = np.array([[x, 3500.0] for x in np.linspace(-500, 500, 11)[1:]])
    right = np.array([[500.0, y] for y in np.linspace(3500, 500, 31)[1:]])
    pts = np.vstack([left, top, right])
    loop_raw = water._detect_loop(pts)
    assert loop_raw is not None
    assert loop_raw["ratio"] >= water.LOOP_MIN_RATIO
    assert loop_raw["site_inside"] is False
    is_loop = loop_raw["ratio"] >= water.LOOP_MIN_RATIO and loop_raw["site_inside"]
    assert is_loop is False  # bend_kind обязан остаться "bend"


# --- Требование (README): излучина — части русла, разнесённые по длине не менее чем
# на 1.5 км; меньший разбег петли не даёт. ---

def test_loop_requires_along_at_least_1500_m():
    n = 10
    left = np.array([[0.0, y] for y in np.linspace(0, 500, n)])
    top = np.array([[x, 500.0] for x in np.linspace(0, 250, n)[1:]])
    right = np.array([[250.0, y] for y in np.linspace(500, 0, n)[1:]])
    pts = np.vstack([left, top, right])
    assert len(pts) >= 20
    loop = water._detect_loop(pts)
    # вдоль русла между концами ~1250 м < 1500 м — петли быть не должно
    assert loop is None


# --- Требование (README): 來水/去水 — азимуты входа и выхода ИЗ КРУГА 2 км.
# Точки пересечения обязаны лежать на окружности и давать два разных конца
# (вход и выход); вход/выход не должны браться с концов русла. ---

def test_in_out_bearings_taken_from_2km_circle():
    # шаг ~101 м: вершины ломаной не попадают точно на окружность,
    # чтобы не проверять вырожденный случай двойного счёта
    pts = np.array([[x, 0.0] for x in np.linspace(-5000, 5000, 100)])
    cross = water._crossings_with_circle(pts, 2000.0)
    assert len(cross) == 2
    for p in cross:
        assert abs(np.hypot(*p) - 2000.0) < 1.0
    xs = sorted(p[0] for p in cross)
    assert xs[0] == pytest.approx(-2000.0, abs=1.0)
    assert xs[1] == pytest.approx(2000.0, abs=1.0)


# --- Требование (README): «inner — участок внутри изгиба, outer — снаружи»,
# сторона определяется относительно центра кривизны. ---

def test_bend_inner_outer_by_curvature_center():
    # дуга окружности радиуса 1000; проверяем оба случая относительно участка
    ang = np.linspace(0.75 * math.pi, 1.25 * math.pi, 60)

    # (а) участок (0,0) снаружи окружности с центром (2000, 0): выпуклая сторона → outer
    pts = np.column_stack([2000.0 + 1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    i = len(pts) // 2
    center = water._circumcenter(pts[i - 1], pts[i], pts[i + 1])
    assert center is not None
    to_center = center - pts[i]
    to_site = -pts[i]
    cos = float(np.dot(to_center, to_site) /
                (np.hypot(*to_center) * np.hypot(*to_site)))
    assert cos < 0  # outer

    # (б) участок в центре той же окружности: внутри изгиба → inner
    pts2 = pts - [2000.0, 0.0]
    i2 = len(pts2) // 2
    center2 = water._circumcenter(pts2[i2 - 1], pts2[i2], pts2[i2 + 1])
    to_center2 = center2 - pts2[i2]
    to_site2 = -pts2[i2]
    cos2 = float(np.dot(to_center2, to_site2) /
                 (np.hypot(*to_center2) * np.hypot(*to_site2)))
    assert cos2 > 0  # inner


# --- Требование (README): «Прямой участок у участка — радиус кривизны больше 5 км». ---

def test_straight_threshold_is_5km_radius():
    # почти прямая линия: провис 10 м на хорде 2 км даёт радиус ~50 км
    a, b, c = np.array([0.0, 0.0]), np.array([1000.0, 10.0]), np.array([2000.0, 0.0])
    center = water._circumcenter(a, b, c)
    radius = float(np.hypot(*(center - b)))
    assert radius > 5000.0


# --- Требование (water_mouth.md, п.2): борт не поднялся за 3 км → ширина стороны = 3 км
# (записанный предел), не 0 и не больше. ---

def test_mouth_capped_side_width_is_3km():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 2
    assert m["width_m"] == pytest.approx(6000.0)  # 3000 + 3000


# --- Требование (water_mouth.md, п.3): высота борта — максимум превышения по всему
# профилю до конца замера, а не значение в точке первого подъёма на 20 м. ---

def test_mouth_hill_height_is_profile_maximum():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(math.radians(30.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    expected_top = 3000.0 * math.tan(math.radians(30.0))  # борт на пределе замера
    assert m["left_hill_m"] == pytest.approx(expected_top, rel=0.05)
    assert m["left_hill_m"] > 100.0  # явно не высота в точке подъёма на 20 м (~35 м)


# --- Требование (water_mouth.md / errata, П7): при enclosure < 0.05 уверенность
# принудительно low, даже если упора в предел нет. ---

def test_mouth_low_enclosure_forces_low_confidence():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * (20.0 / 2900.0) * 1.01  # порог 20 м достигается до 3 км
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 0
    assert m["enclosure"] is not None and m["enclosure"] < 0.05
    assert m["closure_confidence"] == "low"


# --- Требование (README): «Скрытая вода: culvert, covered, underground → kind: culvert». ---

def test_hidden_kind_overrides_feature_kind():
    f = make("Fleet", [(0.00, 51.51), (0.01, 51.51)], kind="river",
             tags={"waterway": "river", "tunnel": "culvert"}, osm_id=99)
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.005, 51.51))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.51, lon=0.005, epsg=32630, grid=None)
    assert m is not None
    assert m.kind == "culvert"


# --- Требование (README): «направление течения… приливная река — решает OSM»
# (правило 2, уверенность medium). ---

def test_tidal_river_uses_rule_2_osm():
    f = make("T", [(0.000, 51.0), (0.002, 51.0), (0.004, 51.0), (0.006, 51.0),
                   (0.008, 51.0), (0.010, 51.0)], kind="river",
             tags={"waterway": "river", "tidal": "yes"}, osm_id=7)
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.005, 51.0))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.005, epsg=32630, grid=None)
    assert m.tidal is True
    assert m.flow_rule == 2
    assert m.flow_confidence == "medium"
    assert m.flow_chosen == "downstream_toward_end"


# --- Требование (README): у канала течения нет — flow_chosen None, не догадка. ---

def test_canal_has_no_flow_direction():
    f = make("C", [(0.000, 51.0), (0.002, 51.0), (0.004, 51.0), (0.006, 51.0),
                   (0.008, 51.0), (0.010, 51.0)], kind="canal",
             tags={"waterway": "canal"}, osm_id=8)
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.005, 51.0))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.005, epsg=32630, grid=None)
    assert m.flow_chosen is None
    assert m.flow_rule == 0


# --- Требование (README): «Слияния — пересечения разных водотоков». Река, разрезанная
# на несколько линий (разрыв > 150 м), не должна выпадать из поиска слияний из-за
# совпадающего ключа склеенных линий. ---

def test_confluences_same_name_pieces_not_collapsed():
    piece1 = merged("R", [(0.000, 51.003), (0.020, 51.003)])
    piece2 = merged("R", [(0.000, 51.005), (0.020, 51.005)])
    other = merged("B", [(0.010, 51.001), (0.010, 51.007)])
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.010, 51.002))
    res = water.find_confluences([piece1, piece2, other], site_xy=site_xy, epsg=32630)
    entries = res.get("osm-R-river") or []
    # обе линии R пересекают B в двух точках, разнесённых больше merge_m (50 м):
    # слияний у R с B должно быть две записи
    assert len(entries) == 2, f"слияний у R: {len(entries)}"
    dists = sorted(e["dist_m"] for e in entries)
    assert dists[1] - dists[0] > 50.0


# --- Требование (README): «Ближайшее расстояние — до ломаной русла», не до концов. ---

def test_nearest_distance_to_polyline_not_endpoints():
    f = make("L", [(0.000, 51.000), (0.010, 51.000), (0.020, 51.000)], osm_id=5)
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.010, 51.0005))  # у середины среднего отрезка
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.010, epsg=32630, grid=None)
    assert m.nearest_m < 100.0


# --- Требование (README): «где нет ни тега, ни записи в таблице, tidal: null» —
# без догадок. ---

def test_tidal_null_when_no_data():
    f = make("Xyzunknownriver", [(0.000, 51.0), (0.005, 51.0), (0.010, 51.0)],
             kind="river", tags={"waterway": "river"}, osm_id=3)
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.005, 51.0))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.005, epsg=32630, grid=None)
    assert m.tidal is None


# --- Требование (README): при расхождении DEM и OSM — правило 4, уверенность low
# (и по I-10 такой случай требует предупреждения flow_conflict в пакете). ---

def test_rule4_conflict_low_confidence():
    f = make("D", [(0.000, 51.0), (0.002, 51.0), (0.004, 51.0),
                   (0.006, 51.0), (0.008, 51.0), (0.010, 51.0)],
             kind="river", tags={"waterway": "river"}, osm_id=4)

    class FakeGrid:
        # рельеф РАСТЁТ к концу русла: DEM говорит «вниз к началу», OSM — «вниз к концу»
        def point_value(self, x, y):
            return 100.0 * ((x - 0.0) / 700.0)  # x в метрах UTM от начала русла

    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.005, 51.0))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.005, epsg=32630, grid=FakeGrid())
    assert m.dem_slope_m_per_km is not None
    assert m.dem_slope_snr is not None and m.dem_slope_snr >= 3.0
    assert m.flow_dem_dir != m.flow_osm_dir
    assert m.flow_rule == 4
    assert m.flow_confidence == "low"


# --- Требование (README): «geosite validate — 12 инвариантов», список кодов зафиксирован. ---

def test_validate_codes_count_is_12():
    assert len(V.CODES) == 12
    assert set(V.CODES) == {f"I-{i:02d}" for i in range(1, 13)}


# --- Требование (README, W2): порог петли одинаков в модуле воды и в валидаторе (I-05). ---

def test_validate_loop_threshold_matches_water_module():
    assert V.LOOP_MIN_RATIO == water.LOOP_MIN_RATIO == 3.0


# --- Требование (water_mouth.md): «closure_confidence пишется в пакет всегда»:
# обе стороны упёрлись → low, null, flat_valley. ---

def test_mouth_flat_valley_full_contract():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 2
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"
    assert m["closure_confidence"] == "low"
    assert m["width_capped"] is True


# --- Требование (README): «Водные врата — где вода уходит из круга 8 км»:
# точки выхода лежат на окружности мезо-радиуса и их две (вход и выход круга). ---

def test_mouth_exit_point_on_meso_circle():
    # шаг ~100.5 м: вершины не попадают точно на окружность (без вырожденного случая)
    pts = np.array([[x, 0.0] for x in np.linspace(-12000, 12000, 240)])
    outer = water._crossings_with_circle(pts, 8000.0)
    assert len(outer) == 2
    for p in outer:
        assert abs(np.hypot(*p) - 8000.0) < 1.0
    xs = sorted(p[0] for p in outer)
    assert xs[0] == pytest.approx(-8000.0, abs=1.0)
    assert xs[1] == pytest.approx(8000.0, abs=1.0)
>>>

<<<FILE bugs.json
{
  "test_confluences_same_name_pieces_not_collapsed": "find_confluences строит словарь lines по ключу getattr(f, 'key'): у склеенных линий одной реки (MergedLine из merge_by_name) ключ всегда 'osm-<имя>-<kind>'. Если русло разрезано разрывом больше max_gap_m (150 м), merge_by_name возвращает несколько линий с одинаковым ключом, и в find_confluences каждая следующая линия той же реки перезаписывает предыдущую в словаре lines. Пересечения потерянной линии с другими водотоками не ищутся вовсе — слияние пропадает; кроме того, записи в result оказываются под одним ключом, что даёт ложные дубли (нарушение I-06). Требование README: «Слияния — пересечения разных водотоков», а README также объясняет, что реки в OSM разрезаны на ways и потому линии склеиваются перед измерением — разрезанность реки не должна приводить к потере слияний. Ошибка в коде, а не в проверке."
}
>>>
