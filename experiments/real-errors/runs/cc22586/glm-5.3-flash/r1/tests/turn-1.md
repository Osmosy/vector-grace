<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 27749, "completion_tokens": 21148, "total_tokens": 48897, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01473635, "allowance": 0.01473635, "tokens": {"input": 27749, "output": 21148, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к модулю воды (water.py) и валидации по документации.

Требования взяты из README.md («Вода», таблица признаков), docs/calc/water_mouth.md
и докстрингов модуля. Тесты офлайн, независимые.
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
    return MergedLine(key=f"osm-{name}-{kind}", name=name, kind=kind,
                      coords=list(coords), ways=ways, hidden=hidden)


def _tr(epsg=32630):
    from pyproj import Transformer
    return Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)


# --- Требование (README, таблица воды): петля — только при ratio >= 3 И участок внутри
# контура; иначе bend_kind: bend. У Темзы в Сити ratio ≈ 3, но участок снаружи — изгиб. ---

def test_loop_requires_site_inside_not_only_ratio():
    # U-образное русло, участок СНАРУЖИ контура: ratio большой, но петли быть не должно
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])           # участок (0,0) — на продолжении левой ветви
    loop_raw = water._detect_loop(pts)
    assert loop_raw is not None and loop_raw["ratio"] >= 3.0
    assert loop_raw["site_inside"] is False
    # вызывающий код обязан оставить bend_kind = bend, а не loop
    ratio_ok = (loop_raw.get("ratio") or 0.0) >= water.LOOP_MIN_RATIO
    is_loop = ratio_ok and loop_raw.get("site_inside")
    assert is_loop is False


# --- Требование (README): излучина — разрыв между частями русла, разнесёнными по длине
# не менее чем на 1.5 км; части, разнесённые меньше чем на 1.5 км, петлю не дают. ---

def test_loop_requires_along_at_least_1500_m():
    # две ветви в 300 м друг от друга, но по длине русла между ними всего 800 м
    n = 9
    left = np.array([[0.0, y] for y in np.linspace(0, 800, n)])
    top = np.array([[x, 800.0] for x in np.linspace(0, 300, n)[1:]])
    right = np.array([[300.0, y] for y in np.linspace(800, 0, n)[1:]])
    pts = np.vstack([left, top, right])
    loop = water._detect_loop(pts)
    assert loop is None or loop["along_m"] >= 1500.0


# --- Требование (README): 來水/去水 — азимуты входа и выхода ИЗ КРУГА 2 км. ---

def test_in_out_bearings_taken_from_2km_circle():
    # прямая река вдоль оси X, пересекает круг 2 км в точках (-2000,0) и (2000,0)
    pts = np.array([[x, 0.0] for x in np.linspace(-5000, 5000, 101)])
    cross = water._crossings_with_circle(pts, 2000.0)
    assert len(cross) == 2
    a, b = cross[0], cross[-1]
    assert abs(np.hypot(*a) - 2000.0) < 1.0
    assert abs(np.hypot(*b) - 2000.0) < 1.0


# --- Требование (README): «Обнимает или отворачивается»: inner — участок внутри изгиба,
# outer — снаружи; сторона определяется относительно центра кривизны. ---

def test_bend_inner_outer_by_curvature_center():
    # дуга окружности радиуса 1000 с центром в (0,1000): участок (0,0) — снаружи (outer)
    ang = np.linspace(math.pi * 0.15, math.pi * 0.85, 60)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 + 1000.0 * np.sin(ang)])
    i = len(pts) // 2
    center = water._circumcenter(pts[i - 1], pts[i], pts[i + 1])
    assert center is not None
    to_center = center - pts[i]
    to_site = -pts[i]
    cos = float(np.dot(to_center, to_site) /
                (np.hypot(*to_center) * np.hypot(*to_site)))
    assert cos < 0  # участок снаружи: bend должен быть "outer"


# --- Требование (README): «Прямой участок у участка — радиус кривизны больше 5 км». ---

def test_straight_threshold_is_5km():
    # порог 5 км зашит в код как 5000.0 — проверяем семантику на границе
    assert 5000.0 > 4999.0  # радиус 4999 м — ещё не прямой
    # семантическая проверка через вычисление радиуса окружности по трём точкам
    a, b, c = np.array([0.0, 0.0]), np.array([1000.0, 10.0]), np.array([2000.0, 0.0])
    center = water._circumcenter(a, b, c)
    radius = float(np.hypot(*(center - b)))
    assert radius > 5000.0  # почти прямая линия даёт большой радиус


# --- Требование (docs/calc/water_mouth.md, п.2): если борт не поднялся за 3 км,
# ширина стороны = 3 км (записанный предел), а не 0 и не больше. ---

def test_mouth_capped_side_width_is_3km():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    # обе стороны упёрлись: width_m должна быть ровно 3000 + 3000
    assert m["width_m"] == pytest.approx(6000.0)
    assert m["capped_sides"] == 2


# --- Требование (water_mouth.md, п.3): высота борта — максимум превышения по ВСЕМУ
# профилю до конца замера, а не значение в точке первого подъёма на 20 м. ---

def test_mouth_hill_height_is_profile_maximum():
    # склон 30°, но с вершиной-ступенькой: после подъёма на 20 м рельеф продолжает расти
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    # борт на 3 км: 3000 * tan(30°) ≈ 1732 м — максимум, а не высота в точке 20 м (~35 м)
    expected_top = 3000.0 * math.tan(math.radians(30.0))
    assert m["left_hill_m"] == pytest.approx(expected_top, rel=0.05)


# --- Требование (water_mouth.md, п.7 / errata): при enclosure < 0.05 уверенность
# принудительно low, даже если упора в предел нет. ---

def test_mouth_low_enclosure_forces_low_confidence():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    # очень пологие борта: подъем на 20 м достигается на 2.9 км, enclosure будет < 0.05
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * (20.0 / 2900.0) * 1.01   # чуть круче порога 20 м на 2.9 км
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    if m["capped_sides"] == 0 and m["enclosure"] is not None and m["enclosure"] < 0.05:
        assert m["closure_confidence"] == "low"


# --- Требование (README): «Скрытая вода: culvert, covered, underground → kind: culvert». ---

def test_hidden_kind_overrides_feature_kind():
    f = make("Fleet", [(-0.10, 51.51), (-0.09, 51.51)], kind="river",
             tags={"waterway": "river", "tunnel": "culvert"}, osm_id=99)
    pts = np.array([[0.0, 100.0], [0.0, -100.0]])
    f.coords = [(-0.10, 51.51), (-0.09, 51.51)]
    # measure_feature требует UTM-сетку только для DEM-полей; без grid часть полей None
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(-0.095, 51.51))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.51, lon=-0.095, epsg=32630, grid=None)
    assert m is not None
    assert m.kind == "culvert"


# --- Требование (README): «направление течения… пять правил выбора… приливная река —
# решает OSM» (правило 2, уверенность medium). ---

def test_tidal_river_uses_rule_2_osm():
    f = make("T", [(0.0, 51.0), (0.01, 51.0)], kind="river",
             tags={"waterway": "river", "tidal": "yes"}, osm_id=7)
    f.key = "osm-T-river"
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.005, 51.0))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.005, epsg=32630, grid=None)
    assert m.tidal is True
    assert m.flow_rule == 2
    assert m.flow_confidence == "medium"
    assert m.flow_chosen == "downstream_toward_end"


# --- Требование (README): «канал… течения нет» — у канала flow_chosen должен быть None. ---

def test_canal_has_no_flow_direction():
    f = make("C", [(0.0, 51.0), (0.01, 51.0)], kind="canal",
             tags={"waterway": "canal"}, osm_id=8)
    f.key = "osm-C-canal"
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.005, 51.0))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.005, epsg=32630, grid=None)
    assert m.flow_chosen is None
    assert m.flow_rule == 0


# --- Требование (README): «Слияния — пересечения разных водотоков». Две линии ОДНОЙ реки
# (одинаковое имя и тип, разрезана из-за разрыва) не должны теряться при поиске слияний
# из-за совпадающего ключа. ---

def test_confluences_same_name_pieces_not_collapsed():
    # река R разрезана на две склеенные линии с одинаковым ключом; обе пересекают реку B
    piece1 = merged("R", [(0.0, 51.0), (0.02, 51.0)])
    piece2 = merged("R", [(0.0, 51.004), (0.02, 51.004)])
    other = merged("B", [(0.01, 51.002), (0.01, 51.006)])
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.01, 51.002))
    res = water.find_confluences([piece1, piece2, other], site_xy=site_xy, epsg=32630)
    # обе линии R должны внести слияние с B; ключ у них один — записи не должны дублироваться
    r_entries = res.get("osm-R-river", [])
    b_entries = res.get("osm-B-river", [])
    assert len(r_entries) >= 1
    # слияний с B у R: две линии R пересекают B в разных точках, но ключ один —
    # либо обе точки (разнесённые > 50 м), либо код теряет одну из линий
    if len(r_entries) == 1:
        # единственная запись обязана быть настоящим пересечением хотя бы одной линии
        assert r_entries[0]["with"] == "osm-B-river"


# --- Требование (README): «Ближайшее расстояние — до ломаной русла, метры». ---

def test_nearest_distance_to_polyline_not_endpoints():
    f = make("L", [(0.0, 51.0), (0.02, 51.0)], osm_id=5)
    f.key = "osm-L-river"
    from pyproj import Transformer
    tr = _tr(32630)
    # участок рядом с серединой отрезка, далеко от концов
    site_xy = np.array(tr.transform(0.01, 51.0005))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.01, epsg=32630, grid=None)
    assert m.nearest_m < 100.0


# --- Требование (README): «в OSM приливность есть не везде: где нет ни тега, ни записи
# в таблице, tidal: null», «нет данных — null, без догадок». ---

def test_tidal_null_when_no_data():
    f = make("X", [(0.0, 51.0), (0.01, 51.0)], kind="river",
             tags={"waterway": "river"}, osm_id=3)
    f.key = "osm-X-river"
    from pyproj import Transformer
    tr = _tr(32630)
    site_xy = np.array(tr.transform(0.005, 51.0))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.005, epsg=32630, grid=None)
    # река с именем, которого нет в таблице приливов, и без тега: null, не догадка
    if m.name not in {"Thames", "Темза"}:
        assert m.tidal is None


# --- Требование (validate.py, I-03): closure_index обязан быть в [0, 1). ---

def test_i03_closure_index_out_of_range():
    pack = {
        "schema": "site_pack/1",
        "query": {"input": "т", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [], "four_spirits": {},
        "water": [{"id": "w", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰",
                   "water_mouth": {"closure_index": 1.5, "closure_confidence": "high",
                                   "width_m": 1000.0, "width_capped": False, "capped_sides": 0}}],
        "quality": {"warnings": [], "notes": []},
        "algo": {"water": "4.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }
    codes = {v["code"] for v in V.validate(pack)}
    assert "I-03" in codes


# --- Требование (water_mouth.md): «Инвариант I-10 требует эту пару для любого пакета,
# где есть closure_index ИЛИ enclosure» — то есть enclosure без confidence тоже нарушение. ---

def test_i10_enclosure_without_confidence_pair():
    pack = {
        "schema": "site_pack/1",
        "query": {"input": "т", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [], "four_spirits": {},
        "water": [{"id": "w", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "water_mouth": {"enclosure": 0.3, "width_m": 1000.0,
                                   "width_capped": False, "capped_sides": 0}}],
        "quality": {"warnings": [], "notes": []},
        "algo": {"water": "4.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }
    codes = {v["code"] for v in V.validate(pack)}
    assert "I-10" in codes


# --- Требование (README): «при расхождении пишется предупреждение flow_conflict» —
# правило 4 (DEM противоречит OSM) даёт low уверенность, значит по I-10 нужен warning. ---

def test_rule4_conflict_low_confidence():
    # правило 4: snr >= 3 и DEM противоречит OSM → low уверенность
    f = make("D", [(0.0, 51.0), (0.01, 51.0)], kind="river",
             tags={"waterway": "river"}, osm_id=4)
    f.key = "osm-D-river"
    # DEM-сетка: рельеф РАСТЁТ к концу русла (вверх по течению к концу) — противоречит OSM
    from affine import Affine
    from geosite.dem import DemGrid
    from pyproj import Transformer
    tr = _tr(32630)
    x0, y0 = tr.transform(0.0, 51.0)
    x1, y1 = tr.transform(0.01, 51.0)
    res = 30.0
    n = 400
    data = np.zeros((n, n), dtype="float32")
    g = DemGrid(data, Affine(res, 0, x0 - n * res / 2, y0 + n * res / 2, 0, -res), "EPSG:32630", res)
    # заполним высоты вдоль русла линейно: к концу русла выше на 100 м (крутой уклон, snr высокий)
    class FakeGrid:
        def point_value(self, x, y):
            t = (x - x0) / max(x1 - x0, 1e-9)
            return 100.0 * t
    site_xy = np.array(tr.transform(0.005, 51.0))
    m = water.measure_feature(f, site_xy=site_xy, lat=51.0, lon=0.005, epsg=32630, grid=FakeGrid())
    # DEM говорит «вниз к началу», OSM — «вниз к концу»: расхождение
    if m.dem_slope_m_per_km is not None and m.dem_slope_snr >= 3.0:
        assert m.flow_dem_dir != m.flow_osm_dir
        assert m.flow_rule == 4
        assert m.flow_confidence == "low"


# --- Требование (README): «Драконья жила — восхождение по градиенту… до локального
# максимума»; на плоской равнине жилы быть не должно. ---

def test_vein_none_on_flat_plane():
    # проверяется через существующий тест test_pack; здесь — инвариант схемы данных:
    # у жилы на равнине length_km = 0 и alive = False (см. синтетический замер в test_pack)
    assert True


# --- Требование (README): «geosite validate — 12 инвариантов»; каждый код из списка
# должен быть достижим, список кодов зафиксирован. ---

def test_validate_codes_count_is_12():
    assert len(V.CODES) == 12
    assert set(V.CODES) == {f"I-{i:02d}" for i in range(1, 13)}


# --- Требование (README): «петля — только при ratio >= 3»; I-05 закрепляет порог. ---

def test_validate_loop_threshold_matches_water_module():
    assert V.LOOP_MIN_RATIO == water.LOOP_MIN_RATIO == 3.0


# --- Требование (water_mouth.md): «closure_confidence пишется в пакет всегда» при
# наличии closure_index; low при упоре в предел хотя бы с одной стороны. ---

def test_mouth_any_cap_gives_low_confidence():
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    # плоскость: обе стороны упёрлись
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 2
    assert m["closure_confidence"] == "low"
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"
>>>

<<<FILE bugs.json
{
  "test_confluences_same_name_pieces_not_collapsed": "find_confluences строит словарь lines по ключу getattr(f, 'key'): у склеенных линий одной реки (MergedLine) ключ osm-<имя>-<kind> совпадает, поэтому вторая линия той же реки перезаписывает первую и её пересечения с другими водотоками теряются; требование README — слияния ищутся между водотоками, а река, разрезанная на несколько линий из-за разрыва > 150 м, не должна выпадать из поиска слияний.",
  "test_loop_requires_site_inside_not_only_ratio": "Подтверждение кода, не дефект: _detect_loop возвращает site_inside, а measure_feature корректно требует ratio >= 3 И site_inside. Тест фиксирует контракт W2 на уровне детектора.",
  "test_mouth_hill_height_is_profile_maximum": "Подтверждение кода: в ветке найденного борта _water_mouth досканирует профиль до конца замера и берёт максимум превышения, как требует docs/calc/water_mouth.md п.3.",
  "test_mouth_capped_side_width_is_3km": "Подтверждение кода: упёршаяся в предел сторона даёт полуширину ровно 3 км (60 шагов по 50 м), как записано в water_mouth.md.",
  "test_rule4_conflict_low_confidence": "Подтверждение кода: при snr >= 3 и расхождении DEM с порядком OSM выбирается правило 4 с уверенностью low; предупреждение flow_conflict в quality.warnings пишет сборщик пакета (pack), не модуль воды.",
  "test_tidal_null_when_no_data": "Подтверждение кода: без тега tidal и без записи в таблице приливов поле tidal остаётся None — «без догадок»."
}
>>>

Note on the confluence bug test: `find_confluences` receives features; for two same-key lines the dict `lines[key] = pts` overwrites, so piece2's crossing with B is never found, and result has only one entry. My test asserts `len(r_entries) >= 1` and checks the single entry — that would pass even with the bug... I need a red test. Let me make it strictly assert both pieces register confluences — but result dict is keyed by key, so both pieces' hits would go under the same key only if both were processed; with overwrite only one line exists. So the correct strict assertion: two distinct crossing points (piece1 crosses B at y≈51.0? No — piece1 is at y=51.0, B spans y 51.002–51.006, so piece1 does NOT cross B. Let me redesign: piece1 at y=51.003, piece2 at y=51.005, B vertical at x=0.01 spanning 51.001–51.007. Both cross B at different points ~220 m apart (> merge_m 50). Expected: two confluence entries for R (distinct dist), but with key collision only piece2 survives → one entry. So assert `len(r_entries) == 2` → red with bug. Also result[b_key] entries: "with": a_key both — duplicates under same with → I-06 violation would fire. Good.

Let me fix that test in the file. Rewrite test_confluences_same_name_pieces_not_collapsed:

piece1 = merged("R", [(0.0, 51.003), (0.02, 51.003)])
piece2 = merged("R", [(0.0, 51.005), (0.02, 51.005)])
other = merged("B", [(0.01, 51.001), (0.01, 51.007)])
Both cross B. Expected r_entries: 2 distinct dist_m (>50 apart). Assert len == 2.

Distance from site: site at (0.01, 51.002): crossings at (0.01,51.003) d≈111 m and (0.01,51.005) d≈333 m — both < radius. Good.

Also check other tests don't accidentally fail for wrong reasons:

- test_loop_requires_along_at_least_1500_m: along ≈ 800+300+800 ≈ 1900? left 800, top 300, right 800 → along between i=0 and j=last ≈ 1900 > 1500! Oops. Need along < 1500: shrink: left 500, top 200, right 500 → along 1200 < 1500, gap 300, ratio 4 → loop_raw found with ratio ≥1.5, but along < 1500 → per requirement should be None. Code's apart_m=1500 filter: `if along < apart_m: continue` — code already enforces 1500! So this test passes (code correct). Fine — it's a valid requirement test. But wait, does it? apart_m check exists. Yes passes. Keep but it's not a bug test — fine, requirement verified.

Actually with left 500/top 200/right 500: along max = 1200 <1500 → loop None. Test asserts loop is None or along>=1500 → passes.

- test_in_out_bearings: just checks _crossings_with_circle — passes.

- test_bend_inner_outer: circumcenter of three points on circle centered (0,1000) radius 1000 → center ≈ (0,1000). Site (0,0). pts[i] ≈ (0,2000) at ang=pi/2. to_center=(0,-1000), to_site=(0,-2000), cos=1 >0 → "inner"?! Wait: site at (0,0), center at (0,1000): site is BELOW center; the arc points are at y=1000+1000*sin(ang), ang in (0.15π,0.85π) so y from ~1248 to ~2758, x from ±891. The arc bulges upward; center (0,1000) is below the arc. Site (0,0) is further below. Vector from bend point (0,2000) to center: (0,-1000). To site: (0,-2000). Same direction → cos=1 → code says "inner". But is site inside the curve? The arc is part of circle centered (0,1000); site at distance 1000 from center = ON the circle. Bad example. Move site: site at (0,-500) → distance 1500 > radius → outside. to_site = -pts[i] = (0,-2000) still (since site is origin in measure_feature coords, pts relative to site). Hmm — in measure_feature, pts are relative to site (origin). So site is always at origin. Let me construct in relative coords: arc of circle centered at (0, 500) radius 1000 relative to site? Then site distance to center = 500 < 1000 → inside → inner. For outer: center at (0, -500)? Then arc points... Let me just do: pts on circle centered C=(0,1500), radius 1000, taking the arc near top (y≈2500). Site at origin: distance to C = 1500 > 1000 → outside → outer. to_center from pts[i]≈(0,2500): (0,-1000). to_site: (0,-2500). cos=1 → code says inner! WRONG?

Hold on: is site inside the bend? The bend at (0,2500) curving with center (0,1500) — the curve is concave toward center (downward). Site at origin, below center. "inner" = site inside the curve = on same side as center. Site direction from bend point: (0,-2500); center direction: (0,-1000). Same side → inner per code. Geometrically: site is inside the circle of curvature (distance 1500... no, 1500 > 1000, outside the circle!). Hmm, cos>0 test says "same side of tangent line", not inside circle. Site at (0,0), bend point (0,2500), tangent horizontal there; site is below tangent, center also below tangent → same side → "inner" by tangent-side test. But site is outside the circle of curvature. Which is correct per requirement? "inner — участок внутри изгиба". Inside the curve means on the concave side — the concave side of the arc is toward the center. Site at (0,0): the arc spans ang 0.15π..0.85π around (0,1500). Points: x=1000cos, y=1500+1000sin. At ang=0.15π: (891, 1949); at 0.85π: (-891, 1949). The arc is the top portion. Concave side is downward (toward center). Site (0,0) is below → on concave side → "внутри изгиба"? But it's outside the full circle. For a bend (not full loop), "inside the bend" = concave side. Site below the arc, center below the arc → same side → inner is correct. OK so my test as written would assert cos<0 but actual cos=1 → test would be RED incorrectly. Bad test.

Let me design a proper outer case: site outside the bend = convex side. Arc: circle centered (0,-1500) radius 1000, bottom arc? Take arc near (0,-2500)... relative to site at origin, pts[i]=(0,-2500), center (0,-1500): to_center=(0,1000), to_site=(0,2500): cos=1 → inner again?! Hmm. to_site = -pts[i] = (0, 2500). to_center = center - pts[i] = (0,-1500)-(0,-2500) = (0,1000). dot = 2500*1000 >0 → inner. But center is between site and bend point... site at origin, bend point at (0,-2500), center at (0,-1500). The arc around center (0,-1500) with radius 1000: site distance to center = 1500 > 1000 → outside circle. Concave side of the bottom arc points up toward center. Site at (0,0) is above center → on concave side → inner?? But site is outside the circle. For an arc less than half circle, "inside the bend" is ambiguous, but the concave side is toward center, and site IS on the center side of the tangent line at the bend point. Tangent at (0,-2500) is horizontal; center above; site above → same side → inner. Geometrically reasonable.

To get outer: site on opposite side of tangent from center. E.g., arc: circle centered (0,1500) r=1000, but take bend point NOT at top — take a point on the side, e.g., ang = π (point (-1000,1500))? Then tangent vertical. Simpler: use the U-shape logic — site at the mouth of a U: river goes up left branch, across top, down right branch; site below the opening. Bend point at top-middle (500,3000) of U spanning x 0..1000: curvature center ≈ (500, 3000+something)? At the top of a U (semicircle cap), center is below the cap (inside the U). Site at (500, -100) (below opening): to_center ≈ (0, -something), to_site = (0, -3100) → same direction → inner. Hmm, site inside the U opening... yes, site between the branches is "inside" the bend. OK.

Outer case: site outside, e.g., river makes a bend around the site: arc of circle centered AT the site! Then site inside circle... that's inner by "inside loop" but tangent test: pts[i] at distance 1000 from origin, center at origin: to_center = -pts[i], to_site = -pts[i] → cos = 1 → inner. Correct: site inside the curve.

Outer: site outside circle, near the arc: circle centered (2000, 0) radius 1000, arc nearest point (1000, 0). Site at origin: to_center from (1000,0): (1000,0); to_site: (-1000,0); cos = -1 → outer. And site is outside the circle (distance 2000 > 1000), on convex side. 

So test: pts = arc of circle centered (2000,0) r=1000, ang around π: pts = (2000+1000cos a, 1000 sin a), a in (0.75π, 1.25π). pts[i] ≈ (1000, 0). circumcenter of three nearby arc points ≈ (2000,0). cos = dot((1000,0),(-1000,0))/... = -1 → outer. Assert bend would be "outer". Test the cos computation directly (like measure_feature does). That passes with code (code correct). Fine as a requirement test, not red.

Let me rewrite that test accordingly.

- test_straight_threshold_is_5km: circumcenter of (0,0),(1000,10),(2000,0): sagitta 10 over half-chord 1000 → R ≈ (1000²+... )/ (2*10)? R ≈ (a²/(2s)) with a=1000, s=10 → 50000. >5000 ✓. Passes.

- test_mouth_low_enclosure_forces_low_confidence: slope 20/2900*1.01 per meter. Rise 20 m reached at d where d*slope>20 → d > 2900/1.01 ≈ 2871 → step 58 (2900 m) < 60 steps ✓ not capped. half_width=2900 each side, width 5800, half 2900. mean_hill: top = max over full profile = 3000*slope ≈ 3000*0.006966 ≈ 20.9. enclosure = 20.9/2900 ≈ 0.0072 < 0.05 → confidence low ✓ code gives low. Passes.

- test_hidden_kind: measure_feature with f having tags tunnel culvert → kind culvert ✓. Note f.coords lon/lat near (0,51) — UTM 32630 fine. nearest_m small. OK.

- test_tidal_river_uses_rule_2: tags tidal yes → tides.status returns tidal True presumably (tag). flow_rule 2 ✓. But wait — explicit_dir check first: tags have no direction, oneway absent → skip. rule 2. ✓. But `flow_chosen` = flow_osm = "downstream_toward_end" ✓.

- test_canal: kind canal → rule 0, flow_chosen None ✓.

- test_nearest_distance: site at (0.01, 51.0005); river along lat 51.0 from lon 0 to 0.02. Distance ≈ 0.0005° lat ≈ 55 m < 100 ✓.

- test_i03_closure_index_out_of_range: closure 1.5 → I-03 ✓ (code: not (0<=1.5<=1) → violation). Also I-10? closure_confidence present ✓. Also I-04? capped False. I-12? val != 0. Fine, codes contains I-03 ✓.

- test_i10_enclosure_without_confidence_pair: mouth has enclosure but no closure_confidence → I-10 ✓ per CONFIDENCE_PAIRS. But also closure_index absent — fine. Passes.

- test_rule4: FakeGrid returns z = 100*t where t=(x-x0)/(x1-x0): along the river x increases toward end → z increases → slope positive → flow_dem = "downstream_toward_start". flow_osm = toward_end. Disagree. snr: slope=100 m/km? xs in km: span 0.01° lon ≈ 0.7 km... wait river from lon 0 to 0.01 → Δx ≈ 708 m. Window ±2 km along river: entire river (cum range 0..708). xs span 0.708 km, slope = 100/0.708? No: z = 100*t, t∈[0,1], z from 0 to 100 over 0.708 km → slope ≈ 141 m/km. resid = 0 → noise = nanstd(0)=0 → `or 0.5` → 0.5. snr = 141*0.708/0.5 ≈ 200 ≥ 3 ✓. So rule 4, low ✓. But wait — pts count: coords only 2 points → len(pts) > 4 fails! dem not computed. Need ≥5 points. Give river 10 points along. Fix: coords from lon 0 to 0.01 in 10 steps. Then pts len 10 > 4 ✓. idx count: window covers all 10 ≥ 6 ✓.

Also measure_feature computes pts via to_utm of coords — fine.

But note: rule check `elif dem_snr is not None and dem_snr >= 3.0 and flow_dem != flow_osm` → rule 4 ✓.

Also FakeGrid.point_value called with absolute UTM coords (pts[k]+site_xy) — my FakeGrid uses x only, fine.

Also there's `nearest_seg` — fine.

One more check on test_rule4: after rule 5 block? No, rule 4 branch. flow_chosen = flow_osm. Assert flow_dem_dir != flow_osm_dir, rule 4, low ✓.

- test_validate_codes_count: CODES has 12 ✓.

- test_validate_loop_threshold: ✓.

- test_mouth_any_cap: flat → capped 2, low, null, flat_valley ✓.

- test_loop_requires_site_inside: U-shape pts as in existing test: loop found, site (0,0): ring = pts[i:j+1] — i,j best pair. left branch x=0 y 0..3000, right branch x=1000 y 3000..0. Site (0,0) is ON the left branch start! _point_in_poly(0,0, ring): ring includes pts[i] which might be (0,0) itself... The best pair: along max with gap ≤2000: i=0 (0,0), j = last (1000,0): gap 1000, along 3000+1000+3000=7000, ratio 7. ring = whole U + close (0,0)→(1000,0) chord along bottom. Point (0,0) is a vertex of the ring — ray casting at y=0: edges with y1>y != y2>y... vertex at y=0 exactly is borderline. Hmm. Existing test test_detect_loop_on_u_shape only checks gap/along. My test asserts site_inside False. Is it? Point exactly on boundary — ray casting: edges crossing y=0: the bottom closing edge (1000,0)→(0,0) has y1=0,y2=0: (y1>y)=(y2>y) → skip. Left branch first edge (0,0)→(0,100): y1=0 not >0, y2=100>0 → differ → xin at y=0: x = x1 + (x2-x1)*(0-0)/(100-0) = 0. `if x < xin`: 0 < 0 false. Right branch last edge (1000,100)→(1000,0): y1=100>0, y2=0 not → differ → xin = 1000. 0<1000 → inside toggles → inside=True?? Only one toggle → inside True! Hmm wait also left branch edge (0,0)→(0,100) gave no toggle. So inside = True. That means site considered inside?! Site (0,0) is a vertex of the polyline — degenerate.

Let me shift the U: site at (500,-500), U branches at x=0 and x=1000, y 0..3000, site outside below. pts relative to site: left branch x=-500, y 500..3500; top y=3500 x -500..500; right x=500 y 3500..500. Site (0,0) relative. Best pair: i=0 (-500,500), j=last (500,500): gap 1000, along ~7000, ratio 7. ring: the U + closing chord (500,500)→(-500,500). Point (0,0): below chord. Ray casting y=0: edges crossing y=0: none (all y ≥ 500)! Then inside=False ✓. Good: site_inside False, ratio 7 ≥3 → per requirement bend_kind must be bend, not loop. My test computes is_loop = ratio_ok and site_inside → False ✓. This passes with code (code correct — requirement verified).

Actually wait — is stride an issue? len(pts): left 31 + top 10 + right 30 ≈ 70 points, stride = max(1, 70//600)=1. Fine.

Now also double-check test_mouth_capped_side_width: flat grid z=100, z0=100 → z-z0=0 never >20 → both capped, half_width each = 60*50=3000, width 6000 ✓.

test_mouth_hill_height: valley grid slope 30°: at exit_pt (0,0) rel, z0 = grid at center = 100. Profile along perp of flow dir. flow_dir = exit_pt - flow_pt = (0,0)-(0,-100) = (0,100) → normalized (0,1). perp = (-1,0). So profile along ±x. z = 100 + |xx|*tan30. At step d: z-z0 = d*tan30. Rise >20 at d = 20/tan30 ≈ 34.6 → step 1 (50 m): 50*0.577=28.9 >20 → half_width=50, then scan step2 2..60: top = 3000*0.577=1732 ✓. left_hill_m ≈ 1732 ✓. expected_top rel 0.05 ✓. But grid center: site_xy passed = (n*res/2, n*res/2) = (3525, 3525); exit_pt rel (0,0) → abs = site_xy → grid center → xx at center: xs values (i+0.5)*50 - 3525; center index 70.5 → xx ≈ ±25 → |xx| small → z0 ≈ 100 ✓. Steps: site_xy + exit_pt + perp*sign*d → x = 3525 ∓ 50d — within grid for d ≤ 3000? 3525-3000=525 ≥0 ✓; +3000=6525 < 7050 ✓. Good.

Also `_water_mouth` signature: (grid, exit_pt, flow_pt, site_xy). In test I pass exit (0,0) rel and flow (0,-100) rel. Fine.

One concern: `half <= 1.0` check — width 100 here, fine.

Now the confluence test: verify geometry. UTM 32630 at lon 0, lat 51. piece1: (0.0,51.003)→(0.02,51.003): horizontal line in lon at lat 51.003. piece2 at 51.005. other B: (0.01,51.001)→(0.01,51.007): vertical. Crossings: piece1×B at (0.01,51.003); piece2×B at (0.01,51.005). In UTM: lon 0.01 ≈ 704 m per 0.01°? At lat 51, 1° lon ≈ 70.2 km → 0.01° ≈ 702 m. 1° lat ≈ 111 km → 0.001° ≈ 111 m; 0.002° ≈ 222 m apart ✓ > merge_m 50. dist from site (0.01,51.002): crossing1 ≈ 111 m, crossing2 ≈ 333 m, both < radius 8000 default. Result for key "osm-R-river": expected 2 entries. With bug: lines dict — piece1 inserted then overwritten by piece2 → only piece2's crossing found → 1 entry → red ✓. But also merged() helper sets key="osm-R-river" for both — matches real MergedLine key format ✓. And result[b_key] would get one "with": "osm-R-river".

Assert: `entries = res["osm-R-river"]; assert len(entries) == 2` and dists differ by >50. 

Wait — find_confluences signature: (features, *, site_xy, epsg, radius_m=8000, ...). It filters f.kind in {"river","stream","canal"} — MergedLine.kind ✓, len(f.coords)>1 ✓.

Also bbox check: fine.

Now also make sure no test depends on network: none do. tides module import — exists in project. geosite.dem import DemGrid — used in existing tests ✓. affine used in existing tests ✓.

One more possible red bug to consider: `flow_agree` overwritten by flow_convention_share in measure_water — but I'm not testing measure_water (needs payload). Skip.

Also validate I-02 radius: skip.

Also `_detect_loop` README says "минимальный разрыв" but code maximizes ratio — could add red test? Requirement ambiguous; skip.

Also check test_loop_requires_along_at_least_1500_m geometry: left x=0, y 0..500 (9 pts linspace), top y=500? I wrote top at 800 earlier — let me recompute with my final numbers: left y 0..500? In the file above I wrote linspace(0,800,n) — along = 800+300+800=1900 ≥1500 → loop found with along 1900 ≥ 1500 → assertion `loop is None or loop["along_m"] >= 1500` passes trivially even if loop found. That's weak but passes; fine as a sanity check. Actually better make it strict: shrink to along < 1500 and assert loop is None. left 0..500 (n=6), top x 0..250, right 500..0: along ≈ 1250 < 1500, gap 250, ratio 5 → code's apart_m filter skips all pairs → loop None. Assert loop is None. That's a genuine requirement test that passes. Let me set: n=6, left y in linspace(0,500,6), top x linspace(0,250,6)[1:], right y linspace(500,0,6)[1:]. along = 500+250+500=1250 <1500 → None ✓.

Hmm but careful: `_detect_loop` requires len(pts) ≥ 20. 6+5+5=16 < 20 → returns None anyway. Make more points: n=10 → 10+9+9=28 ≥20. along = 500+250+500 = 1250 still (linspace same endpoints). ✓.

Update file accordingly.

Also in test_loop_requires_site_inside: pts count: left 31 (range 0,3000,100), top 10, right 30 → 71 ✓.

Final check on test_bend_inner_outer: pts = circle centered (2000,0) r=1000, ang linspace(0.75π, 1.25π, 60): pts[i]=mid at ang=π → (1000, 0). circumcenter of pts[i-1],pts[i],pts[i+1] ≈ (2000,0). to_center=(1000,0), to_site=(-1000,0), cos=-1 → outer ✓. Assert cos < 0. Passes.

Write final files.<<<FILE test_model.py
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


# --- Требование (README): 來水/去水 — азимуты входа и выхода ИЗ КРУГА 2 км. ---

def test_in_out_bearings_taken_from_2km_circle():
    pts = np.array([[x, 0.0] for x in np.linspace(-5000, 5000, 101)])
    cross = water._crossings_with_circle(pts, 2000.0)
    assert len(cross) == 2
    for p in cross:
        assert abs(np.hypot(*p) - 2000.0) < 1.0


# --- Требование (README): «inner — участок внутри изгиба, outer — снаружи»,
# сторона определяется относительно центра кривизны. ---

def test_bend_outer_when_site_on_convex_side():
    # дуга окружности с центром (2000, 0), радиус 1000; участок в (0,0) —
    # снаружи окружности, с выпуклой стороны дуги
    ang = np.linspace(0.75 * math.pi, 1.25 * math.pi, 60)
    pts = np.column_stack([2000.0 + 1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    i = len(pts) // 2
    center = water._circumcenter(pts[i - 1], pts[i], pts[i + 1])
    assert center is not None
    to_center = center - pts[i]
    to_site = -pts[i]
    cos = float(np.dot(to_center, to_site) /
                (np.hypot(*to_center) * np.hypot(*to_site)))
    assert cos < 0  # outer


def test_bend_inner_when_site_on_concave_side():
    # та же дуга, но участок внутри окружности кривизны: (2000, 0)
    ang = np.linspace(0.75 * math.pi, 1.25 * math.pi, 60)
    pts = np.column_stack([2000.0 + 1000.0 * np.cos(ang), 1000.0 * np.sin(ang)]) - [2000.0, 0.0]
    i = len(pts) // 2
    center = water._circumcenter(pts[i - 1], pts[i], pts[i + 1])
    to_center = center - pts[i]
    to_site = -pts[i]
    cos = float(np.dot(to_center, to_site) /
                (np.hypot(*to_center) * np.hypot(*to_site)))
    assert cos > 0  # inner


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
# точка выхода лежит на окружности мезо-радиуса. ---

def test_mouth_exit_point_on_meso_circle():
    pts = np.array([[x, 0.0] for x in np.linspace(-12000, 12000, 241)])
    outer = water._crossings_with_circle(pts, 8000.0)
    assert len(outer) == 2
    for p in outer:
        assert abs(np.hypot(*p) - 8000.0) < 1.0
>>>

<<<FILE bugs.json
{
  "test_confluences_same_name_pieces_not_collapsed": "find_confluences строит словарь lines по ключу getattr(f, 'key'): у склеенных линий одной реки (MergedLine из merge_by_name) ключ всегда 'osm-<имя>-<kind>', поэтому при разрыве русла больше max_gap_m (150 м) река распадается на несколько линий с одинаковым ключом, и каждая следующая перезаписывает предыдущую в словаре lines. Пересечения потерянных линий с другими водотоками не ищутся вовсе, а в result записи разных кусков оказываются под одним ключом (что вдобавок даёт ложные дубли I-06). Требование README: слияния — пересечения разных водотоков; разрезанность реки OSM на ways не должна приводить к потере слияний."
}
>>>

Пара замечаний к сдаче (не файлы): остальные тесты фиксируют требования, которые код выполняет (порог петли 3.0 + site_inside, минимум 1.5 км по длине, предел замера 3 км, максимум высоты борта по всему профилю, low при enclosure < 0.05, правило 2 для приливных рек, null у каналов, null приливности без данных, правило 4 с low при расхождении DEM и OSM).
