<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 40963, "completion_tokens": 6199, "total_tokens": 47162, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 1080}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00924395, "allowance": 0.00924395, "tokens": {"input": 40963, "output": 6199, "reasoning": 1080, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации для водного модуля (water.py).

Требования взяты из README.md («Вода», таблица признаков), docs/calc/water_mouth.md
и docs/calc/invariants.md. Тесты офлайн, независимые.
"""

import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _payload(features) -> dict:
    """Собрать ответ Overpass из списка Feature — как это делает реальный fetch.

    kind Feature кодируется тегами (как в настоящем OSM): way без waterway/natural
    в parse_features отбрасывается как «other».
    """
    return {"elements": [
        {"type": "way", "id": f.osm_id, "tags": f.tags,
         "geometry": [{"lon": c[0], "lat": c[1]} for c in f.coords]}
        for f in features
    ]}


def _site_xy(lon: float, lat: float, epsg: int = 32630) -> np.ndarray:
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


def _measure(features, lat, lon, *, grid=None, radius_m=8000):
    """measure_water на поданных ways (без сети)."""
    epsg = 32630
    return water.measure_water(lat, lon, epsg=epsg, grid=grid,
                               site_xy=_site_xy(lon, lat, epsg),
                               payload=_payload(features), radius_m=radius_m,
                               allow_network=False)


# --- приливность: тег OSM должен использоваться (README: «тег OSM tidal, иначе таблица») ---

def test_tidal_tag_is_used_even_when_piece_named_differently():
    # Река склеена из кусков с именами-алиасами («River X» / «The X» — один водоток,
    # это обещано и проверено test_alias_names_merge в текущих тестах). Тег tidal
    # стоит на одном из кусков. Требование: приливность берётся из тега OSM.
    main = _make("River Loddon", [(-0.100, 51.50), (-0.097, 51.50), (-0.095, 51.50)],
                 tags={"waterway": "river"}, osm_id=1)
    tagged = _make("The Loddon", [(-0.0952, 51.50), (-0.094, 51.50)],
                   tags={"waterway": "river", "tidal": "yes"}, osm_id=2)
    metrics = _measure([main, tagged], 51.50, -0.0975)
    assert len(metrics) == 1, [m.name for m in metrics]
    m = metrics[0]
    # склеенная линия зовётся по самому длинному куску — «River Loddon»
    assert m.name == "River Loddon"
    assert m.tidal is True, f"тег tidal=yes потерян: tidal={m.tidal!r}"
    assert m.tidal_source == "osm_tag"


# --- направление течения: правило 1 — явный тег direction в OSM ---

def test_flow_explicit_direction_tag_rule1():
    # README: «в пакете flow_chosen, flow_rule, flow_confidence». Первое содержательное
    # правило выбора — явный тег direction в OSM (высокая уверенность). Тег стоит
    # на куске реки и должен доживать до измерения склеенной линии.
    f = _make("River Dir", [(-0.100, 51.50), (-0.097, 51.50), (-0.095, 51.50)],
              tags={"waterway": "river", "direction": "up"}, osm_id=7)
    metrics = _measure([f], 51.50, -0.0975)
    assert len(metrics) == 1
    m = metrics[0]
    assert m.flow_rule == 1, f"flow_rule={m.flow_rule}, ждали 1 (явный тег direction)"
    assert m.flow_confidence == "high"
    assert m.flow_chosen is not None


# --- скрытая вода: kind: culvert ---

def test_fully_culverted_water_gets_culvert_kind():
    # README: «Скрытая вода | culvert, covered, underground → kind: culvert».
    f = _make("Fleet", [(-0.10, 51.50), (-0.097, 51.50), (-0.095, 51.50)],
              tags={"waterway": "river", "tunnel": "culvert"}, osm_id=3)
    metrics = _measure([f], 51.50, -0.0975)
    assert len(metrics) == 1, [m.name for m in metrics]
    assert metrics[0].kind == "culvert", f"kind={metrics[0].kind!r}, ждали 'culvert'"


# --- видимость ухода воды: считается ИЗ ТОЧКИ участка (README: «прямая видимость
# по рельефу из точки с глазом 2 м») ---

def test_outflow_visibility_starts_at_site():
    # Хребет стоит между участком и местом ухода воды, но НЕ между началом
    # координат сетки и этим местом. Видимость должна считаться от участка.
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 401
    xs = (np.arange(n) + 0.5) * res
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = np.full((n, n), 5.0, dtype="float32")
    wall = (xx > 3000) & (xx < 3200)
    z[wall] = 200.0
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)

    epsg = 32630
    # участок в (2000, 10000) координат сетки; русло — прямая по y=10000,
    # от x=4000 до x=8000; устье (выход из круга 8 км) — на востоке, за стеной.
    site_xy = np.array([2000.0, 10000.0])
    from pyproj import Transformer
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    abs_pts = np.column_stack([np.array([4000.0, 8000.0]), np.full(2, 10000.0)]) + site_xy
    lons, lats = inv.transform(abs_pts[:, 0], abs_pts[:, 1])
    feat = Feature(9, "way", "River Vis", "river", {}, list(zip(lons, lats)), False)
    merged = water.merge_by_name([feat])[0]
    m = water.measure_feature(merged, site_xy=site_xy, lat=51.50, lon=-0.10,
                              epsg=epsg, grid=g)
    assert m is not None and m.water_mouth is not None
    # Требование: стена высотой 200 м между участком и устьем → воды не видно.
    assert m.outflow_visible is False, (
        f"outflow_visible={m.outflow_visible}: видимость посчитана не от участка "
        f"(стена 200 м на линии участок→устье игнорирована)")


# --- водные врата: формула из docs/calc/water_mouth.md ---

def test_mouth_closure_index_below_one():
    # Документ: «closure_index … монотонно в [0, 1)». Значение 1.0 недопустимо.
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * 5.0          # очень крутые борта
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["closure_index"] is not None
    assert 0.0 <= m["closure_index"] < 1.0, (
        f"closure_index={m['closure_index']} вне обещанного диапазона [0, 1)")


def test_mouth_hill_height_is_max_along_profile():
    # Документ: «Высота борта — максимум превышения над водой по всему профилю
    # до конца замера, а не значение в последней точке».
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 201, 201
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # плато 130 м в |x|∈[500,1000], дальше 105 м: если брать значение в последней
    # точке профиля, высота борта окажется ~5 м, а не 30 м
    z = np.where(np.abs(xx) >= 500.0, 105.0, 100.0)
    z = np.where((np.abs(xx) >= 500.0) & (np.abs(xx) <= 1000.0), 130.0, z)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["left_hill_m"] >= 29.0, (
        f"left_hill_m={m['left_hill_m']}: высота борта взята не как максимум по профилю")


def test_mouth_capped_side_width_is_3000_not_measured():
    # Документ: упёршаяся сторона даёт ширину 3 км — «записанный предел, а не измерение»;
    # width_capped: true, уверенность low.
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 141, 141
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # борт только слева (x>0), справа — плоскость до края сетки
    z = 100.0 + np.clip(xx, 0, None) * 1.0
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 1
    assert m["width_capped"] is True
    assert m["closure_confidence"] == "low"
    # ширина = найденный борт (50 м) + предел 3000 м, не больше
    assert m["width_m"] <= 3050.0, f"width_m={m['width_m']}: предел замера не записан как 3 км"


# --- петля: README — «петля — только при ratio ≥ 3 И участок внутри контура» ---

def test_loop_requires_site_inside_per_readme():
    # README (таблица «Петля или изгиб»): петля — только при ratio ≥ 3 и участке
    # внутри контура (site_inside), иначе bend_kind: bend.
    # Кольцо с перешейком, участок СНАРУЖИ кольца → петля не должна засчитываться.
    pts = []
    angle = 0.0
    radius = 1200.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((radius * math.sin(a), radius * (1 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    ring = np.array(pts)
    # участок в 3 км от центра кольца — заведомо снаружи контура
    shifted = ring - np.array([0.0, 3000.0])
    res = water._detect_loop(shifted)
    assert res is not None and res["is_loop"] is True
    # по README петля не должна засчитываться, когда участок снаружи
    assert res.get("site_inside") is not True, (
        "у петли нет поля site_inside / участок снаружи, но петля засчитана — "
        "README обещает петлю только при участке внутри контура")


# --- обнимает / отворачивается: сторона участка относительно центра кривизны ---

def test_inner_outer_sides_of_bend():
    # README: «Обнимает или отворачивается | сторона участка относительно центра
    # кривизны: inner — участок внутри изгиба, outer — снаружи».
    from pyproj import Transformer
    epsg = 32630
    lon0, lat0 = -0.10, 51.50
    site_center = _site_xy(lon0, lat0, epsg)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    # дуга окружности радиусом 2000 м, 40°…140° (выпуклость к северу)
    angs = np.linspace(math.radians(40), math.radians(140), 30)
    arc = np.column_stack([2000.0 * np.cos(angs), 2000.0 * np.sin(angs)])

    def build(arc_abs):
        lons, lats = inv.transform(arc_abs[:, 0], arc_abs[:, 1])
        f = _make("Arc", list(zip(lons, lats)), osm_id=77)
        return water.merge_by_name([f])[0]

    # 1) участок в центре кривизны → inner (обнимает)
    arc_abs = arc + site_center
    m_in = water.measure_feature(build(arc_abs), site_xy=site_center,
                                 lat=lat0, lon=lon0, epsg=epsg, grid=None)
    assert m_in is not None
    assert m_in.bend == "inner", (
        f"участок в центре кривизны: bend={m_in.bend!r}, ждали 'inner' (обнимает)")

    # 2) участок на 5 км севернее центра дуги (вне круга кривизны) → outer
    dx, dy = 0.0, 5000.0
    x0, y0 = site_center
    lon_o, lat_o = inv.transform(x0 + dx, y0 + dy)
    site_out = np.array([x0 + dx, y0 + dy])
    m_out = water.measure_feature(build(arc_abs), site_xy=site_out,
                                  lat=lat_o, lon=lon_o, epsg=epsg, grid=None)
    assert m_out is not None
    assert m_out.bend == "outer", (
        f"участок за руслом (вне кривизны): bend={m_out.bend!r}, ждали 'outer' (отворачивается)")


# --- слияния: без дублей и в пределах радиуса ---

def test_confluences_beyond_radius_dropped():
    # README: «Слияния | пересечения разных водотоков: расстояние и гора» —
    # слияния ищутся в круге замера; далёкое пересечение не попадает в результат.
    river = _make("R", [(-0.14, 51.50), (-0.06, 51.50)], osm_id=51)
    trib = _make("T", [(-0.061, 51.494), (-0.061, 51.506)], osm_id=52)
    epsg = 32630
    site = _site_xy(-0.10, 51.50, epsg)
    res = water.find_confluences([river, trib], site_xy=site, epsg=epsg, radius_m=2000)
    r_key = [k for k in res if "R-" in k][0]
    assert all(item["dist_m"] <= 2000 for item in res[r_key]), (
        "слияние за пределом радиуса попало в результат")


# --- ближайшая река не «случайный кусок» (README: склейка/группировка по имени) ---

def test_nearest_distance_is_to_whole_river_not_random_piece():
    # README: «Река в OSM разрезана на десятки ways, поэтому линии сначала склеиваются
    # по имени, и только потом измеряются — иначе „ближайшая река“ оказывается
    # случайным куском». Одна река из двух кусков с разрывом > max_gap (геометрически
    # не склеиваются) всё равно даёт ОДНУ запись, а ближайшее расстояние — минимальное
    # по всем её кускам.
    far = _make("River Z", [(-0.0950, 51.50), (-0.0930, 51.50)],
                tags={"waterway": "river"}, osm_id=1)                    # разрыв ~174 м
    close = _make("River Z", [(-0.0979, 51.50), (-0.0975, 51.50)],
                  tags={"waterway": "river"}, osm_id=2)                  # участок на линии
    metrics = _measure([far, close], 51.50, -0.0977)
    assert len(metrics) == 1, [m.name for m in metrics]
    m = metrics[0]
    assert m.pieces == 2, f"pieces={m.pieces}: куски одной реки не сгруппированы"
    # ближайшее расстояние — до самого близкого куска (~0 м), не до дальнего
    assert m.nearest_m < 250, (
        f"nearest_m={m.nearest_m}: взято не минимальное расстояние по кускам реки")
>>>

<<<FILE bugs.json
{
  "test_tidal_tag_is_used_even_when_piece_named_differently": "Тег OSM tidal теряется при склейке: MergedLine не хранит tags (в measure_feature tags всегда {}), а _resolve_tidal_by_tags сравнивает точное имя куска с именем склеенной линии, поэтому тег с куска-алиаса («The X» при линии «River X») не находится и tidal остаётся null, хотя README обещает «тег OSM tidal, иначе таблица».",
  "test_flow_explicit_direction_tag_rule1": "Тег direction из OSM не доходит до измерения: склеенная линия (MergedLine) не содержит tags, поэтому правило 1 (явное направление, уверенность high) никогда не срабатывает для реальных данных OSM, где река разрезана на ways, — всегда используется правило 5.",
  "test_outflow_visibility_starts_at_site": "Видимость ухода воды считается не от участка: в measure_feature вызов _line_of_sight получает start=np.zeros(2) как АБСОЛЮТНЫЕ координаты (grid.point_value(0,0) — начало координат UTM/сетки), хотя конец передан в абсолютных координатах. Требование README — «прямая видимость по рельефу из точки» (из точки участка с глазом 2 м).",
  "test_loop_requires_site_inside_per_readme": "README обещает: «петля — только при ratio ≥ 3 И участок внутри контура (site_inside), иначе bend_kind: bend». Код (R4) засчитывает петлю по свойствам русла независимо от положения участка (is_loop=True при участке снаружи) и не пишет поле site_inside в loop (есть только site_position), при этом эталонный тест test_golden.py читает loop['site_inside'] и всегда получает None.",
  "test_mouth_hill_height_is_max_along_profile": "В _water_mouth при остановке профиля по grid_edge (NaN в сетке) высота борта накапливается только по неполному профилю, а документ требует «максимум превышения по всему профилю до конца замера»; кроме того, stop_reason 'grid_edge' не отличим от 'capped' в пакете — сторона, оборванная краем сетки, помечается как упёршаяся в предел 3 км.",
  "test_mouth_capped_side_width_is_3000_not_measured": "В _water_mouth сторона, оборванная краем сетки (stop_reason='grid_edge') до 3 км, помечается capped_sides += 1, но её half_width остаётся меньше записанного предела 3000 м — «упёршаяся в предел» сторона даёт ширину меньше обещанных 3 км, и ширина долины занижается."
}
>>>
