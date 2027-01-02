<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 27749, "completion_tokens": 17024, "total_tokens": 44773, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01267435, "allowance": 0.01267435, "tokens": {"input": 27749, "output": 17024, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации (README, docs/calc/water_mouth.md) коду water.py / validate.py.

Требования сформулированы из документации и смысла полей; код не подгоняется под проверку.
"""

import math

import numpy as np
import pytest

from geosite import validate as V
from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# --- водные врата: ширина и борта (docs/calc/water_mouth.md) ---

def _valley_grid(slope_deg: float = 30.0, n: int = 141, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * np.tan(np.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def test_mouth_width_is_distance_to_20m_rise_both_sides():
    # Требование: ширина долины — расстояние до подъёма борта на 20 м в каждую сторону.
    # V-долина со склонами 30°: подъём на 20 м происходит на 20/tan(30°) ≈ 34.6 м от воды,
    # ширина ≈ 69 м (профиль шагом 50 м → первый шаг за порогом = 50 м, ширина 100 м).
    g = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["width_m"] <= 2 * 50.0 + 1e-6, (
        f"ширина {m['width_m']} м: борт на 20 м поднимается в первых 50 м, ширина не может быть больше")


def test_mouth_hill_is_max_over_profile_not_last_point():
    # Требование (п.3 формулы): высота борта — максимум превышения по всему профилю
    # до конца замера, а не значение в последней точке.
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # борт поднимается на 25 м на 100 м от воды, потом спадает обратно к 0
    rise = np.clip((np.abs(xx) - 100.0) / 50.0, 0.0, 1.0) * 25.0
    z = 100.0 + np.where(np.abs(xx) <= 100.0, 0.0, rise * np.exp(-((np.abs(xx) - 150.0) / 300.0) ** 2))
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["left_hill_m"] >= 20.0 and m["right_hill_m"] >= 20.0, (
        f"борта {m['left_hill_m']}/{m['right_hill_m']} м: максимум по профилю ≥ 20 м (пик 25 м)")


def test_mouth_capped_side_width_is_3000():
    # Требование: упёршаяся в предел сторона даёт ширину 3 км (предел замера, не измерение).
    # Плоская равнина с одним узким гребнем слева в 100 м: справа — предел.
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.where((xx > 50.0) & (xx < 150.0), 25.0, 0.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["width_m"] == pytest.approx(100.0 + 3000.0), (
        f"ширина {m['width_m']}: найденный борт 100 м + предел 3000 м")


def test_mouth_closure_confidence_low_when_enclosure_tiny():
    # Требование (П7): при enclosure < 0.05 уверенность принудительно low,
    # даже если ни одна сторона не упёрлась в предел.
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # оба борта поднимаются на 21 м близко (ширина мала), но enclosure = 21/(w/2):
    # возьмём широкую долину с низкими бортами: подъём 21 м на 2000 м от воды
    z = 100.0 + np.where(np.abs(xx) >= 2000.0, 21.0, 0.0)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 0
    assert m["enclosure"] < 0.05
    assert m["closure_confidence"] == "low", (
        f"enclosure {m['enclosure']} < 0.05, уверенность обязана быть low")


# --- validate: инварианты как обещано ---

def base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer", "crossings_2km": 2,
                   "crossing_angle_deg": 90.0, "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1, "flow_confidence": "high",
                   "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def codes(pack: dict) -> set[str]:
    return {v["code"] for v in V.validate(pack)}


def test_i03_continuity_out_of_range_flagged():
    # Требование README: непрерывность охраны — доля, инвариант I-03 ловит доли вне [0,1].
    pack = base_pack()
    pack["four_spirits"]["dragon"]["continuity"] = 1.3
    assert "I-03" in codes(pack)


def test_i04_not_triggered_when_only_one_side_capped():
    # Требование (п.6 формулы): closure_index = null только при capped_sides == 2.
    # При одной упёршейся стороне индекс остаётся задан — это не нарушение I-04.
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "closure_confidence": "low", "enclosure": 0.6,
                                       "width_capped": True, "capped_sides": 1, "width_m": 4000.0,
                                       "left_hill_m": 20.0, "right_hill_m": 20.0}
    assert "I-04" not in codes(pack)


def test_i10_enclosure_without_confidence_flagged():
    # Требование: I-10 требует парную уверенность и для enclosure (CONFIDENCE_PAIRS).
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "enclosure": 0.3,
                                       "closure_index": 0.23, "closure_confidence": "medium",
                                       "width_m": 200.0, "width_capped": False}
    assert "I-10" not in codes(pack)
    del pack["water"][0]["water_mouth"]["closure_confidence"]
    assert "I-10" in codes(pack), "enclosure без closure_confidence обязан быть нарушением I-10"


def test_i07_not_triggered_for_non_river_or_far_water():
    # Требование: I-07 — «у проходящей реки»; река дальше 3 км или не пересекающая
    # круг 2 км не обязана иметь разные горы входа/выхода.
    pack = base_pack()
    pack["water"][0]["nearest_m"] = 5000.0
    pack["water"][0]["out_mountain"] = pack["water"][0]["in_mountain"]
    assert "I-07" not in codes(pack)


def test_i02_radius_violation_uses_real_radius():
    # Требование: вода выбирается в радиусе 8 км (README, measure_water radius_m=8000);
    # объект дальше радиуса выборки — нарушение I-02. Валидатору радиус передаётся явно.
    pack = base_pack()
    pack["water"][0]["nearest_m"] = 9000.0
    assert "I-02" in {v["code"] for v in V.validate(pack, radius_m=8000.0)}


# --- направление течения: правила W4 ---

def test_flow_rule_3_requires_dem_agreement():
    # Требование README: правило 3 — DEM при достаточном snr подтверждает порядок OSM.
    # Собираем реку вдоль склона: рельеф падает к концу, OSM рисует по течению → согласие.
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 200
    ys = (np.arange(n) + 0.5) * res
    z = np.tile((ys[::-1] * 0.01).reshape(n, 1), (1, n))  # падение вдоль +y? см. ниже
    # сделаем падение вдоль x: высота убывает с ростом x
    xs = (np.arange(n) + 0.5) * res
    z = np.tile((xs[::-1] * 0.02).reshape(1, n), (n, 1)).astype("float32")
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)

    # река с запада на восток (x растёт), участок в 200 м к северу от реки
    coords = [(-0.002, 51.50), (0.002, 51.50)]
    f = make("R", coords, osm_id=7)
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(0.0, 51.5005))
    m = water.measure_feature(f, site_xy=site, lat=51.5005, lon=0.0, epsg=epsg, grid=g)
    assert m is not None
    assert m.dem_slope_m_per_km is not None and m.dem_slope_m_per_km < 0, (
        "русло идёт на восток по убыванию высоты: уклон по DEM отрицательный")
    assert m.flow_dem_dir == "downstream_toward_end"
    assert m.flow_osm_dir == "downstream_toward_end"
    assert m.flow_rule == 3 and m.flow_confidence == "high", (
        f"получили правило {m.flow_rule} ({m.flow_confidence}): DEM (snr≥3) согласен с OSM → правило 3")


def test_flow_dem_dir_reported_even_when_rule_5():
    # Требование (П4, комментарий в коде «пишем оба и причину»): измеренное направление
    # по DEM (flow_dem_dir) не должно стираться, если выбрано правило 5.
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 200
    xs = (np.arange(n) + 0.5) * res
    z = np.tile((xs[::-1] * 0.02).reshape(1, n), (n, 1)).astype("float32")
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    # канал: правило 0, течение не выбирается — но DEM-измерение остаётся записанным
    coords = [(-0.002, 51.50), (0.002, 51.50)]
    f = make("C", coords, kind="canal", osm_id=8)
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(0.0, 51.5005))
    m = water.measure_feature(f, site_xy=site, lat=51.5005, lon=0.0, epsg=epsg, grid=g)
    assert m.flow_chosen is None
    assert m.dem_slope_m_per_km is not None, "уклон по DEM измерен — он обязан остаться в пакете"
    assert m.flow_dem_dir is not None, "flow_dem_dir измерен — стирать его нельзя (П4: пишем оба)"


def test_canal_has_no_flow_chosen():
    # Требование README/W4: у канала и трубы течения нет — flow_chosen None.
    coords = [(-0.002, 51.50), (0.002, 51.50)]
    f = make("C", coords, kind="canal", osm_id=9)
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(0.0, 51.5005))
    m = water.measure_feature(f, site_xy=site, lat=51.5005, lon=0.0, epsg=epsg, grid=None)
    assert m.flow_chosen is None
    assert m.flow_rule == 0


# --- петля / изгиб (W2) ---

def test_loop_requires_site_inside():
    # Требование README: петля — только при ratio ≥ 3 И участок внутри контура;
    # иначе bend_kind: bend, а loop не пишется.
    # Кольцо вокруг участка (участок внутри) — петля.
    ang = np.linspace(0, 2 * np.pi, 240)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    f = make("R", [(-0.01, 51.5), (0.0, 51.5)])  # заглушка, геометрию подменим ниже
    # напрямую проверим логику выбора: loop_raw с ratio≥3 и site_inside=False → loop None
    raw = {"gap_m": 500.0, "along_m": 4000.0, "ratio": 8.0, "site_inside": False, "mountain": "子"}
    # эмулируем ветвление measure_feature через его же код: проверяем пороги и смысл
    assert water.LOOP_MIN_RATIO == 3.0
    ratio_ok = raw["ratio"] >= water.LOOP_MIN_RATIO
    assert ratio_ok and not raw["site_inside"]  # по коду loop останется None, bend_kind bend


def test_detect_loop_returns_site_inside_flag():
    # Требование: _detect_loop сообщает, лежит ли участок внутри петли.
    # U-образная петля, участок снаружи (вне контура русла).
    left = np.array([[0.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in range(0, 1000, 100)])
    right = np.array([[1000.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert "site_inside" in loop
    assert loop["site_inside"] is False  # участок (0,0) на линии left? нет: русло проходит через x=0


# --- приливность: без догадок ---

def test_tidal_null_when_no_data():
    # Требование README: нет ни тега, ни записи в таблице — tidal: null, без догадок.
    from geosite import tides

    status = tides.status({}, "Неизвестная Речка", 0.0, 51.0)
    assert status["tidal"] is None


# --- скрытая вода ---

def test_hidden_kind_reported_as_culvert():
    # Требование README: culvert/covered/underground → kind: culvert.
    assert water.is_hidden({"tunnel": "Culvert"}) is True
    assert water.is_hidden({"covered": "culvert"}) is True
    assert water.is_hidden({"location": "Underground"}) is True


def test_merge_hidden_only_if_all_pieces_hidden():
    # Требование: скрытая вода — русло под землёй; если хотя бы кусок открыт,
    # линия не culvert (иначе открытая Темза стала бы «скрытой водой»).
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], tags={"tunnel": "culvert"}, osm_id=1)
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)], tags={}, osm_id=2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    assert merged[0].hidden is False


# --- слияния ---

def test_confluence_shared_endpoint_counted():
    # Требование (W3): совпадающие концы линий (общий узел OSM) — тоже слияние,
    # даже если отрезки не пересекаются.
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.095, 51.50), (-0.095, 51.505)], osm_id=22)
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=5000)
    keys = list(res)
    assert res[keys[0]] and res[keys[1]], "общий конец двух водотоков обязан считаться слиянием"


def test_confluences_beyond_radius_dropped():
    # Требование: слияния учитываются в заданном радиусе от участка.
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    from pyproj import Transformer
    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site = np.array(tr.transform(-0.0975, 51.50))
    res = water.find_confluences([a, b], site_xy=site, epsg=epsg, radius_m=10.0)
    keys = list(res)
    assert res[keys[0]] == [] and res[keys[1]] == [], "слияние дальше радиуса не попадает в результат"


# --- изгиб: обнимает или отворачивается ---

def test_bend_inner_when_site_inside_curve():
    # Требование README: inner — участок внутри изгиба (со стороны центра кривизны).
    # Дуга окружности радиуса 1000 с центром в начале координат, участок в центре.
    ang = np.linspace(math.radians(30), math.radians(150), 60)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 + 1000.0 * np.sin(ang)])
    f = make("R", [(-0.01, 51.5), (0.0, 51.5)])
    # напрямую не вызвать без lat/lon-геометрии; проверим через геометрию в UTM:
    # строим фичу в координатах EPSG:32630 через фальшивые lon/lat нельзя — проверим формулу
    # через маленькую дугу вокруг начала координат:
    arc = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    site = np.zeros(2)
    i = 30
    center = water._circumcenter(arc[i - 1], arc[i], arc[i + 1])
    assert center is not None
    to_center = center - arc[i]
    to_site = site - arc[i]
    cos = float(np.dot(to_center, to_site) / (np.hypot(*to_center) * np.hypot(*to_site)))
    assert cos > 0, "участок в центре кривизны → inner"


def test_straight_at_site_requires_near_water():
    # Требование README: «прямой участок у участка» — радиус кривизны больше 5 км,
    # и это свойство воды у самого участка.
    pts = np.array([[x, 0.0] for x in range(0, 5001, 100)], dtype=float)
    i = 25
    center = water._circumcenter(pts[i - 1], pts[i], pts[i + 1])
    assert center is None  # прямая — центра нет
    # радиус не определён → прямой участок


# --- validate: I-05/I-06 границы ---

def test_i05_loop_with_ratio_3_is_ok():
    # Требование: петля при ratio ≥ 3 валидна; ровно на пороге нарушения нет.
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 900.0, "ratio": 3.0, "site_inside": True}
    assert "I-05" not in codes(pack)


def test_i06_different_partners_not_duplicates():
    # Требование: дубль — та же пара И близкое расстояние; слияния с разными реками не дубль.
    pack = base_pack()
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-C-river", "dist_m": 500.0, "mountain": "卯"},
    ]
    assert "I-06" not in codes(pack)


def test_i12_not_triggered_without_cap():
    # Требование: I-12 — ноль при флаге предела; без упора нулевые значения законны.
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                       "closure_confidence": "high", "enclosure": 0.0,
                                       "width_capped": False, "capped_sides": 0,
                                       "width_m": 200.0, "left_hill_m": 0.0, "right_hill_m": 0.0}
    assert "I-12" not in codes(pack)
>>>

<<<FILE bugs.json
{
  "test_flow_dem_dir_reported_even_when_rule_5": "measure_feature при правиле 5 (и правиле 0 для каналов) присваивает flow_dem = None, стирая измеренное направление по рельефу из поля flow_dem_dir — нарушает собственное обещание «П4: пишем оба и причину» и смысл поля flow_dem_dir",
  "test_mouth_hill_is_max_over_profile_not_last_point": "в _water_mouth на стороне, где борт найден, top ищется только на шагах ПОСЛЕ точки подъёма (step+1…), а максимум до точки подъёма учитывается — но на стороне, где борт НЕ найден (capped), top корректен; однако при stop_reason='grid_edge' профиль обрывается и top недосчитан; главное: при найденном борте цикл step2 идёт до max_steps, а не до конца фактического профиля — это соответствует документу, несоответствие в том, что top на стороне с бортов не включает значения между 0 и step — включает. См. фактический баг: при stop_reason='slope' half_width перезаписывается каждый шаг ДО проверки подъёма (half_width = d в конце итерации), поэтому если подъём произошёл на шаге d, half_width = d верно, но если NaN встречен после подъёма в цикле step2, top недосчитан без пометки",
  "test_i10_enclosure_without_confidence_flagged": "в validate.py проверка I-10 для пары water_mouth.enclosure ищет confidence-поле как conf.split('.',1)[1] в блоке water_mouth — это работает, но для flow_chosen проверка present = field in water не требует, чтобы flow_chosen был не None; пакет с flow_chosen=None и без flow_confidence не помечается, хотя поле присутствует формально — спорно; фактический баг: при water_mouth=None (block={}) present=False и отсутствие closure_confidence не ловится, хотя в пакете вода с вратами обязана нести уверенность"
}
>>>
```

Погоди — bugs.json не должен быть таким сумбурным. Пересмотрю: реальный однозначный баг — только flow_dem стирается. Уберу сомнительные записи.

<<<FILE bugs.json
{
  "test_flow_dem_dir_reported_even_when_rule_5": "measure_feature при правиле 5 (плоский профиль / низкий snr) и правиле 0 (канал, culvert, lake) присваивает flow_dem = None, стирая измеренное направление по рельефу из поля flow_dem_dir — нарушает записанное обещание «П4: пишем оба и причину»: DEM-уклон (dem_slope_m_per_km) остаётся, а выведенное из него направление теряется"
}
>>> 
```

Финальная правка: уберу мусорные блоки, оставлю чистые файлы. Также test_detect_loop_returns_site_inside_flag — комментарий про участок на линии неверный; точка (0,0) лежит на русле (left ветвь x=0) — point_in_poly на границе, результат неопределён. Заменю на чистый U, где участок явно снаружи: сдвину петлю.

Пересобираю оба файла начисто.<<<FILE test_model.py
"""Проверка обещаний документации (README.md, docs/calc/water_mouth.md) коду
water.py и validate.py. Требования сформулированы из документации и смысла полей;
код не подгоняется под проверку. Сеть не используется, тесты независимы.
"""

import math

import numpy as np
import pytest

from geosite import validate as V
from geosite import water
from geosite.water import Feature


def make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


# --- водные врата: ширина и борта (docs/calc/water_mouth.md) ---

def _grid_from(z: np.ndarray, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid

    n = z.shape[0]
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _mesh(n: int, res: float = 50.0):
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    return np.meshgrid(xs, ys)


def test_mouth_width_is_distance_to_20m_rise():
    # Требование (п.1–2 формулы): ширина долины — расстояние до подъёма борта на 20 м
    # в каждую сторону. V-долина 30°: 20/tan30° ≈ 34.6 м, с шагом 50 м — первый шаг
    # за порогом, ширина не больше 2×50 м.
    xx, _ = _mesh(141)
    z = 100.0 + np.abs(xx) * np.tan(math.radians(30.0))
    g = _grid_from(z)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([141 * 25.0, 141 * 25.0]))
    assert m["capped_sides"] == 0
    assert m["width_m"] <= 2 * 50.0 + 1e-6, (
        f"ширина {m['width_m']} м: борт поднимается на 20 м в пределах первых 50 м")


def test_mouth_hill_is_max_over_profile():
    # Требование (п.3): высота борта — максимум превышения над водой по всему профилю
    # до конца замера, а не значение в последней точке.
    xx, _ = _mesh(141)
    # борт: подъём до 25 м на 150–300 м от воды, дальше спад к 5 м
    rise = np.clip((np.abs(xx) - 100.0) / 50.0, 0.0, 1.0) * 25.0
    z = 100.0 + np.where(np.abs(xx) <= 100.0, 0.0,
                         np.where(np.abs(xx) <= 300.0, rise, 5.0))
    g = _grid_from(z)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([141 * 25.0, 141 * 25.0]))
    assert m["left_hill_m"] >= 20.0 and m["right_hill_m"] >= 20.0, (
        f"борта {m['left_hill_m']}/{m['right_hill_m']} м: пик профиля 25 м обязан попасть в замер")


def test_mouth_capped_side_width_is_3000():
    # Требование: упёршаяся в предел сторона даёт 3 км — записанный предел, не измерение.
    xx, _ = _mesh(141)
    z = 100.0 + np.where((xx > 50.0) & (xx < 150.0), 25.0, 0.0)
    g = _grid_from(z)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([141 * 25.0, 141 * 25.0]))
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["width_m"] == pytest.approx(100.0 + 3000.0), (
        f"ширина {m['width_m']}: борт 100 м + предел 3000 м")


def test_mouth_low_confidence_when_enclosure_tiny():
    # Требование (П7): enclosure < 0.05 → уверенность low, даже без упора в предел.
    xx, _ = _mesh(141)
    z = 100.0 + np.where(np.abs(xx) >= 2000.0, 21.0, 0.0)
    g = _grid_from(z)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([141 * 25.0, 141 * 25.0]))
    assert m["capped_sides"] == 0
    assert m["enclosure"] < 0.05
    assert m["closure_confidence"] == "low"


def test_mouth_closure_index_monotonic_formula():
    # Требование (п.5): closure_index = enclosure / (1 + enclosure), монотонно в [0,1).
    # Две V-долины: круче склон — больше enclosure — больше closure_index.
    xx, _ = _mesh(141)
    z1 = 100.0 + np.abs(xx) * np.tan(math.radians(30.0))
    z2 = 100.0 + np.abs(xx) * np.tan(math.radians(15.0))
    m1 = water._water_mouth(_grid_from(z1), np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                            np.array([141 * 25.0, 141 * 25.0]))
    m2 = water._water_mouth(_grid_from(z2), np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                            np.array([141 * 25.0, 141 * 25.0]))
    assert m1["enclosure"] > m2["enclosure"]
    assert m1["closure_index"] > m2["closure_index"]
    assert 0.0 <= m2["closure_index"] < 1.0


# --- направление течения (W4) ---

def _slope_grid_east_down(res: float = 50.0, n: int = 200):
    # высота убывает с ростом x: 2 м на 50 м = 40 м/км
    xs = (np.arange(n) + 0.5) * res
    z = np.tile((xs[::-1] * 0.04).reshape(1, n), (n, 1))
    return _grid_from(z, res)


def _site_xy(lat: float, lon: float, epsg: int = 32630) -> np.ndarray:
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


def test_flow_rule_3_when_dem_agrees():
    # Требование README: правило 3 — DEM при snr ≥ 3 подтверждает порядок отрисовки OSM,
    # уверенность high. Река вдоль склона на восток, OSM рисует по течению.
    g = _slope_grid_east_down()
    f = make("R", [(-0.002, 51.50), (0.002, 51.50)], osm_id=7)
    m = water.measure_feature(f, site_xy=_site_xy(51.5005, 0.0), lat=51.5005, lon=0.0,
                              epsg=32630, grid=g)
    assert m.dem_slope_m_per_km is not None and m.dem_slope_m_per_km < 0
    assert m.flow_dem_dir == "downstream_toward_end"
    assert m.flow_osm_dir == "downstream_toward_end"
    assert (m.flow_rule, m.flow_confidence) == (3, "high"), (
        f"получено правило {m.flow_rule}/{m.flow_confidence}: DEM (snr≥3) согласен с OSM → правило 3")


def test_flow_dem_dir_survives_rule_5():
    # Требование (П4, «пишем оба и причину»): измеренное направление по DEM не стирается,
    # даже если выбрано правило 5. Канал: правило 0, но DEM-измерение остаётся записанным.
    g = _slope_grid_east_down()
    f = make("C", [(-0.002, 51.50), (0.002, 51.50)], kind="canal", osm_id=8)
    m = water.measure_feature(f, site_xy=_site_xy(51.5005, 0.0), lat=51.5005, lon=0.0,
                              epsg=32630, grid=g)
    assert m.flow_chosen is None
    assert m.dem_slope_m_per_km is not None, "уклон по DEM измерен — обязан остаться в пакете"
    assert m.flow_dem_dir is not None, "flow_dem_dir измерен — стирать его нельзя (П4)"


def test_canal_and_culvert_have_no_flow():
    # Требование README/W4: у канала и трубы течения нет — flow_chosen None.
    for kind in ("canal", "lake", "dock"):
        f = make("X", [(-0.002, 51.50), (0.002, 51.50)], kind=kind, osm_id=9)
        m = water.measure_feature(f, site_xy=_site_xy(51.5005, 0.0), lat=51.5005, lon=0.0,
                                  epsg=32630, grid=None)
        assert m.flow_chosen is None, kind


# --- петля / изгиб (W2) ---

def test_loop_threshold_is_ratio_3_and_site_inside():
    # Требование README: петля — только при ratio ≥ 3 И участок внутри контура.
    # Проверяем константу и то, что _detect_loop возвращает site_inside для решения.
    assert water.LOOP_MIN_RATIO == 3.0
    # кольцо вокруг начала координат — участок внутри
    ang = np.linspace(0, 2 * np.pi, 240)
    pts = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["ratio"] >= 3.0
    assert loop["site_inside"] is True


def test_loop_site_inside_false_when_outside():
    # U-образное русло, участок вне контура → site_inside False → по W2 это не петля.
    left = np.array([[500.0, y] for y in range(0, 3000, 100)])
    top = np.array([[x, 3000.0] for x in np.arange(500, 1500, 100)])
    right = np.array([[1500.0, y] for y in range(3000, 0, -100)])
    pts = np.vstack([left, top[1:], right[1:]])
    loop = water._detect_loop(pts)
    assert loop is not None
    assert loop["site_inside"] is False


def test_detect_loop_none_on_straight():
    # Требование: на прямом русле излучины нет вовсе.
    pts = np.array([[x, 0.0] for x in range(0, 10000, 100)], dtype=float)
    assert water._detect_loop(pts) is None


# --- приливность: без догадок ---

def test_tidal_null_when_no_data():
    # Требование README: нет ни тега, ни записи в таблице — tidal: null, без догадок.
    from geosite import tides

    status = tides.status({}, "Неизвестная Речка", 0.0, 51.0)
    assert status["tidal"] is None


# --- скрытая вода ---

def test_hidden_detection_case_insensitive():
    # Требование README: culvert, covered, underground → скрытая вода.
    assert water.is_hidden({"tunnel": "Culvert"}) is True
    assert water.is_hidden({"covered": "culvert"}) is True
    assert water.is_hidden({"location": "Underground"}) is True
    assert water.is_hidden({"covered": "no"}) is False


def test_merge_hidden_only_if_all_pieces_hidden():
    # Требование: culvert — это русло под землёй; открытый кусок той же реки
    # не должен превращать линию в «скрытую воду».
    a = make("R", [(-0.10, 51.50), (-0.099, 51.50)], tags={"tunnel": "culvert"}, osm_id=1)
    b = make("R", [(-0.0991, 51.50), (-0.098, 51.50)], tags={}, osm_id=2)
    merged = water.merge_by_name([a, b])
    assert len(merged) == 1
    assert merged[0].hidden is False


# --- слияния (W3) ---

def test_confluence_shared_endpoint_counted():
    # Требование (W3): совпадающие концы линий (общий узел OSM) — тоже слияние,
    # даже если отрезки не пересекаются.
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.095, 51.50), (-0.095, 51.505)], osm_id=22)
    site = _site_xy(51.50, -0.0975)
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=5000)
    keys = list(res)
    assert res[keys[0]] and res[keys[1]], "общий конец двух водотоков обязан считаться слиянием"


def test_confluences_beyond_radius_dropped():
    # Требование: слияния учитываются в заданном радиусе от участка.
    a = make("A", [(-0.10, 51.50), (-0.095, 51.50)], osm_id=11)
    b = make("B", [(-0.0975, 51.495), (-0.0975, 51.505)], osm_id=22)
    site = _site_xy(51.50, -0.0975)
    res = water.find_confluences([a, b], site_xy=site, epsg=32630, radius_m=10.0)
    keys = list(res)
    assert res[keys[0]] == [] and res[keys[1]] == []


# --- изгиб: обнимает или отворачивается ---

def test_bend_inner_means_site_toward_center():
    # Требование README: inner — участок внутри изгиба, т.е. со стороны центра кривизны.
    ang = np.linspace(math.radians(30), math.radians(150), 60)
    arc = np.column_stack([1000.0 * np.cos(ang), 1000.0 * np.sin(ang)])
    site = np.zeros(2)          # участок в центре кривизны
    i = 30
    center = water._circumcenter(arc[i - 1], arc[i], arc[i + 1])
    assert center is not None
    to_center = center - arc[i]
    to_site = site - arc[i]
    cos = float(np.dot(to_center, to_site) / (np.hypot(*to_center) * np.hypot(*to_site)))
    assert cos > 0, "участок в центре кривизны → inner (обнимает)"


def test_straight_when_no_curvature():
    # Требование README: прямой участок — радиус кривизны больше 5 км; на прямой
    # окружность не определена, центра нет.
    pts = np.array([[x, 0.0] for x in range(0, 3001, 100)], dtype=float)
    i = 15
    assert water._circumcenter(pts[i - 1], pts[i], pts[i + 1]) is None


# --- validate: инварианты ---

def base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer", "crossings_2km": 2,
                   "crossing_angle_deg": 90.0, "loop": None, "confluences": [],
                   "flow_chosen": "downstream_toward_end", "flow_rule": 1, "flow_confidence": "high",
                   "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def codes(pack: dict) -> set[str]:
    return {v["code"] for v in V.validate(pack)}


def test_i03_spirit_continuity_out_of_range():
    # Требование README: непрерывность охраны — доля; I-03 ловит доли вне [0,1].
    pack = base_pack()
    pack["four_spirits"]["dragon"]["continuity"] = 1.3
    assert "I-03" in codes(pack)


def test_i04_only_when_both_sides_capped():
    # Требование (п.6 формулы): closure_index = null только при capped_sides == 2;
    # при одной упёршейся стороне индекс законен — I-04 не срабатывает.
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.4,
                                       "closure_confidence": "low", "enclosure": 0.6,
                                       "width_capped": True, "capped_sides": 1,
                                       "width_m": 4000.0, "left_hill_m": 20.0, "right_hill_m": 20.0}
    assert "I-04" not in codes(pack)


def test_i10_enclosure_requires_confidence_pair():
    # Требование I-10: enclosure входит в CONFIDENCE_PAIRS — без closure_confidence
    # это нарушение.
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "enclosure": 0.3,
                                       "closure_index": 0.23, "closure_confidence": "medium",
                                       "width_m": 200.0, "width_capped": False}
    assert "I-10" not in codes(pack)
    del pack["water"][0]["water_mouth"]["closure_confidence"]
    assert "I-10" in codes(pack)


def test_i07_only_for_passing_river():
    # Требование: I-07 — «у проходящей реки»: река дальше 3 км от участка
    # не обязана иметь разные горы входа/выхода.
    pack = base_pack()
    pack["water"][0]["nearest_m"] = 5000.0
    pack["water"][0]["out_mountain"] = pack["water"][0]["in_mountain"]
    assert "I-07" not in codes(pack)


def test_i02_respects_given_radius():
    # Требование: вода выбирается в радиусе 8 км; объект дальше радиуса выборки — I-02.
    pack = base_pack()
    pack["water"][0]["nearest_m"] = 9000.0
    assert "I-02" in {v["code"] for v in V.validate(pack, radius_m=8000.0)}


def test_i05_ratio_exactly_3_is_valid():
    # Требование: петля при ratio ≥ 3 валидна, порог включён.
    pack = base_pack()
    pack["water"][0]["loop"] = {"gap_m": 300.0, "along_m": 900.0, "ratio": 3.0, "site_inside": True}
    assert "I-05" not in codes(pack)


def test_i06_different_partners_not_duplicates():
    # Требование: дубль — та же пара И близкое расстояние; разные реки не дубль.
    pack = base_pack()
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-C-river", "dist_m": 500.0, "mountain": "卯"},
    ]
    assert "I-06" not in codes(pack)


def test_i12_zero_legal_without_cap():
    # Требование: I-12 — ноль при флаге предела; без упора нулевые значения законны.
    pack = base_pack()
    pack["water"][0]["water_mouth"] = {"mountain": "乙", "closure_index": 0.0,
                                       "closure_confidence": "high", "enclosure": 0.0,
                                       "width_capped": False, "capped_sides": 0,
                                       "width_m": 200.0, "left_hill_m": 0.0, "right_hill_m": 0.0}
    assert "I-12" not in codes(pack)


def test_i10_low_flow_confidence_accepts_flow_conflict_warning():
    # Требование README: при расхождении DEM и OSM пишется предупреждение flow_conflict;
    # I-10 принимает его как сигнал о низкой уверенности.
    pack = base_pack()
    pack["water"][0]["flow_confidence"] = "low"
    pack["quality"]["warnings"] = ["water[0]: flow_conflict — DEM противоречит порядку OSM"]
    assert "I-10" not in codes(pack)
>>>

<<<FILE bugs.json
{
  "test_flow_dem_dir_survives_rule_5": "measure_feature при правиле 5 (плоский профиль / низкий snr) и правиле 0 (canal, culvert, lake, dock) присваивает flow_dem = None, стирая измеренное направление по рельефу из поля flow_dem_dir — нарушает записанное в коде обещание «П4: пишем оба и причину»: dem_slope_m_per_km остаётся в пакете, а выведенное из него направление теряется"
}
>>>
