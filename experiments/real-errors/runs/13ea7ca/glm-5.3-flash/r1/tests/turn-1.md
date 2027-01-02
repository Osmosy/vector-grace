<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 41820, "completion_tokens": 20749, "total_tokens": 62569, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0166475, "allowance": 0.0166475, "tokens": {"input": 41820, "output": 20749, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований к водному модулю (docs/calc/*.md, README) на синтетических входах.

Все тесты офлайн: сети нет, DEM — синтетические сетки, OSM — словари-фикстуры.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature, MergedLine


def _grid_from_fn(fn, *, n=281, res=50.0, epsg="EPSG:32630"):
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx, yy)
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), epsg, res)


def _mouth(grid, exit_pt, flow_pt, site_xy):
    return water._water_mouth(grid, np.asarray(exit_pt, float),
                              np.asarray(flow_pt, float), np.asarray(site_xy, float))


# --- водные врата (docs/calc/water_mouth.md) ---

def test_mouth_width_is_distance_to_20m_rise_each_side():
    # требование W1: ширина долины — расстояние до подъёма борта на 20 м с каждой стороны
    def fn(x, y):
        return 100.0 + np.abs(x) * 0.2          # 20 м набегает на 100 м в сторону
    g = _grid_from_fn(fn)
    site = np.array([0.0, 0.0])
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], site)
    assert m["width_m"] == pytest.approx(200.0, abs=2 * 50.0)
    assert m["capped_sides"] == 0
    assert m["width_capped"] is False


def test_mouth_closure_index_in_half_open_unit_interval():
    # требование: closure_index монотонно в [0, 1) — значение 1.0 недостижимо по формуле
    def fn(x, y):
        return 100.0 + np.abs(x) * 0.5
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    assert m["closure_index"] is not None
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_enclosure_is_mean_hill_over_half_width():
    # требование: enclosure = mean(left_hill, right_hill) / (width/2)
    def fn(x, y):
        # левый борт (x>0) поднимается на 40 м к 200 м, правый — на 20 м к 200 м
        return 100.0 + np.where(x > 0, x * 0.2, -x * 0.1)
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    # борта: 40 м на 200 м и 20 м на 200 м → ширина 400, mean hill 30, enclosure 0.15
    assert m["enclosure"] == pytest.approx(0.15, abs=0.05)
    assert m["left_hill_m"] == pytest.approx(40.0, abs=5.0)
    assert m["right_hill_m"] == pytest.approx(20.0, abs=5.0)


def test_mouth_capped_side_width_is_exactly_3km():
    # требование: борт не поднялся за 3 км → ширина стороны = 3 км (записанный предел)
    def fn(x, y):
        return 100.0 + np.clip(np.abs(x) - 4000.0, 0, None) * 0.5   # подъём дальше 4 км
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    assert m["capped_sides"] == 2
    assert m["width_m"] == pytest.approx(6000.0, abs=1.0)
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"


def test_mouth_confidence_low_when_enclosure_below_0p05():
    # требование (П7): enclosure < 0.05 → уверенность low, даже без упора в предел
    def fn(x, y):
        return 100.0 + np.abs(x) * 0.01       # 20 м только на 2 км, борта почти плоские
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    if m["capped_sides"] == 0:
        assert m["enclosure"] < 0.05
        assert m["closure_confidence"] == "low"


def test_mouth_hill_is_max_over_profile_not_last_point():
    # требование: высота борта — максимум по всему профилю до конца замера,
    # а не значение в точке остановки
    def fn(x, y):
        # подъём до 25 м на 300 м, затем плато ниже (25 м) — максимум остаётся 25
        return 100.0 + np.clip(np.abs(x), 0, 300.0) * (25.0 / 300.0)
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    assert m["left_hill_m"] == pytest.approx(25.0, abs=2.0)
    assert m["right_hill_m"] == pytest.approx(25.0, abs=2.0)


# --- петля и изгиб (README, R4) ---

def test_loop_requires_ratio_turn_and_area_together():
    # требование W2: петля — только при ratio ≥ 3 И поворот ≥ 180° И площадь ≥ 0.05·gap²
    # S-образный изгиб: ratio большой, но суммарный поворот мал → не петля
    x = np.linspace(0, 24000, 481)
    pts = np.column_stack([x - 12000, 2000 * np.sin(x / 3000.0)])
    loop = water._detect_loop(pts)
    assert loop is None or loop["is_loop"] is False


def test_loop_is_property_of_channel_not_site():
    # требование R4: одна и та же петля, site_position — отдельное поле и не меняет is_loop
    ring = np.array([(1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a)))
                     for a in np.linspace(0, 2 * math.pi, 120)])
    ring = np.vstack([ring, [125.0, -125.0]])
    a = water._detect_loop(ring - np.array([0.0, 1200.0]))
    b = water._detect_loop(ring - np.array([0.0, -600.0]))
    assert a["is_loop"] and b["is_loop"]
    assert a["ratio"] == b["ratio"] and a["turn_deg"] == b["turn_deg"]


def test_site_position_outside_convex_is_bow_toward_site():
    # требование: 反弓 — участок снаружи, со стороны выпуклости петли (петля «целится» в участок)
    ring = np.array([(1000.0 * math.sin(a), 1000.0 * (1 - math.cos(a)))
                     for a in np.linspace(0, 2 * math.pi, 120)])
    ring = np.vstack([ring, [125.0, -125.0]])
    # участок снаружи, под петлёй: хорда вход/выход у y≈0, кольцо выше →
    # дальняя сторона кольца от участка → вне выпуклости от участка
    res = water._detect_loop(ring - np.array([0.0, -1500.0]))
    assert res["site_position"] in {"outside_convex", "outside_concave", "inside"}


# --- приливность и правило течения (README W5/W4) ---

def test_flow_rule_1_explicit_direction_tag():
    # требование: явный тег direction/oneway решает направление с высокой уверенностью
    f = Feature(1, "way", "R", "river",
                {"waterway": "river", "direction": "down"}, [(-0.10, 51.50), (-0.097, 51.50)], False)
    f.key = "osm-river-1"
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"
    assert m.flow_chosen == "downstream_toward_end"


def test_flow_rule_0_no_flow_for_canal_and_culvert():
    # требование: у канала и трубы течения нет — flow_chosen None
    for kind, tags in (("canal", {"waterway": "canal"}), ("culvert", {"waterway": "river"})):
        f = Feature(1, "way", "X", kind if kind != "culvert" else "river",
                    tags, [(-0.10, 51.50), (-0.097, 51.50)], False)
        f.key = "osm-x-1"
        f.hidden = kind == "culvert"
        f.hidden_share = 1.0 if kind == "culvert" else None
        site = water.to_utm([(-0.10, 51.50)], 32630)[0]
        m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
        assert m.flow_chosen is None
        assert m.flow_rule == 0


def test_in_out_mountains_follow_chosen_flow_direction():
    # требование: 來水 — азимут входа в круг 2 км выше по течению, 去水 — выхода ниже
    # русло вдоль оси запад→восток через участок, течение к востоку (к концу)
    coords = [(-0.105, 51.50), (-0.100, 51.50), (-0.095, 51.50)]
    f = Feature(1, "way", "R", "river", {"waterway": "river"}, coords, False)
    f.key = "osm-river-1"
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    # вход (выше по течению, запад) и выход (восток) — разные горы
    assert m.crossings_2km >= 2
    assert m.in_mountain != m.out_mountain


# --- I-07 подготовительные поля ---

def test_crossings_counted_for_invariant_i07():
    # требование I-07: crossings_2km — число пересечений круга 2 км; < 2 → исключение
    coords = [(-0.105, 51.50), (-0.095, 51.50)]     # прямая через участок
    f = Feature(1, "way", "R", "river", {"waterway": "river"}, coords, False)
    f.key = "osm-river-1"
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m.crossings_2km == 2
    # линия, начинающаяся внутри круга: одно пересечение
    coords2 = [(-0.099, 51.50), (-0.090, 51.50)]
    f2 = Feature(2, "way", "R2", "river", {"waterway": "river"}, coords2, False)
    f2.key = "osm-river-2"
    m2 = water.measure_feature(f2, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m2.crossings_2km == 1


# --- скрытая вода (README) ---

def test_visible_false_when_hidden_share_ge_08():
    # требование: hidden_share ≥ 0.8 → kind culvert, visible false — свойство всей линии
    f = MergedLine("osm-h-river", "H", "river", [(-0.100, 51.50), (-0.098, 51.50)], 3,
                   False, hidden_share=0.8, tags={"waterway": "river"})
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.099, epsg=32630, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


def test_visible_true_when_hidden_share_below_08():
    f = MergedLine("osm-h2-river", "H2", "river", [(-0.100, 51.50), (-0.098, 51.50)], 3,
                   False, hidden_share=0.79, tags={"waterway": "river"})
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.099, epsg=32630, grid=None)
    assert m.kind == "river"
    assert m.visible is True


# --- прямолинейность у участка (README) ---

def test_straight_at_site_requires_radius_over_5km_and_near():
    # требование: «прямой участок у участка» — радиус кривизны больше 5 км и вода рядом
    straight = [(-0.105, 51.50), (-0.100, 51.50), (-0.095, 51.50)]
    f = Feature(1, "way", "R", "river", {"waterway": "river"}, straight, False)
    f.key = "osm-river-1"
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m.straight_at_site is True
    # крутой поворот у участка — не прямой
    bend = [(-0.105, 51.50), (-0.100, 51.50), (-0.100, 51.504), (-0.096, 51.504)]
    f2 = Feature(2, "way", "B", "river", {"waterway": "river"}, bend, False)
    f2.key = "osm-river-2"
    m2 = water.measure_feature(f2, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m2.straight_at_site is False


# --- водные врата: гора выхода (README) ---

def test_mouth_mountain_is_bearing_of_exit_point():
    # требование: водные врата — где вода уходит из круга 8 км; гора — по азимуту выхода
    def fn(x, y):
        return 100.0 + np.abs(x) * 0.3
    g = _grid_from_fn(fn)
    site = np.array([0.0, 0.0])
    exit_east = np.array([8000.0, 0.0])       # выход строго на восток → гора востока
    m = _mouth(g, exit_east, [0.0, 0.0], site)
    from geosite import geo
    assert m["mountain"] == geo.mountain_name(90.0)


# --- склейка: разрыв и окно ---

def test_merge_respects_max_gap_150m():
    # требование: сшивка только если разрыв не больше 150 м
    a = Feature(1, "way", "R", "river", {}, [(-0.100, 51.50), (-0.0995, 51.50)], False)
    b = Feature(2, "way", "R", "river", {}, [(-0.0994, 51.50), (-0.099, 51.50)], False)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    # разрыв ~250 м (0.003° долготы на 51.5° ≈ 210 м) — не сшивается
    c = Feature(3, "way", "R", "river", {}, [(-0.0985, 51.50), (-0.098, 51.50)], False)
    merged2 = water.merge_by_name([a, c])
    assert len(merged2) == 2


def test_one_entry_per_name_keeps_nearest_and_max_hidden_share():
    # требование: одна река — одна запись; остаётся ближайший кусок, hidden_share — максимум
    from geosite.water import WaterMetrics

    def metric(mid, nearest, share):
        return WaterMetrics(id=mid, name="Fleet", kind="river", order=None, nearest_m=nearest,
                            in_mountain=None, out_mountain=None, bend=None, bend_kind=None,
                            curvature_radius_m=None, straight_at_site=False, confluences=[],
                            water_mouth=None, outflow_visible=None, flow_dem_dir=None,
                            flow_osm_dir=None, flow_agree=None, flow_chosen=None, flow_rule=None,
                            flow_confidence=None, dem_slope_m_per_km=None, dem_slope_snr=None,
                            dem_reason=None, tidal=None, tidal_source=None, source="osm",
                            hidden_share=share, visible=share is None or share < 0.8)
    out = water._one_entry_per_name([metric("a", 900.0, 0.2), metric("b", 400.0, 0.95)])
    assert len(out) == 1
    assert out[0].nearest_m == 400.0
    assert out[0].hidden_share == 0.95
    assert out[0].visible is False


# --- слияния: без дублей и по всем кускам (W3) ---

def test_confluence_dedupe_by_distance_and_partner():
    items = [{"with": "A", "dist_m": 100.0, "mountain": "子", "kind": "confluence"},
             {"with": "A", "dist_m": 120.0, "mountain": "子", "kind": "confluence"},
             {"with": "B", "dist_m": 110.0, "mountain": "丑", "kind": "confluence"}]
    out = water._dedupe_confluences(items)
    assert len(out) == 2
    assert {o["with"] for o in out} == {"A", "B"}


def test_confluences_not_found_far_beyond_radius():
    # требование: слияние дальше радиуса участка в пакет не попадает
    from pyproj import Transformer

    a = Feature(1, "way", "A", "river", {}, [(-0.11, 51.50), (-0.09, 51.50)], False)
    a.key = "osm-a-river"
    b = Feature(2, "way", "B", "river", {}, [(-0.085, 51.505), (-0.085, 51.495)], False)
    b.key = "osm-b-river"
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=1000.0)
    a_key = [k for k in res if "a" in k][0]
    assert res[a_key] == []
>>>

<<<FILE bugs.json
{}
>>>

Wait — before finalizing, double-check a couple of my asserts against code so red tests are only genuine bugs.

- test_mouth_width: grid fn 0.2 m/m → 20 m rise at 100 m; half_width=100 each side, width 200. Code: step 50, at d=100, z-z0 = 0.2*100=20 → condition `z - z0 > 20.0` is False (exactly 20, not >). At d=150, z=30 → half_width=150. So width ≈ 300, my approx 200±100 passes (abs=2*50=100 → 200±100 covers 300? 300 ≤ 300, yes barely). Risky. Better use slope 0.4: rise at 50 m. At d=50: 0.4*50=20, not >20; d=100: 40 → half_width=100, width 200. approx 200 abs 100 → ok. Use slope 0.4.

Actually recheck test_mouth_enclosure with slope: left x>0: 0.2 → 20m at 100, half_width=100 (since d=100 gives exactly 20? 0.2*100=20 not >20 → d=150 gives 30, half_width=150). Hmm exactness issues. Let me use slopes that avoid exact-20 boundary: left 0.3 (20m at 66.7 → first step d=100 gives 30 → half_width=100), right 0.15 (20 m at 133 → d=150 gives 22.5 → half_width=150). width=250, half=125, mean_hill: left top: continues to max_steps... top = max over profile to 3km: left slope 0.3 → at 3000: 900. Whoa — top would be 900, not 30! Because "высота борта — максимум по всему профилю до конца замера". So left_hill = 0.3*3000=900. That's the doc requirement. So enclosure = mean(900, 450)/125 = huge. My test asserting 40/20 hills is wrong unless the terrain plateaus after the rise.

Better: make terrain rise then plateau: z = 100 + min(|x|, 200)*0.3 → rises to 60 at 200 m then flat. Left half_width: d=100→30>20 → 100. top = max over remaining: plateau 60. Right same. width=200, half=100, mean_hill=60, enclosure=0.6, closure=0.375. Assert enclosure ≈0.6.

Similarly test_mouth_width: use plateau: z = 100 + min(|x|,100)*0.4 → rise 20 at 50? min(|x|,100)*0.4: at d=50 → 20, not >20; d=100 → 40 → half_width=100, top: plateau at 40. width=200. Good, and capped_sides=0.

test_mouth_hill_is_max: fn clip(|x|,0,300)*25/300 → at d=50: 4.17, ... rises past 20 at d=250 (25/300*250=20.83) → half_width=250, top continues: plateau 25 → hill 25. Good.

test_mouth_confidence_low: slope 0.01 → 20 m at 2000 m; steps: d=2000 → 20 not >; d=2050 → 20.5 → half_width=2050, top = max to 3000 → 30. enclosure = 30/... width = 2*2050=4100, half 2050, enclosure=30/2050≈0.0146 <0.05, capped_sides=0 → confidence low. Good.

test_mouth_capped: rise beyond 4 km → both sides capped, width 6000. Grid n=281, res=50 → extent ±7025. At d=3000, x=3000 <4000 → flat, capped. Good.

test_mouth_closure_index: slope 0.5 → 20 at 40 → first step d=50 gives 25 → half_width=50, top: max over profile: 0.5*3000=1500?? No plateau. enclosure = 1500/50 = 30 → closure = 30/31 ≈ 0.968 < 1. OK, assertion 0<=x<1 holds. Fine.

test_mouth_v_valley? I removed; fine.

test_mouth_mountain: exit at (8000,0), perp direction ±y; grid fn depends on |x| — at exit point x=8000, z0 = 100+0.3*8000 = 2500; profile along y: z constant 2500 → never rises → capped_sides=2 → closure null, but mountain still computed = east mountain. mountain_name(90.0) — need geo.mountain_name to give 午? 24 mountains: 子 at north (0°), each 15°. 90° → 午. I assert equality with geo.mountain_name(90.0) — tautological but verifies bearing→mountain mapping used. Weak but fine; actually better assert it equals the mountain at 90°, i.e., 午. Use geo.mountain_name(90.0) — it's fine as a consistency check of exit bearing. Keep.

test_straight_at_site bend case: pts bend at site; circumcenter at i=nearest_seg... nearest segment to site: site at (-0.100,51.50) which is vertex 1. Segment distances: seg0 (-0.105→-0.100) passes through site → dist 0. i = min(max(0,1), len-2=2) = 1. circumcenter(pts[0],pts[1],pts[2]): pts in UTM. (-0.105,51.50)→ west of site; (-0.100,51.504) north. Angle at vertex 1 between west and north = 90° → radius moderate: legs ~400m each (0.005° lat ≈ 555m; 0.005° lon ≈ 345m). Circumradius = hypot? For right triangle, circumradius = hypotenuse/2 ≈ sqrt(345²+555²)/2 ≈ 327 m < 5000 → straight_at_site False. Good. But wait m2 nearest_m: site lies exactly on segment 0 → nearest 0 < 2000. bend computed. Good.

test_in_out_mountains: crossings: line along latitude through site, in UTM roughly along x-axis. Circle 2 km. Crossings at ±2000 m. flow_chosen: no tags, grid=None → dem_reason "no_dem", rule 5, flow_chosen = flow_osm = downstream_toward_end. upstream=a=cross[0], downstream=b=cross[-1]. Crossings order: segments iterate west→east, so cross[0] west (upstream), cross[-1] east. in_bearing west (270°→ mountain 兌?), out east (90° 午). Different. Good. But wait: crossings bisection condition `(da - radius)*(db - radius) > 0: continue` — endpoints distances: start (-0.105) ≈ -3900 m from site... distance from site in UTM: 0.005° lon ≈ 345 m?? Hmm: 0.005° longitude at 51.5° ≈ 0.005*111320*cos(51.5) ≈ 346 m. So my coords span only ±346 m — inside 2 km circle! Crossings = 0. Need larger span: use ±0.03° ≈ 2080 m. Let me fix: coords = [(-0.13,51.50),(-0.10,51.50),(-0.07,51.50)]; 0.03°≈2079 m — borderline vs 2000. Use ±0.035°. crossings=2. For the one-crossing test: start inside: (-0.099,...) is 69 m from site? site at -0.100: (-0.099 - -0.100)=0.001° ≈ 69 m inside; end -0.090 → 0.010° ≈ 693 m — still inside! Need end beyond 2000: -0.065 → 0.035° ≈ 2424 m. Fix coords2 = [(-0.099,51.50), (-0.065,51.50)] → 1 crossing. Good.

Also test_straight_at_site straight case: coords span ±0.005° — fine, straightness doesn't need crossings.

test_flow_rule_1: coords span 0.003° — fine.

test_crossings... rename consistent.

test_loop_requires_ratio_turn_and_area: sine amplitude 2000, period 2π*3000≈18850. Two full waves over 24 km. Candidate pairs: points on opposite... gap ≤ 2000 (near_m). Along ≥1500. ratio = along/gap. For sine, points 2 km apart along path, gap maybe small near zero crossings? Points at x and x+Δ on same side... e.g., i and j near a peak and next trough: gap up to 4000 > near_m. Points separated along path by 1.5-2 km with small chord: on steep parts, chord ≈ along → ratio ~1. Near extremes path is flat: points at x=... amplitude slope dz/dx = 2000/3000 * cos → max 0.667. chord vs along: along = sqrt(Δx² + Δy²)... For pair with along 1500 and gap small: need path to fold back — sine doesn't. Max ratio maybe ~1.2. candidates[0][0] < 1.5 → return None. Good, assertion passes (None). But stride: len(pts)=481 → stride 1... fine.

Actually careful: candidates require both i,j within near_site_m=8000 of origin. pts centered at origin (x-12000). Fine.

test_loop_is_property: ring radius 1200, plus neck point. For shifted variants, candidates i,j among ring points within 8 km — all. ratio: full circle along = 2π*1200 ≈ 7540, gap between i and j... best pair: antipodal-ish? gap max 2400 → ratio 3.14 ≥ 3. turn for full wrap: need i..j covering ≥ full loop? j>i only, so along ≤ 7540, turn up to 360. Best ratio pair: i and j nearly coincident (start and end of circle, plus neck point at (125,-125) close to (0,0)). i=0 (0,0), j=last ring point (0,0) approx (sin(2π)→0) → gap ~0 <1.0 skipped. Next: neck point (125,-125) vs ring start (0,0): gap 177, along = distance from neck to start... order: ring points then neck appended last. near indices include all. Pair (i=neck_idx, j=?) — j after i only. Pair (0, neck): along = full circle 7540, gap = 177 → ratio 42! turn over full circle = 360. area = π*1200² = 4.5e6 ≥ 0.05*177²=1567. is_loop True. Both shifts: same geometry relative → same ratio/turn. Good. But wait — candidates sorted by ratio; chosen loop requires turn≥180 and area: pair (0,neck) turn = 360 ✓. Good.

test_site_position_outside_convex: I made it weak (just membership) — pointless. Replace with a meaningful check: site outside near the neck, on the side opposite the bulge → outside_concave; site on the bulge side → outside_convex. Ring: circle centered (0,1200) radius 1200, from (0,0) around to (0,0), plus neck (125,-125). Shift ring by -1500 in y: ring points y from -1500 up; chord between entry (0,-1500) and exit... Actually entry/exit pair chosen is (i=0 at (0,-1500), j=neck at (125,-1625)). Chord ~ vertical-ish small. mid ≈ (62,-1562). far = farthest ring point from chord line — the top of circle (0, 900-1500=... circle top y = 1200*2-1500 = 900). Hmm complex. Site at origin (after shift, coordinates relative to site). -mid direction = (−62,1562) pointing up (toward circle). bulge = far − mid: far is top of circle (0,900): bulge = (−62, 2462) → dot(-mid, bulge) = (−62)(−62)+1562*2462 > 0 → outside_convex. Is that right semantically? Site is below the ring; the loop bulges upward away from site → water bows away → site sees concave side? Hmm. 反弓 = water's convex side faces the site. Here convex side of the loop faces up (away from site) → site on concave side → outside_concave expected semantically, but code gives outside_convex?? 

Let me recheck: far = ring point with max |offset along normal| from chord. Normal = perp of chord. Chord from pts[i]=(0,-1500) to pts[j]=(125,-1625). The farthest ring point by perpendicular offset — could be either top (0,900) or bottom of circle (0,-300)... offsets measured as absolute projection onto normal. Chord direction ≈ (125,-125)→ normalized (0.707,-0.707); normal = (0.707, 0.707) (perp). Points: top (0,900): rel to pts[i] = (0,2400) → proj onto normal = 1697. Bottom (0,-300): rel = (0,1200) → proj 848. Left/right of circle: (-1200, -1500+... circle center (0,-300) after shift? Wait circle center originally (0,1200), shifted by (0,-1500) → (0,-300), radius 1200. Points: leftmost (-1200,-300): rel to (0,-1500) = (-1200,1200) → proj = 0. Top (0,900): 1697. So far = top (0,900). bulge = far - mid. mid = midpoint of i,j = (62.5,-1562.5). bulge = (-62.5, 2462.5). -mid = (-62.5, 1562.5). dot = 3906 + 3.85e6 > 0 → outside_convex.

Semantics: site at origin, below the loop. The loop's body is above the chord; the site is below. The river curves around with its concave side facing down toward the site? The loop encloses area above; site outside, on the opposite side from the loop body → the water's near bank curves... For a circular loop, site below the bottom of the circle: the circle's bottom arc is concave up (center above). Site below sees the convex side of the bottom arc? Bottom arc of circle: curvature center above → the arc bulges downward toward the site → convex side faces site → 反弓 → outside_convex. Hmm wait: the bottom of a circle bulges downward (away from center). Site is below → yes, convex toward site → 反弓 → outside_convex. And code gives outside_convex. ✓. 

And the README's London case: site on concave side of Isle of Dogs loop → outside_concave. So test: site inside the loop's concave pocket — e.g., site above the bottom arc but outside ring? Place site between the neck and the circle bottom, i.e., inside the "pocket". Hmm, with my ring, site at (0,-600) relative shift: ring shifted by (0, +600)? Original ring spans y 0..2400 with bottom arc at y≈0. Site at (0,-600): shift ring by (0,600): ring y 600..3000, site at origin below bottom arc (y=600) — same geometry as before, convex toward site.

For outside_concave: site should be on the same side of the chord as the loop body but outside the ring — e.g., in the neck pocket. With chord being entry(0,0)→neck(125,-125), site at origin is basically on the chord... Tricky. Simpler: site inside ring → "inside" (already covered by existing tests). For outside_concave: site beyond the top of the circle: shift ring by (0,-3000): ring y -3000..-600, site at origin above top arc (top at y=-600). Top arc bulges upward toward site → convex toward site → outside_convex again?? Hmm — for a full circle, any exterior point sees convex side. outside_concave happens when site is in the pocket between the two arms near the neck, outside the ring but "inside" the U. E.g., site just beyond the neck, between the arms' extension? With a closed ring + neck point, the pocket is inside the ring... 

Given existing test test_loop_circle_neck_positions asserts outside site gives startswith("outside") — the concave/convex distinction is hard to construct reliably. I'll drop my weak version of that test and keep a check that site_position is one of the three documented values for both placements, plus inside case. Actually existing tests cover inside. I'll instead test: site far outside laterally → still one of the three values, and is_loop unchanged. Fine — or just drop. I'll keep a light test asserting the field exists and is in the allowed set.

test_merge_respects_max_gap: 0.0005° lon at 51.5 ≈ 34.6 m — a-b gap 34.6 ≤150 merged ✓. c: from -0.0995? No—merge_by_name([a,c]): a ends (-0.0995), c starts (-0.0985): gap 0.001° ≈ 69 m ≤ 150 → merged! Oops. Need gap >150: 0.005° ≈ 346 m. c starts at -0.0945. Fix: c = [(-0.0945,51.50),(-0.094,51.50)]. Then merged2 = 2. ✓

test_one_entry_per_name: WaterMetrics constructor — check required fields order: id, name, kind, order, nearest_m, in_mountain, out_mountain, bend, bend_kind, curvature_radius_m, straight_at_site, confluences, water_mouth, outflow_visible, flow_dem_dir, flow_osm_dir, flow_agree, flow_chosen, flow_rule, flow_confidence, dem_slope_m_per_km, dem_slope_snr, dem_reason, tidal, tidal_source, source — matches dataclass. Then keyword loop etc. My metric() helper passes positionally up to source, then hidden_share, visible keywords. OK.

test_confluence_dedupe: sorted by dist; first A@100 kept; A@120 same with, diff 20 ≤50 → skipped; B@110 kept. len 2 ✓.

test_confluences_not_found_far_beyond_radius: b at x=-0.085 → 0.015° ≈ 1039 m from site... intersection of a (along y=51.50 line through site) and b (vertical at -0.085): point (-0.085, 51.50), dist ≈1039 > radius 1000 → filtered. But clip_m default 5000; lines kept. res[a_key] == [] ✓. But also check: does find_confluences include entries with dist > radius? Code: `if dist > radius_m: continue` ✓. a_key selection: keys are uid = getattr(f,'uid',None) or key → Feature has no uid attr → key "osm-a-river". `[k for k in res if "a" in k]` — "osm-a-river" contains "a"; also... only two keys. ✓

test_flow_rule_0: for canal: kind "canal" via tags waterway=canal and kind param "canal". measure_feature uses feature.kind for kind unless hidden. Canal → rule 0, flow_chosen None ✓. For culvert: I set f.kind="river", hidden=True, hidden_share=1.0 → kind="culvert" → rule 0 ✓. But note: `if share is not None and share >= 0.8 and not hidden` — hidden already True; kind = "culvert" from earlier `kind = "culvert" if hidden else feature.kind` ✓.

test_visible_false_when_hidden_share_ge_08: MergedLine hidden=False, hidden_share=0.8 → share>=0.8 and not hidden → hidden=True, kind culvert. visible = (0.8 or 0) < 0.8 → False ✓.

test_flow_rule_1: tags direction "down" → explicit_dir in set → rule 1 ✓. flow_chosen = flow_osm = "downstream_toward_end" ✓.

test_mouth tests: check _water_mouth signature: (grid, exit_pt, flow_pt, site_xy). flow_dir = exit_pt - flow_pt; perp = [-fy, fx]. Profile from site_xy + exit_pt. z0 at exit point. In test_mouth_width with fn depending on |x| and exit at (0,0): perp of flow (0,0)-(0,-100) → flow_dir (0,1), perp (-1,0) → profile along ±x. ✓ site (0,0). Grid fn: 100 + min(|x|,100)*0.4. At exit (0,0): z0=100. Steps ±50: z=120? min(50,100)*0.4=20 → z-z0=20, not >20. d=100: 40>20 → half_width=100. top continues: plateau 40 → top=40. width=200 ✓ capped 0 ✓.

Grid extent: n=281, res=50 → ±7025 ✓ (3 km profile fits).

test_mouth_enclosure revised: fn = 100 + min(|x|,200)*0.3. At d=50: 15; d=100: 30>20 → half_width=100. top: max over steps 150..3000: min(|x|,200)*0.3 → max 60. hill=60 both. width=200, half=100, enclosure=0.6, closure=0.375. Assert enclosure ≈0.6 abs 0.05; hills ≈60 abs 5. ✓

test_mouth_hill_is_max: fn = 100 + clip(|x|,0,300)*(25/300). Rise: at d=250 → 20.83 > 20 → half_width=250. top: max over remaining → 25. hill 25 ✓ both sides. width=500.

test_mouth_capped: fn = 100 + clip(|x|-4000,0,None)*0.5. Profile to 3000: max z-z0 = 0 → capped both. half_width: loop runs all 60 steps, half_width = d = 3000 each. width 6000 ✓. closure None, reason flat_valley, width_capped True ✓.

test_mouth_confidence_low: fn = 100 + |x|*0.01. d=2000: 20 not >; d=2050: 20.5 → half_width 2050. top = 0.01*3000 = 30. enclosure = 30/2050 ≈ 0.0146 < 0.05, capped 0 → low ✓. My assert guards capped_sides==0 ✓.

test_mouth_closure_index: fn 100 + |x|*0.5: d=50 → 25 > 20 → half_width=50; top = 0.5*3000=1500; enclosure=1500/50=30; closure=30/31≈0.9677 <1 ✓.

test_mouth_mountain: exit (8000,0) — grid extent ±7025! exit_pt outside grid → z0 NaN → return None. Fix: exit at (6000, 0) — bearing east still. z0 = 100+0.3*6000=1900; profile along ±y: z constant → capped 2, closure null; mountain = bearing of exit = atan2(6000,0)=90° → 午. Assert m["mountain"] == geo.mountain_name(90.0). But flow_pt (0,0): flow_dir = (6000,0) → perp (0,6000) normalized (0,1) → profile along y ✓. But z varies with x only → constant along profile ✓ capped. Mountain computed before closure logic ✓. But is mountain_name(90)="午"? README says 子 centered north; 90° east → 午 (li). Assert equality with geo.mountain_name(90.0) — self-consistent; better: assert m["mountain"] == geo.mountain_name(90.0) and geo.mountain_name(90.0) == "午"? I don't know exact charset used (they use 子, 乾 etc. in README). 午 likely. Risky — keep comparison to geo.mountain_name(90.0) only, plus assert exit bearing east maps to the same mountain as 90°, that's the requirement "гора — по азимуту выхода". Fine.

test_crossings_counted: coords [(-0.135,51.50),(-0.10,51.50),(-0.065,51.50)]: 0.035° ≈ 2424 m > 2000 ✓ crossings 2. coords2 [(-0.099,51.50),(-0.065,51.50)]: start 69 m inside, end 2424 outside → 1 crossing ✓. But note: `_crossings_with_circle` precheck skips segments with both endpoints on same side; bisection fine. Also dists: measure_feature requires nearest_m ≤ 8000 ✓.

Also check in test_in_out: crossings a=cross[0] (west), b=cross[-1] (east). in_mountain west = geo.mountain_name(270°) = 兌; out east 午. Different ✓.

test_loop circle: check `_detect_loop` near filter uses np.hypot(pts[i]) ≤ 8000 — ring radius 1200 fine.

One more possible genuine bug to test: `_site_position` outside_convex/concave — skip.

Another: `clip_near` both-endpoints-outside crossing segment — genuine per docstring "граница сохраняется точкой пересечения"? The docstring doesn't promise pieces for segments fully outside. Skip.

Another real one: `_water_mouth` doc says "Профиль поперёк течения... до 3 км в каждую сторону" and "Если борт не поднялся за 3 км... ширина = 3 км". Code: when NaN (grid edge) → stop_reason="grid_edge", counted as capped. Not a doc contradiction necessarily.

Another: I-10 pairs — flow fields: measure_feature always sets flow_confidence. ✓

Another genuine bug candidate: `merge_by_name` `ways` count and chain building `rest.pop(0)` picks wrong piece — not user-facing requirement.

Another: `_one_entry_per_name` keeps `keep.confluences`? confluences assigned after in measure_water via by_name — fine.

Another: README: "у реки одна запись, слияния собираются по всем её кускам" — measure_water: `by_name` built from `near` chunks only (within 3000 m). Confluences computed on `near` chunks with clip radius. Fine.

Hmm, one more real check — `measure_water` window: chunk re-projection: for split lines, new MergedLine coords are lon/lat of the clipped piece ✓.

Also `test_golden` uses climate.summarize but cli uses climate.summary — inconsistent, but climate module not shown; skip.

Final check on test_flow_rule_0 canal: measure_feature with grid=None: dem section skipped, dem_reason="no_dem". Rule 0 branch first ✓. flow fields: flow_rule=0, flow_conf="high", flow_chosen=None ✓.

Also in test_flow_rule_1: after rule 1, in/out computed with flow_chosen="downstream_toward_end" — fine.

Write final file. Also drop the weak site_position test or make it: site_position in allowed set for a site beyond the neck. Keep simple.

Also the test_mouth_hill: check `top` for slope side: after rise at step where d=250 (step 5), inner loop steps 6..60: z2 = 25 (plateau) → top=25 ✓. But careful: at d=250, z-z0 = 250*25/300 = 20.83 > 20 ✓ half_width=250.

Also test_mouth_width fn: min(|x|,100)*0.4: at d=100 → 40 → half_width=100; but wait at d=50: 20 exactly, not >20 ✓ so half_width=100. width=200, approx abs=2*50? I'll assert approx 200 abs 1.0 — deterministic. Actually grid sampling: point_value at exact coordinates — DemGrid.point_value presumably bilinear; points at multiples of 50 on grid nodes/centers... Grid xs start at 0.5*res → 25, 75, ... So x=50 falls between nodes 25 and 75: values 100+min(25,100)*0.4=110 and 100+30=130 → bilinear at 50 → 120 → z-z0=20 exactly? z0 at (0,0): x=0 between -25 and 25 → both 100 → 100. At (50,0): 120 → diff 20.0, not > 20. At 100: nodes 75(130),125(150) → 140 → 40 > 20 ✓ half_width=100. width=200 exact ✓ abs 1.0 fine.

Enclosure test: min(|x|,200)*0.3: at 100: nodes 75→22.5? min(75,200)*0.3=22.5 → z=122.5, diff 22.5 > 20 → half_width=100? Wait d=100 first check: at d=50: nodes 25→7.5 → 7.5 not >20. d=100: 22.5 > 20 → half_width=100 ✓. top: plateau 60 at |x|≥200: at d=3000, x=3000 → 60. top=60 ✓. hill 60, width 200, enclosure 0.6 ✓.

Hill-max test: clip(|x|,0,300)*25/300: at d=250: nodes 225→18.75, 275→22.9 → bilinear at 250 → 20.83 > 20 ✓ half_width=250, top=25 ✓ (plateau 25 at |x|≥300; at d=3000 → 25).

Low-confidence test: |x|*0.01: d=2000: nodes 1975→19.75, 2025→20.25 → at 2000 → 20.0 exactly, not >20. d=2050: 20.5 > 20 → half_width=2050. top = 30. width=4100, half 2050, enclosure=30/2050=0.01463 <0.05 ✓.

Capped test: clip(|x|-4000,0)*0.5: all z=100 within 3000 → capped 2, half_width=3000 each, width 6000 ✓.

Closure index test: |x|*0.5: d=50: nodes 25→12.5, 75→37.5 → 25.0 exactly, not >20! d=100: 50 → half_width=100. top=1500. enclosure=1500/50... width=200, half=100, enclosure=15, closure=15/16=0.9375 <1 ✓.

Good. Also grid n=281 res=50 → half-extent 7025 ≥ 3000 ✓.

Now finalize. Also keep bugs.json empty (no genuine contradictions found that my tests expose red — everything I assert should pass). Actually should I include bugs.json only if there's a red test? Task: "Если ты уверен, что ошибается код... добавь bugs.json". I found no clear bug; omit bugs.json? Format says each file in block; bugs.json optional. I'll omit it since no red tests. Hmm, but maybe safer to omit. Yes omit.<<<FILE test_model.py
"""Проверка требований к водному модулю (README «Вода», docs/calc/water_mouth.md, R2/R4/W1–W5).

Все тесты офлайн: сети нет, DEM — синтетические сетки, OSM — словари-фикстуры.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from geosite import geo, water
from geosite.water import Feature, MergedLine


def _grid_from_fn(fn, *, n=281, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    return DemGrid(fn(xx, yy).astype("float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _mouth(grid, exit_pt, flow_pt, site_xy):
    return water._water_mouth(grid, np.asarray(exit_pt, float),
                              np.asarray(flow_pt, float), np.asarray(site_xy, float))


# --- водные врата (docs/calc/water_mouth.md) ---

def test_mouth_width_is_distance_to_20m_rise_each_side():
    # требование W1: ширина долины — расстояние до подъёма борта на 20 м с каждой стороны
    def fn(x, y):
        return 100.0 + np.minimum(np.abs(x), 100.0) * 0.4
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    assert m["width_m"] == pytest.approx(200.0, abs=1.0)
    assert m["capped_sides"] == 0
    assert m["width_capped"] is False


def test_mouth_closure_index_in_half_open_unit_interval():
    # требование: closure_index монотонно в [0, 1) — значение 1.0 недостижимо по формуле
    def fn(x, y):
        return 100.0 + np.abs(x) * 0.5
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    assert m["closure_index"] is not None
    assert 0.0 <= m["closure_index"] < 1.0


def test_mouth_enclosure_is_mean_hill_over_half_width():
    # требование: enclosure = mean(left_hill_m, right_hill_m) / (width_m / 2)
    def fn(x, y):
        return 100.0 + np.minimum(np.abs(x), 200.0) * 0.3
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    assert m["left_hill_m"] == pytest.approx(60.0, abs=5.0)
    assert m["right_hill_m"] == pytest.approx(60.0, abs=5.0)
    assert m["enclosure"] == pytest.approx(0.6, abs=0.05)


def test_mouth_capped_side_width_is_exactly_3km():
    # требование: борт не поднялся за 3 км → ширина стороны = 3 км (записанный предел,
    # а не измерение); обе стороны → closure_index null, причина flat_valley
    def fn(x, y):
        return 100.0 + np.clip(np.abs(x) - 4000.0, 0, None) * 0.5
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    assert m["capped_sides"] == 2
    assert m["width_m"] == pytest.approx(6000.0, abs=1.0)
    assert m["closure_index"] is None
    assert m["closure_reason"] == "flat_valley"
    assert m["width_capped"] is True


def test_mouth_confidence_low_when_enclosure_below_0p05():
    # требование (П7): enclosure < 0.05 → уверенность low, даже без упора в предел
    def fn(x, y):
        return 100.0 + np.abs(x) * 0.01
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    if m["capped_sides"] == 0:
        assert m["enclosure"] < 0.05
        assert m["closure_confidence"] == "low"


def test_mouth_hill_is_max_over_profile_not_value_at_stop():
    # требование: высота борта — максимум превышения по всему профилю до конца замера
    def fn(x, y):
        return 100.0 + np.clip(np.abs(x), 0, 300.0) * (25.0 / 300.0)
    g = _grid_from_fn(fn)
    m = _mouth(g, [0.0, 0.0], [0.0, -100.0], np.array([0.0, 0.0]))
    assert m["left_hill_m"] == pytest.approx(25.0, abs=2.0)
    assert m["right_hill_m"] == pytest.approx(25.0, abs=2.0)


def test_mouth_mountain_is_bearing_of_exit_point():
    # требование: водные врата — где вода уходит из круга 8 км; гора — по азимуту точки выхода
    def fn(x, y):
        return 100.0 + np.abs(x) * 0.3
    g = _grid_from_fn(fn)
    m = _mouth(g, [6000.0, 0.0], [0.0, 0.0], np.array([0.0, 0.0]))
    assert m is not None
    assert m["mountain"] == geo.mountain_name(90.0)


# --- петля и изгиб (README W2, R4) ---

def test_loop_requires_ratio_turn_and_area_together():
    # требование W2: петля — только при ratio ≥ 3 И поворот ≥ 180° И площадь ≥ 0.05·gap²;
    # синусоида даёт изгибы, но не петлю
    x = np.linspace(0, 24000, 481)
    pts = np.column_stack([x - 12000, 2000.0 * np.sin(x / 3000.0)])
    loop = water._detect_loop(pts)
    assert loop is None or loop["is_loop"] is False


def test_loop_is_property_of_channel_not_site():
    # требование R4: петля — свойство русла; положение участка не меняет ratio/turn/is_loop
    ring = np.array([(1200.0 * math.sin(a), 1200.0 * (1 - math.cos(a)))
                     for a in np.linspace(0, 2 * math.pi, 120)])
    ring = np.vstack([ring, [125.0, -125.0]])
    a = water._detect_loop(ring - np.array([0.0, 1200.0]))
    b = water._detect_loop(ring - np.array([0.0, -600.0]))
    assert a["is_loop"] and b["is_loop"]
    assert a["ratio"] == b["ratio"]
    assert a["turn_deg"] == b["turn_deg"]
    assert a["site_position"] in {"inside", "outside_convex", "outside_concave"}
    assert b["site_position"] in {"inside", "outside_convex", "outside_concave"}


# --- приливность и правило течения (README W4/W5) ---

def test_flow_rule_1_explicit_direction_tag():
    # требование: явный тег direction решает направление с высокой уверенностью (правило 1)
    f = Feature(1, "way", "R", "river",
                {"waterway": "river", "direction": "down"},
                [(-0.10, 51.50), (-0.097, 51.50)], False)
    f.key = "osm-river-1"
    site = water.to_utm([(-0.10, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
    assert m.flow_rule == 1
    assert m.flow_confidence == "high"
    assert m.flow_chosen == "downstream_toward_end"


def test_flow_rule_0_no_flow_for_canal_and_culvert():
    # требование: у канала и трубы течения нет — flow_chosen None, правило 0
    for hidden, kind, tags in ((False, "canal", {"waterway": "canal"}),
                               (True, "river", {"waterway": "river"})):
        f = Feature(1, "way", "X", kind, tags, [(-0.10, 51.50), (-0.097, 51.50)], False)
        f.key = "osm-x-1"
        f.hidden = hidden
        f.hidden_share = 1.0 if hidden else None
        site = water.to_utm([(-0.10, 51.50)], 32630)[0]
        m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.10, epsg=32630, grid=None)
        assert m.flow_chosen is None
        assert m.flow_rule == 0


def test_in_out_mountains_follow_chosen_flow_direction():
    # требование: 來水 — вход в круг 2 км выше по течению, 去水 — выход ниже;
    # русло запад→восток через участок, течение к востоку → разные горы
    coords = [(-0.135, 51.50), (-0.100, 51.50), (-0.065, 51.50)]
    f = Feature(1, "way", "R", "river", {"waterway": "river"}, coords, False)
    f.key = "osm-river-1"
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m.crossings_2km >= 2
    assert m.in_mountain != m.out_mountain


def test_crossings_counted_for_invariant_i07():
    # требование I-07: crossings_2km — число пересечений круга 2 км;
    # < 2 — водоток не пересекает участок, а начинается/кончается рядом
    f = Feature(1, "way", "R", "river", {"waterway": "river"},
                [(-0.135, 51.50), (-0.065, 51.50)], False)
    f.key = "osm-river-1"
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m.crossings_2km == 2
    f2 = Feature(2, "way", "R2", "river", {"waterway": "river"},
                 [(-0.099, 51.50), (-0.065, 51.50)], False)
    f2.key = "osm-river-2"
    m2 = water.measure_feature(f2, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m2.crossings_2km == 1


# --- скрытая вода (README, R2) ---

def test_visible_false_when_hidden_share_ge_08():
    # требование: hidden_share ≥ 0.8 → kind culvert, visible false — свойство всей линии
    f = MergedLine("osm-h-river", "H", "river", [(-0.100, 51.50), (-0.098, 51.50)], 3,
                   False, hidden_share=0.8, tags={"waterway": "river"})
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.099, epsg=32630, grid=None)
    assert m.kind == "culvert"
    assert m.visible is False


def test_visible_true_when_hidden_share_below_08():
    f = MergedLine("osm-h2-river", "H2", "river", [(-0.100, 51.50), (-0.098, 51.50)], 3,
                   False, hidden_share=0.79, tags={"waterway": "river"})
    site = water.to_utm([(-0.099, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.099, epsg=32630, grid=None)
    assert m.kind == "river"
    assert m.visible is True


# --- прямолинейность у участка (README) ---

def test_straight_at_site_requires_radius_over_5km_and_near():
    # требование: «прямой участок у участка» — радиус кривизны больше 5 км и вода рядом
    f = Feature(1, "way", "R", "river", {"waterway": "river"},
                [(-0.105, 51.50), (-0.100, 51.50), (-0.095, 51.50)], False)
    f.key = "osm-river-1"
    site = water.to_utm([(-0.100, 51.50)], 32630)[0]
    m = water.measure_feature(f, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m.straight_at_site is True
    bend = [(-0.105, 51.50), (-0.100, 51.50), (-0.100, 51.504), (-0.096, 51.504)]
    f2 = Feature(2, "way", "B", "river", {"waterway": "river"}, bend, False)
    f2.key = "osm-river-2"
    m2 = water.measure_feature(f2, site_xy=site, lat=51.50, lon=-0.100, epsg=32630, grid=None)
    assert m2.straight_at_site is False


# --- склейка (README: линии склеиваются по имени, потом измеряются) ---

def test_merge_respects_max_gap_150m():
    # требование: сшивка только если разрыв между концами не больше 150 м
    a = Feature(1, "way", "R", "river", {}, [(-0.100, 51.50), (-0.0995, 51.50)], False)
    b = Feature(2, "way", "R", "river", {}, [(-0.0994, 51.50), (-0.099, 51.50)], False)
    assert len(water.merge_by_name([a, b])) == 1
    c = Feature(3, "way", "R", "river", {}, [(-0.0945, 51.50), (-0.094, 51.50)], False)
    assert len(water.merge_by_name([a, c])) == 2


def test_one_entry_per_name_keeps_nearest_and_max_hidden_share():
    # требование: одна река — одна запись; остаётся ближайший кусок,
    # hidden_share — максимум по кускам, visible пересчитывается
    from geosite.water import WaterMetrics

    def metric(mid, nearest, share):
        return WaterMetrics(mid, "Fleet", "river", None, nearest, None, None, None, None,
                            None, False, [], None, None, None, None, None, None, None,
                            None, None, None, None, None, None, "osm",
                            hidden_share=share, visible=(share is None or share < 0.8))
    out = water._one_entry_per_name([metric("a", 900.0, 0.2), metric("b", 400.0, 0.95)])
    assert len(out) == 1
    assert out[0].nearest_m == 400.0
    assert out[0].hidden_share == 0.95
    assert out[0].visible is False


# --- слияния (W3) ---

def test_confluence_dedupe_by_distance_and_partner():
    # требование: точки одной пары ближе 50 м схлопываются в одну запись
    items = [{"with": "A", "dist_m": 100.0, "mountain": "子", "kind": "confluence"},
             {"with": "A", "dist_m": 120.0, "mountain": "子", "kind": "confluence"},
             {"with": "B", "dist_m": 110.0, "mountain": "丑", "kind": "confluence"}]
    out = water._dedupe_confluences(items)
    assert len(out) == 2
    assert {o["with"] for o in out} == {"A", "B"}


def test_confluences_not_reported_beyond_radius():
    # требование: слияние дальше радиуса участка в пакет не попадает
    from pyproj import Transformer

    a = Feature(1, "way", "A", "river", {}, [(-0.11, 51.50), (-0.09, 51.50)], False)
    a.key = "osm-a-river"
    b = Feature(2, "way", "B", "river", {}, [(-0.085, 51.505), (-0.085, 51.495)], False)
    b.key = "osm-b-river"
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.10, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=1000.0)
    a_key = [k for k in res if "a" in k][0]
    assert res[a_key] == []
>>>

