<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 52884, "completion_tokens": 29083, "total_tokens": 81967, "prompt_tokens_details": {"cached_tokens": 52480}, "completion_tokens_details": {"reasoning_tokens": 26729}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01766784, "allowance": 0.0106007, "tokens": {"input": 404, "output": 29083, "reasoning": 26729, "cache_read": 52480, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE test_model.py
from __future__ import annotations

import json
import math
import urllib.error

import numpy as np
import pytest
from pyproj import Transformer

from geosite import water
from geosite.water import MergedLine


def _site_and_coords(lat: float, lon: float, epsg: int, offsets):
    forward = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inverse = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    x0, y0 = forward.transform(lon, lat)
    coords = [inverse.transform(x0 + dx, y0 + dy) for dx, dy in offsets]
    return np.array([x0, y0], dtype=float), coords


def _river(name: str, coords, tags=None) -> MergedLine:
    return MergedLine(
        key=f"osm-{name}-river",
        name=name,
        kind="river",
        coords=list(coords),
        ways=1,
        hidden=False,
        hidden_share=0.0,
        tags=tags or {},
        geom="line",
    )


class _FlatGrid:
    def __init__(self, cx: float, cy: float, radius: float):
        self.cx = cx
        self.cy = cy
        self.radius = radius

    def point_value(self, x: float, y: float) -> float:
        if math.hypot(x - self.cx, y - self.cy) <= self.radius:
            return 100.0
        return float("nan")


def test_outflow_visibility_measured_from_site():
    # Требование: видимость ухода воды — прямая видимость по рельефу из точки участка с глазом 2 м.
    lat, lon, epsg = 0.0, 0.0, 32631
    site_xy, coords = _site_and_coords(
        lat, lon, epsg, [(-9000.0, 0.0), (0.0, 0.0), (9000.0, 0.0)]
    )
    grid = _FlatGrid(site_xy[0], site_xy[1], 16000.0)
    metric = water.measure_feature(
        _river("Test River", coords),
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
    )
    assert metric is not None
    assert metric.water_mouth is not None
    assert metric.outflow_visible is True


def test_zero_length_in_2km_circle_omits_entry_and_exit_mountains():
    # Требование: при length_2km_m = 0 (русла в круге 2 км нет вовсе)
    # in_mountain и out_mountain не пишутся, независимо от секторов концов линии.
    lat, lon, epsg = 0.0, 0.0, 32631
    site_xy, coords = _site_and_coords(
        lat, lon, epsg, [(5000.0, 0.0), (0.0, 5000.0)]
    )
    metric = water.measure_feature(
        _river("Far River", coords),
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )
    assert metric is not None
    assert metric.length_2km_m == pytest.approx(0.0, abs=1.0)
    assert metric.in_mountain is None
    assert metric.out_mountain is None


def test_coverage_length_inside_two_km_circle_is_exact():
    # Требование: length_2km_m — длина русла внутри круга 2 км, а не длина целых отрезков,
    # выбранных по положению их середины.
    lat, lon, epsg = 0.0, 0.0, 32631
    site_xy, coords = _site_and_coords(
        lat, lon, epsg, [(-2500.0, 0.0), (3000.0, 0.0)]
    )
    got = water._coverage_m(coords, site_xy, epsg, 2000.0)
    # Внутри круга лежит участок от -2000 до +2000 м, то есть 4000 м.
    assert got == pytest.approx(4000.0, abs=30.0)


def test_crossings_detect_segment_passing_through_circle_from_outside():
    # Требование: функция пересечений ломаной с окружностью должна находить обе точки
    # пересечения даже тогда, когда оба конца отрезка лежат вне окружности.
    pts = np.array([[-3000.0, 0.0], [3000.0, 0.0]])
    hits = water._crossings_with_circle(pts, 2000.0)
    assert len(hits) == 2
    assert all(abs(float(np.hypot(*hit)) - 2000.0) < 1.0 for hit in hits)


def test_clip_near_keeps_segment_crossing_circle_with_both_ends_outside():
    # Требование: clip_near возвращает куски ломаной, попадающие в круг, сохраняя
    # точки пересечения границы.
    pts = np.array([[-20000.0, 0.0], [20000.0, 0.0]])
    pieces = water.clip_near(pts, 12000.0)
    assert len(pieces) == 1
    assert float(np.hypot(*pieces[0][0])) == pytest.approx(12000.0, abs=1.0)
    assert float(np.hypot(*pieces[0][-1])) == pytest.approx(12000.0, abs=1.0)


def test_clip_runs_keeps_single_vertex_inside_with_outside_neighbours():
    # Требование: clip_runs_near возвращает участки ломаной внутри круга вместе
    # с одной точкой снаружи с каждой стороны.
    pts = np.array([[-13000.0, 0.0], [0.0, 0.0], [13000.0, 0.0]])
    runs = water.clip_runs_near(pts, 12000.0)
    assert runs == [(0, 2)]


def test_overpass_query_requests_landuse_reservoirs_and_basins():
    # Требование: в выборку площадной воды входят полигоны landuse=reservoir и landuse=basin.
    query = water._query(51.5138, -0.0984, 8000)
    assert '"landuse"' in query
    assert "reservoir" in query
    assert "basin" in query


def test_overpass_empty_answer_requires_all_mirrors(monkeypatch):
    # Требование: пустой ответ Overpass принимается только после того, как его дали
    # все зеркала; ошибка остальных зеркал не должна превращаться в достоверное «воды нет».
    class _Response:
        def __init__(self, payload):
            self._payload = payload

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def read(self):
            return json.dumps(self._payload).encode("utf-8")

    def fake_urlopen(req, timeout=None):
        url = req.full_url
        if "maps.mail.ru" in url or "overpass-api.de" in url:
            raise urllib.error.URLError("mirror is down")
        return _Response({"version": 0.6, "elements": []})

    monkeypatch.setattr(water.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(water.time, "sleep", lambda *_args, **_kwargs: None)

    with pytest.raises(RuntimeError):
        water._ask("query", retries=1)
>>>

<<<FILE bugs.json
{
  "test_outflow_visibility_measured_from_site": "measure_feature вызывает _line_of_sight от (0, 0), а не от UTM-координат участка site_xy; на реальной сетке видимость получается None или считается не из точки участка.",
  "test_zero_length_in_2km_circle_omits_entry_and_exit_mountains": "При length_2km_m = 0 поля in_mountain/out_mountain очищаются только если они уже совпали; если концы линии попали в разные сектора, поля остаются заполненными вопреки правилу 7.4.0.",
  "test_coverage_length_inside_two_km_circle_is_exact": "_coverage_m учитывает весь отрезок по положению его середины, а не считает точную длину части отрезка внутри круга 2 км.",
  "test_crossings_detect_segment_passing_through_circle_from_outside": "_crossings_with_circle пропускает отрезок, оба конца которого находятся вне окружности, даже если отрезок пересекает её дважды.",
  "test_clip_near_keeps_segment_crossing_circle_with_both_ends_outside": "clip_near теряет отрезок с обоими концами вне круга, хотя этот отрезок проходит через круг и должен возвращаться с граничными точками.",
  "test_clip_runs_keeps_single_vertex_inside_with_outside_neighbours": "clip_runs_near отбрасывает участок, когда внутри круга находится только одна вершина, хотя соседние внешние точки должны обрамлять этот участок.",
  "test_overpass_query_requests_landuse_reservoirs_and_basins": "Запрос Overpass не выбирает way с landuse=reservoir или landuse=basin, хотя документация обещает учитывать такие площадные водоёмы.",
  "test_overpass_empty_answer_requires_all_mirrors": "_ask принимает пустой ответ одного зеркала как итоговый, даже если остальные зеркала завершились ошибкой; обещано принимать пустой ответ только после пустых ответов всех зеркал."
}
>>>
