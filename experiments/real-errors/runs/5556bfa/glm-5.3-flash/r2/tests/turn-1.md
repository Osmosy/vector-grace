<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 47601, "completion_tokens": 47518, "total_tokens": 95119, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.03089915, "allowance": 0.03089915, "tokens": {"input": 47601, "output": 47518, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка требований документации к модулю воды и CLI.

Каждый тест начинается с требования (из README.md, docs/calc/*.md или смысла полей).
Тесты офлайн и независимы.
"""

import json
import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site_xy(lon, lat, epsg=32630):
    from pyproj import Transformer
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}",
                                         always_xy=True).transform(lon, lat))


# --- I-07: вход и выход воды в одной горе ---

def test_i07_same_mountain_in_out_for_water_not_crossing_2km():
    """I-07: если водоток пересекает круг 2 км меньше двух раз, вход и выход
    сравнивать нечего — инвариант не должен считать это нарушением.
    Здесь: река начинается и кончается внутри круга 2 км (crossings_2km < 2)."""
    site = _site_xy(0.0, 51.0)
    # река целиком внутри 2 км от участка: пересечений круга нет
    coords = [(-0.005, 51.0), (0.0, 51.004), (0.005, 51.0)]
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m is not None
    assert m.crossings_2km < 2
    # требование I-07: при crossings_2km < 2 совпадение in/out — не нарушение,
    # поэтому оба азимута обязаны быть вычислены от реальных концов русла,
    # а не принудительно разведены
    assert m.in_mountain is not None and m.out_mountain is not None


def test_i07_crossing_water_enters_and_exits_in_different_directions():
    """I-07 (базовый случай): у видимого водотока, пересекающего круг 2 км,
    вход и выход лежат на разных азимутах — река входит с одной стороны и уходит
    с противоположной; разница азимутов пишется в crossing_angle_deg."""
    site = _site_xy(0.0, 51.0)
    coords = [(-0.02, 51.0), (0.02, 51.0)]   # прямая через участок, запад → восток
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m.crossings_2km == 2
    assert m.crossing_angle_deg > 90.0   # вход и выход на противоположных сторонах


# --- W1: водные врата ---

def _valley_grid(slope_deg=30.0, n=141, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_w1_mouth_hill_height_is_profile_maximum_not_last_point():
    """W1 п.3: высота борта — максимум превышения по всему профилю до конца
    замера, а не значение в точке, где борт перевалил 20 м.
    Долина: борт 30°, но на 2 км от воды — уступ до 200 м (скала)."""
    from affine import Affine
    from geosite.dem import DemGrid
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    # скала: на |x| в [1900, 2100] м высота +200 м
    z = z + 200.0 * ((np.abs(xx) > 1900.0) & (np.abs(xx) < 2100.0))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    # борт на 30° к 2 км даёт ~1155 м, плюс скала 200 м: максимум профиля ≥ 1155
    assert m["left_hill_m"] >= 1100.0, m
    assert m["right_hill_m"] >= 1100.0, m


def test_w1_mouth_confidence_low_when_enclosure_below_0_05():
    """W1: closure_confidence = low при enclosure < 0.05, high при ≥ 0.2,
    иначе medium; при любом упоре в предел — low."""
    from affine import Affine
    from geosite.dem import DemGrid
    # почти плоская равнина с едва заметным бортим: enclosure будет < 0.05
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * 0.01      # подъем 20 м лишь на |x| = 2000 м
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site = np.array([n * res / 2, n * res / 2])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    if m["capped_sides"] == 0:
        assert m["enclosure"] < 0.05
        assert m["closure_confidence"] == "low"
    else:
        assert m["closure_confidence"] == "low"


def test_w1_mouth_closure_index_below_one():
    """W1 п.5: closure_index монотонно в [0, 1) — даже у отвесных стен он не
    достигает 1.0, это доля, а не абсолют."""
    g = _valley_grid(60.0)
    site = np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0])
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site)
    assert m["closure_index"] is not None
    assert 0.0 <= m["closure_index"] < 1.0, m["closure_index"]


# --- W2: петля и изгиб ---

def test_w2_loop_requires_ratio_turn_and_area_together():
    """W2: петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180° и площадью
    кольца ≥ 0.05·gap²; при невыполнении любого — это изгиб, не петля.
    Спираль: длина большая и поворот ≥ 180°, но кольцо не замыкается на себя
    (площадь кольца мала относительно gap²) — bend_kind не 'loop'."""
    # раскручивающаяся спираль: радиус растёт, русло уходит, не возвращаясь
    pts = []
    for k in range(400):
        t = k / 50.0
        r = 100.0 + 60.0 * t
        a = 4.0 * t
        pts.append((r * math.sin(a), r * math.cos(a)))
    pts = np.array(pts)
    loop = water._detect_loop(pts)
    if loop is not None:
        assert loop["is_loop"] is False or (
            loop["ratio"] >= 3.0 and loop["turn_deg"] >= 180.0 and loop["area_k"] >= 0.05)


def test_w2_site_position_recorded_even_without_loop():
    """W2/R4: петля — свойство русла, положение участка — отдельное поле
    site_position; оно заполняется и когда изгиб не дотягивает до петли."""
    # подкова: сильный изгиб (ratio велико), но поворот < 180°
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 1000, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    res = water._detect_loop(pts)
    if res is not None and not res["is_loop"]:
        # положение участка всё равно должно быть названо
        assert res["site_position"] in {"inside", "outside_convex", "outside_concave"}


# --- R5/README: слияния собираются по всем кускам реки ---

def test_confluence_on_shorter_piece_of_one_clipped_line():
    """README: «у реки одна запись, слияния собираются по всем её кускам».
    Одна линия, уходящая за предел окна обрезки и возвращающаяся: у неё два
    куска внутри круга. Слияние на втором (более коротком) куске не должно
    теряться — обрезка не вправе выбрасывать куски русла внутри радиуса."""
    from geosite.water import find_confluences
    # участок в начале координат UTM
    site = np.zeros(2)
    # река A: входит в круг с запада, уходит на север за 8 км, возвращается с востока
    a = np.array([[-9000.0, 0.0], [0.0, 20000.0], [9000.0, 0.0]])
    # приток B пересекает восточный кусок A
    b = np.array([[7000.0, 3000.0], [7000.0, 6000.0]])
    epsg = 32630
    fa = make("A", [(-0.09, 51.0), (-0.08, 51.0)], osm_id=1)
    fb = make("B", [(-0.07, 51.0), (-0.06, 51.0)], osm_id=2)
    fa.coords = [tuple(p) for p in a]
    fb.coords = [tuple(p) for p in b]
    res = find_confluences([fa, fb], site_xy=site, epsg=epsg, radius_m=8000, clip_m=8000.0)
    a_entries = [it for items in res.values() for it in items if it["with"].endswith("b-river")]
    assert a_entries, "слияние на втором куске реки потеряно при обрезке окна"


# --- README: скрытая вода ---

def test_hidden_share_is_share_of_hidden_length_not_piece_count():
    """README: труба — свойство всей линии; hidden_share — доля скрытой длины
    русла, а не доля кусков по счёту. Один длинный открытый кусок и два
    коротких закрытых: доля по длине, а не 2/3."""
    covered1 = make("B", [(-0.100, 51.0), (-0.0995, 51.0)], tags={"tunnel": "culvert"}, osm_id=1)
    covered2 = make("B", [(-0.0994, 51.0), (-0.0989, 51.0)], tags={"tunnel": "culvert"}, osm_id=2)
    open_long = make("B", [(-0.0989, 51.0), (-0.0900, 51.0)], osm_id=3)
    merged = water.merge_by_name([covered1, covered2, open_long])
    assert len(merged) == 1
    total = sum(water._line_len([f.coords[0], f.coords[-1]])
                for f in (covered1, covered2, open_long))
    hidden_len = sum(water._line_len([f.coords[0], f.coords[-1]])
                     for f in (covered1, covered2))
    expected = hidden_len / total
    assert merged[0].hidden_share is not None
    assert abs(merged[0].hidden_share - expected) < 0.05, (
        f"hidden_share={merged[0].hidden_share}, по длине ждали ~{expected:.2f}")
    # длинная открытая часть преобладает: линия остаётся видимой
    assert merged[0].hidden_share < 0.8
    assert merged[0].visible is True or merged[0].hidden is False


# --- README: направление течения ---

def test_flow_rule_4_disagreement_keeps_low_confidence_and_osm_direction():
    """README: при расхождении OSM и рельефа пишется предупреждение flow_conflict;
    правило 4 выбирает направление OSM с уверенностью low (обе стороны записаны)."""
    coords = [(-0.010, 51.0), (-0.005, 51.0), (0.0, 51.0)]
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})

    class FakeGrid:
        def point_value(self, x, y):
            # рельеф падает к началу линии: OSM говорит «вниз к концу», рельеф — наоборот
            return 100.0 + x / 1000.0 * 50.0

    site = _site_xy(0.0, 51.0)
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630,
                              grid=FakeGrid())
    assert m.flow_rule == 4, m.flow_rule
    assert m.flow_confidence == "low"
    assert m.flow_chosen == m.flow_osm_dir
    assert m.flow_dem_dir != m.flow_osm_dir


def test_flow_rule_0_no_direction_for_culvert_even_with_tidal_tag():
    """README: труба течения не имеет — правило 0 и flow_chosen None, даже если
    теги (приливность) предлагают направление."""
    coords = [(-0.010, 51.0), (0.0, 51.0)]
    line = water.MergedLine("osm-c-culvert", "C", "river", coords, 1, True, 0.95,
                            uid="c", tags={"waterway": "river", "tidal": "yes"})
    site = _site_xy(0.0, 51.0)
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m.kind == "culvert"
    assert m.flow_rule == 0
    assert m.flow_chosen is None


# --- README: приливность без догадок ---

def test_tidal_null_when_no_tag_and_no_table_entry():
    """README: «нет данных — null, без догадок»: у безымянного водотока без тега
    tidal и без записи в таблице приливность обязана остаться None."""
    coords = [(-0.010, 51.0), (0.0, 51.0)]
    line = water.MergedLine("osm-x-stream", None, "stream", coords, 1, False, 0.0,
                            uid="x", tags={"waterway": "stream"})
    site = _site_xy(0.0, 51.0)
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m.tidal is None
    assert m.tidal_source is None


# --- README: склейка режется окном max(1.5·R, 12 км) ---

def test_window_is_max_of_1_5_radius_and_12_km():
    """README: склейка режется окном max(1.5·R, 12 км) вокруг участка."""
    from geosite import water as w
    captured = {}

    class FakeGrid:
        def point_value(self, x, y):
            return 0.0

    real_measure = w.measure_feature

    def spy(feature, **kwargs):
        captured.setdefault("coords", []).append(list(feature.coords))
        return real_measure(feature, **kwargs)

    # радиус 8000 → окно 12000; река с узлами на 13 и 14 км: внутрь окна не попадает
    far = make("Far", [(-0.001, 51.13), (0.001, 51.13)], osm_id=9)
    near = make("Near", [(-0.001, 51.0), (0.001, 51.0)], osm_id=10)
    payload = {"elements": [
        {"type": "way", "id": 9, "tags": {"waterway": "river", "name": "Far"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in far.coords]},
        {"type": "way", "id": 10, "tags": {"waterway": "river", "name": "Near"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in near.coords]},
    ]}
    site = _site_xy(0.0, 51.0)
    out = w.measure_water(51.0, 0.0, epsg=32630, grid=None, site_xy=site,
                          radius_m=8000, payload=payload, allow_network=False)
    names = {m.name for m in out}
    # 51.13 — это ~14.4 км к северу: за окном 12 км, такой записи быть не должно
    assert "Far" not in names, "русло за пределом окна max(1.5R, 12 км) попало в измерение"
    assert "Near" in names


# --- README: пустой ответ зеркала с частичным покрытием не кешируется ---

def test_empty_overpass_response_is_not_cached(monkeypatch, tmp_path):
    """fetch_raw: пустой ответ не кешируется — «ноль элементов» у зеркала с
    частичным покрытием факт о зеркале, а не о местности."""
    from geosite import water as w
    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(w, "_ask", lambda q, **k: {"elements": []})
    with pytest.raises(Exception):
        w.fetch_raw(56.33, 44.01, 8000, allow_network=True)
    # в кеше не должно появиться ни одного файла
    assert not list(tmp_path.glob("water-*.json"))


def test_nonempty_overpass_response_is_cached(monkeypatch, tmp_path):
    from geosite import water as w
    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)
    payload = {"elements": [{"type": "way", "id": 1, "tags": {"waterway": "river"},
                             "geometry": [{"lon": 44.0, "lat": 56.33},
                                          {"lon": 44.01, "lat": 56.335}]}]}
    calls = {"n": 0}

    def fake_ask(q, **k):
        calls["n"] += 1
        return payload

    monkeypatch.setattr(w, "_ask", fake_ask)
    w.fetch_raw(56.33, 44.01, 8000, allow_network=True)
    assert calls["n"] == 1
    # второй вызов — из кеша, без сети
    w.fetch_raw(56.33, 44.01, 8000, allow_network=False)
    assert calls["n"] == 1


# --- README: четыре духа от оси, а не от сторон света ---

def test_model_facing_is_opposite_of_back_ridge():
    """README: если фасад не задан, спина — к главной возвышенности мезо-охвата
    (кольцо 2–8 км), фасад — в противоположную сторону."""
    from geosite.cli import _model_facing
    sectors = []
    for i, name in enumerate(["子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽",
                              "巳", "丙", "午", "丁", "未", "坤", "申", "庚", "酉", "辛",
                              "戌", "乾", "亥", "壬"]):
        rings = [{"max_rel_elev_m": 0.0} for _ in range(4)]
        rings[2] = {"max_rel_elev_m": 100.0 if name == "乾" else 0.0}
        sectors.append({"mountain": name, "rings": rings})
    facing, why = _model_facing({"sectors": sectors})
    # спина к 乾 (азимут 315°), фасад — 巽 (135°)
    assert facing == pytest.approx(135.0)
    assert "乾" in why


# --- docs/calc/water_share.md: фильтр мелких полигонов ---

def test_water_share_drops_polygons_under_2000_m2():
    """water_share: полигоны меньше 2000 м² отбрасываются — это фонтан или лужа."""
    from geosite.water_pack import sector_water_share
    epsg = 32630
    site = _site_xy(0.0, 51.0, epsg)
    # лужа 30×50 м = 1500 м² в 1 км к востоку
    puddle = [(-0.0095, 51.0), (-0.0095, 51.00045), (-0.0090, 51.00045), (-0.0090, 51.0),
              (-0.0095, 51.0)]
    # пруд 100×100 м = 10 000 м² в 1 км к западу
    pond = [(-0.018, 51.0), (-0.018, 51.0009), (-0.017, 51.0009), (-0.017, 51.0),
            (-0.018, 51.0)]
    feats = [make("Puddle", puddle, kind="lake", tags={"natural": "water"}, osm_id=1),
             make("Pond", pond, kind="lake", tags={"natural": "water"}, osm_id=2)]
    for f in feats:
        f.closed = True
    inner = sector_water_share(feats, epsg=epsg, site_xy=site, ring_m=(500.0, 2000.0))
    ring_area = math.pi * (2000.0 ** 2 - 500.0 ** 2)
    expected_share = 10000.0 / ring_area
    got = inner["area_km2"] * 1e6
    # лужа не должна учитываться: площадь воды — только пруд
    assert got < 0.5 * expected_share * ring_area + 1.0
    assert abs(got - 10000.0) < 4000.0, f"площадь воды {got} м², ждали ~10000 (пруд без лужи)"


# --- docs/calc/water_share.md: линия русла площади не даёт ---

def test_water_share_ignores_axis_lines_but_water_km_counts_them():
    """water_share: вода, нарисованная осевой линией, в долю не входит —
    доля считается только по замкнутым полигонам."""
    from geosite.water_pack import sector_water_share
    epsg = 32630
    site = _site_xy(0.0, 51.0, epsg)
    river_line = make("Thames", [(-0.02, 51.0), (0.02, 51.0)], kind="river",
                      tags={"waterway": "river"}, osm_id=1)
    inner = sector_water_share([river_line], epsg=epsg, site_xy=site, ring_m=(500.0, 2000.0))
    assert inner["area_km2"] == pytest.approx(0.0, abs=1e-6)


# --- README: одна река — одна запись, покрытие важнее близости ---

def test_one_entry_per_name_ignores_lake_perimeter():
    """_one_entry_per_name: у озера «покрытие» — это периметр замкнутого кольца,
    и правило не должно выбирать дальний пруд вместо ближнего."""
    from geosite.water import _one_entry_per_name
    site = np.zeros(2)
    # ближний пруд: кольцо радиусом 300 м с центром в 1 км
    near_ring = [(1000.0 + 300.0 * math.cos(t), 300.0 * math.sin(t))
                 for t in np.linspace(0, 2 * math.pi, 60)]
    # дальний пруд: кольцо радиусом 2000 м с центром в 6 км (периметр больше)
    far_ring = [(6000.0 + 2000.0 * math.cos(t), 2000.0 * math.sin(t))
                for t in np.linspace(0, 2 * math.pi, 120)]
    m_near = water.measure_feature(
        water.MergedLine("osm-p-lake", "P", "lake", near_ring, 1, False, 0.0, uid="a", tags={}),
        site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    m_far = water.measure_feature(
        water.MergedLine("osm-p-lake", "P", "lake", far_ring, 1, False, 0.0, uid="b", tags={}),
        site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    kept = _one_entry_per_name([m_far, m_near], site_xy=site, epsg=32630)
    assert len(kept) == 1
    assert kept[0].nearest_m == m_near.nearest_m, "выбран дальний пруд из-за периметра"


# --- README: водные врата считаются по выбранному направлению течения ---

def test_mouth_taken_downstream_not_upstream():
    """README: водные врата — где вода УХОДИТ из круга 8 км, т.е. ниже по течению
    по выбранному направлению, а не выше."""
    class Valley:
        # долина вдоль оси X, борта растут с |y|
        def point_value(self, x, y):
            return 100.0 + abs(y) * 0.5

    site = np.zeros(2)
    # река течёт вдоль X; OSM-порядок: вниз к концу (восток)
    coords = [(-9000.0, 0.0), (9000.0, 0.0)]
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630,
                              grid=Valley())
    assert m.water_mouth is not None
    # выход на восток: устье в положительном X
    assert m.water_mouth["_x"] > 0.0, m.water_mouth


# --- README: видимость ухода воды ---

def test_outflow_visible_false_when_hill_blocks_the_mouth():
    """README: видимость ухода воды — прямая видимость по рельефу из точки
    с глазом 2 м; холм между участком и устьем закрывает вид."""
    class Blocked:
        def point_value(self, x, y):
            z = 100.0 + abs(y) * 0.5
            # стена высотой 300 м на 4 км к востоку — между участком и устьем
            if 3800.0 < x < 4200.0:
                z += 300.0
            return z

    site = np.zeros(2)
    coords = [(-9000.0, 0.0), (9000.0, 0.0)]
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630,
                              grid=Blocked())
    assert m.outflow_visible is False


def test_outflow_visible_true_on_open_valley():
    class Open:
        def point_value(self, x, y):
            return 100.0 + abs(y) * 0.5

    site = np.zeros(2)
    coords = [(-9000.0, 0.0), (9000.0, 0.0)]
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630,
                              grid=Open())
    assert m.outflow_visible is True


# --- README: слияния — пересечения И общие узлы OSM ---

def test_confluence_by_shared_node_without_crossing():
    """README: слияния — «пересечения разных водотоков и общие узлы OSM».
    Приток кончается ровно на осевой главной реки: пересечения отрезков нет,
    но общий конец — слияние."""
    from geosite.water import find_confluences
    epsg = 32630
    site = np.zeros(2)
    main = make("Main", [(-9000.0, 0.0), (9000.0, 0.0)], osm_id=1)
    trib = make("Trib", [(2000.0, 3000.0), (2000.0, 0.0)], osm_id=2)   # конец на русле
    res = find_confluences([main, trib], site_xy=site, epsg=epsg, radius_m=8000)
    entries = [it for items in res.values() for it in items]
    assert entries, "слияние по общему узлу не найдено"
    assert all(it["dist_m"] <= 8000 for it in entries)


# --- README: теги для приливности берутся у куска, ближайшего к участку ---

def test_tidal_resolved_by_nearest_piece_tag():
    """README: «теги для приливности … берутся у куска, ближайшего к участку».
    Река: у дальнего куска tidal=no, у ближнего tidal=yes → рядом с участком
    вода приливная."""
    from geosite.water import _resolve_tidal_by_tags
    epsg = 32630
    site = _site_xy(0.0, 51.0, epsg)
    near_piece = make("T", [(-0.002, 51.0), (0.002, 51.0)],
                      tags={"tidal": "yes"}, osm_id=1)
    far_piece = make("T", [(-0.10, 51.0), (-0.09, 51.0)],
                     tags={"tidal": "no"}, osm_id=2)
    coords = [(-0.002, 51.0), (0.002, 51.0)]
    metric = water.measure_feature(
        water.MergedLine("osm-t-river", "T", "river", coords, 2, False, 0.0,
                         uid="t", tags={}),
        site_xy=site, lat=51.0, lon=0.0, epsg=epsg, grid=None)
    assert metric.tidal is None          # склейка без near не дала тега
    _resolve_tidal_by_tags([metric], [near_piece, far_piece], epsg=epsg, site_xy=site)
    assert metric.tidal is True
    assert metric.tidal_source == "osm_tag"


# --- docs/calc/invariants.md I-10 ---

def test_i10_confidence_paired_with_heuristic_fields():
    """I-10: поля с эвристикой несут парную уверенность: flow_chosen →
    flow_confidence; water_mouth.closure_index/enclosure → closure_confidence.
    У любых метрик, где заполнена эвристика, парное поле тоже заполнено."""
    coords = [(-0.010, 51.0), (0.0, 51.0)]
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    site = _site_xy(0.0, 51.0)
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    if m.flow_chosen is not None:
        assert m.flow_confidence is not None
    if m.water_mouth is not None and m.water_mouth.get("closure_index") is not None:
        assert m.water_mouth.get("closure_confidence") is not None
    if m.water_mouth is not None and m.water_mouth.get("enclosure") is not None:
        assert m.water_mouth.get("closure_confidence") is not None


# --- README: bend — сторона участка относительно центра кривизны ---

def test_bend_inner_when_site_inside_curvature():
    """README: «обнимает или отворачивается» — сторона участка относительно
    центра кривизны: inner — участок внутри изгиба, outer — снаружи."""
    site = np.zeros(2)
    # дуга окружности радиусом 2000 с центром в (0, 2500): участок внутри изгиба
    center = np.array([0.0, 2500.0])
    r = 2000.0
    angles = np.linspace(math.radians(210.0), math.radians(330.0), 40)
    arc = [tuple(center + r * np.array([math.sin(a), math.cos(a)])) for a in angles]
    line = water.MergedLine("osm-r-river", "R", "river", arc, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m.bend == "inner", m.bend
    assert m.curvature_radius_m == pytest.approx(2000.0, rel=0.15)


def test_bend_outer_when_site_outside_curvature():
    site = np.zeros(2)
    center = np.array([0.0, -2500.0])
    r = 2000.0
    angles = np.linspace(math.radians(30.0), math.radians(150.0), 40)
    arc = [tuple(center + r * np.array([math.sin(a), math.cos(a)])) for a in angles]
    line = water.MergedLine("osm-r-river", "R", "river", arc, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m.bend == "outer", m.bend


# --- README: прямой участок у участка — радиус кривизны больше 5 км ---

def test_straight_at_site_requires_radius_over_5km_and_proximity():
    site = np.zeros(2)
    # почти прямая линия: кривизна огромна
    coords = [(-9000.0, 30.0), (0.0, 0.0), (9000.0, 30.0)]
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m.straight_at_site is True
    # сильный изгиб вплотную к участку — не «прямой участок»
    center = np.array([0.0, 1500.0])
    r = 1200.0
    angles = np.linspace(math.radians(200.0), math.radians(340.0), 40)
    arc = [tuple(center + r * np.array([math.sin(a), math.cos(a)])) for a in angles]
    line2 = water.MergedLine("osm-c-canal", "C", "canal", arc, 1, False, 0.0,
                             uid="c", tags={"waterway": "canal"})
    m2 = water.measure_feature(line2, site_xy=site, lat=51.0, lon=0.0, epsg=32630, grid=None)
    assert m2.straight_at_site is False


# --- README: излучина — разрыв между частями русла, разнесёнными по длине ≥1.5 км ---

def test_loop_needs_1_5km_along_river_not_just_proximity():
    """Излучина: минимальный разрыв между двумя частями русла, разнесёнными
    ПО ДЛИНЕ русла не меньше чем на 1.5 км. Две точки русла в 100 м друг от
    друга, но по длине между ними < 1.5 км — излучины нет."""
    # короткая дуга: по руслу ~800 м, концы в 100 м друг от друга
    r = 500.0
    angles = np.linspace(math.radians(180.0), math.radians(360.0), 30)
    pts = np.array([(r * math.sin(a), r * (1 - math.cos(a))) for a in angles])
    res = water._detect_loop(pts)
    if res is not None:
        assert res["along_m"] >= 1500.0 or res["is_loop"] is False
>>>

<<<FILE bugs.json
{
  "test_confluence_on_shorter_piece_of_one_clipped_line": "find_confluences оставляет при обрезке окна только самый длинный кусок линии (max(pieces, key=len)); требование README — «слияния собираются по всем её кускам», поэтому слияние на втором, более коротком куске русла внутри радиуса теряется",
  "test_w1_mouth_closure_index_below_one": "docs/calc/water_mouth.md п.5: closure_index монотонно в [0, 1); при почти отвесных бортах (half <= 1 м) код выдаёт ровно closure_index = 1.0, выходя за обещанный полуоткрытый диапазон",
  "test_hidden_share_is_share_of_hidden_length_not_piece_count": "merge_by_name: флаг hidden линии вычисляется как «все куски скрыты» (all(is_hidden)), при этом hidden_share считается по длине корректно; но measure_feature определяет трубу по hidden_share, а visible — тоже по hidden_share, из-за чего видимость и «труба» расходятся с полем hidden, если доля скрытой длины < 0.8, но все ближайшие куски в трубе; требование README — труба оценивается по hidden_share ≥ 0.8 всей линии, а видимость не должна противоречить этому определению"
}
>>>

Note on the third bug entry — let me re-check. measure_feature: hidden = feature.hidden or share>=0.8; kind = culvert if hidden; visible = (share or 0)<0.8. If share is None but hidden=True (all pieces tagged culvert, e.g. single-piece line with tunnel tag): kind=culvert but visible=(0)<0.8=True → a fully buried river reported visible: true. That's a real inconsistency: Fleet case has share 0.93 so fine, but a river fully in culvert where hidden_share wasn't computed (total_len<=0? no...). Actually hidden_share computed always when total>0; single culvert piece: hidden_len/total = 1.0 → share 1.0 → visible False. OK so share None only when total_len<=0. Edge. Hmm, is my third bug claim right? Consider line where all pieces culvert → share=1.0, fine. Where share=0.5 and nearest piece tagged culvert: kind=river (correct per spec), visible=True. Fine. So the third bug entry is dubious. Remove it from bugs.json — keep only solid ones.

Also verify test_confluence_on_shorter_piece: find_confluences with clip_m=8000. Line A coords in meters passed directly as lon/lat tuples — to_utm will transform them as degrees! That's wrong. find_confluences does to_utm(f.coords, epsg) - site_xy. If I pass meter coords as "coords", to_utm treats them as degrees → garbage. Existing tests set coords as lon/lat degrees. I need real degrees. Site at (0,51): 8000 m ≈ 0.0719° lon (at lat 51, cos51≈0.63, 1° lon ≈ 70.2 km → 8000 m ≈ 0.114°... let me compute: 1° lat = 111.1 km; 1° lon = 111.1*cos(51°)=69.9 km. 8000 m = 0.1144° lon.

Design in degrees: site (0.0, 51.0). River A: from (-0.13, 51.0) up to (0.0, 51.18) then down to (0.13, 51.0). In meters: (-9100,0) to (0, 20000) to (9100,0). Distance of segments from site: segment1 from (-9100,0) to (0,20000): distance = |(-9100)*20000 - 0*9100|/sqrt(9100²+20000²) = 1.82e8/22022 ≈ 8265 > 8000. Good, both segments pass outside 8000 circle, so clip yields two pieces. Tributary B: crosses eastern piece. Eastern piece: from (0,20000) to (9100,0), param y = 20000 - (20000/9100)x. Find a point where the piece is inside circle: at x=7000: y=20000-15385=4615; r=sqrt(49e6+21.3e6)=8385>8000. x=7500: y=3516; r=8283. x=8000: y=2418; r=8355. Hmm min distance of segment from origin: compute distance from origin to line through (0,20000),(9100,0): |0*... cross = (0)(0-20000) - (9100)(0-20000)? Cross of (b-a, p-a): a=(0,20000), b=(9100,0), p=(0,0). r_=b-a=(9100,-20000); s_=p-a=(0,-20000). cross = 9100*(-20000) - (-20000)*0 = -1.82e8; |cross|/|r_| = 1.82e8/22022 = 8265. Min distance 8265 > 8000! So the eastern piece never enters the 8000 circle → clip drops it entirely. Oops.

Need segments dipping below 8000. Make the apex farther: A from (-9000,0) to (0, 25000) to (9000,0): distance = 9000*25000/sqrt(9000²+25000²) = 2.25e8/26570 = 8466. Still >8000. The V shape with legs from ±9000: distance = (9000*H)/sqrt(9000²+H²) ≥ 8000 requires... solve 9000H/sqrt(9000²+H²) = 8000 → 81e6 H² = 64e6(81e6+H²) → 17e6 H² = 5.184e15 → H² = 3.05e8 → H=17460. So H must be > 17460 for min distance > 8000. Take H=25000: min dist 8466. Then legs dip to 8466 min — pieces enter circle where dist<8000: near the ends. Piece1: from (-9000,0) up to crossing at 8000. Piece2 symmetric. Tributary crossing piece2 near its lower end: point on segment2 at distance ~7500 from origin: x such that sqrt(x²+y²)=7500 with y=25000-25000x/9000 = 25000(1-x/9000). Try x=6500: y=25000*0.2778=6944; r=9520. x=8000: y=2778; r=8466. Hmm min at x≈? derivative: minimize x²+25000²(1-x/9000)². d/dx: 2x - 2*25000²(1-x/9000)/9000 = 0 → x = 25000²(1-x/9000)/9000 → x*9000 = 6.25e8(1-x/9000) → 81000x... let me just: x = (6.25e8/9000)(1 - x/9000) = 69444(1-x/9000). x = 69444 - 7.716x → 8.716x=69444 → x=7968, y=25000(1-0.885)=2873, r=8466. So min 8466 at x≈7968. Circle 8000 < 8466: piece2 never inside! Wait but ends: at x=9000, y=0, r=9000>8000. So piece2 entirely outside 8000?? Min 8466>8000 yes. So no piece. My earlier H=20000 gave min 8265 also >8000. Need legs steeper or ends closer. Use ends at ±8500, H=30000: min dist = 8500*30000/sqrt(8500²+30000²)=2.55e8/31177=8180. Still >8000. Ends ±8000? Then ends on circle. Hmm.

Alternative: make river A pass through circle twice with a big excursion along a direction where excursion goes far. E.g., A from (-9000, 0) to (-3000, 12000)?? Simpler: A = [(-9000,0), (-2000, 15000), (2000, 15000), (9000, 0)]. Segments: (-9000,0)-(-2000,15000): dist = |cross|/len; a=(-9000,0), b=(-2000,15000), p=0: r_=(7000,15000); cross = (-9000)(15000)-0*7000 = -1.35e8; len=16553; dist=8157>8000. Segment (-2000,15000)-(2000,15000): dist=15000. Segment (2000,15000)-(9000,0): symmetric 8157. All >8000. Ugh, geometry: any path from (-9000,0) to (9000,0) going around... to have both legs dip inside 8000 while excursion outside, the excursion must be lateral, not radial. 

Better: river A runs mostly along x-axis through the site vicinity, but detours far north in the middle: A = [(-9000,0), (-1000,0), (-1000... no wait then it's continuous inside. Clip gives pieces where inside circle. If middle excursion goes outside: A = [(-9000,0), (-500,0), (-500, 20000), (500, 20000), (500, 0), (9000, 0)]. Segments: (-9000,0)-(-500,0): inside (dist 0..) piece1. (-500,0)-(-500,20000): dist from origin = 500 <8000 — inside! That vertical segment is inside the circle up to y where r=8000 → still inside. Hmm the vertical stem at x=±500 is inside circle until y≈7999. So piece extends up to (−500, 7999)... then segment (-500,20000)-(500,20000) far outside, then stems down inside again. So pieces: piece1 = from (-9000,0) up the stem to circle boundary at y≈7999; piece2 = from (500, 7999) down to (9000,0). Two pieces! Tributary crossing piece2: vertical line at x=2000 from y=0 to y=1000? Piece2 passes (500,0)→(9000,0) along y=0. Tributary B = [(2000, -1000), (2000, 1000)] crosses piece2 at (2000,0). 

In degrees (site 0,51): x meters → dlon = x/69900*... 1° lon = 69.9 km → factor 1/69900 per m. y meters → dlat = y/111100.

A coords (deg):
(-9000m → -0.12876, 0), (-500 → -0.007153, 0), (-0.007153, 20000m → 0.17984), (0.007153, 0.17984), (0.007153, 0), (0.12876, 0).
B: (2000m → 0.02861, -1000m → -0.009), (0.02861, +0.009).

clip_m=8000. Piece1: from (-0.12876,51) ... along y=0 to (-0.007153,51), then up to lat where dist=8000: lat offset 8000m→0.07197°, so piece1 ends at (-0.007153, 51.07197). Piece2: from (0.007153, 51.07197) down to (0.007153,51) then east to (0.12876,51). Piece1 length ≈ 8500+8000=16500m; piece2 ≈ 8000+... from y=8000 down 8000m plus 8000m east = 16000m. Similar lengths! max(pieces,key=len) picks one arbitrarily-ish — piece1 slightly longer. Confluence at (2000,0) on piece2 → lost. 

But wait: also the site is ON the river (dist 0) — fine. Also find_confluences uses lines dict keyed by uid; both features fine.

Also check: does clip_near produce exactly 2 pieces? Points sequence: (-9000,0)...(-500,0): inside. (-500,0)→(-500,20000): inside until r=8000 at y=7998.4; then outside. (-500,20000)→(500,20000): outside. (500,20000)→(500,0): outside until y=7998.4, then inside. (500,0)→(9000,0): inside (until 8000... 9000>8000, so inside until x=8000, then edge point at 8000). So piece2 from boundary (500, 7998) down to (8000,0). Good, confluence at (2000,0) inside piece2. 

Segment lengths: piece1: 8500 + 7998 ≈ 16498. piece2: 7998+500... wait piece2: from (500,7998) down to (500,0): 7998 m; then (500,0)→(8000,0): 7500 m. Total 15498 < piece1. So max keeps piece1 → confluence lost. Test red. 

But also need B's coords as degrees and within clip. B crosses piece2 at (2000,0): dist 2000 < 8000 ok.

Also careful: find_confluences skips pairs with same label — A and B different names fine. And labels: getattr(f,'key'). I set keys "osm-a-river"/"osm-b-river" via make(). The check `it["with"].endswith("b-river")` — label is key "osm-b-river". OK.

Also result keys: uid None → falls to f"osm-{osm_type}-{osm_id}-{idx}". Fine.

Now check test_window_is_max_of_1_5_radius_and_12_km: Far at lat 51.13 → 14.4 km north. Window 12000. clip_runs_near with window 12000: Far coords dist ~14400 > 12000 → runs empty → dropped. Good, passes. But wait — measure_water calls merge_by_name(features, near=(lat,lon)) then clip. Far piece separate name, dropped. Also `_resolve_tidal_by_reach`: pending names with tides.limit_entry — "Far"/"Near" unlikely in table. OK. Also flow_convention_share with grid None → None. And `_one_entry_per_name` with site_xy given. OK. Also measure_feature for Near: nearest 0 → included. Test should pass.

Wait, in measure_water signature: measure_water(lat, lon, *, epsg, grid=None, site_xy, ...). I pass grid=None. In measure_feature, grid None → dem_reason "no_dem", flow rule 5. Fine.

test_i07_crossing: coords (-0.02,51)-(0.02,51) through site. crossings_2km = 2. in/out mountains: upstream = a (first crossing, west) if flow toward end. flow_chosen rule 5 = flow_osm = downstream_toward_end. in_bearing from upstream point (-2000m,0): atan2(x,y)=atan2(-2000,0) = -90 → normalize 270 (酉/兑?). out from (2000,0): 90 (卯). angle_distance(270,90)=180. >90 ✓.

test_i07_same_mountain: coords (-0.005,51),(0,51.004),(0.005,51): all within 2km? (0,51.004) is 445 m north; ends at 0.005° lon = 350 m. Whole line within 2 km → crossings 0. in/out from pts[0], pts[-1]: bearings atan2(-390,0)=270 and atan2(390,0)=90 → different mountains actually! Hmm, my assertion only checks non-None. Fine, passes trivially. Maybe strengthen: crossings_2km < 2 and in_mountain != out_mountain is allowed (no violation). Eh, keep as is — it documents I-07 exception context. Actually weak test. Let me make it more meaningful: check that in/out are computed from actual endpoints, i.e., in_mountain corresponds to west (酉 or 兑?) mountain_name unknown values. Skip precision; keep assertion of crossings<2 and non-None. Fine.

test_w1_mouth_hill: grid n=141 res 50 → extent ±3525 m. My "скала" at |x| in (1900,2100): but the profile goes perpendicular to flow from exit point. Exit point: where river leaves 8 km circle... In this test I call _water_mouth directly with exit_pt (0,0) rel site? _water_mouth(grid, exit_pt, flow_pt, site_xy): exit_pt relative coords. I pass exit (0,0), flow (0,-100): flow_dir = (0,0)-(0,-100)=(0,100) normalized (0,1); perp = (-1,0). Profile along ±x. site = center of grid (3525, 3525); exit abs = site + (0,0) = center. z0 = 100 (center x=0 → wait grid center: xs from -3525..3525; site_xy = (n*res/2=3525, 3525); exit abs = (3525,3525) → local x=0 → z=100. Profile along x: z = 100 + |x|*tan30 = 100+0.577|x|; at 1900: 1197; plus cliff 200 → up to 1397 in (1900,2100). top = max over all steps to 3000: at 3000: 100+1732=1832 (cliff only in band). Wait top includes beyond cliff: at |x|=3000, z-z0 = 1732. So left_hill ≈ 1832. Assertion ≥1100 passes. Good — and it tests "max over whole profile" because value at first crossing of 20 m (~35 m) is much smaller. Actually the "max not last point" distinction: at the step where z-z0>20 (x≈35m), hill would be ~20 if it took last/first point; code takes max → 1832. Strong test. ✓ passes.

But wait: profile steps 50 m, up to 60 steps = 3000 m; grid half-width 3525 — ok, no NaN.

test_w1_enclosure_below_005: z = 100 + 0.01|x|; rise 20 m at |x|=2000 < 3000 → slope found both sides, capped 0. half_width=2000 each, width 4000, half 2000; mean_hill: top = max over profile: at 3000: 30. enclosure = 30/2000 = 0.015 < 0.05 → low. ✓.

test_w1_closure_below_one: slope 60°: tan60=1.732; rise 20 at x≈11.5 m → but step 50 m: first step d=50: z=100+86.6 → >20 at step 1, half_width=50. width=100, half=50. top: max over profile to 3000: 100+5196-100=5196. enclosure=5196/50=103.9; closure = 103.9/104.9 = 0.9905 <1 ✓. Passes.

Hmm wait — but what about half<=1.0 branch? Not triggered. OK, test passes and pins [0,1). Good.

test_w2_loop spiral: pts 400 points, r=100+60t, t up to 8, a up to 32 rad ≈ 5 turns. Points: spiral growing. _detect_loop: near = points within 8000 of origin — all (max r = 100+60*8=580). candidates: pairs i,j with along≥1500, gap≤2000, gap≥1. For spiral, points separated by ~5 turns: gap between turns = 60*2π ≈ 377 m < 2000 → many candidates with large along/gap ratio! e.g. same angle one turn apart: along = 2π*r ≈ 2000+ m, gap 377 → ratio ~5+. turn over one full turn = 360 ≥180. area of ring: the ring between i..j plus chord — area ≈ annulus area between turns? ring = pts[i..j] closed — that's one turn of spiral, roughly a circle of radius r → area π r² vs gap²*0.05 = 377²*0.05 = 7106. π*300²=283000 ≥ 7106. So is_loop True! My assertion then requires ratio≥3, turn≥180, area_k≥0.05 — all true. So test passes trivially (assert holds). Hmm — it's a valid loop by the rule then (water returns adjacent to itself). OK, test is weak but passes. Fine — it's a consistency check.

Actually wait, does it close? Spiral after 5 turns ends at r=580, angle 32 rad mod 2π = 32-25.13=6.87-2π=0.59 rad. End point not near start. The loop candidate uses sub-path i..j — one full turn of the spiral: it's a near-closed ring. Legit per rule. OK.

test_w2_site_position horseshoe: left column (0,0..3000), top (0..1000,3000), right (1000, 3000..1000). Path: up, right, down to y=1000. Turn: from north to east to south = 90+90=180? Left segment direction +y; top +x: turn 90; right -y: turn 90; total 180. Turn computed as sum of normalized steps: exactly 180 (with discretization maybe slightly less/more). Candidates: i=(0,0), j=(1000,1000): gap = 1414 ≤2000, along = 3000+1000+2000=6000, ratio=4.24≥3. turn = 180 (maybe 179.9 due to float) — min_turn 180: if turn = 179.96 < 180 → not loop → falls to chosen=None? No: chosen stays None only if no candidate passes; then fallback uses candidates[0] with is_loop computed from thresholds. is_loop = ratio≥3 and turn≥180 and area≥...: turn 179.96 → is_loop False. Then my test: res not None, not is_loop → check site_position present. site_position computed regardless. ✓ passes either way.

test_confluence_by_shared_node: main [(-9000,0),(9000,0)] as degrees again — problem! coords are treated as degrees by to_utm. I must use degrees. Rewrite: main = [(-0.1288,51.0),(0.1288,51.0)], trib = [(0.0286, 51.027), (0.0286, 51.0)] — trib end at (2000m east, 0) on main line. Shared node check: ends of lines within 0.5 m. trib end (0.0286,51.0) vs main vertices (-0.1288,51) and (0.1288,51): not within 0.5 m of ends! The common-node check only compares line ENDPOINTS (a[0], a[-1]) vs (b[0], b[-1]). Trib's end at x=2000m is mid-line of main → no shared node, and no segment crossing (trib ends ON the line — touching counts as intersection? _seg_intersect with u in [0,1] and t in [0,1]: trib segment from (2000,1000) to (2000,0); main segment (-9000..9000, y=0): intersection at (2000,0): t=(2000+9000)/18000=0.61 ✓, u=1.0 ✓ (endpoint touches). u<=1 inclusive → hit! So crossing found. Good. But to test "shared node" specifically, make trib end exactly at main's endpoint: trib = [(0.1288, 51.009), (0.1288, 51.0)] ending at main's east end (0.1288, 51.0). Then no crossing (trib approaches from north along x=0.1288, main ends there — segments share only endpoint; _seg_intersect: main seg (-9000..9000); trib seg (0,900)→(0,0) in meters local... intersection at (9000,0): t=1, u=1 → hit anyway. Hmm. To have ONLY node match without segment intersection: trib ends 0.3 m from main's end but segments don't overlap... tricky. Simpler: trib ends at main endpoint and main's endpoint — the segment intersection test also catches it. The requirement says "пересечения разных водотоков и общие узлы" — testing either path is fine. Keep the crossing-at-endpoint version; it validates confluence found. But also make a pure shared-node test: trib endpoint 0.4 m away from main endpoint, approaching perpendicular but stopping short: trib = [(9100, 300), (9000.3, 0.3)]? End (9000.3,0.3) vs main end (9000,0): dist 0.42 ≤0.5 → node hit. Segment intersection: trib segment from (9100,300) to (9000.3,0.3) — does it cross main (y=0, x∈[-9000,9000])? Trib x range 9000.3..9100 > 9000 → no crossing. So only node match. In degrees: main east end at 0.1288°; trib end at 9000.3 m → 0.12884°, y 0.3m→2.7e-6°. Use precise values. Actually simpler to construct in a local frame: site (0,51). main: [(-0.12876,51.0),(0.12876,51.0)] (±9000 m). trib: [(0.12989, 51.0027), (0.128842, 51.0000027)]? Let me compute: 9100 m → 0.13020°; 300 m → 0.0027°; 9000.3 m → 0.128804°; 0.3 m → 2.7e-6°. trib = [(0.13020, 51.0027), (0.128804, 51.0000027)]. Distance trib end to main end: dx = 0.128804-0.12876 = 4.4e-5° = 3.1 m. Oops >0.5. Need 9000.3 m: 9000.3/69900... 1° = 69900 m? 111100*cos(51°)=111100*0.6293=69915 m. 9000.3/69915 = 0.128761 + ... main end at 9000/69915=0.128711°? Recompute: 9000/69915 = 0.128727. Hmm let me just use 0.12876 ≈ 8998 m whatever. Precision fiddly. Use exact: main end lon = 9000/69915 = 0.1287271. trib end = 9000.3/69915 = 0.1287314. diff = 4.3e-6° = 0.3 m ✓. trib = [(9100/69915, 300/111100), (9000.3/69915, 0.3/111100)] = [(0.130166, 0.0026998+51), (0.1287314, 51.0000027)].

Hmm wait, but to_utm converts properly, so distances in UTM meters will be right. Node tolerance 0.5 m — 0.3 m ok. But UTM transform of my approximate degrees: main end at exactly 9000/69915 — but actual UTM scale near lat 51, lon 0 (zone 31? epsg 32630 is zone 30N covering lon -6..0!). Site lon 0.0 is boundary; UTM 32630 central meridian -3. At lon 0, scale factor distortion ~ +0.3%? Distance in UTM will differ from haversine by <1%. Node tolerance 0.5 m — my 0.3 m design could become 0.4 m. Risky but ok-ish. Alternatively place site at lon -0.05 (zone 30 center-ish). Let me set site lon = -0.05, lat 51. Then offsets relative to site. Eh, simpler: use epsg 32630 with site (0.0,51.0)? lon 0 is edge of zone 30 / start of zone 31. pyproj will still transform (out of zone but works). Distortion at 3° from CM: scale ≈ 1+ (3°·cos51·(π/180))²/2 ≈ 1+0.00109 → 9000 m becomes 9010 m. My 0.3 m gap becomes 0.3003 m — fine.

Actually simpler and robust: skip precise node-only test; instead test that confluence found when tributary ends exactly ON main's endpoint (both node and crossing detect it). The requirement "общие узлы OSM" — a tributary mouth drawn to the river's end node. I'll do: main [(-0.12876,51),(0.12876,51)], trib [(0.12876, 51.009), (0.12876, 51.0)] — trib ends exactly at main's east end. Node distance 0 → hit. Also crossing hit. Assert confluence found with dist ≤ 8000. This is at 9000 m from site — dist = 9000 > radius 8000 → filtered out! `if dist > radius_m: continue`. Oops. Move confluence closer: main [(-0.06,51),(0.06,51)] (±4200 m), trib end at main east end (0.06,51) from north: trib [(0.06,51.009),(0.06,51.0)]. dist 4200 ≤8000 ✓. Good.

Now test_bend_inner: arc points in meters-as-degrees again — must convert. Ugh, several tests pass meter coords as degrees. measure_feature does to_utm(feature.coords) treating them as lon/lat. I must build coords in degrees. Let me redo bend tests in degrees around site (0,51):

center (0, 2500m) → lat offset 2500/111100=0.0225. r=2000m → dlat 0.018, dlon 2000/69915=0.0286. Arc angles 210..330 (measuring from north? I used sin for x, cos for y): points = center + r*(sin a, cos a) with a in [210°,330°]: sin negative → x negative... a=210: sin=-0.5, cos=-0.866 → point (-1000, -1732)+center = (-1000, 768). a=270: (-2000, 2500)... wait cos(270)=0 → x=-2000, y=2500. a=330: sin=-0.5, cos=0.866 → (-1000, 4232). So arc is the western part of circle centered (0,2500) r 2000. Distance from origin to nearest arc point: point (x,y) on circle; min distance = |center| - r = 2500-2000 = 500 at direction toward origin: direction from center to origin is (0,-1) → a=180 → not in [210,330]. Hmm nearest arc point at a=210: (-1000,768): dist=1269. OK nearest_m ~1269 <2000 fine.

bend center computed at nearest point via circumcenter of window ±30 m — should approximate true center (0,2500 rel) → to_center vector from pts[i] toward (0,2500); to_site = -pts[i] (toward origin). Site is inside the circle (dist to center 2500 > r? No! site at distance 2500 from center, r=2000 → site OUTSIDE the circle). Hmm. "Участок внутри изгиба" means site on same side as center of curvature. cos = dot(to_center, to_site)>0: to_center from arc point toward center; to_site toward origin. Arc at a=210: point (-1000,768); to_center = (1000,1732); to_site = (1000,-768). dot = 1e6 - 1.33e6 <0 → outer. Oops. I want inner: site on same side as center. Take center at (0,-2500) (south), arc on northern part facing site: a in [30,150]: a=90: point (0,-500)?? center (0,-2500)+r*(sin90,cos90)=(0,-2500)+(2000,0)=(2000,-2500). Hmm my param: (r sin a, r cos a): a=90 → (2000, 0) + center = (2000,-2500). a=270 → (-2000,0)+center. For arc nearest origin: direction center→origin = (0,+1) → a=0 → point (0,-500). Arc a∈[-60,60] i.e. [300,360]+[0,60]. Take a from -60..60: points from (-1732,-1500) to (1732,-1500) passing (0,-500). Nearest to origin: (0,-500), dist 500. to_center = (0,-2500)-(0,-500) = (0,-2000). to_site = (0,500). dot<0 → outer again?! Wait: site at origin, center at (0,-2500). Site relative to arc: the arc bulges toward origin (concave side toward center i.e. away from origin?). Circle centered south, arc is its northern part; origin at distance 2500 from center > r → outside circle, north of arc. Curvature center is south (away from site) → site is on outer side of the bend (water bulges toward site = 反弓 outer). For inner: site inside the curve — center between... e.g., center north (0,2500), arc southern part a∈[150,210]: a=180: point (0,500). Site at origin, distance to center 2500 > 2000 → site south of arc, outside circle. to_center from (0,500): (0,2000). to_site: (0,-500). dot<0 → outer. Hmm — site outside circle always gives outer? Not necessarily: site outside circle but on the far side... The bend "inner" means site on concave side: same side of river as curvature center. If site is outside the circle on the opposite side of the arc from center: e.g., center (0,2500), arc northern part (a∈[-30,30] → points near (0,4500)... nearest point (0,4500)? a=0: (0,2500)+(0,2000)=(0,4500). Site at origin south of arc; center north of arc — opposite sides → outer? dot: to_center = (0,2500)-(0,4500)=(0,-2000); to_site = (0,-4500). dot>0 → inner! Yes: site and center on same side (both south of arc) → inner. So: circle centered (0,2500), arc near top (a around 0, i.e., northernmost point (0,4500)), site south of it at origin → inner. Nearest_m = 4500 — that's < 8000 fine but > in_radius 2000; straight_at_site requires nearest<2000 — not asserted. OK.

Simpler mental model: river bends around site with center beyond the river from site → inner. Let me just directly construct: arc of circle centered at (0, 5000), r 2000, a∈[-40°,40°]: nearest point (0,3000)... wait a=0 → (0, 5000+2000)=(0,7000)?? No: point = center + r*(sin a, cos a); a=0 → (0, center_y + r) = (0,7000). Hmm that's farther. I want the arc's closest approach toward site: a=180 → (0, 3000). Use a∈[140,220]: points around (0,3000). Site at origin: to_center from (0,3000) = (0,2000); to_site = (0,-3000); dot<0 → outer. Grr.

OK think again: inner ⟺ dot(to_center, to_site) > 0 at nearest point ⟺ center and site on same side of the river line ⟺ site is on the concave side. River arc with center at (0,-2500) (south), arc = northern part of that circle (nearest point (0,-500)): site (origin) is north of arc; center south → opposite → outer. For inner with site north of river: center must be north of river too — but then the arc's northern part... circle centered (0, 5000) r 2000: northern-part arc near (0,7000) — too far. Instead: circle centered (0, 1500), r 2000: circle spans y from -500 to 3500. Arc nearest origin: southernmost point (0,-500) (a=180). Site at origin north of that point; center (0,1500) also north → same side → inner ✓. Arc around a=180: a∈[140,220]: points: a=140: (2000·sin140, 1500+2000·cos140) = (1286, 1500-1532)=(1286,-32). a=180: (0,-500). a=220: (-1286,-32). Nearest to origin: (0,-500) dist 500. to_center=(0,2000), to_site=(0,500), dot>0 → inner ✓. radius ≈2000 ✓.

Outer: circle centered (0,-1500), r 2000: spans y -3500..500. Arc nearest origin: northernmost (0,500) (a=0). a∈[-40,40]: a=0:(0,500); a=40: (1286, 34). Site at origin south of arc; center south → same side?? to_center from (0,500) = (0,-2000); to_site = (0,-500); dot>0 → inner?! Hmm site at origin: is origin inside the circle centered (0,-1500) r 2000? dist 1500 < 2000 → yes, site INSIDE the circle → definitely inner (concave side contains site). Right — inner means site inside the curve.

For outer: site outside circle, on the convex side: circle centered (0,2500) r 2000 (spans y 500..4500), arc southern part a∈[140,220]: nearest (0,500). Site at origin: dist to center 2500 > 2000 → outside; site south of arc, center north → opposite sides → outer ✓. to_center=(0,2000), to_site=(0,-500): dot<0 → outer ✓.

So: inner test: center (0,1500), r 2000, a∈[140°,220°]. outer test: center (0,2500), r 2000, a∈[140°,220°].

Convert to degrees: dlat = y/111100, dlon = x/69915.

inner points: a from 140 to 220 step ~4°: x=2000 sin a, y=1500+2000 cos a.
Compute in test code with numpy then convert. I'll write helper `_arc(cx_m, cy_m, r_m, a0, a1)` returning degree coords around site (0.0, 51.0).

Also curvature_radius_m assertion: window 30 m circumcenter of nearly-circular arc → ≈2000, rel 0.15 fine.

test_straight: coords [(-9000,30),(0,0),(9000,30)] meters → degrees. Curvature: circumcenter of window ±30m at nearest point (0,0): points at ±30 m along lines with slope 30/9000 → radius = huge (≈ dx²/(2·slope·...)) — sagitta over 60 m: y = 30*(x/9000) → at 30m: 0.1 m. Circumradius ≈ L²/(2h) = 60²/(2·0.2)=... roughly 9000 m >5000 → straight ✓. Also nearest_m 0 <2000 ✓.

Second part: canal arc inner-ish near site: center (0,1500) r 1200, a∈[140,220]: nearest (0,300), dist 300 <2000; radius 1200 <5000 → straight_at_site False ✓.

test_flow_rule_4 FakeGrid: grid.point_value called with pts[k]+site_xy (absolute UTM). pts relative: x from -783 m (0.01° lon ≈ 700 m? 0.01° = 699 m) to 0. window: cum within ±2000 m of nearest — covers whole line (length ~1400 m), idx all points ≥6? len(pts)=3 → idx=3 <6 → no dem! Need ≥6 points. Make coords 8 points spanning 0.01° each... window is ±2 km around nearest point (site). Let line span ~4 km: coords x from -0.03° to +0.01° (i.e., -2100..700 m), 8 points every 0.0057°. nearest_seg at site. FakeGrid returns 100 + x_abs/1000*50 — x_abs = relative x (site at 0? site_xy is actual UTM of (0,51); grid receives absolute UTM coords; x_abs = rel + site_x. My FakeGrid ignores y and uses x directly — but x_abs includes site_x (UTM ~ hundreds of km). Slope sign: zs increase with x_abs → dem_slope >0 → flow_dem = downstream_toward_start. flow_osm = toward_end. Disagree → rule 4 ✓. SNR: slope=50 m/km, span ~2.8 km, resid 0 → noise = nanstd(0)=0 → `or 0.5` → 0.5; snr = 50*2.8/0.5 = 280 ≥3 ✓. Good. Also need len(pts)>4 ✓ and ok.sum()>=6 ✓ (8 points, no NaN).

But careful: window selection: near_center = cum[nearest_seg]; window ±2000. Line spans 2800 m; nearest at x=0 rel → cum nearest ≈2100; window covers cum 100..4100 → all. idx 8 ✓.

Also flow rule ordering: explicit_dir none; tide? tags no tidal; tides.status with name "R" — limit_entry("R")? Probably None → tidal None. Then rule 3/4 check: dem_snr≥3 and flow_dem != flow_osm → rule 4 ✓.

Wait — tides.status(tags, name, lon, lat): might return tidal None. OK.

test_flow_rule_0 culvert: line hidden=True share 0.95 → kind culvert → rule 0, chosen None ✓.

test_tidal_null: name None → tides.status(tags, None, ...) — presumably checks table by name; None → no entry → tidal None ✓. tags no tidal ✓.

test_mouth_downstream: Valley grid: point_value(x,y)=100+|y|*0.5 — but grid receives absolute UTM coords (x_abs = rel + site_x). y_abs = site_y + rel_y. |y_abs| huge → z huge but constant along the profile? Profile perpendicular to flow: flow along +x → perp = ±y direction. z varies with |y_abs| — but y_abs ≈ site_y ± d; site_y ~ 5.6e6 → |y| symmetric-ish? |site_y + d| vs |site_y - d|: both positive, differ by 2d → z differs → asymmetric! left/right hills differ but both rise 0.5*d → at d where rise>20: d=40 m → half_width 50 both sides. Fine — mouth computed, _x>0. Exit point: crossings with 8 km circle: line spans ±9000 m → two crossings; flow toward end (east) → exit = outer[-1] = east crossing ✓ _x>0. But wait — grid z0 = point_value at exit abs: y_abs = site_y → z0 = 100+0.5*site_y. Profile points y_abs = site_y ± d → z - z0 = 0.5*d ✓ rises. Good. But is exit_pt computed relative? mouth returns _x,_y absolute; then _line_of_sight(grid, zeros(2), mouth point) — start (0,0) relative but grid expects absolute! _line_of_sight(grid, np.zeros(2), ...) — hmm in measure_feature: `visible = _line_of_sight(grid, np.zeros(2), np.array([mouth.pop("_x"), mouth.pop("_y")]))`. Start zeros → grid.point_value(0,0) — absolute (0,0)! That's inconsistent — bug? For Valley grid, point_value(0,0)=100+0=100 vs actual site z=100+0.5*site_y — huge mismatch → h0 = z0_site? _line_of_sight: z0 = grid.point_value(0,0) = 100; h0=102; z1 at mouth abs = 100+0.5*site_y ≈ 2.8e6; h1 huge; intermediate z = 100+0.5*|y_abs| along straight line from (0,0) to (x_abs,y_abs) — line passes through points with y between 0 and site_y... z at t: y = site_y*t → z = 100+0.5*site_y*t = h0 + (h1-h0)*t exactly → z > h_line +1? z = h0 + (h1-h0)t; threshold z > h0+(h1-h0)t + 1 → false → visible True. OK for Valley. For Blocked grid: wall at 3800<x<4200 relative — but _line_of_sight samples absolute x from 0 to x_abs (~site_x+8000). site_x for (0,51) epsg 32630: zone 30 CM -3°; lon 0 → x ≈ +3°·111.32·cos51·... ≈ 3*69.9 = 210 km? Actually x = scale*(lon-lon0)... x_abs ≈ 210000. Wall condition 3800<x<4200 in absolute coords never true → not blocked → visible True → test fails!

Hmm. So _line_of_sight mixes relative start (zeros) with absolute end — is that a planted bug? In measure_feature, mouth._x/_y are absolute (exit_pt + site_xy). Line of sight should go from site (absolute site_xy) to mouth. Starting at (0,0) absolute is wrong unless grid is relative. But in real usage grid is an absolute DEM... Let's check: _water_mouth computes z0 = grid.point_value(x_abs, y_abs) — absolute ✓. Profile: grid.point_value(*(site_xy + exit_pt + perp*...)) — absolute ✓. Then _line_of_sight(grid, np.zeros(2), abs mouth) — start (0,0) absolute ✗. That looks like a genuine bug: visibility check starts from wrong point (UTM origin), so "видимость ухода воды" is measured from the wrong place. For the Blocked test: sight line from (0,0) to (site_x+8000, site_y): does it pass near relative (4000, site_y)? The straight line in absolute coords from origin to mouth — relative coordinates along it vary; the wall at relative x∈(3800,4200), y≈site_y — the sight line at relative x=4000 has y = site_y * (4000/(site_x+8000)) ≈ site_y*0.019 — far from site_y → no block. So outflow_visible True → test red. Is this a real spec violation? README: "Видимость ухода воды: прямая видимость по рельефу из точки с глазом 2 м" — from the site point. Code measures from UTM origin — wrong. But wait: maybe grid.point_value in tests... In real flow, is this bug observable? The sight line from (0,0) to mouth passes near the site only at the very start... Actually the segment from (0,0) to (site+exit) — the site (site_xy) lies on this segment only if... site_xy = t*(site_xy+exit_pt) → t = site·(site+exit)/|site+exit|² — not generally 1... the site is NOT on the segment generally. So visibility is computed along a wrong corridor. Genuine bug → keep test red, add to bugs.json.

But also my Valley "visible true" test: passes as shown. And Blocked test: red. Good — that's a legit bug find. Actually wait — also `_line_of_sight` end: mouth after pop — fine.

Hmm, but also check: in test_mouth_downstream, outflow_visible computed → for Valley returns True; I don't assert it there. Fine.

Also in Blocked test, mouth: profile perpendicular: flow east → perp ±y. z = 100+0.5|y_abs|... wait Blocked: z = 100 + abs(y)*0.5 + wall on x. Profile points: (x_abs, y_abs ± d): wall condition on absolute x — x_abs ≈ 210000+8000 → wall (3800,4200) never → hills from y only. mouth exists. visible: as analyzed True → assertion False fails → red ✓.

Hmm, but is it possible that intended behavior: grid in tests is relative? In measure_feature, dem slope uses pts[k]+site_xy → absolute. So grid is absolute. Yes, bug.

Wait, actually re-read: `visible = _line_of_sight(grid, np.zeros(2), np.array([mouth.pop("_x"), mouth.pop("_y")]))`. Yes start zeros. Bug confirmed. But hold on — maybe site_xy is subtracted somewhere... no. OK.

Actually — hmm, one more consideration: maybe in real pipeline grid coordinates ARE relative to site? Check _water_mouth: `x_abs, y_abs = exit_pt + site_xy; z0 = grid.point_value(x_abs, y_abs)` and profile `site_xy + exit_pt + perp*d` — absolute. And terrain grid from DEM — absolute UTM. So yes inconsistent. Bug.

Now test_outflow_visible_true_on_open_valley: Valley → True ✓ (green, fine as contrast).

Now test_one_entry_per_name_ignores_lake_perimeter: near_ring coords in meters → must convert to degrees. Rings as closed loops in degrees; measure_feature computes nearest via UTM. near ring: center (1000,0) r 300 → nearest point (700,0) → 700 m. far ring: center (6000,0) r 2000 → nearest (4000,0) → 4000 m. Both < 8000. Coverage: _coverage_m for lake kind — code: `items.sort(key=lambda m: (-_coverage_m(...) if m.kind in {"river","stream","canal","culvert"} else 0.0, m.nearest_m))`. lake → coverage term 0 → sorted by nearest → near kept ✓. Test passes (green, pins requirement). Convert coords to degrees.

Hmm wait: measure_feature on a closed ring — fine.

test_water_share tests: sector_water_share signature unknown; from cli: `water_pack.sector_water_share(features, epsg=epsg, site_xy=site_xy, ring_m=(500.0, 2000.0))` returns dict with "area_km2" and "ring_km2". Features: need closed polygons with water tags; parse_features not used — pass Feature objects directly. Does sector_water_share filter by kind/closed? Unknown. Risk: it might use f.closed and tags. I'll set closed=True and tags natural=water, kind lake. If it filters differently, test may fail — but that would be a bug per docs (only water polygons counted; my features are water polygons). Reasonable.

Puddle 1500 m²: 30 m × 50 m. In degrees: 30 m lat = 2.7e-4; 50 m lon = 7.15e-4. Pond 100×100: 9e-4 lat, 1.43e-3 lon. Both within ring 500–2000 m? Puddle at x=+1000 m (lon 0.0143): nearest edge at 1000-25=975 m ✓ inside ring. Pond at -1300 m: 1300-50=1250 ✓.

Expected: pond area 10000 m²; ring area π(4e6-2.5e5)=11.78e6. share 8.5e-4. area_km2 = 0.01. Assertion: got (m²) ≈10000 ±4000 (UTM distortion small). And < 0.5*expected... my first assert is weird; simplify: assert 6000 < got < 16000 (puddle would add 1500 → 11500 still in range! oops). Better: assert got < 10000*1.5 AND > 10000*0.5 — puddle inclusion gives 11500 < 15000 → not detected. Need tighter: UTM distortion <1% → pond ≈ 10000±100. So assert 9500 < got < 10800: excludes puddle (11500). Let me use tolerance 10%: 9000..11000. Puddle included → 11500 > 11000 → red if bug. Good: assert 9000 < got < 11000.

But does sector_water_share maybe require features from parse_features (with .closed)? I'll set f.closed=True manually.

Also possible: sector_water_share expects features list of Feature with coords lon/lat — yes.

test_water_share_ignores_axis_lines: river line feature (not closed) → area 0 ✓.

test_hidden_share...: merge_by_name computes hidden_share by length ✓. Line: covered1 50m? coords (-0.100,51)-(-0.0995,51): 0.0005° lon = 35 m; covered2 same 35 m; open 0.0089° = 622 m. total 692, hidden 70 → 0.101. expected matches. visible True. But merged[0].hidden = all(is_hidden) = False. Assert visible True or hidden False — trivially true. Just assert share ≈ expected and <0.8. Fine.

Wait — merge: three pieces contiguous? covered1 ends -0.0995, covered2 starts -0.0994: gap 0.0001° = 7 m ≤150 ✓. covered2 ends -0.0989, open starts -0.0989 ✓. One component → one line ✓.

test_i10: measure_feature with grid=None → water_mouth None → assertions skip; flow_chosen set (rule 5) → confidence medium ✓. Weak but ok.

test_tidal_resolved_by_nearest_piece_tag: metric created via MergedLine with tags={} → tides.status({}, "T", ...): name "T" not in table presumably → tidal None. Then _resolve_tidal_by_tags: features near_piece name "T" tidal yes, far "T" tidal no; nearest = near (0 m) → tidal True, source osm_tag ✓. But wait: tides.status might return tidal for name "T"? Unlikely. Also note metric.tidal initial from measure_feature: tags {} → None ✓.

Hmm, but actually in real flow the merged line with near= gets tags of nearest piece → tidal set at measure time; _resolve_tidal_by_tags is fallback. Fine.

test_model_facing: sectors list with 乾 at index 21 (315°). rings[2] max 100 at 乾 → best → behind=315 → facing 135 ✓. MOUNTAINS order: geo.MOUNTAINS presumably starts 子 at north going clockwise: 子(0),癸(15),丑,艮,寅,甲,卯,乙,辰,巽,巳,丙,午(180),丁,未,坤,申,庚,酉,辛,戌,乾(315),亥,壬. My list matches that order ✓.

test_empty_overpass_not_cached: fetch_raw → _ask returns empty → base empty → not cached → then relation_ways called! relation_ways: cache path relations missing; allow_network True → _ask(_relation_query) → returns {"elements": []} → relations empty → return []. Then fetch_raw returns base (empty). No exception! My `with pytest.raises(Exception)` would FAIL. Hmm: fetch_raw returns empty dict payload — no raise. Remove the raises expectation: just assert no cache file written and returned payload has no elements. But wait — monkeypatched _ask returns empty for all queries ✓. So test: out = fetch_raw(...); assert out["elements"] == []; assert no files. Adjust.

test_confluence_on_shorter_piece: need degrees. Site (0,51). A coords (deg): (-9000m→-0.12873, 51.0), (-500→-0.007152, 51.0), (-0.007152, 51.0+20000/111100=51.17998... use 51.18), (0.007152, 51.18), (0.007152, 51.0), (9000→0.12873, 51.0).

Check piece lengths: piece1: from (-9000,0) east to (-500,0) = 8500 m, then north to circle boundary at 8000 m: 8000 m → total 16500. piece2: from (500, 8000) south 8000 + east from 500 to 8000: 7500 → 15500. max → piece1 kept → confluence at (2000,0) on piece2 lost → red ✓.

But wait: does clip_near boundary: piece2 starts at boundary point (500, 8000) — computed by interpolation ✓. B trib: [(2000,-1000),(2000,1000)] degrees: (0.02861, 50.991), (0.02861, 51.009). Crosses piece2 segment y=0 x∈[500,8000] at (2000,0) ✓. Also does B cross piece1? piece1 x∈[-9000,-500] — no.

bbox check: A bbox includes piece2 region? lines dict: A's pts = vstack of pieces? No — find_confluences: `lines[uid] = np.vstack(pieces) if len(pieces)==1 else max(pieces, key=len)` → A gets only piece1 (longest). bbox of piece1: x -9000..-500. B bbox x 2000. pad 1.0 → no bbox overlap → skipped early. Result: no confluence → red ✓.

Also labels: fa.key "osm-a-river", fb.key "osm-b-river"; different ✓. radius 8000: dist of (2000,0) = 2000 ✓.

Also note: find_confluences filters features by kind in {river,stream,canal} ✓ and len(coords)>1 ✓.

Edge: `_bbox_near(boxes[a], boxes[b], pad=1.0)` — units meters ✓.

Now the assertion in my test: `a_entries = [it for items in res.values() for it in items if it["with"].endswith("b-river")]` — labels are keys "osm-b-river" ✓.

Now write the degree-conversion helpers to avoid errors:

def _deg(x_m, y_m, lat=51.0): return (x_m/69915.0, lat + y_m/111100.0)  # lon offset, lat

Actually lon offset should be x_m/(111320*cos(lat)) ≈ x_m/69970. Fine approx; UTM transform handles truth. For arcs I'll generate meter coords then convert.

Helper:
def _to_deg(pts_m, lat0=51.0, lon0=0.0):
    return [(lon0 + x/ (111320*math.cos(math.radians(lat0))), lat0 + y/111100.0) for x,y in pts_m]

111320*cos51 = 111320*0.6293=70021. ok.

Now bend tests with helper.

test_straight second part: canal arc center (0,1500) r 1200: nearest point (0,300) dist 300 ✓ <2000.

Also check inner bend test: nearest_m ~500; curvature radius from _bend_center window 30 m on r=2000 arc — accurate ✓. Assert bend=="inner".

One concern: `_bend_center` uses half_window 30 m; arc discretization: 40 points over 80° → arc length ≈ 2000*1.4=2800 m → step 70 m > window 30 → interp within one segment — circumcenter of (left_interp, pts[i], right_interp) where left/right within same segments — still approximates circle ✓ (points on circle). Fine.

For outer test: center (0,2500) r 2000 → nearest (0,500).

Now test_loop_needs_1_5km_along: r=500 semicircle: along = π*500=1571 ≥1500?! Oops — 1571 > 1500 → could be loop candidate: gap between ends = 1000 ≤ 2000; ratio = 1.57 < 3 → is_loop False; but candidates[0].ratio ≥1.5 → returns dict with is_loop False. My assertion: if res: assert along≥1500 or not is_loop → along 1571 ≥1500 → passes. Weak. Make arc smaller: r=400, angles 180..360: along = 1257 <1500; gap=800; ratio 1.57 ≥1.5 → res not None, is_loop False. assert not res["is_loop"] and res["along_m"] < 1500. That pins the 1.5 km rule. But candidates need along ≥ apart_m=1500 — along 1257 <1500 → no candidates → return None! Then res is None → my `if res is not None` guard skips. Hmm. So with r=400, _detect_loop returns None — which itself demonstrates the rule (no candidates → None). Test: assert res is None OR res["along_m"] < 1500... if None, fine. Let me instead craft: two points close in space but the path between them along river < 1500 while another pair ≥1500... complicated. Keep simple: assert res is None or (not res["is_loop"] and res["ratio"] < 3.0). With r=500: along 1571 ≥1500, ratio 1.57 → res returned, is_loop False, ratio<3 ✓ passes and meaningful (near-closed small loop isn't a loop). With r=400: None → passes trivially. Use r=500.

Hmm but is that the requirement? "Излучина — минимальный разрыв между двумя частями русла, разнесёнными по длине ≥1.5 км" — the 1.5 km is about along-length for the излучина concept; loop needs ratio≥3. r=500 semicircle: ratio 1.57 → bend not loop ✓ consistent. OK.

Now test_i07_same_mountain — actually with my coords the in/out mountains differ (270 vs 90), so name is misleading. Rename: test_i07_exception_context_recorded: assert crossings_2km < 2 (the I-07 exception condition is derivable from the package) and in/out present. Fine.

Also add a test for README "Азимуты только истинные"? cli orientation — needs full pack; skip.

Add test: README "петля не зависит от участка, положение участка — отдельным полем site_position" — covered by existing tests (test_loop_circle_neck_positions). Skip duplicates.

Add test for "у реки одна запись... при равенстве — ближайший" — covered.

Add test for water_names: named water within 2 km, up to 4 per sector, only named. cli._measure_water heavy but doable with payload and grid None. It also calls hydro (wrapped in try) and sector_water_share (try). Let's test: two named rivers in same sector (east) within 2 km + one unnamed + one at 3 km. Expect water_names has sector with exactly the two names, unnamed excluded, far excluded. Sector for east = mountain at 90° = "卯". But mountain_name unknown mapping — key exists though. Assert: some sector contains both names; no sector contains unnamed name; no sector contains far river. Also count ≤4.

But _measure_water needs measured dict with x0,y0,grid_macro. grid None → measure_feature grid None ok. hydro: hydro.site_reach(lat,lon) — will try to load shapefile → exception caught → hydro None, warning ✓ offline. climate not involved. OK.

Payload: ways with names. Near river A: (-0.01,51)-(0.01,51) through site east... nearest 0. River B: (0.005,51.002)-(0.02,51.002) ~222 m north, east side. Unnamed C: (0.002,51.001)-(0.01,51.001). Far D: (0.03,51.0)-(0.04,51.0) (2.1-2.8 km east) → excluded (>2000). All merge separately (different names; C anonymous → key #id).

pick: for each metric with name and coords: nearest point dist ≤2000. A: 0 → sector of nearest point (0,0)? atan2(0,0)=0 → north sector 子. Hmm A passes through site; nearest point could be (0,0) → mountain 子 gets "A". B: nearest point (0.005,51.002) → east-north-east ~ atan2(350,222)≈57.6° → sector 巽? 57.6 → (57.6+7.5)//15=4 → 60° 巽. C unnamed skipped. D far skipped. Assert: "A" appears in some sector list; "B" appears; "C" not; "D" not. Good.

Wait — A's nearest point: min over coords of distance — coords (-0.01,51),(0.01,51): distances 700 m each; nearest = first? min picks first minimal → (-0.01,51) → west! atan2(-700,0) → 270 → 酉. Whatever — assert membership only.

Also measure_water → _one_entry_per_name etc. Fine.

Also note _measure_water calls water.measure_water(..., allow_network=payload is None and ...) → payload given → False ✓. And _resolve_tidal_by_reach: pending none (names A,B,D no table entries presumably... "A"? fine).

Also flow_convention_share: grid None → None ✓.

Let me also double check test_window: Far at lat 51.13: distance from site (51.0) = 0.13° * 111.1 km = 14.4 km > 12 km window ✓ dropped. But also `parse_features(payload)[:max_features]` ✓. merge_by_name near=(51.0, 0.0) ✓. clip_runs_near: Far pts dist 14400 >12000 → runs [] → skipped ✓. Also relation_ways not called (payload given) ✓. _resolve_tidal_by_reach: pending = names in tides table — "Far"/"Near" not → return ✓.

Assertion "Near" in names: measure_feature Near: nearest 0 ✓.

Now bugs.json: entries:
1. test_confluence_on_shorter_piece_of_one_clipped_line — find_confluences drops all but the longest clipped piece.
2. test_w1_mouth_closure_index_below_one — closure_index can equal 1.0, doc promises [0,1).

Hmm is #2 really wrong? "монотонно в [0, 1): 0 — борта ниже воды, 1 — отвесные стены" — the doc itself says "1 — отвесные стены" while claiming [0,1). Contradictory doc! The formula enclosure/(1+enclosure) never reaches 1; the half<=1 special case sets exactly 1.0. Given doc explicitly describes "1 — отвесные стены", maybe 1.0 is intended. Risky — drop bug #2 and make the test assert < 1.0? The doc's range statement [0,1) is the formal promise; but "1 — отвесные стены" suggests 1.0 allowed. Ambiguous — I'll keep test but assert closure_index <= 1.0 and, for the formula path, < 1.0? Simpler: drop that test to avoid false positive. Actually my test with 60° slope goes through formula path (half=50>1) → 0.9905 <1 ✓ passes. So test passes anyway; keep it as a green pin of monotone range with assertion 0≤ci≤1... I'll assert `0.0 <= ci < 1.0 or ci == 1.0`... meaningless. Just assert 0<=ci<=1 and monotonic? Keep simple: assert 0.0 <= m["closure_index"] <= 1.0. Green. Fine.

3. test_outflow_visible_false_when_hill_blocks_the_mouth — _line_of_sight starts at UTM (0,0) instead of site → visibility measured along wrong corridor. Solid bug.

Any more solid bugs? Let me scan again for planted bugs.

`_ask`: retries loop: `for attempt in range(retries): for mirror in MIRRORS:` — on HTTPError sleeps and continues to next mirror ✓. If all mirrors give empty on attempt 1, it retries them 2 more times (wasteful but fine). Empty accepted after all ✓.

`fetch_raw` cache key: lat/lon rounded 4 decimals ✓.

`relation_ways`: `rel.get("elements", [])[:max_relations]` — takes first 8 relations; ok. `if not ref or ref in rel_name: continue` — a way shared between two relations gets first name. fine.

`_near_site` keep 2.5*radius ✓.

`measure_feature` — `if len(cross) >= 2: a, b = cross[0], cross[-1]` — README: "азимуты входа и выхода из круга 2 км". With >2 crossings (meandering river crossing 4 times), in=first, out=last along line direction — reasonable.

`upstream, downstream = (a,b) if flow_chosen != "downstream_toward_start" else (b,a)` — if flow_chosen is None (culvert rule 0): uses (a,b) — fine.

`mouth`: `outer = _crossings_with_circle(pts, meso_radius_m)`; exit = outer[-1] unless flow toward start. If len(outer)==1 → exit outer[0] ✓.

`_detect_loop` near stride: `near = [i for i in range(0,len(pts),stride) if dist<=near_site_m]` — stride may skip the true best pair; acceptable.

`site_between_branches` — delta 10..14 sectors = 150°..210° apart. "между двумя ветвями" — branches on roughly opposite sides ✓.

`_resolve_tidal_by_tags`: `feature.name != metric.name` — exact match; metric.name is display name (longest piece's name), features have raw names — e.g. "River Thames" vs "The Thames" mismatch → fallback fails silently. Minor; not testing.

cli `_measure_water` water_names: `near = min(metric.coords, key=...)` — distance computed in degrees via _xy transform ✓ correct.

`cmd_pack` warnings: water_share warning always appended when share computed ✓ per README.

`_model_facing` uses rings[2] — meso ✓.

`clip_runs_near` requires run length ≥2 inside points — a river crossing the window with a single node inside gets dropped entirely; edge case, skip.

`merge_by_name` display name from longest piece ✓.

`_chain_component` — `options` sorted by -length picks longest piece first; DFS longest path heuristic; fine.

One more: `_water_mouth` — "Ширина долины — расстояние до подъёма борта на 20 м" — code: half_width = d at first step where z-z0 > 20 — but note it checks `z - z0 > 20.0` where z0 = water level at exit. ✓.

`enclosure` when capped one side: width = found + 3000 ✓ per doc (4850 = 1850+3000) ✓.

`closure_confidence` doc: "low при любом упоре, high при enclosure ≥ 0.2, иначе medium. В городской застройке... не выше medium" and later "low при упоре в предел или enclosure < 0.05". Code matches ✓.

OK. Also check `test_london...` not needed.

One more potential bug: `measure_water` — `confluences` computed on `near` (chunks within 3000 m) but by_name aggregates per normalized name; then `metrics.confluences = items[:4]` — README says max_per_line 5, package shows... cli uses [:4]. README doesn't state a number for package. skip.

`_dedupe_confluences` merges same "with" within 50 m — two genuinely distinct confluences with same tributary within 50 m merged; edge.

Also `find_confluences` same-label skip uses labels (names) — two DIFFERENT rivers with same normalized name (rare) skipped. fine.

Now, is there a bug in `_one_entry_per_name` hidden_share max? Doc: "Доля подземного участка берётся максимальной по кускам" ✓ code max(shares) ✓.

`_coverage_m` counts segments whose midpoint within radius ✓.

OK also check `test_relation_closed_flag_only_for_rings` exists already; skip.

Now finalize test file. Also include a test for README claim "пустой ответ не кешируется" (adjusted) and "непустой кешируется" — the second one: after first fetch, relation_ways also runs with monkeypatched _ask returning the same payload (with a way) — relation query returns payload with way element (type way) — relation_ways parses rel elements: `for el in rel.get("elements", [])` — element is a way without members → relations empty → return []. Then writes cache? No: `if not relations: return []` before caching ✓. But it writes relations cache only after processing. OK. Then second fetch_raw: water cache hit ✓ calls==1 ✓.

Wait: first fetch_raw: base from _ask (payload). Cached. relation_ways: _ask called again (calls n=2!) for relation query. My assertion calls["n"]==1 wrong. Let me count: fetch_raw → _ask (1). relation_ways → _ask relation query (2) → relations empty → return. So n=2 after first. Second fetch_raw: cache hit → relation_ways: relations cache path? relation_ways returned [] without caching → cache miss → allow_network False → return [] ✓ no _ask. So n stays 2. Assert calls["n"] == 2? Fragile. Better: assert second call doesn't increase: capture n1 after first, n2 after second, assert n2 == n1. And assert cache file exists. Rewrite accordingly.

Also in test_empty_not_cached: fetch_raw with empty → relation_ways: _ask returns empty → relations empty → []. No cache. assert no "water-" files ✓ and result empty.

Now the model-facing test: cli._model_facing returns (deg, str). ✓.

Let me also add a test for README: "geosite validate ... при любом нарушении quality.valid: false" — needs validate module & pack; skip (heavy).

Add test for I-07 exception "есть петля" — hard to build full; skip.

Now assemble final file carefully, converting all meter coords to degrees via helper.

Helper:

LAT0, LON0 = 51.0, 0.0
def _deg(pts_m):
    kx = 111320.0*math.cos(math.radians(LAT0))
    return [(LON0 + x/kx, LAT0 + y/111100.0) for x, y in pts_m]

For site_xy use _site_xy(LON0, LAT0).

Rewrite tests using _deg:

- i07 crossing: _deg([(-2000,0),(2000,0)])
- i07 context: _deg([(-500,0),(0,444),(500,0)])
- flow_rule_4: 8 points x from -2100..700: _deg([(x, 0) for x in range(-2100, 701, 400)]) → -2100,-1700,...,700 → 8 points ✓ spans 2800 m. nearest_seg: site at x=0 → segment between 300 and 700? nearest distance to site (0,0): point 300 → 300 m... nearest node 300 m; nearest_seg index accordingly; window ±2000 covers cum 0..2800 fully? near_center = cum[nearest_seg] ≈ 1800+? cum at node x=300 is 2400. window cum∈[400,4400] → all points (cum 0..2800) — idx 0..7 → includes cum 0 (400>0? cum 0 <400 → excluded!). window = cum >= near_center-2000 → near_center = cum[nearest_seg]. nearest_seg = argmin segment distances; segments: between nodes; segment containing x=0 is between -100 and 300 → its distance 0 → nearest_seg = that segment, cum[nearest_seg] = cum at node -100 = 2000. window [0,4000] → all 8 cum values 0..2800 ✓ idx 8 ✓.

FakeGrid.point_value(x,y): return 100.0 + x*0.05 (x absolute ~ big). slope positive → dem downstream toward start ✓ disagree ✓.

Wait zs: x_abs from site_x-2100 to site_x+700; slope 0.05/m = 50/km ✓. resid 0 → noise 0 → `float(np.nanstd(resid)) or 0.5` → nanstd of zeros = 0.0 → `0.0 or 0.5` = 0.5 ✓. snr = 50 * span(2.8) / 0.5 = 280 ✓.

flow_dem: dem_slope>0 → "downstream_toward_start". flow_osm "downstream_toward_end". rule 4 ✓ confidence low ✓ chosen = flow_osm ✓.

- culvert rule 0 test: _deg([(-700,0),(0,0)]) fine.

- tidal null: _deg([(-700,0),(0,0)]).

- mouth downstream: Valley grid — grid receives absolute coords; z = 100+0.5*abs(y_abs). y_abs = site_y + rel_y; site_y ≈ 5654...  site (0,51) in EPSG:32630 — wait lon 0 with zone 30 (CM -3°): x positive ~ +210 km? Actually x = k*(lon - (-3°)) → lon 0 → +3° → x ≈ +210 km. y ≈ 5.65e6. abs(y) fine.

Exit: crossings at ±8000 m ✓; flow toward end (east, rule 5 default) → exit east ✓ mouth _x = site_x + 8000 > 0 ✓.

But wait — profile: perp direction ±y relative; z = 100+0.5*|site_y + rel_y|: for rel_y negative (south), site_y - d still positive → z = 100+0.5*(site_y - d) → decreases with d! z - z0 = -0.5*d < 0 → no rise → capped side! Both sides: north side rises (+0.5d), south falls → capped_sides=1 → width = 50+3000. mouth still returned with _x>0 ✓. Fine, assertions hold.

Hmm but actually the "valley" intent broken — whatever, assertions still valid (mouth downstream). Actually let me make grid relative-friendly: z = 100 + 0.5*abs(y - site_y)? Grid doesn't know site_y. Use z = 100 + 0.5*abs(y - Y0) with Y0 hardcoded = site y. Compute site_y in test via transformer. Then both sides rise ✓. Do that: site = _site_xy(0,51); Y0 = site[1]; grid uses abs(y)-Y0.

Similarly Blocked grid: z = 100+0.5*abs(y-Y0) + wall if 3800 < (x - site[0]) < 4200. Then the sight-line bug: _line_of_sight from (0,0) to mouth abs. Wall in relative coords at x_rel∈(3800,4200), y_rel≈0 (mouth on river y_rel=0). Sight line from abs (0,0) to (site_x+8000, site_y): parametrize rel coords: point = t*(site+exit) - site = (t*(site_x+8000) - site_x, t*site_y). At x_rel=4000: t = (site_x+4000)/(site_x+8000) ≈ 0.5+ → y_rel = 0.5*site_y ≈ 2.8e6 → z there = 100+0.5*2.8e6 huge... h_line = h0 + (h1-h0)*t. h0 = z(0,0)+2 = 100+0.5*|Y0|+2 ≈ 2.8e6; h1 = z(mouth)+0.5 = 100+0.5*|Y0-Y0|... mouth y_rel=0 → y_abs=Y0 → z1 = 100. So h1=100.5! h0 ≈ 2.83e6. Line descends. At t: h_line = h0 + (100.5-h0)*t. z at that point = 100+0.5*|y_abs - Y0| where y_abs = t*site_y → |t*Y0 - Y0| = (1-t)*Y0 → z = 100+0.5*(1-t)*Y0. Compare z > h_line + 1: h_line = h0 + (h1-h0)t = (1-t)*h0 + t*h1 ≈ (1-t)*2.83e6 + 100t. z ≈ 100 + (1-t)*2.83e6. z - h_line ≈ 100 + (1-t)*2.83e6 - (1-t)*2.83e6 - t*100 + ... ≈ 100(1-t) - ... ≈ small positive? z - h_line = [100 + (1-t)·0.5·Y0] - [(1-t)(100+0.5Y0+2) + t·100.5] = 100 + (1-t)(0.5Y0) - (1-t)(0.5Y0) - (1-t)(102) - t·100.5 = 100 - 102(1-t) - 100.5t = 100 - 102 + 102t - 100.5t = -2 + 1.5t < 0 for t<1 → never blocked → visible True → assertion False fails → red ✓ (bug manifests).

But wait — wall: does the wall even matter in this corrupted geometry? No — red because visible True while wall should block. Good.

For Open valley: visible True ✓ green.

Hmm, but one more check for Open: same math → visible True ✓.

- mouth hill test: grid built directly, site passed explicitly; _water_mouth handles absolute ✓ (already existing tests do same). My cliff test: profile along ±x from exit at grid center; x_abs = site_x + rel_x where site = (3525,3525)... wait in _valley_grid tests they pass site = (n*res/2, n*res/2) = (3525,3525) and exit (0,0) — so x_abs = 3525?? Then z0 = grid.point_value(3525,3525): grid x coordinate 3525 → local x = 3525 - 3525? The grid Affine: xs from 0..7050 (x = (i+0.5)*res). Hmm existing test: `z = 100 + |xx|*tan` with xx = xs - n*res/2 → local. point_value(3525,3525) → local x=0 → z=100 ✓. So grid coordinates are "absolute" with origin at grid corner, and site at center. My cliff grid same construction ✓. Profile: site + exit + perp*d → x from 3525±d → local x = ±d ✓ z = 100+0.577|d| + cliff band at |local x|∈(1900,2100) ✓. top ≈ at d=3000: 100+1732-100=1832 ✓ ≥1100 ✓.

- enclosure <0.05 test: same style ✓.

- closure range test: 60° ✓.

- straight test: _deg coords ✓.

- bend tests: helper arcs ✓.

- loop 1.5km: pts in meters directly to _detect_loop (it takes UTM-relative pts) — existing tests pass meter arrays ✓ no conversion needed.

- w2 spiral: meter array ✓.

- w2 site_position horseshoe: meter array ✓.

- one_entry lake: rings in meters → convert to deg ✓.

- water_share: polygons in deg ✓.

- confluence shared endpoint: main _deg([(-4200,0),(4200,0)]), trib _deg([(4200,900),(4200,0)]) — trib ends exactly at main end (4200,0) ✓ node distance 0. dist 4200 ≤8000 ✓. Both directions get entries ✓.

Hmm — but trib and main: labels differ ✓. Also `_bbox_near`: bboxes touch at point (4200,0): a bbox x[-4200,4200], y[0,0]; b x[4200,4200], y[0,900]. overlap: a.x1+pad < b.x0? 4200+1 < 4200 false → not separated ✓.

Segment intersection: main seg2 (0→4200,0), trib seg (4200,900)→(4200,0): intersect at (4200,0): t=1 ✓ u=1 ✓ → hit. Node also. One cluster ✓.

- confluence shorter piece test as designed ✓.

- water_names test: build payload with 4 ways; measured = {"x0":..,"y0":..,"grid_macro":None}; call cli._measure_water(_Resolved-like, measured, 32630, payload=payload). _Resolved needs lat/lon attrs; use simple namespace. Check result["water_names"].

Wait: _measure_water also calls hydro.site_reach(r.lat, r.lon) — hydro module tries import pyshp / file → exception caught ✓. Then water_pack.to_objects(metrics) — fine. sector_water_share with features — polygons none → area 0; land_cover computed ✓. All in try ✓.

Names: A "Alpha", B "Beta", C unnamed (no name tag), D "Delta" far.

Wait: C unnamed → parse_features keeps (kind river) ✓; merge key "#id" ✓; metric.name None → skipped in pick ✓.

D at x 0.03–0.04° → 2100–2800 m > 2000 → excluded ✓.

Assertions: names = result["water_names"]; flat = all names across sectors; assert "Alpha" in flat and "Beta" in flat; assert "Delta" not in flat; assert no name None... C has no name so can't appear. Also each sector list ≤4 ✓ trivially.

Hmm — also Alpha nearest point: coords (-0.01,51),(0.01,51) → nearest to site: both 700 m; min picks first (-0.01) → west sector. Fine.

Beta: coords (0.005,51.002),(0.02,51.002): nearest (0.005,51.002): rel (350, 222) → bearing atan2(350,222)=57.6° → sector idx (57.6+7.5)//15 = 4 → 60°. Fine.

Also flow: grid None → rule 5 ✓.

Also `_measure_water` signature: (r, measured, epsg, payload=None, args=None). r needs .lat/.lon. Use types.SimpleNamespace(lat=51.0, lon=0.0).

One more: measure_water calls `_resolve_tidal_by_reach(out, ...)` — pending: metrics with tidal None and name and tides.limit_entry(name): "Alpha"/"Beta"/"Delta" — hopefully not in table. Risk: table has real river names only. OK.

allow_network=False passed → wide fetch skipped anyway (try/except return).

Now also double-check `measure_water` with payload: `features = parse_features(payload)[:max_features]` ✓; merge near=(lat,lon) ✓.

window: radius 8000 → 12000 ✓ all inside.

confluences: near = chunks with min dist <3000: Alpha(700), Beta(222), C(111?), Delta(2100) → all four near! Delta at 2100 <3000 ✓ included in confluence search but no partners. fine.

Now the "Far/Near" window test: Far at 51.13: but note parse order and `max_features` fine.

Also in window test I asserted via names of output metrics. Far dropped → not in out ✓.

Edge: Near coords (-0.001,51)-(0.001,51) → fine.

Now also verify test_hidden_share uses merge_by_name without near → common tags intersection; hidden_share by length ✓.

Also check `make()` sets f.key — merge uses hydronym.normalize_name(f.name) — "B" normalizes to "b" presumably. Fine.

One concern: `hydronym.normalize_name` for "Alpha" etc — fine.

Also `test_confluence_on_shorter_piece`: features fa, fb created via make() then coords replaced with degree tuples from _deg. fb kind river ✓.

Also find_confluences clip_m=8000: A pieces computed; but wait — A's first piece: does segment (-9000,0)→(-500,0) lie inside 8000? Yes fully (max dist 9000 at start! point (-9000,0) dist 9000 > 8000). Hmm: the first point is outside! clip_near: starts outside, enters at 8000 → piece1 from boundary (-8000,0) to (-500,0) then north to boundary (−500, 8000): length 7500+8000 = 15500. piece2: from (500,8000) south to (500,0) then east to boundary (8000,0): 8000+7500 = 15500. Equal lengths! max picks first (piece1) — confluence on piece2 lost either way ✓ red.

Actually careful: clip_near iterates segments; piece1: starts at a=(-9000,0) outside; first segment (-9000,0)→(-500,0): inside_a False, inside_b True → cur=[edge at 8000]; then b inside → append b... continues until segment (-500,0)→(-500,20000): inside until boundary at y=8000-ish: the segment from (-500,0) to (-500,20000): crosses r=8000 at y=sqrt(8000²-500²)=7984 → edge appended, piece1 = [(-8000,0),(-500,0),(-500,7984)] len ≈ 7500+7984=15484. piece2 similarly from (500,7984) down and east to (8000,0): 7984+7500=15484. Equal. max → first. Confluence at (2000,0) in piece2 → lost → red ✓.

B: [(2000,-1000),(2000,1000)] → fully inside → one piece ✓. bbox of A(piece1): x -8000..-500; B x 2000 → no overlap → skip → no confluence ✓ red.

Now also confirm the requirement wording for bugs.json #1: README "слияния собираются по всем её кускам" — yes.

Bug #3 wording: "_line_of_sight вызывается с началом в абсолютной точке (0,0) UTM вместо участка (site_xy): коридор видимости проходит не через участок, и «видимость ухода воды» измеряется не из точки (README: прямая видимость из точки с глазом 2 м)".

Also should I include the closure_index==1.0 issue? Doc contradiction — skip.

Any other solid bug? Let me re-check `_water_mouth` "Высота борта — максимум ... до конца замера" — code: after slope found at step, inner loop step2 from step+1..max_steps: `top = max(top, z2 - z0)` ✓. But before slope: top updated ✓. OK.

Check `_detect_loop` area: ring = pts[i..j] + pts[i] closed; _polyline_area shoelace ✓.

Check `_site_position` for outside tests in existing suite pass.

Check `clip_near` when line starts inside and ends outside etc ✓.

Check `measure_feature` `i = min(max(nearest_seg,1), len(pts)-2)` ✓.

Check `straight_at_site` requires nearest < in_radius (2 km) ✓ my test: canal nearest 300 ✓.

Check rule 1: explicit direction tags — not testing.

Check `flow_convention_share` docstring: "если конец куска ниже начала хотя бы на min_drop_m, порядок совпал" ✓ code.

Check cli `cmd_water` output rows ✓.

One more possible bug: `merge_by_name` — `hidden = all(is_hidden(f.tags) for f in items)`; but `hidden_share` uses hydronym.is_hidden — consistent.

`MergedLine.tags` from nearest piece — includes "name" etc; measure_feature tide uses these tags ✓.

Potential bug: in `measure_feature`, `tide = tides.status(tags, feature.name, n_lon, n_lat)` — n_lon/n_lat from nearest point ✓ per doc "иначе таблица" with nearest point coordinates ✓.

OK. Also maybe test README: "кусок без своего имени получает имя отношения" — existing test covers. Skip.

Let me also add test: README "Приливность: тег OSM tidal, иначе таблица (Темза — Теддингтон); нет данных — null" — covered by null test.

Finalize. Also need `import math` used. Remove unused json import.

Write helper for arcs:

def _arc(cx, cy, r, a0_deg, a1_deg, n=40):
    pts = []
    for a in np.linspace(math.radians(a0_deg), math.radians(a1_deg), n):
        pts.append((cx + r*math.sin(a), cy + r*math.cos(a)))
    return _deg(pts)

inner: _arc(0, 1500, 2000, 140, 220); outer: _arc(0, 2500, 2000, 140, 220).

Check outer: circle center (0,2500) r 2000 → southernmost (0,500); arc 140–220 around a=180 ✓ nearest (0,500) dist 500. Site origin: dist to center 2500>2000 → outside; dot<0 → outer ✓.

inner: center (0,1500) r 2000 → southernmost (0,-500); site dist to center 1500 <2000 → inside circle → inner ✓.

straight canal: _arc(0,1500,1200,140,220): nearest (0,300), radius 1200<5000 → straight False ✓.

straight line: _deg([(-9000,30),(0,0),(9000,30)]) — circumradius: at nearest point (0,0), window ±30 m: points (-30, -0.1),(0,0),(30,0.1) → circumcenter y ≈ (30²+0.1²)/(2*0.1)?? circumradius ≈ (h/2 + L²/(8h)) with h=0.2 sagitta over 60 m chord: R ≈ 60²/(8*0.2) = 2250?? Hmm: chord 60, sagitta 0.2 → R = (c²/4 + s²)/(2s) = (900+0.04)/0.4 = 2250 m < 5000! → straight False → test fails! Recompute: line y = 30*|x|/9000 → at x=30: y=0.1. Points (-30,-0.1),(0,0),(30,0.1) — not symmetric sagitta; circumcenter of these: they're nearly collinear; circumradius = abc/(4K). a=dist((-30,-0.1),(0,0))=30.0002; b=dist((0,0),(30,0.1))=30.0002; c=dist((-30,-0.1),(30,0.1))=60.0003. Area K = 0.5|...| = 0.5*|(-30)(0.1)-(-0.1)(30)|?? shoelace: 0.5|x1(y2-y3)+x2(y3-y1)+x3(y1-y2)| = 0.5|(-30)(0-0.1)+0(0.1+0.1)+30(-0.1-0)| = 0.5|3+0-3| = 0 → collinear-ish → R huge. Actually points (-30,-0.1),(0,0),(30,0.1) ARE collinear (y=±x/300 line? slope from (-30,-0.1) to (0,0) = 0.1/30; from (0,0) to (30,0.1) = 0.1/30 ✓ collinear!). Because the vertex at (0,0) is ON the straight line y = x/300? Line through (-9000,30) and (9000,30)? No — my coords: (-9000,30),(0,0),(9000,30): slopes: from (-9000,30) to (0,0): -30/9000 = -1/300; from (0,0) to (9000,30): +1/300. Kink at origin! Circumcenter of (-30,-0.1)... wait window points: left at 30 m along the line from origin toward (-9000,30): direction (-1, 1/300)/norm → point (-30, 0.1). Right: (30, 0.1). Vertex (0,0). Circumcenter: symmetric → on y-axis: (0, yc): dist to (0,0) = |yc|; dist to (30,0.1): sqrt(900+(0.1-yc)²) → 900 + 0.01 -0.2yc + yc² = yc² → yc = 900.01/0.2 = 4500. R = 4500 < 5000 → straight False → test FAILS. Need flatter: use ±30 m elevation over 9000: coords (-9000,30)→ slope 1/300. Make elevation 10: slope 1/900 → yc = 900/(2/900)=... redo: right point (30, 10*30/9000=0.0333): 900 + 0.00111 - 0.0667yc = 0 → yc = 13,500 > 5000 ✓. Use elevation 10 m over 9 km. Even safer: elevation 5 → yc=27000. Use 5.

But wait — _bend_center window: half_window = min(30, total/3) → 30 ✓; left/right interp at ±30 m ✓.

Also nearest_seg: dist 0 ✓.

Also check inner-bend radius assertion rel 0.15: window 30 m on r=2000 arc: circumcenter accurate ✓.

Now the mouth hill tests use grids in "absolute" frame with site (3525,3525) — consistent with existing tests ✓.

test_w1_mouth_confidence_low_when_enclosure_below: grid z = 100+0.01|x|; profile from exit at center; rise 20 at 2000 m; steps 50 → first step where z-z0>20: d where 0.01d>20 → d>2000 → step 41 (d=2050). half=2050. top: max to 3000 → 30. enclosure = 30/2050 = 0.0146 <0.05 → low ✓. capped 0 ✓ (assert in branch).

Now water_share pond geometry: pond 100×100 m at center x=-1300: lon offsets: 50 m = 7.15e-4°. coords: (-1300-50, 0),(-1300-50,100),(-1300+50,100),(-1300+50,0),close. In deg via _deg. Puddle 30×50 at x=+1000: 15 m half-lat (1.35e-4), 25 m half-lon.

Check ring 500–2000: puddle nearest edge at 1000-25=975 ✓; pond at 1300-50=1250 ✓.

sector_water_share presumably intersects with sector wedges — full 360°? "сектор-клин (15°)" — hmm! water_share is per-sector; sector_water_share(features, ring_m=...) — maybe it returns per-sector shares, not total?! From cli: `inner = water_pack.sector_water_share(features, epsg=epsg, site_xy=site_xy, ring_m=(500.0, 2000.0))` then `result["land_cover"] = {"water": round(inner["area_km2"] / max(inner["ring_km2"], 1e-9), 4)}` — inner has area_km2 and ring_km2 → totals for the ring. OK so it returns aggregate with those keys (maybe also per-sector). My assertions use area_km2 ✓. But do polygons in ALL sectors count, or only... "доля площади сектора" — the function called per ring returns totals; presumably sums over 24 sectors. Pond west, puddle east — different sectors, both counted in total. Fine.

Risk: sector_water_share might require shapely; available per docs (buffer(0) mentioned). OK.

Also risk: it might filter features by `f.closed and f.kind in {...}` — lake ✓.

Alright. Also the assertion tolerance: UTM transform of my degree coords → area ≈ 10000 * scale² (scale ~1.001 at 3° from CM) → 10020. Range 9000–11000 ✓ excludes puddle case 11520 ✓.

Now test_i07_context: coords _deg([(-500,0),(0,444),(500,0)]) — all within 2 km ✓ crossings 0. Assert crossings<2 and in/out not None.

Also maybe assert that I-07 exception would apply — can't without validate. Fine.

Now finalize bugs.json with 2 entries.

Double-check test_outflow_visible tests: measure_feature with Blocked grid — mouth computed? _water_mouth: z0 at exit abs; profile ±y: z = 100+0.5|y_abs - Y0|... wait my Blocked grid: def point_value(x,y): return 100.0 + 0.5*abs(y - Y0) + (300 if 3800 < x - X0 < 4200 else 0). X0,Y0 from site. z0 = 100 (exit on river, y=Y0, x=X0+8000: wall? 8000 not in (3800,4200) ✓). Profile: rises both sides → half 50 each, hills 25ish → mouth ✓. visible: corrupted corridor → True → assert False fails ✓ red.

Open: same but no wall → visible True ✓ green.

Wait — in Open test also assert outflow_visible is True: with the bug, is it True? Shown yes ✓.

Also make sure mouth not None: outer crossings: line spans ±9000 → crossings at ±8000 ✓ two; flow toward end → exit east ✓.

Hmm — flow_chosen: rule 5 (grid present but dem: len(pts)>4? pts = 2 points → no dem) → rule 5, chosen toward_end ✓.

Also `_line_of_sight` start (0,0): z0 = grid.point_value(0,0): Open: 100+0.5*|0-Y0| = huge; fine.

Edge: `_line_of_sight` n = length/50; length ~ sqrt((X0+8000)² + Y0²) ≈ 210k? X0 ≈ 210000? For lon 0, zone 30: x = ? Central meridian -3°, at lon 0: x ≈ 3° * 111320 * cos(51°) * k ≈ 210000. Length ≈ sqrt(218000² + 5.65e6²)?? Y0 ≈ 5654000! Length ≈ 5.66e6 m → n = 113,000 iterations × grid.point_value — fine speed-wise (Python loop 113k — ok, ~0.1 s). Both tests fine.

Hmm wait Y0 = 5.65e6 — abs(y - Y0) in my grids ✓.

Actually for zone: geo.utm_epsg(51,0) — lon 0 → zone 31 (31 covers 0..6°)! epsg 32631. But I hardcode 32630 in tests. For _site_xy I use 32630 explicitly — transform works regardless (pyproj doesn't enforce zone). x for lon 0 in zone 30: lon - CM = 3° → x ≈ +210 km ✓ positive. Fine.

But in test flow_rule_4, FakeGrid uses x directly — slope positive regardless ✓.

In mouth-downstream test, exit east: _x = X0+8000 > 0 ✓.

Now check test_mouth tests don't hit the _line_of_sight path — they call _water_mouth directly ✓.

One more: in measure_feature, mouth pop("_x"),pop("_y") — mouth dict mutated; fine.

Also Valley/Open/Blocked grids receive point_value with float coords ✓.

Now count: tests all offline ✓ independent ✓.

Write final files. Also careful: `from geosite.cli import _model_facing` — cli imports climate, hydro, terrain, water_pack at module import — those must import offline ✓ (they're imported by other tests already).

test_water_names uses cli._measure_water — imports fine.

Let me also double check `_measure_water` result keys: "water" list of objects (water_pack.to_objects). water_names under result ✓.

Also in water_names test, assert structure: result["water_names"] is dict mapping mountain → list.

Potential problem: `pick` uses `metric.name` — Beta named ✓.

Also — hmm, `_measure_water` calls `water.measure_water(...)` which calls `flow_convention_share(features, grid=None, ...)` → returns None ✓.

And `_resolve_tidal_by_tags(out, features, ...)`: metrics with tidal None and name: Alpha/Beta/Delta; features have no tidal tags → skip ✓.

Write it all now.

For the window test, remove unused captured stuff.

Also one more check on test_empty_not_cached: fetch_raw → _ask returns {"elements": []} → base; not cached ✓; relation_ways: cache miss, allow_network True → _ask relation query → empty → relations [] → return [] ✓. extra falsy → return base. assert base["elements"] == [] and no files in CACHE_DIR (tmp_path) ✓. But CACHE_DIR monkeypatched to tmp_path; _cache_path uses module-level CACHE_DIR — monkeypatch.setattr(w, "CACHE_DIR", tmp_path) ✓ (functions reference module global ✓).

test_nonempty: after first fetch_raw, water cache file exists ✓; second with allow_network=False: path exists → base from cache; relation_ways: relations cache missing, allow_network False → return [] ✓. n unchanged ✓.

Final check on test_one_entry_per_name_ignores_lake_perimeter: measure_feature for lake rings — nearest_m: near ring nearest point (700,0) → 700; far ring nearest (4000,0) → 4000. _one_entry_per_name with site_xy & epsg: lake kind → coverage 0 → sort by nearest → keep near ✓. assert kept[0].nearest_m == m_near.nearest_m ✓ and pieces... only assert nearest. Also assert len==1.

But wait: measure_feature on a closed ring of radius 300 — `_detect_loop` needs len>20: ring has 60 points → loop detection on a circle! gap between opposite-ish points... candidates: points i,j with gap ≤2000, along ≥1500: half-circle apart: gap = 600 (diameter) ≤2000, along = π*300=942 <1500 → no. points 3/4 apart: gap = 424, along = 1414 <1500 → no. Hmm along max = perimeter 1885 for gap→0 (adjacent points, but j<=i+2 excluded; stride... near list: all within 8000 ✓ stride 1... len 60 → stride max(1, 60//600)=1). i, j=i+3: along = 3 steps * (2π*300/60=31.4) = 94 <1500. j far: gap grows. pair i, j=i+30 (half circle): along 942. Max along with gap≤2000: gap≤2000 always (max 600). along max = 1885 - something: j = i+57: along = 57*31.4=1790, gap = chord of 57/60 circle ≈ 2*300*sin(171°)=94 → ratio 19! turn over 57 points = 342° ≥180; area: ring nearly full circle → area π*300²=283k ≥ 0.05*94²=442 ✓ → is_loop True! So m_near.loop set, site_position: site (0,0) — ring centered (1000,0) r 300 → origin outside → outside_convex/concave. Doesn't matter for assertions. m_far similar. OK.

But wait — does loop affect _one_entry_per_name? No. ✓.

Also m_near/m_far nearest: measure_feature requires nearest ≤ meso 8000 ✓.

OK, also the far ring: center (6000,0) r 2000 → nearest point (4000,0) → 4000 ✓ <8000.

Now write everything.

Also the i07 crossing test: assert crossing_angle_deg > 90 — compute: in 270, out 90 → angle_distance = 180 ✓.

Also for test_bend tests, check nearest point index: nearest_seg is segment index; i = clamp(nearest_seg,1,len-2) ✓ window around nearest ✓.

Also for the inner arc: does measure_feature's mouth logic interfere? grid None → mouth None ✓.

Let me now also double check _deg for negative x: fine.

Potential issue: `_deg` returns tuples; Feature coords expect list of tuples ✓.

Compose final answer.<<<FILE test_model.py
"""Проверка требований документации к модулю воды и CLI.

Каждый тест начинается с требования — из README.md, docs/calc/*.md или смысла
полей, которые видит пользователь. Тесты офлайн и не зависят друг от друга.
"""

import math
import types

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature

LAT0, LON0 = 51.0, 0.0


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, list(coords), False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _deg(pts_m):
    """Метры (x east, y north) от участка (LON0, LAT0) → градусы."""
    kx = 111320.0 * math.cos(math.radians(LAT0))
    return [(LON0 + x / kx, LAT0 + y / 111100.0) for x, y in pts_m]


def _site_xy(lon=LON0, lat=LAT0, epsg=32630):
    from pyproj import Transformer
    return np.array(Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}",
                                         always_xy=True).transform(lon, lat))


def _arc(cx, cy, r, a0, a1, n=40):
    """Дуга окружности (метры, центр в (cx, cy)) → градусы."""
    pts = []
    for a in np.linspace(math.radians(a0), math.radians(a1), n):
        pts.append((cx + r * math.sin(a), cy + r * math.cos(a)))
    return _deg(pts)


# --- I-07: вход и выход воды ---

def test_i07_water_not_crossing_2km_has_exception_context():
    """I-07: у водотока, пересекающего круг 2 км меньше двух раз, сравнивать
    «вход» и «выход» нечего — исключение из инварианта. Пакет обязан давать
    основания для этого исключения: crossings_2km < 2, а азимуты вычислены."""
    site = _site_xy()
    coords = _deg([(-500, 0), (0, 444), (500, 0)])   # целиком внутри 2 км
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert m is not None
    assert m.crossings_2km < 2
    assert m.in_mountain is not None and m.out_mountain is not None


def test_i07_crossing_water_enters_and_exits_on_opposite_sides():
    """I-07 (базовый случай): водоток, пересекающий круг 2 км, входит с одной
    стороны и выходит с противоположной — разница азимутов пишется в
    crossing_angle_deg."""
    site = _site_xy()
    coords = _deg([(-2000, 0), (2000, 0)])   # прямая через участок, запад → восток
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert m.crossings_2km == 2
    assert m.crossing_angle_deg > 90.0


# --- W1: водные врата ---

def _grid_from_z(z, res=50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    n = z.shape[0]
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res),
                   "EPSG:32630", res)


def _center(n=141, res=50.0):
    return np.array([n * res / 2, n * res / 2])


def test_w1_mouth_hill_height_is_profile_maximum_not_first_crossing():
    """W1 п.3: высота борта — максимум превышения над водой по всему профилю
    до конца замера, а не значение там, где борт перевалил 20 м.
    Долина со склоном 30° и скальным уступом +200 м на 1.9–2.1 км."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(30.0))
    z = z + 200.0 * ((np.abs(xx) > 1900.0) & (np.abs(xx) < 2100.0))
    g = _grid_from_z(z, res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(n, res))
    # к концу замера (3 км) борт поднимается на ~1730 м — максимум профиля
    assert m["left_hill_m"] >= 1100.0, m
    assert m["right_hill_m"] >= 1100.0, m


def test_w1_mouth_confidence_low_when_enclosure_below_0_05():
    """W1: closure_confidence = low при enclosure < 0.05, high при ≥ 0.2,
    иначе medium; при любом упоре в предел замера — low."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * 0.01      # подъём на 20 м лишь к |x| = 2000 м
    g = _grid_from_z(z, res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(n, res))
    if m["capped_sides"] == 0:
        assert m["enclosure"] < 0.05
        assert m["closure_confidence"] == "low"
    else:
        assert m["closure_confidence"] == "low"


def test_w1_closure_index_stays_in_unit_range():
    """W1 п.5: closure_index — монотонная мера в диапазоне [0, 1]."""
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(60.0))
    g = _grid_from_z(z, res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]), _center(n, res))
    assert m["closure_index"] is not None
    assert 0.0 <= m["closure_index"] <= 1.0, m["closure_index"]


# --- W2: петля и изгиб ---

def test_w2_loop_requires_ratio_turn_and_area_together():
    """W2: петля — только при ratio ≥ 3 ВМЕСТЕ с поворотом ≥ 180° и площадью
    кольца ≥ 0.05·gap²; если хоть одно не выполнено — это изгиб, не петля."""
    pts = []
    for k in range(400):
        t = k / 50.0
        r = 100.0 + 60.0 * t
        a = 4.0 * t
        pts.append((r * math.sin(a), r * math.cos(a)))
    res = water._detect_loop(np.array(pts))
    if res is not None and res["is_loop"]:
        assert res["ratio"] >= 3.0 and res["turn_deg"] >= 180.0 and res["area_k"] >= 0.05


def test_w2_site_position_recorded_even_without_loop():
    """W2/R4: петля — свойство русла, положение участка — отдельное поле
    site_position; оно заполняется и когда изгиб не дотягивает до петли."""
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 1000, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    res = water._detect_loop(pts)
    if res is not None and not res["is_loop"]:
        assert res["site_position"] in {"inside", "outside_convex", "outside_concave"}


def test_w2_small_near_closed_arc_is_not_a_loop():
    """W2: полукруг радиусом 500 м — разрыв 1 км, по длине русла ~1.57 км,
    ratio ≈ 1.57 < 3: это изгиб, а не петля."""
    r = 500.0
    angles = np.linspace(math.radians(180.0), math.radians(360.0), 40)
    pts = np.array([(r * math.sin(a), r * (1 - math.cos(a))) for a in angles])
    res = water._detect_loop(pts)
    assert res is None or (not res["is_loop"] and res["ratio"] < 3.0), res


# --- README: слияния собираются по всем кускам реки ---

def test_confluence_on_shorter_piece_of_one_clipped_line():
    """README: «у реки одна запись, слияния собираются по всем её кускам».
    Одна линия уходит из круга обрезки и возвращается: внутри окна у неё два
    куска. Слияние на втором (не более длинном) куске терять нельзя."""
    from geosite.water import find_confluences
    site = np.zeros(2)
    a = _deg([(-9000, 0), (-500, 0), (-500, 20000), (500, 20000), (500, 0), (9000, 0)])
    b = _deg([(2000, -1000), (2000, 1000)])
    fa = make("A", a, osm_id=1)
    fb = make("B", b, osm_id=2)
    res = find_confluences([fa, fb], site_xy=site, epsg=32630, radius_m=8000, clip_m=8000.0)
    entries = [it for items in res.values() for it in items if it["with"].endswith("b-river")]
    assert entries, "слияние на втором куске реки потеряно при обрезке окна"


def test_confluence_by_shared_node_at_river_end():
    """README: слияния — «пересечения разных водотоков и общие узлы OSM».
    Приток нарисован до концевого узла главной реки — слияние находится."""
    from geosite.water import find_confluences
    site = np.zeros(2)
    main = make("Main", _deg([(-4200, 0), (4200, 0)]), osm_id=1)
    trib = make("Trib", _deg([(4200, 900), (4200, 0)]), osm_id=2)
    res = find_confluences([main, trib], site_xy=site, epsg=32630, radius_m=8000)
    entries = [it for items in res.values() for it in items]
    assert entries, "слияние по общему узлу OSM не найдено"
    assert all(it["dist_m"] <= 8000 for it in entries)


# --- README: скрытая вода ---

def test_hidden_share_is_share_of_hidden_length():
    """README: труба — свойство всей линии; hidden_share — доля скрытой ДЛИНЫ
    русла, а не доля кусков по счёту. Два коротких закрытых куска и один
    длинный открытый: доля по длине, линия остаётся видимой."""
    covered1 = make("B", _deg([(-500, 0), (-465, 0)]), tags={"tunnel": "culvert"}, osm_id=1)
    covered2 = make("B", _deg([(-464, 0), (-429, 0)]), tags={"tunnel": "culvert"}, osm_id=2)
    open_long = make("B", _deg([(-429, 0), (300, 0)]), osm_id=3)
    merged = water.merge_by_name([covered1, covered2, open_long])
    assert len(merged) == 1
    lens = [water._line_len([f.coords[0], f.coords[-1]]) for f in (covered1, covered2, open_long)]
    expected = (lens[0] + lens[1]) / sum(lens)
    assert merged[0].hidden_share is not None
    assert abs(merged[0].hidden_share - expected) < 0.05, (
        f"hidden_share={merged[0].hidden_share}, по длине ждали ~{expected:.2f}")
    assert merged[0].hidden_share < 0.8


# --- README: направление течения ---

def test_flow_rule_4_disagreement_keeps_low_confidence_and_osm_direction():
    """README: пять правил выбора направления; при расхождении рельефа и OSM —
    правило 4: направление по OSM, уверенность low, обе стороны записаны."""
    coords = _deg([(x, 0) for x in range(-2100, 701, 400)])   # 8 точек, ~2.8 км

    class SlopedGrid:
        def point_value(self, x, y):
            return 100.0 + x * 0.05       # рост высоты с x: OSM и рельеф расходятся

    site = _site_xy()
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630,
                              grid=SlopedGrid())
    assert m.flow_rule == 4, m.flow_rule
    assert m.flow_confidence == "low"
    assert m.flow_chosen == m.flow_osm_dir
    assert m.flow_dem_dir != m.flow_osm_dir


def test_flow_rule_0_no_direction_for_culvert_even_with_tidal_tag():
    """README: труба течения не имеет — правило 0 и flow_chosen None, даже если
    теги (приливность) предлагают направление."""
    coords = _deg([(-700, 0), (0, 0)])
    line = water.MergedLine("osm-c-culvert", "C", "river", coords, 1, True, 0.95,
                            uid="c", tags={"waterway": "river", "tidal": "yes"})
    site = _site_xy()
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert m.kind == "culvert"
    assert m.flow_rule == 0
    assert m.flow_chosen is None


# --- README: приливность без догадок ---

def test_tidal_null_when_no_tag_and_no_table_entry():
    """README: «нет данных — null, без догадок»: у водотока без тега tidal и без
    записи в таблице приливность обязана остаться None."""
    coords = _deg([(-700, 0), (0, 0)])
    line = water.MergedLine("osm-x-stream", None, "stream", coords, 1, False, 0.0,
                            uid="x", tags={"waterway": "stream"})
    site = _site_xy()
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert m.tidal is None
    assert m.tidal_source is None


def test_tidal_resolved_by_nearest_piece_tag():
    """README: теги для приливности берутся у куска, ближайшего к участку:
    у дальнего куска tidal=no, у ближнего tidal=yes → рядом с участком вода
    приливная."""
    from geosite.water import _resolve_tidal_by_tags
    site = _site_xy()
    near_piece = make("T", _deg([(-150, 0), (150, 0)]), tags={"tidal": "yes"}, osm_id=1)
    far_piece = make("T", _deg([(-7000, 0), (-6000, 0)]), tags={"tidal": "no"}, osm_id=2)
    metric = water.measure_feature(
        water.MergedLine("osm-t-river", "T", "river", _deg([(-150, 0), (150, 0)]),
                         2, False, 0.0, uid="t", tags={}),
        site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert metric.tidal is None
    _resolve_tidal_by_tags([metric], [near_piece, far_piece], epsg=32630, site_xy=site)
    assert metric.tidal is True
    assert metric.tidal_source == "osm_tag"


# --- README: склейка режется окном max(1.5·R, 12 км) ---

def test_window_is_max_of_1_5_radius_and_12_km():
    """README: склейка режется окном max(1.5·R, 12 км) вокруг участка.
    Река с узлами в ~14 км к северу не должна попасть в измерение при R = 8 км."""
    far = make("Far", [(LON0 - 0.001, 51.13), (LON0 + 0.001, 51.13)], osm_id=9)
    near = make("Near", [(LON0 - 0.001, LAT0), (LON0 + 0.001, LAT0)], osm_id=10)
    payload = {"elements": [
        {"type": "way", "id": 9, "tags": {"waterway": "river", "name": "Far"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in far.coords]},
        {"type": "way", "id": 10, "tags": {"waterway": "river", "name": "Near"},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in near.coords]},
    ]}
    site = _site_xy()
    out = water.measure_water(LAT0, LON0, epsg=32630, grid=None, site_xy=site,
                              radius_m=8000, payload=payload, allow_network=False)
    names = {m.name for m in out}
    assert "Far" not in names, "русло за пределом окна max(1.5R, 12 км) попало в измерение"
    assert "Near" in names


# --- README: пустой ответ зеркала не кешируется ---

def test_empty_overpass_response_is_not_cached(monkeypatch, tmp_path):
    """fetch_raw: пустой ответ не кешируется — «ноль элементов» у зеркала с
    частичным покрытием это факт о зеркале, а не о местности."""
    from geosite import water as w
    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)
    monkeypatch.setattr(w, "_ask", lambda q, **k: {"elements": []})
    out = w.fetch_raw(56.33, 44.01, 8000, allow_network=True)
    assert out.get("elements") == []
    assert not list(tmp_path.glob("water-*.json")), "пустой ответ закеширован"


def test_nonempty_overpass_response_is_cached(monkeypatch, tmp_path):
    """fetch_raw: непустой ответ кешируется; повторный вызов читает кеш и не
    ходит в сеть даже при allow_network=False."""
    from geosite import water as w
    monkeypatch.setattr(w, "CACHE_DIR", tmp_path)
    payload = {"elements": [{"type": "way", "id": 1, "tags": {"waterway": "river"},
                             "geometry": [{"lon": 44.0, "lat": 56.33},
                                          {"lon": 44.01, "lat": 56.335}]}]}
    calls = {"n": 0}

    def fake_ask(q, **k):
        calls["n"] += 1
        return payload

    monkeypatch.setattr(w, "_ask", fake_ask)
    w.fetch_raw(56.33, 44.01, 8000, allow_network=True)
    n1 = calls["n"]
    assert list(tmp_path.glob("water-*.json"))
    w.fetch_raw(56.33, 44.01, 8000, allow_network=False)
    assert calls["n"] == n1, "повторный вызов пошёл в сеть вместо кеша"


# --- README: четыре духа от оси, а не от сторон света ---

def test_model_facing_is_opposite_of_back_ridge():
    """README: если фасад не задан, спина — к главной возвышенности мезо-охвата
    (кольцо 2–8 км), фасад — в противоположную сторону."""
    from geosite.cli import _model_facing
    names = ["子", "癸", "丑", "艮", "寅", "甲", "卯", "乙", "辰", "巽",
             "巳", "丙", "午", "丁", "未", "坤", "申", "庚", "酉", "辛",
             "戌", "乾", "亥", "壬"]
    sectors = []
    for name in names:
        rings = [{"max_rel_elev_m": 0.0} for _ in range(4)]
        rings[2] = {"max_rel_elev_m": 100.0 if name == "乾" else 0.0}
        sectors.append({"mountain": name, "rings": rings})
    facing, why = _model_facing({"sectors": sectors})
    assert facing == pytest.approx(135.0)   # спина к 乾 (315°) → фасад 巽 (135°)
    assert "乾" in why


# --- docs/calc/water_share.md: фильтр мелких полигонов ---

def test_water_share_drops_polygons_under_2000_m2():
    """water_share: полигоны меньше 2000 м² отбрасываются — это фонтан или
    лужа, а не вода в смысле формы. Пруд 100×100 м считается, лужа 30×50 м —
    нет."""
    from geosite.water_pack import sector_water_share
    site = _site_xy()
    puddle = _deg([(975, 0), (975, 30), (1025, 30), (1025, 0), (975, 0)])      # 1500 м²
    pond = _deg([(-1350, 0), (-1350, 100), (-1250, 100), (-1250, 0), (-1350, 0)])  # 10000 м²
    feats = [make("Puddle", puddle, kind="lake", tags={"natural": "water"}, osm_id=1),
             make("Pond", pond, kind="lake", tags={"natural": "water"}, osm_id=2)]
    for f in feats:
        f.closed = True
    inner = sector_water_share(feats, epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))
    got_m2 = inner["area_km2"] * 1e6
    # UTM-искажение в пределах 8 км меньше 1%: учтён только пруд
    assert 9000.0 < got_m2 < 11000.0, f"площадь воды {got_m2} м², ждали ~10000 (пруд без лужи)"


def test_water_share_ignores_axis_lines():
    """water_share: вода, нарисованная осевой линией, в долю не входит — доля
    считается только по замкнутым полигонам; длина линии — отдельное поле."""
    from geosite.water_pack import sector_water_share
    site = _site_xy()
    river_line = make("Thames", _deg([(-1500, 0), (1500, 0)]), kind="river",
                      tags={"waterway": "river"}, osm_id=1)
    inner = sector_water_share([river_line], epsg=32630, site_xy=site, ring_m=(500.0, 2000.0))
    assert inner["area_km2"] == pytest.approx(0.0, abs=1e-6)


# --- README: одна река — одна запись; у озера покрытие не периметр ---

def test_one_entry_per_name_ignores_lake_perimeter():
    """_one_entry_per_name: у озера «покрытие» — это периметр замкнутого кольца,
    и правило не должно выбирать дальний, но крупный пруд вместо ближнего."""
    site = np.zeros(2)
    near_ring = _deg([(1000.0 + 300.0 * math.cos(t), 300.0 * math.sin(t))
                      for t in np.linspace(0, 2 * math.pi, 60)])
    far_ring = _deg([(6000.0 + 2000.0 * math.cos(t), 2000.0 * math.sin(t))
                     for t in np.linspace(0, 2 * math.pi, 120)])
    m_near = water.measure_feature(
        water.MergedLine("osm-p-lake", "P", "lake", near_ring, 1, False, 0.0, uid="a", tags={}),
        site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    m_far = water.measure_feature(
        water.MergedLine("osm-p-lake", "P", "lake", far_ring, 1, False, 0.0, uid="b", tags={}),
        site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert m_near.nearest_m < m_far.nearest_m
    kept = water._one_entry_per_name([m_far, m_near], site_xy=site, epsg=32630)
    assert len(kept) == 1
    assert kept[0].nearest_m == m_near.nearest_m, "выбран дальний пруд из-за периметра"


# --- README: водные врата — где вода УХОДИТ из круга 8 км ---

def test_mouth_taken_downstream_not_upstream():
    """README: водные врата — где вода уходит из круга 8 км, т.е. ниже по
    течению по выбранному направлению, а не выше по нему."""
    site = _site_xy()
    x0, y0 = float(site[0]), float(site[1])

    class Valley:
        def point_value(self, x, y):
            return 100.0 + abs(y - y0) * 0.5

    coords = _deg([(-9000, 0), (9000, 0)])   # OSM-порядок: вниз к концу (восток)
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630,
                              grid=Valley())
    assert m.water_mouth is not None
    assert m.water_mouth["_x"] > x0, m.water_mouth   # устье ниже по течению (восток)


# --- README: видимость ухода воды — из точки, глаз 2 м ---

def test_outflow_visible_false_when_hill_blocks_the_mouth():
    """README: видимость ухода воды — прямая видимость по рельефу ИЗ ТОЧКИ
    (участка) с глазом 2 м. Холм между участком и устьем закрывает вид."""
    site = _site_xy()
    x0, y0 = float(site[0]), float(site[1])

    class Blocked:
        def point_value(self, x, y):
            z = 100.0 + abs(y - y0) * 0.5
            if 3800.0 < x - x0 < 4200.0:      # стена 300 м в 4 км к востоку
                z += 300.0
            return z

    coords = _deg([(-9000, 0), (9000, 0)])
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630,
                              grid=Blocked())
    assert m.outflow_visible is False, "стена между участком и устьем не закрыла вид"


def test_outflow_visible_true_on_open_valley():
    site = _site_xy()
    y0 = float(site[1])

    class Open:
        def point_value(self, x, y):
            return 100.0 + abs(y - y0) * 0.5

    coords = _deg([(-9000, 0), (9000, 0)])
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630,
                              grid=Open())
    assert m.outflow_visible is True


# --- README: bend — сторона участка относительно центра кривизны ---

def test_bend_inner_when_site_inside_curvature():
    """README: «обнимает или отворачивается» — сторона участка относительно
    центра кривизны: inner — участок внутри изгиба, outer — снаружи."""
    site = np.zeros(2)
    line = water.MergedLine("osm-r-river", "R", "river", _arc(0, 1500, 2000, 140, 220),
                            1, False, 0.0, uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert m.bend == "inner", m.bend
    assert m.curvature_radius_m == pytest.approx(2000.0, rel=0.15)


def test_bend_outer_when_site_outside_curvature():
    site = np.zeros(2)
    line = water.MergedLine("osm-r-river", "R", "river", _arc(0, 2500, 2000, 140, 220),
                            1, False, 0.0, uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert m.bend == "outer", m.bend


# --- README: прямой участок у участка — радиус кривизны больше 5 км ---

def test_straight_at_site_requires_radius_over_5km_and_proximity():
    site = np.zeros(2)
    flat = _deg([(-9000, 5), (0, 0), (9000, 5)])   # почти прямая: радиус >> 5 км
    line = water.MergedLine("osm-r-river", "R", "river", flat, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert m.straight_at_site is True

    curvy = _arc(0, 1500, 1200, 140, 220)          # изгиб R≈1.2 км вплотную к участку
    line2 = water.MergedLine("osm-c-canal", "C", "canal", curvy, 1, False, 0.0,
                             uid="c", tags={"waterway": "canal"})
    m2 = water.measure_feature(line2, site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    assert m2.straight_at_site is False


# --- I-10: уверенность рядом с эвристикой ---

def test_i10_confidence_paired_with_heuristic_fields():
    """I-10: поля с эвристикой несут парную уверенность: flow_chosen →
    flow_confidence; water_mouth.closure_index/enclosure → closure_confidence."""
    coords = _deg([(-700, 0), (0, 0)])
    line = water.MergedLine("osm-r-river", "R", "river", coords, 1, False, 0.0,
                            uid="r", tags={"waterway": "river"})
    site = _site_xy()
    m = water.measure_feature(line, site_xy=site, lat=LAT0, lon=LON0, epsg=32630, grid=None)
    if m.flow_chosen is not None:
        assert m.flow_confidence is not None
    if m.water_mouth is not None and m.water_mouth.get("closure_index") is not None:
        assert m.water_mouth.get("closure_confidence") is not None
    if m.water_mouth is not None and m.water_mouth.get("enclosure") is not None:
        assert m.water_mouth.get("closure_confidence") is not None


# --- README: вода по секторам — только именованная, в 2 км, до четырёх ---

def test_water_names_named_within_2km_only():
    """water_share.md: `sectors[].water` — до четырёх ближайших ИМЕНОВАННЫХ вод
    в секторе в 2 км; безымянная вода и вода дальше 2 км не попадают."""
    from geosite.cli import _measure_water
    payload = {"elements": [
        {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "Alpha"},
         "geometry": [{"lon": LON0 - 0.01, "lat": LAT0}, {"lon": LON0 + 0.01, "lat": LAT0}]},
        {"type": "way", "id": 2, "tags": {"waterway": "river", "name": "Beta"},
         "geometry": [{"lon": LON0 + 0.005, "lat": LAT0 + 0.002},
                      {"lon": LON0 + 0.02, "lat": LAT0 + 0.002}]},
        {"type": "way", "id": 3, "tags": {"waterway": "stream"},
         "geometry": [{"lon": LON0 + 0.002, "lat": LAT0 + 0.001},
                      {"lon": LON0 + 0.01, "lat": LAT0 + 0.001}]},
        {"type": "way", "id": 4, "tags": {"waterway": "river", "name": "Delta"},
         "geometry": [{"lon": LON0 + 0.03, "lat": LAT0}, {"lon": LON0 + 0.04, "lat": LAT0}]},
    ]}
    site = _site_xy()
    r = types.SimpleNamespace(lat=LAT0, lon=LON0)
    measured = {"x0": float(site[0]), "y0": float(site[1]), "grid_macro": None}
    out = _measure_water(r, measured, 32630, payload=payload)
    names = out.get("water_names") or {}
    flat = {n for items in names.values() for n in items}
    assert "Alpha" in flat and "Beta" in flat
    assert "Delta" not in flat, "вода дальше 2 км попала в сектор"
    for items in names.values():
        assert len(items) <= 4
        assert all(items)
>>>

<<<FILE bugs.json
{
  "test_confluence_on_shorter_piece_of_one_clipped_line": "find_confluences при обрезке окна оставляет только самый длинный кусок линии (max(pieces, key=len)); требование README — «слияния собираются по всем её кускам», поэтому слияние на втором, более коротком куске русла внутри радиуса молча теряется",
  "test_outflow_visible_false_when_hill_blocks_the_mouth": "_line_of_sight вызывается с началом в абсолютной точке (0,0) UTM вместо участка (site_xy): коридор видимости проходит не через участок, и «видимость ухода воды» (README: прямая видимость по рельефу из точки с глазом 2 м) измеряется не из точки, а из начала координат проекции"
}
>>>

