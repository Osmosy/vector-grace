<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 29461, "completion_tokens": 51343, "total_tokens": 80804, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 3584, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 46896, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0346981, "allowance": 0.02081886, "tokens": {"input": 25877, "output": 51343, "reasoning": 46896, "cache_read": 3584, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверки обещаний модулей воды и валидатора, не покрытые существующими тестами."""

from __future__ import annotations

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import validate as V
from geosite import water
from geosite.dem import DemGrid


def _feature(name, coords, kind="river", tags=None, osm_id=1):
    return water.Feature(osm_id, "way", name, kind, tags or {}, coords, False)


def _base_pack() -> dict:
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
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0,
                   "loop": None, "confluences": [], "flow_chosen": "downstream_toward_end",
                   "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _codes(pack: dict) -> set[str]:
    return {item["code"] for item in V.validate(pack)}


def test_merge_joins_pieces_at_both_ends():
    # Требование: подряд идущие куски одной реки сшиваются по ближайшим концам, с любой стороны уже собранной линии.
    left = _feature("R", [(-0.105, 51.5), (-0.103, 51.5)], osm_id=1)
    middle = _feature("R", [(-0.103, 51.5), (-0.102, 51.5), (-0.101, 51.5), (-0.100, 51.5)], osm_id=2)
    right = _feature("R", [(-0.100, 51.5), (-0.098, 51.5)], osm_id=3)

    merged = water.merge_by_name([left, middle, right])

    assert len(merged) == 1
    assert merged[0].ways == 3


def test_merge_counts_ways_per_disconnected_line():
    # Требование: каждая отдельная склеенная линия хранит число вошедших именно в неё OSM ways.
    a = _feature("R", [(-0.10, 51.5), (-0.099, 51.5)], osm_id=1)
    b = _feature("R", [(-0.05, 51.5), (-0.049, 51.5)], osm_id=2)

    merged = water.merge_by_name([a, b])

    assert len(merged) == 2
    assert sorted(item.ways for item in merged) == [1, 1]


def test_merged_culvert_piece_stays_hidden():
    # Требование: culvert / covered / underground даёт скрытую воду с kind == "culvert",
    # даже если рядом есть видимый участок той же реки, но он не склеивается с этим.
    hidden_piece = _feature("R", [(-0.10, 51.5), (-0.099, 51.5)],
                            tags={"tunnel": "culvert"}, osm_id=1)
    visible_piece = _feature("R", [(-0.05, 51.5), (-0.049, 51.5)], osm_id=2)

    merged = water.merge_by_name([hidden_piece, visible_piece])
    target = next(item for item in merged if item.coords[0][0] < -0.08)

    assert target.hidden is True

    epsg = 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    site_xy = np.array(tr.transform(-0.0995, 51.5))
    metric = water.measure_feature(target, site_xy=site_xy, lat=51.5, lon=-0.0995,
                                   epsg=epsg, grid=None)
    assert metric is not None
    assert metric.kind == "culvert"


def test_flat_valley_enclosure_uses_documented_formula():
    # Требование: enclosure = mean(left_hill_m, right_hill_m) / (width_m / 2);
    # при двух упёршихся сторонах обнуляется только closure_index, а не enclosure.
    res, n = 50.0, 141
    flat = DemGrid(np.full((n, n), 100.0, dtype="float32"),
                   Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)
    site_xy = np.array([n * res / 2.0, n * res / 2.0])

    mouth = water._water_mouth(flat, np.array([0.0, 0.0]), np.array([0.0, -100.0]), site_xy)

    assert mouth["closure_index"] is None
    assert mouth["closure_reason"] == "flat_valley"
    assert mouth["enclosure"] == pytest.approx(0.0)


def test_validate_rejects_closure_index_when_capped_sides_two():
    # Требование: если capped_sides == 2, closure_index обязан быть null независимо от значения width_capped.
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "closure_confidence": "low",
        "width_capped": False,
        "capped_sides": 2,
        "width_m": 4000.0,
    }

    assert "I-04" in _codes(pack)


def test_validate_rejects_loop_outside_site():
    # Требование: петлёй считается только вода с ratio >= 3 И site_inside == true;
    # иначе это изгиб, и объект loop в пакете недопустим.
    pack = _base_pack()
    pack["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "site_inside": False,
    }

    assert "I-05" in _codes(pack)


def test_validate_accepts_flat_valley_zero_board_heights():
    # Требование: плоская котловина — допустимый результат (closure_index null / flat_valley);
    # нулевые высоты бортов являются измеренным максимумом, а не нулём при пределе ширины.
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "width_m": 6000.0,
        "left_hill_m": 0.0,
        "right_hill_m": 0.0,
        "width_capped": True,
        "capped_sides": 2,
        "enclosure": 0.0,
        "closure_index": None,
        "closure_reason": "flat_valley",
        "closure_confidence": "low",
    }

    assert "I-12" not in _codes(pack)


def test_outflow_visibility_starts_from_site():
    # Требование: видимость ухода воды считается прямой видимостью по рельефу из точки участка с глазом 2 м.
    lat, lon, epsg = 51.5, -0.1, 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))

    res, n = 100.0, 301
    origin_x = site_xy[0] - 15000.0
    origin_y = site_xy[1] + 15000.0
    flat = np.full((n, n), 100.0, dtype="float32")
    grid = DemGrid(flat, Affine(res, 0, 0, 0, -res, origin_y) * Affine(1, 0, 0, 1, origin_x, 0),
                   f"EPSG:{epsg}", res)

    # Более простая аффинная привязка без композиции:
    grid = DemGrid(flat, Affine(res, 0, origin_x, 0, -res, origin_y), f"EPSG:{epsg}", res)

    rel = [(-1000.0, 100.0), (9000.0, 100.0)]
    coords = []
    for dx, dy in rel:
        lon_i, lat_i = inv.transform(site_xy[0] + dx, site_xy[1] + dy)
        coords.append((float(lon_i), float(lat_i)))

    canal = _feature("Canal", coords, kind="canal", osm_id=7)
    metric = water.measure_feature(canal, site_xy=site_xy, lat=lat, lon=lon, epsg=epsg, grid=grid)

    assert metric is not None
    assert metric.outflow_visible is True


def test_osm_tidal_tag_overrides_table_after_merge(monkeypatch):
    # Требование: приливность определяется тегом OSM tidal, и только при его отсутствии — таблицей.
    epsg = 32630
    lat, lon = 51.5, -0.1
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))

    def fake_status(tags, name, lon_, lat_):
        if (tags.get("tidal") or "").lower() == "no":
            return {"tidal": False, "tidal_source": "osm_tag"}
        return {"tidal": True, "tidal_source": "table"}

    monkeypatch.setattr(water.tides, "status", fake_status)

    coords = []
    for dx, dy in [(-500.0, 0.0), (500.0, 100.0)]:
        lon_i, lat_i = inv.transform(site_xy[0] + dx, site_xy[1] + dy)
        coords.append((float(lon_i), float(lat_i)))

    payload = {
        "elements": [{
            "type": "way",
            "id": 9,
            "tags": {"waterway": "river", "name": "TideTest", "tidal": "no"},
            "geometry": [{"lon": x, "lat": y} for x, y in coords],
        }]
    }

    metrics = water.measure_water(lat, lon, epsg=epsg, grid=None, site_xy=site_xy,
                                  radius_m=8000, allow_network=False, payload=payload)
    metric = next(item for item in metrics if item.name == "TideTest")

    assert metric.tidal is False
    assert metric.tidal_source == "osm_tag"


def test_flow_agree_is_local_to_each_waterway():
    # Требование: flow_agree сообщает согласие DEM-направления и порядка OSM для данного водотока;
    # общая доля по всем ways хранится отдельно в flow_ways_share.
    lat, lon, epsg = 51.5, -0.1, 32630
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    site_xy = np.array(tr.transform(lon, lat))

    res, n = 100.0, 101
    origin_x = site_xy[0] - 5000.0
    origin_y = site_xy[1] + 5000.0
    x_cols = origin_x + (np.arange(n) + 0.5) * res
    z_col = 100.0 - 0.01 * (x_cols - site_xy[0])      # восток ниже запада, уклон 10 м/км
    data = np.tile(z_col, (n, 1)).astype("float32")
    grid = DemGrid(data, Affine(res, 0, origin_x, 0, -res, origin_y), f"EPSG:{epsg}", res)

    def make_coords(xs, y):
        out = []
        for x in xs:
            lon_i, lat_i = inv.transform(site_xy[0] + x, site_xy[1] + y)
            out.append({"lon": float(lon_i), "lat": float(lat_i)})
        return out

    # A нарисована по падению (запад -> восток): DEM и OSM согласны.
    # B нарисована против падения (восток -> запад): не согласны.
    geom_a = make_coords(np.linspace(-2000.0, 2000.0, 9), 300.0)
    geom_b = make_coords(np.linspace(2000.0, -2000.0, 9), -300.0)
    payload = {
        "elements": [
            {"type": "way", "id": 1, "tags": {"waterway": "river", "name": "A"}, "geometry": geom_a},
            {"type": "way", "id": 2, "tags": {"waterway": "river", "name": "B"}, "geometry": geom_b},
        ]
    }

    metrics = water.measure_water(lat, lon, epsg=epsg, grid=grid, site_xy=site_xy,
                                  radius_m=8000, allow_network=False, payload=payload)
    metric_a = next(item for item in metrics if item.name == "A")

    assert metric_a.flow_rule == 3
    assert metric_a.flow_agree is True
    assert metric_a.flow_ways_share == pytest.approx(0.5)
>>>

<<<FILE bugs.json
{
  "test_merge_joins_pieces_at_both_ends": "merge_by_name наращивает линию только с хвоста: кусок, примыкающий к началу уже собранной цепи, не присоединяется, и одна река распадается на несколько линий.",
  "test_merge_counts_ways_per_disconnected_line": "merge_by_name считает ways как len(items) - len(rest) без учёта уже закрытых линий; у второй и последующих отдельных линий число ways накопительно завышено.",
  "test_merged_culvert_piece_stays_hidden": "merge_by_name вычисляет hidden через all() по всем кускам имени; при наличии видимого куска скрытый culvert теряет hidden и получает kind river вместо culvert.",
  "test_flat_valley_enclosure_uses_documented_formula": "В _water_mouth при capped_sides == 2 обнуляется не только closure_index, но и enclosure, хотя формула enclosure задана и обнулять обещано только closure_index.",
  "test_validate_rejects_closure_index_when_capped_sides_two": "I-04 проверяется только при width_capped is True; пакет с capped_sides == 2 и заданным closure_index, но ложным/отсутствующим width_capped не отклоняется.",
  "test_validate_rejects_loop_outside_site": "I-05 проверяет только ratio >= 3 и не требует site_inside == true, хотя петлёй объект является лишь при обоих условиях.",
  "test_validate_accepts_flat_valley_zero_board_heights": "I-12 считает нарушением нулевые left_hill_m/right_hill_m при width_capped, из-за чего допустимая плоская котловина с измеренными нулевыми бортами помечается невалидной.",
  "test_outflow_visibility_starts_from_site": "Видимость ухода воды считается из UTM-начала координат (np.zeros(2)), а не из точки участка site_xy; для обычной сетки это даёт None вместо результата наблюдения из участка.",
  "test_osm_tidal_tag_overrides_table_after_merge": "MergedLine не сохраняет OSM-теги, поэтому measure_feature не видит tidal; таблица успевает выставить значение, а _resolve_tidal_by_tags пропускает объект с непустым tidal, нарушая приоритет тега OSM.",
  "test_flow_agree_is_local_to_each_waterway": "measure_water перезаписывает локальный flow_agree каждого водотока глобальным условием flow_share >= 0.6; согласная река получает flow_agree false из-за несогласной соседней реки."
}
>>>
