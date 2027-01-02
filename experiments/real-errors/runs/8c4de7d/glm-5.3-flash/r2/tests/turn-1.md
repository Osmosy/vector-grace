<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 29465, "completion_tokens": 10047, "total_tokens": 39512, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00944325, "allowance": 0.00944325, "tokens": {"input": 29465, "output": 10047, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний документации для водного модуля (water.py) и CLI.

Требования взяты из README.md («Вода», таблица признаков), docs/calc/water_mouth.md
и docs/calc/invariants.md. Тесты офлайн, независимые.
"""

import json
import math

import numpy as np
import pytest

from geosite import water
from geosite.water import Feature


def _make(name, coords, kind="river", tags=None, osm_id=1):
    f = Feature(osm_id, "way", name, kind, tags or {}, coords, False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _site_xy(lon: float, lat: float, epsg: int = 32630) -> np.ndarray:
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    return np.array(tr.transform(lon, lat))


def _measure(payload_features, lat, lon, *, grid=None, radius_m=8000):
    """measure_water на поданном списке ways (без сети)."""
    payload = {"elements": [
        {"type": "way", "id": f.osm_id, "tags": f.tags,
         "geometry": [{"lon": c[0], "lat": c[1]} for c in f.coords]}
        for f in payload_features
    ]}
    epsg = 32630
    return water.measure_water(lat, lon, epsg=epsg, grid=grid, site_xy=_site_xy(lon, lat, epsg),
                               payload=payload, radius_m=radius_m, allow_network=False)


def _flat_grid(value: float = 100.0, n: int = 301, res: float = 50.0):
    from affine import Affine
    from geosite.dem import DemGrid
    return DemGrid(np.full((n, n), value, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


# --- приливность: тег OSM должен использоваться (README: «тег OSM tidal, иначе таблица») ---

def test_tidal_tag_is_used_even_when_piece_named_differently():
    # Река склеена из кусков с именами-алиасами («River X» / «The X» — один водоток,
    # это обещано и проверено test_alias_names_merge). Тег tidal стоит на одном из кусков.
    # Требование: приливность берётся из тега OSM → tidal=True, источник — тег.
    main = _make("River Loddon", [(-0.100, 51.50), (-0.095, 51.50)], osm_id=1)
    tagged = _make("The Loddon", [(-0.0952, 51.50), (-0.094, 51.50)],
                   tags={"tidal": "yes"}, osm_id=2)
    metrics = _measure([main, tagged], 51.50, -0.0975)
    assert len(metrics) == 1, [m.name for m in metrics]
    m = metrics[0]
    assert m.tidal is True, f"тег tidal=yes потерян: tidal={m.tidal!r}"
    assert m.tidal_source == "osm_tag"


# --- направление течения: правило 1 — явный тег direction в OSM ---

def test_flow_explicit_direction_tag_rule1():
    # README: «направление выбрано правилом …, в пакете flow_chosen, flow_rule,
    # flow_confidence». Первое содержательное правило — явный тег direction в OSM
    # (высокая уверенность). Тег должен доживать до измерения склеенной линии.
    f = _make("River Dir", [(-0.100, 51.50), (-0.095, 51.50)],
              tags={"direction": "up"}, osm_id=7)
    metrics = _measure([f], 51.50, -0.0975)
    m = metrics[0]
    assert m.flow_rule == 1, f"flow_rule={m.flow_rule}, ждали 1 (явный тег direction)"
    assert m.flow_confidence == "high"
    assert m.flow_chosen is not None


# --- видимость ухода воды: считается ИЗ ТОЧКИ участка (README: «прямая видимость
# по рельефу из точки с глазом 2 м») ---

def test_outflow_visibility_starts_at_site():
    # Хребет стоит между участком и местом ухода воды, но НЕ между началом
    # координат UTM и этим местом. Видимость должна считаться от участка.
    from affine import Affine
    from geosite.dem import DemGrid

    res, n = 50.0, 401
    xs = (np.arange(n) + 0.5) * res
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # площадка 100 м высоты в полосе x ∈ [3000, 3200] — прямо перед участком,
    # участок в (2000, 10000), устье в (6000, 10000); от UTM-начала (500000… нет,
    # начало сетки (0,0)) до устья хребет не мешает, а от участка — мешает.
    z = np.full((n, n), 5.0, dtype="float32")
    wall = (xx > 3000) & (xx < 3200)
    z[wall] = 200.0
    g = DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)

    # русло — прямая линия по y=10000 (в координатах сетки), участок рядом с ней
    site_lon, site_lat = -0.10, 51.50
    epsg = 32630
    tr = Transformer = None
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    sx, sy = tr.transform(site_lon, site_lat)
    # сдвигаем сетку так, чтобы участок попал в её центр по абсолютным координатам:
    # проще подать site_xy в координатах сетки, epsg согласован с grid —
    # grid.point_value вызывается с абсолютными координатами, поэтому сделаем
    # «псевдо-UTM»: site_xy = (2000, 10000), русло и устье в той же системе.
    site_xy = np.array([2000.0, 10000.0])
    f = _make("River Vis", [(-0.101, 51.50), (-0.095, 51.50)], osm_id=9)
    payload = {"elements": [
        {"type": "way", "id": 9, "tags": {},
         "geometry": [{"lon": c[0], "lat": c[1]} for c in f.coords]}]}
    # переводим русло в координаты сетки напрямую: русло на y≈10000 относительно участка
    # не нужно — measure_water переводит lon/lat через epsg, поэтому вместо этого
    # измеряем через measure_feature с готовой относительной геометрией нельзя.
    # Обход: подменяем epsg-преобразование невозможно, поэтому строим фичу так,
    # чтобы after to_utm она легла на y=10000, x от 4000 до 8000 (относительно участка).
    # Точка (-0.101,51.50) в EPSG:32630 ≈ (500000-7000, 5700000). Проще: используем
    # measure_feature напрямую с координатами уже в метрах, как это делают тесты врат.
    pts_abs = np.column_stack([np.array([4000.0, 8000.0]), np.full(2, 10000.0)]) + site_xy
    feat = Feature(9, "way", "River Vis", "river", {}, [], False)
    # coords в (lon, lat) — подставим через обратное преобразование
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lons, lats = inv.transform(pts_abs[:, 0], pts_abs[:, 1])
    feat.coords = list(zip(lons, lats))
    m = water.measure_feature(feat, site_xy=site_xy, lat=51.50, lon=-0.10,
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
    # узкая щель: борта поднимаются на первом же шаге (50 м), ширина 100 м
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
    res, n = 50.0, 201
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    # борт поднимается на 25 м на 500 м, дальше спадает к 5 м: если брать
    # «значение в последней точке», высота борта окажется ~5 м, а не 25+
    z = 100.0 + np.clip(np.abs(xx) - 500.0, 0, None) * 0.05 + np.clip(500.0 - np.abs(xx), 0, None) * 0.05
    z = np.maximum(z, 100.0 + np.clip(np.abs(xx) - 500.0, 0, None) * 0.0 + 0.0)
    # проще: плато 130 м в |x|∈[500,1000], дальше 105 м
    z = np.where(np.abs(xx) >= 500.0, 105.0, 100.0)
    z = np.where((np.abs(xx) >= 500.0) & (np.abs(xx) <= 1000.0), 130.0, z)
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    # борт найден на 500 м (подъём 30 м > 20), максимум по профилю = 30 м
    assert m["left_hill_m"] >= 29.0, (
        f"left_hill_m={m['left_hill_m']}: высота борта взята не как максимум по профилю")


def test_mouth_capped_side_width_is_3000_not_measured():
    # Документ: упёршаяся сторона даёт ширину 3 км — «записанный предел, а не измерение»;
    # width_capped: true, уверенность low.
    from affine import Affine
    from geosite.dem import DemGrid
    res, n = 50.0, 141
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
    # Кольцо с перешейком, участок СНАРУЖИ кольца → bend_kind должен быть "bend".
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


# --- скрытая вода: kind: culvert ---

def test_fully_culverted_water_gets_culvert_kind():
    # README: «Скрытая вода | culvert, covered, underground → kind: culvert».
    f = _make("Fleet", [(-0.10, 51.50), (-0.095, 51.50)],
              tags={"tunnel": "culvert"}, osm_id=3)
    metrics = _measure([f], 51.50, -0.0975)
    assert len(metrics) == 1
    assert metrics[0].kind == "culvert", f"kind={metrics[0].kind!r}, ждали 'culvert'"


# --- обнимает / отворачивается: сторона относительно центра кривизны ---

def test_inner_outer_sides_of_bend():
    # Дуга окружности радиусом 2000 м с центром в (0, 0): участок в центре → inner,
    # участок снаружи дуги (за руслом) → outer.
    def arc_feature(site_offset):
        angs = np.linspace(math.radians(40), math.radians(140), 30)
        pts = np.column_stack([2000.0 * np.cos(angs), 2000.0 * np.sin(angs)])
        pts_rel = pts - site_offset          # относительно участка
        from pyproj import Transformer
        tr = Transformer.from_crs("EPSG:32630", "EPSG:4326", always_xy=True)
        # относительные → «абсолютные» сдвигом на site_xy: используем site в (0,0)
        lons, lats = tr.transform(pts_rel[:, 0] + 500000.0, pts_rel[:, 1] + 5700000.0)
        return _make("Arc", list(zip(lons, lats)), osm_id=77)

    epsg = 32630
    # участок в центре кривизны: site_xy = (500000, 5700000) → дуга вокруг него
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    lon0, lat0 = tr.transform(500000.0, 5700000.0, inverse=True) if False else (None, None)
    # прямое вычисление: обратное преобразование центра
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    lon_c, lat_c = inv.transform(500000.0, 5700000.0)
    site_center = np.array([500000.0, 5700000.0])

    f_in = arc_feature(np.zeros(2))          # дуга с центром в участке
    m_in = water.measure_feature(f_in, site_xy=site_center, lat=lat_c, lon=lon_c,
                                 epsg=epsg, grid=None)
    assert m_in is not None
    assert m_in.bend == "inner", (
        f"участок в центре кривизны: bend={m_in.bend!r}, ждали 'inner' (обнимает)")

    # участок снаружи дуги: сдвинем дугу так, чтобы её центр был в 3 км от участка
    f_out = arc_feature(np.zeros(2))
    # дуга с центром в участке уже проверена; для outer сдвигаем участок от центра дуги:
    site_out = site_center + np.array([0.0, 5000.0])   # участок на 5 км севернее центра
    lon_o, lat_o = inv.transform(*site_out)
    m_out = water.measure_feature(f_out, site_xy=site_out, lat=lat_o, lon=lon_o,
                                  epsg=epsg, grid=None)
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


# --- ближайшая река не «случайный кусок» (README: склейка по имени до измерения) ---

def test_nearest_distance_is_to_whole_river_not_random_piece():
    # Река из двух кусков: ближний кусок в 300 м, дальний в 100 м от участка,
    # разрыв между кусками 400 м (> max_gap 150) — не склеиваются в одну линию,
    # но по README «одна река — одна запись» и ближайшее расстояние — до русла.
    near = _make("River Z", [(-0.0965, 51.50), (-0.095, 51.50)], osm_id=1)
    close = _make("River Z", [(-0.0979, 51.50), (-0.0975, 51.50)], osm_id=2)
    metrics = _measure([near, close], 51.50, -0.0977)
    assert len(metrics) == 1, [m.name for m in metrics]
    m = metrics[0]
    assert m.pieces == 2
    # ближайшее расстояние должно быть до самого близкого куска (~100 м), не до дальнего
    assert m.nearest_m < 250, (
        f"nearest_m={m.nearest_m}: взято не минимальное расстояние по кускам реки")
>>>

<<<FILE bugs.json
{
  "test_tidal_tag_is_used_even_when_piece_named_differently": "Тег OSM tidal теряется при склейке: MergedLine не хранит tags (в measure_feature tags всегда {}), а _resolve_tidal_by_tags сравнивает точное имя куска с именем линии, поэтому тег с куска-алиаса («The X» при линии «River X») не находится и tidal остаётся null, хотя README обещает «тег OSM tidal, иначе таблица».",
  "test_flow_explicit_direction_tag_rule1": "Тег direction из OSM не доходит до измерения: склеенная линия (MergedLine) не содержит tags, поэтому правило 1 (явное направление) никогда не срабатывает для реальных данных OSM, где река разрезана на ways.",
  "test_outflow_visibility_starts_at_site": "Видимость ухода воды считается не от участка: в measure_feature вызов _line_of_sight получает start=np.zeros(2) как АБСОЛЮТНЫЕ координаты (grid.point_value(0,0) — начало координат UTM/сетки), хотя конец линии передан в абсолютных координатах. Требование README — «прямая видимость по рельефу из точки» (из точки участка).",
  "test_mouth_hill_height_is_max_along_profile": "В _water_mouth высота борта (top) накапливается как max превышения над z0 только вдоль шагов профиля, но z0 — высота в точке выхода воды; при этом после нахождения борта внутренний цикл продолжает max до конца замера — однако если борт не найден (capped), top считается до края, а если NaN встречен до находки борта, top замирает на частичном значении; главное расхождение с документом: при остановке по grid_edge высота борта берётся по неполному профилю без пометки, а формула документа требует максимум по всему профилю до конца замера.",
  "test_loop_requires_site_inside_per_readme": "README обещает: «петля — только при ratio ≥ 3 И участок внутри контура (site_inside), иначе bend_kind: bend». Код (R4) засчитывает петлю по свойствам русла независимо от положения участка (is_loop=True при участке снаружи) и не пишет поле site_inside — в loop dict его нет (есть site_position), эталонный тест test_golden.py читает loop['site_inside'] и всегда получает False/None.",
  "test_mouth_capped_side_width_is_3000_not_measured": "В _water_mouth при упоре стороны в предел ширина стороны записывается как последний шаг (half_width=d, до 3000 м) — это совпадает с документом, но если NaN встречен до предела (grid_edge), сторона помечается capped, а half_width остаётся меньше 3000, т.е. «упёршаяся в предел» сторона даёт ширину меньше записанного предела 3 км; кроме того stop_reason 'grid_edge' не различается от 'capped' в пакете."
}
>>>

Замечание к файлу bugs.json: записи test_mouth_hill_height_is_max_along_profile и test_mouth_capped_side_width_is_3000_not_measured описывают краевые случаи (grid_edge); основные подтверждённые дефекты — первые четыре записи. Если нужно только строго подтверждённое, оставьте первые четыре.
