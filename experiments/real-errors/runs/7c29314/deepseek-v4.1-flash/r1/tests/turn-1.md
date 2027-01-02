<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 40822, "completion_tokens": 42075, "total_tokens": 82897, "prompt_tokens_details": {"cached_tokens": 40448}, "completion_tokens_details": {"reasoning_tokens": 38632}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02542244, "allowance": 0.01525347, "tokens": {"input": 374, "output": 42075, "reasoning": 38632, "cache_read": 40448, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Требования к измерению воды, проверяемые без сети на синтетических данных."""

from __future__ import annotations

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import water
from geosite.dem import DemGrid

LAT, LON = 51.5138, -0.0984
EPSG = 32630


def _site_xy() -> tuple[float, float]:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    return tr.transform(LON, LAT)


def _coords_from_offsets(dxdy: list[tuple[float, float]]) -> list[tuple[float, float]]:
    sx, sy = _site_xy()
    inv = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    return [inv.transform(sx + dx, sy + dy) for dx, dy in dxdy]


def _feature(name: str, coords, *, kind: str = "river", osm_id: int = 1,
             tags: dict | None = None) -> water.Feature:
    f = water.Feature(osm_id, "way", name, kind, tags or {}, list(coords), False)
    f.key = f"osm-{name}-{kind}-{osm_id}"
    return f


def _metric(name: str, kind: str, nearest_m: float, *,
            hidden_share: float | None = None,
            visible: bool | None = None) -> water.WaterMetrics:
    return water.WaterMetrics(
        id=f"osm-{name}-{kind}", name=name, kind=kind, order=None,
        nearest_m=nearest_m, in_mountain=None, out_mountain=None, bend=None,
        bend_kind=None, curvature_radius_m=None, straight_at_site=False,
        confluences=[], water_mouth=None, outflow_visible=None,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None, flow_chosen=None,
        flow_rule=None, flow_confidence=None, dem_slope_m_per_km=None,
        dem_slope_snr=None, dem_reason=None, tidal=None, tidal_source=None,
        source="openstreetmap", hidden_share=hidden_share, visible=visible,
    )


# Требование: подряд идущие куски одной реки, включая куски до и после самого длинного,
# склеиваются в одну линию, если разрыв не больше max_gap_m (описание merge_by_name).
def test_merge_joins_three_contiguous_chunks():
    left = _feature("Chain", [(0.0000, 0.0), (0.0005, 0.0)], osm_id=1)
    middle = _feature("Chain", [(0.0006, 0.0), (0.00185, 0.0), (0.0031, 0.0)], osm_id=2)
    right = _feature("Chain", [(0.0032, 0.0), (0.0037, 0.0)], osm_id=3)

    merged = water.merge_by_name([middle, left, right])

    assert len(merged) == 1, [len(m.coords) for m in merged]
    assert merged[0].ways == 3


# Требование: одна запись на реку; записи группируются по нормализованному имени и типу
# (описание _one_entry_per_name), поэтому одноимённые река и озеро — разные записи.
def test_one_entry_groups_by_name_and_kind():
    river = _metric("Harbour", "river", 500.0)
    lake = _metric("Harbour", "lake", 100.0)

    out = water._one_entry_per_name([river, lake])

    assert len(out) == 2, [(m.name, m.kind) for m in out]


# Требование: приливность берётся из тега OSM ближайшего куска той же реки;
# «River Fleet» и «The Fleet» — одна река (нормализация имён).
def test_tidal_tag_found_for_alias_name():
    sx, sy = _site_xy()
    site_xy = np.array([sx, sy])
    coords = [(-0.0995, 51.5138), (-0.0985, 51.5138)]
    metric = _metric("River Fleet", "river", 100.0)
    feature = _feature("The Fleet", coords, osm_id=7,
                       tags={"waterway": "river", "tidal": "yes"})

    water._resolve_tidal_by_tags([metric], [feature], epsg=EPSG, site_xy=site_xy)

    assert metric.tidal is True
    assert metric.tidal_source == "osm_tag"


# Требование: слияния — это пересечения разных водотоков; самопересечение двух кусков
# одной реки не превращается в слияние с самим собой.
def test_confluences_do_not_treat_same_waterway_as_different():
    horizontal = _feature("Same", _coords_from_offsets([(-1000, 0), (1000, 0)]), osm_id=1)
    vertical = _feature("Same", _coords_from_offsets([(0, -1000), (0, 1000)]), osm_id=2)
    horizontal.key = vertical.key = "osm-same-river"
    horizontal.uid = "same-river#0"
    vertical.uid = "same-river#1"
    sx, sy = _site_xy()

    res = water.find_confluences(
        [horizontal, vertical], site_xy=np.array([sx, sy]),
        epsg=EPSG, radius_m=8000.0, clip_m=8000.0,
    )

    assert all(not items for items in res.values()), res


# Требование: при обрезке линии окном все её участки внутри радиуса участвуют в поиске
# слияний, а не только самый длинный фрагмент.
def test_confluences_use_all_clipped_pieces():
    # Первый заход в окно 5 км — длинный, вдоль y=0. Затем русло выходит из окна,
    # возвращается по y≈4000 (короткий второй кусок) и снова уходит.
    main_offsets = [
        (-6000, 0), (-3000, 0), (3000, 0), (6000, 0),
        (6000, 3000), (3000, 6000), (0, 4000), (1000, 4000), (0, 6000),
    ]
    main = _feature("Main", _coords_from_offsets(main_offsets), osm_id=11)
    tributary = _feature(
        "Trib", _coords_from_offsets([(500, 3500), (500, 4500)]), osm_id=12
    )
    sx, sy = _site_xy()

    res = water.find_confluences(
        [main, tributary], site_xy=np.array([sx, sy]),
        epsg=EPSG, radius_m=8000.0, clip_m=5000.0,
    )

    assert any(items for items in res.values()), res


# Требование: куски дальше keep_factor·radius выбрасываются; кусок, чей отрезок проходит
# рядом с участком, не является дальним, даже если обе его вершины лежат за пределом.
def test_relation_ways_keeps_segment_crossing_window(monkeypatch, tmp_path):
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path)

    def fake_ask(query: str, **kwargs):
        if "out body;" in query:
            return {"elements": [{
                "type": "relation", "id": 99,
                "tags": {"waterway": "river", "name": "Тест"},
                "members": [{"type": "way", "ref": 555, "role": "main_stream"}],
            }]}
        # Оба конца в ~25 км от участка, но отрезок проходит через участок.
        return {"elements": [{
            "type": "way", "id": 555,
            "tags": {"waterway": "river"},
            "geometry": [
                {"lon": 44.01, "lat": 56.10},
                {"lon": 44.01, "lat": 56.56},
            ],
        }]}

    monkeypatch.setattr(water, "_ask", fake_ask)

    ways = water.relation_ways(56.33, 44.01, 8000)

    assert len(ways) == 1, ways


# Требование: видимость ухода воды считается прямой видимостью по рельефу из точки участка
# с глазом 2 м, а не из начала координат.
def test_outflow_visibility_starts_at_site():
    sx, sy = _site_xy()
    epsg = EPSG
    coords = _coords_from_offsets([(-9000, 0), (-1500, 0), (0, 0), (1500, 0), (9000, 0)])
    feature = water.MergedLine(
        "osm-test-river", "Test", "river", coords, 1, False, 0.0, tags={},
    )

    n, res = 205, 100.0
    half = n * res / 2.0
    data = np.zeros((n, n), dtype="float32")
    grid = DemGrid(
        data,
        Affine(res, 0.0, sx - half, 0.0, -res, sy + half),
        f"EPSG:{epsg}",
        res,
    )

    metric = water.measure_feature(
        feature, site_xy=np.array([sx, sy]), lat=LAT, lon=LON,
        epsg=epsg, grid=grid, in_radius_m=2000.0, meso_radius_m=8000.0,
    )

    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


# Требование: при явном теге направления течения (oneway=-1) выбранное направление
# должно быть противоположно порядку точек way, то есть downstream_toward_start.
def test_oneway_minus_one_reverses_flow():
    coords = _coords_from_offsets([(-2000, 0), (0, 0), (2000, 0)])
    river = water.MergedLine(
        "osm-oneway-river", "Oneway", "river", coords, 1, False, 0.0,
        tags={"waterway": "river", "oneway": "-1"},
    )
    sx, sy = _site_xy()

    metric = water.measure_feature(
        river, site_xy=np.array([sx, sy]), lat=LAT, lon=LON,
        epsg=EPSG, grid=None,
    )

    assert metric is not None
    assert metric.flow_chosen == "downstream_toward_start"


# Требование: высота борта — максимум превышения над водой по всему профилю до конца
# замера, а не значение в последней точке и не высота в момент первого подъёма на 20 м.
def test_water_mouth_bank_height_is_profile_maximum():
    n, res = 181, 50.0
    center = n * res / 2.0
    y_centers = n * res - (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(np.arange(n) * res, y_centers)
    dist = np.abs(yy - center)

    data = np.zeros((n, n), dtype="float32")
    data[(dist >= 100.0) & (dist <= 600.0)] = 25.0
    data[(dist > 600.0) & (dist <= 1000.0)] = 50.0
    grid = DemGrid(
        data, Affine(res, 0.0, 0.0, 0.0, -res, n * res), f"EPSG:{EPSG}", res
    )

    mouth = water._water_mouth(
        grid,
        np.array([0.0, 0.0]),
        np.array([-100.0, 0.0]),
        np.array([center, center]),
    )

    assert mouth is not None
    assert mouth["left_hill_m"] == 50.0
    assert mouth["right_hill_m"] == 50.0
    assert mouth["width_capped"] is False
<<<FILE bugs.json
{
  "test_merge_joins_three_contiguous_chunks": "merge_by_name наращивает цепочку только с хвоста и не пробует присоединять куски к её началу; если самый длинный кусок лежит посередине, соседний кусок с другой стороны не склеивается.",
  "test_one_entry_groups_by_name_and_kind": "_one_entry_per_name группирует только по нормализованному имени и игнорирует тип, хотя описание требует группировку по имени и типу; одноимённые река и озеро схлопываются в одну запись.",
  "test_tidal_tag_found_for_alias_name": "_resolve_tidal_by_tags сравнивает имена буквально, а не через нормализацию; тег tidal у куска «The Fleet» не находится для записи «River Fleet».",
  "test_confluences_do_not_treat_same_waterway_as_different": "find_confluences не исключает пары кусков одного и того же водотока и записывает самопересечение реки как слияние с самой собой.",
  "test_confluences_use_all_clipped_pieces": "find_confluences при нескольких фрагментах после clip_near оставляет только самый длинный фрагмент, поэтому пересечения на остальных участках внутри радиуса теряются.",
  "test_relation_ways_keeps_segment_crossing_window": "_near_site проверяет только вершины geometry и не учитывает отрезки между ними; way, проходящий через окно с далёкими концами, ошибочно выбрасывается.",
  "test_outflow_visibility_starts_at_site": "measure_feature вызывает _line_of_sight от (0, 0) вместо абсолютных координат участка site_xy, поэтому при обычной UTM-сетке видимость ухода воды не измеряется и остаётся None.",
  "test_oneway_minus_one_reverses_flow": "В правиле 1 явного направления тег oneway проверяется только на истинность, а его значение игнорируется; oneway=-1 всё равно даёт downstream_toward_end вместо downstream_toward_start."
}
>>>
