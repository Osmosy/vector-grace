<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 83317, "completion_tokens": 24942, "total_tokens": 108259, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 0, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 22777, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02746275, "allowance": 0.01647765, "tokens": {"input": 83317, "output": 24942, "reasoning": 22777, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
"""Проверка обещаний модуля water на требованиях документации."""

from __future__ import annotations

import numpy as np
from pyproj import Transformer

from geosite import water
from geosite.water import WaterMetrics


def _metric(name: str, kind: str, nearest_m: float, *, hidden_share: float | None = None,
            visible: bool | None = None) -> WaterMetrics:
    return WaterMetrics(
        id=f"osm-{name}-{kind}",
        name=name,
        kind=kind,
        order=None,
        nearest_m=nearest_m,
        in_mountain=None,
        out_mountain=None,
        bend=None,
        bend_kind=None,
        curvature_radius_m=None,
        straight_at_site=False,
        confluences=[],
        water_mouth=None,
        outflow_visible=None,
        flow_dem_dir=None,
        flow_osm_dir=None,
        flow_agree=None,
        flow_chosen=None,
        flow_rule=None,
        flow_confidence=None,
        dem_slope_m_per_km=None,
        dem_slope_snr=None,
        dem_reason=None,
        tidal=None,
        tidal_source=None,
        source="osm",
        geom="line",
        hidden_share=hidden_share,
        visible=visible,
    )


def test_river_circle_crossing_detected_without_inside_vertices():
    """Требование: вход и выход воды — пересечения русла с кругом 2 км; они должны
    находиться и тогда, когда обе вершины длинного прямого отрезка лежат вне круга."""
    pts = np.array([[-6000.0, 0.0], [6000.0, 0.0]])
    hits = water._crossings_with_circle(pts, 2000.0)

    assert len(hits) == 2, (
        "прямой отрезок от -6 км до +6 км пересекает круг 2 км дважды, "
        f"а найдено пересечений: {len(hits)}"
    )
    xs = sorted(float(p[0]) for p in hits)
    assert -2001.0 <= xs[0] <= -1999.0
    assert 1999.0 <= xs[1] <= 2001.0


def test_length_2km_counts_only_part_inside_circle():
    """Требование: length_2km_m — длина русла именно в круге 2 км; в неё не входит
    часть отрезка, лежащая снаружи круга."""
    crs = 32631
    to_utm = Transformer.from_crs("EPSG:4326", f"EPSG:{crs}", always_xy=True)
    to_geo = Transformer.from_crs(f"EPSG:{crs}", "EPSG:4326", always_xy=True)

    site_xy = np.array(to_utm.transform(0.0, 0.0))
    x0, y0 = site_xy
    lon_a, lat_a = to_geo.transform(x0 - 3000.0, y0)
    lon_b, lat_b = to_geo.transform(x0 + 3000.0, y0)
    coords = [(lon_a, lat_a), (lon_b, lat_b)]

    length = water._coverage_m(coords, site_xy, crs, 2000.0)

    # Отрезок длиной 6 км проходит через центр круга: внутри круга ровно 4 км.
    assert 3900.0 <= length <= 4100.0, (
        f"в круге 2 км должно быть около 4000 м русла, получено {length:.1f} м"
    )


def test_nearest_coast_uses_whole_line_not_every_40th_vertex():
    """Требование: ближайшее расстояние до береговой линии — расстояние до линии
    берега, а не до прореженной выборки её вершин."""
    # Вертикальная линия берега в 0.001° восточнее участка (около 111 м).
    # Ближайшая вершина стоит на lat=0 (индекс 49), но при прореживании через
    # каждую вторую вершину она пропускается.
    geometry = [
        {"lon": 0.001, "lat": (i - 49) * 0.004}
        for i in range(100)
    ]
    payload = {"elements": [{"type": "way", "id": 1, "geometry": geometry}]}

    distance = water.nearest_coast_m(payload, 0.0, 0.0)

    assert distance is not None
    assert distance <= 200.0, (
        "берег проходит примерно в 111 м от участка, "
        f"а nearest_coast_m вернул {distance:.1f} м"
    )


def test_hidden_is_property_of_whole_river_not_nearest_piece():
    """Требование: труба — свойство всей линии; при hidden_share ≥ 0.8 вода невидима
    и её вид — culvert, а не вид ближайшего поверхностного куска."""
    surface = _metric("River Fleet", "river", 100.0,
                      hidden_share=0.1, visible=True)
    buried = _metric("River Fleet", "culvert", 800.0,
                     hidden_share=0.9, visible=False)

    kept = water._one_entry_per_name([surface, buried])

    assert len(kept) == 1
    river = kept[0]
    assert river.hidden_share == 0.9
    assert river.visible is False
    assert river.kind == "culvert", (
        "для записи с hidden_share=0.9 и visible=false вид должен быть culvert, "
        f"а остался {river.kind!r} от ближайшего куска"
    )


def test_clip_keeps_segment_crossing_window_without_inside_vertices():
    """Требование: русло, попадающее в окно замеров, не должно выбрасываться только
    потому, что ни одна его вершина не лежит внутри окна."""
    pts = np.array([[-15000.0, 0.0], [15000.0, 0.0]])

    runs = water.clip_runs_near(pts, 12000.0)

    assert runs, (
        "отрезок от -15 км до +15 км пересекает окно 12 км, но клип вернул пустой список"
    )


def test_waterway_relation_members_survive_as_named_line():
    """Требование: члены отношений waterway=river|stream|canal входят в выборку как
    линии русла; кусок без своего имени получает имя отношения."""
    payload = {
        "elements": [
            {
                "type": "relation",
                "id": 101,
                "tags": {
                    "type": "waterway",
                    "waterway": "river",
                    "name": "Test River",
                },
                "members": [
                    {
                        "type": "way",
                        "ref": 1,
                        "role": "",
                        "geometry": [
                            {"lat": 0.0, "lon": 0.0},
                            {"lat": 0.0, "lon": 0.01},
                        ],
                    }
                ],
            }
        ]
    }

    features = water.parse_features(payload, lat=0.0, lon=0.005, radius_m=8000.0)

    assert features, "линейное отношение waterway=river потерялось при разборе"
    assert any(
        f.geom == "line" and f.name == "Test River"
        for f in features
    ), "член отношения реки должен стать линией русла с именем отношения"
>>>
<<<FILE bugs.json
{
  "test_river_circle_crossing_detected_without_inside_vertices": "_crossings_with_circle пропускает отрезок, у которого обе вершины вне круга, хотя сам отрезок пересекает круг дважды; вход и выход воды не находятся.",
  "test_length_2km_counts_only_part_inside_circle": "_coverage_m относит к длине русла в круге весь отрезок, если его середина внутри круга, и не вычитает части снаружи; length_2km_m неверна.",
  "test_nearest_coast_uses_whole_line_not_every_40th_vertex": "_coast_distance_m проверяет только примерно каждую сороковую вершину береговой линии и не считает расстояние до её отрезков; ближайшее расстояние до берега завышается.",
  "test_hidden_is_property_of_whole_river_not_nearest_piece": "_one_entry_per_name обновляет hidden_share и visible по самому скрытому куску, но не меняет kind на culvert; получается невидимая река с видом river.",
  "test_clip_keeps_segment_crossing_window_without_inside_vertices": "clip_runs_near возвращает пустой список для отрезка, пересекающего окно замеров, если обе вершины вне окна; такое русло затем полностью выбрасывается из измерения.",
  "test_waterway_relation_members_survive_as_named_line": "parse_features при известных координатах отправляет любое отношение с членами в сборку полигона; открытые члены линейного отношения waterway=river не дают полигона и исчезают вместе с именем отношения."
}
>>>
