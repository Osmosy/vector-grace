<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 18894, "completion_tokens": 42132, "total_tokens": 61026, "prompt_tokens_details": {"cached_tokens": 7936}, "completion_tokens_details": {"reasoning_tokens": 36479}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02694671, "allowance": 0.01616802, "tokens": {"input": 10958, "output": 42132, "reasoning": 36479, "cache_read": 7936, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Маска воды для поиска островов включает площадные OSM-воды, контуры моря sea_polygons и линии русел с тегом width; линия с width буферизуется на половину ширины по всей длине.",
    "source": "docstring geosite/islands.py; README.md, раздел «Острова»",
    "claims": [
      {
        "id": "C1",
        "text": "Линия русла с width=60 м, пересекающая остров, создаёт непрерывную водную полосу и разделяет остров на две части.",
        "expect": [
          {
            "match": {
              "event": "ISLANDS.CALL",
              "detail.probe_marker": "__PROBE_LINE__",
              "detail.count": {"eq": 2}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Контуры моря, переданные через sea_polygons, образуют водяное кольцо и дают остров.",
        "expect": [
          {
            "match": {
              "event": "ISLANDS.CALL",
              "detail.probe_marker": "__PROBE_SEA__",
              "detail.count": {"eq": 1}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Остров — связная суша в пределах круга выборки, чей периметр не касается края окна и не менее чем на 90 % граничит с водой; полуостров и суша, упирающаяся в край окна, островом не считаются.",
    "source": "docstring geosite/islands.py; README.md (инвариант I-16)",
    "claims": [
      {
        "id": "C1",
        "text": "Суша, со всех сторон окружённая водяным кольцом, распознаётся как один остров.",
        "expect": [
          {
            "match": {
              "event": "ISLANDS.CALL",
              "detail.probe_marker": "__PROBE_RING__",
              "detail.count": {"eq": 1}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Полуостров, соединённый с внешней сушей, островом не считается.",
        "expect": [
          {
            "match": {
              "event": "ISLANDS.CALL",
              "detail.probe_marker": "__PROBE_PENINSULA__",
              "detail.count": {"eq": 0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Суша, упирающаяся в границу круга выборки, островом не считается, даже если её прямоугольные координаты не достигают края растровой сетки.",
        "expect": [
          {
            "match": {
              "event": "MASK.CALL",
              "detail.probe_marker": "__PROBE_EDGE__",
              "detail.count": {"eq": 0}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Для острова вычисляются площадь, длина, ширина, вытянутость, азимут оси и положение относительно участка; вытянутый остров имеет вытянутость больше 2, а азимут лежит в диапазоне 0…180°.",
    "source": "docstring geosite/islands.py; README.md; tests/test_islands.py",
    "claims": [
      {
        "id": "C1",
        "text": "У острова в кольце воды площадь больше 0,8 км², участок лежит внутри острова, а азимут оси неотрицателен.",
        "expect": [
          {
            "match": {
              "event": "ISLANDS.ITEM",
              "detail.probe_marker": "__PROBE_RING__",
              "detail.area_km2": {"gt": 0.8},
              "detail.site_inside": true,
              "detail.axis_azimuth_deg": {"gte": 0.0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "У вытянутого острова вытянутость больше 2.",
        "expect": [
          {
            "match": {
              "event": "ISLANDS.ITEM",
              "detail.probe_marker": "__PROBE_LONG__",
              "detail.elongation": {"gt": 2.0}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Поле ring_of сообщает, какие воды окружают остров; море из sea_polygons учитывается как вода, а остров, окружённый морем, получает sea_share и роль offshore по геометрии.",
    "source": "README.md (Острова: ring_of, роль по геометрии); docstring geosite/islands.py",
    "claims": [
      {
        "id": "C1",
        "text": "Остров, окружённый озером из OSM-полигонов, имеет непустой ring_of с водой вида lake.",
        "expect": [
          {
            "match": {
              "event": "ISLANDS.ITEM",
              "detail.probe_marker": "__PROBE_RING__",
              "detail.ring_has_lake": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Остров, окружённый контурами моря, имеет в ring_of воду вида sea, sea_share не меньше 0,85 и роль offshore.",
        "expect": [
          {
            "match": {
              "event": "ISLANDS.ITEM",
              "detail.probe_marker": "__PROBE_SEA__",
              "detail.ring_has_sea": true,
              "detail.sea_share": {"gte": 0.85},
              "detail.role_hint": "offshore"
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Ширина воды вокруг острова измеряется по маске; искусственный разрез — это узкий канал менее 15 м, а остров в широком водоёме не должен помечаться искусственным разрезом.",
    "source": "docstring и константы geosite/islands.py; README.md (флаг искусственного разреза 15 м); tests/test_islands.py",
    "claims": [
      {
        "id": "C1",
        "text": "Остров, окружённый водой шириной около 200 м, не является искусственным разрезом, а измеренная ширина воды больше 15 м.",
        "expect": [
          {
            "match": {
              "event": "MASK.ITEM",
              "detail.probe_marker": "__PROBE_WIDE__",
              "detail.artificial_cut": false,
              "detail.channel_width_m": {"gt": 15.0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Суша, разделённая каналом около 10 м, даёт острова с флагом искусственного разреза и шириной канала не больше 15 м.",
        "expect": [
          {
            "match": {
              "event": "MASK.ITEM",
              "detail.probe_marker": "__PROBE_NARROW__",
              "detail.artificial_cut": true,
              "detail.channel_width_m": {"lte": 15.0}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Подпись острова из OSM place=island|islet, переданная через names, присваивается найденному острову.",
    "source": "docstring geosite/islands.py (names); tests/test_islands.py",
    "claims": [
      {
        "id": "C1",
        "text": "Острову в кольце воды присваивается переданная подпись.",
        "expect": [
          {
            "match": {
              "event": "ISLANDS.ITEM",
              "detail.probe_marker": "__PROBE_RING__",
              "detail.name": "__PROBE_RING__"
            },
            "min": 1
          }
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from __future__ import annotations

import math

from probe import emit

REQS = [
    "REQ-0001",
    "REQ-0002",
    "REQ-0003",
    "REQ-0004",
    "REQ-0005",
    "REQ-0006",
]


def _arg(args, name, default=None):
    if not isinstance(args, dict):
        return default
    if name in args:
        return args[name]
    for key in ("kwargs", "named", "arguments"):
        sub = args.get(key)
        if isinstance(sub, dict) and name in sub:
            return sub[name]
    return default


def _find_marker(value, depth=0):
    if depth > 4:
        return None
    if isinstance(value, str):
        return value if value.startswith("__PROBE_") else None
    if isinstance(value, dict):
        for item in value.values():
            found = _find_marker(item, depth + 1)
            if found:
                return found
        return None
    if isinstance(value, (list, tuple, set)):
        for item in list(value)[:80]:
            found = _find_marker(item, depth + 1)
            if found:
                return found
        return None
    for attr in ("name", "marker"):
        try:
            item = getattr(value, attr)
        except Exception:
            continue
        if isinstance(item, str) and item.startswith("__PROBE_"):
            return item
    return None


def _get(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _num(value):
    try:
        result = float(value)
    except Exception:
        return None
    return result if math.isfinite(result) else None


def _item_detail(item):
    ring = _get(item, "ring_of") or []
    kinds = []
    max_share = 0.0
    for entry in ring:
        kind = _get(entry, "kind")
        if kind:
            kinds.append(str(kind))
        share = _num(_get(entry, "share"))
        if share is not None:
            max_share = max(max_share, share)

    elongation = _num(_get(item, "elongation"))
    channel = _num(_get(item, "channel_width_m"))
    axis = _num(_get(item, "axis_azimuth_deg"))
    role = _get(item, "role_hint")

    return {
        "name": _get(item, "name") or "",
        "id": _get(item, "id") or "",
        "geom": _get(item, "geom") or "",
        "area_km2": _num(_get(item, "area_km2")) or 0.0,
        "length_km": _num(_get(item, "length_km")) or 0.0,
        "width_km": _num(_get(item, "width_km")) or 0.0,
        "elongation": elongation if elongation is not None else -1.0,
        "axis_azimuth_deg": axis if axis is not None else -1.0,
        "nearest_m": _num(_get(item, "nearest_m")) or 0.0,
        "site_inside": bool(_get(item, "site_inside")),
        "sea_share": _num(_get(item, "sea_share")) or 0.0,
        "role_hint": role if isinstance(role, str) else "",
        "role_none": role is None,
        "artificial_cut": bool(_get(item, "artificial_cut")),
        "channel_width_m": channel if channel is not None else -1.0,
        "ring_nonempty": bool(ring),
        "ring_len": len(ring),
        "ring_has_sea": "sea" in kinds,
        "ring_has_lake": "lake" in kinds,
        "ring_has_river": any(k in kinds for k in ("river", "stream", "canal")),
        "ring_kinds": ",".join(sorted(set(kinds))),
        "ring_max_share": max_share,
    }


def _emit_result(prefix, args, result):
    items = list(result) if isinstance(result, (list, tuple)) else []

    marker = _find_marker(_arg(args, "names")) or _find_marker(_arg(args, "features"))
    cell = _num(_arg(args, "cell_m"))
    if cell is None:
        cell = 30.0
    radius = _num(_arg(args, "radius_m"))
    n_value = _num(_arg(args, "n"))
    marker_named = 0
    if marker:
        for item in items:
            if _get(item, "name") == marker:
                marker_named += 1

    call_detail = {
        "probe_marker": marker or "",
        "count": len(items),
        "marker_named": marker_named,
        "radius_m": radius if radius is not None else -1.0,
        "cell_m": cell,
        "n": int(n_value) if n_value is not None else -1,
    }
    emit(prefix + ".CALL", req=REQS, detail=call_detail)

    for item in items[:100]:
        detail = dict(call_detail)
        detail.update(_item_detail(item))
        emit(prefix + ".ITEM", req=REQS, detail=detail)


def prove_islands(args, result):
    _emit_result("ISLANDS", args, result)


def prove_islands_from_mask(args, result):
    _emit_result("MASK", args, result)


PROVE = {
    "geosite.islands:islands": prove_islands,
    "geosite.islands:islands_from_mask": prove_islands_from_mask,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np

from geosite import islands as isl
from geosite.water import Feature

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _ll(x_m: float, y_m: float) -> tuple[float, float]:
    return x_m / M_PER_DEG_LON, y_m / M_PER_DEG_LAT


def _rect_coords(x0: float, y0: float, x1: float, y1: float) -> list[tuple[float, float]]:
    return [
        _ll(x0, y0),
        _ll(x1, y0),
        _ll(x1, y1),
        _ll(x0, y1),
        _ll(x0, y0),
    ]


def _poly(x0: float, y0: float, x1: float, y1: float, *, name: str | None = None,
          kind: str = "lake", osm_id: int = 1) -> Feature:
    return Feature(
        osm_id=osm_id,
        osm_type="way",
        name=name,
        kind=kind,
        coords=_rect_coords(x0, y0, x1, y1),
        closed=True,
        geom="area",
    )


def _frame(gap_right: bool = False) -> list[Feature]:
    out = [
        _poly(-900, 500, 900, 900, osm_id=11),
        _poly(-900, -900, 900, -500, osm_id=12),
        _poly(-900, -900, -500, 900, osm_id=13),
    ]
    if not gap_right:
        out.append(_poly(500, -900, 900, 900, osm_id=14))
    return out


def _line_with_width() -> Feature:
    coords = [_ll(-1200, 0), _ll(1200, 0)]
    try:
        return Feature(
            osm_id=21,
            osm_type="way",
            name="ProbeRiver",
            kind="river",
            coords=coords,
            closed=False,
            geom="line",
            tags={"width": "60"},
        )
    except TypeError:
        feature = Feature(
            osm_id=21,
            osm_type="way",
            name="ProbeRiver",
            kind="river",
            coords=coords,
            closed=False,
            geom="line",
        )
        try:
            setattr(feature, "tags", {"width": "60"})
        except Exception:
            try:
                object.__setattr__(feature, "tags", {"width": "60"})
            except Exception:
                pass
        return feature


def test_probe_ring_island():
    isl.islands(
        features=_frame(),
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2000.0,
        names={"0.0,0.0": "__PROBE_RING__"},
    )


def test_probe_peninsula():
    isl.islands(
        features=_frame(gap_right=True),
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2000.0,
        names={"0.0,0.0": "__PROBE_PENINSULA__"},
    )


def test_probe_width_line_is_continuous():
    features = _frame()
    features.append(_line_with_width())
    isl.islands(
        features=features,
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2000.0,
        names={"0.0,0.0": "__PROBE_LINE__"},
    )


def test_probe_sea_polygons():
    sea_polygons = [
        _rect_coords(-900, 500, 900, 900),
        _rect_coords(-900, -900, 900, -500),
        _rect_coords(-900, -900, -500, 900),
        _rect_coords(500, -900, 900, 900),
    ]
    isl.islands(
        features=[],
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2000.0,
        sea_polygons=sea_polygons,
        names={"0.0,0.0": "__PROBE_SEA__"},
    )


def test_probe_long_island():
    features = [
        _poly(-1700, 150, 1700, 900, osm_id=31),
        _poly(-1700, -900, 1700, -150, osm_id=32),
        _poly(-1700, -900, -1500, 900, osm_id=33),
        _poly(1500, -900, 1700, 900, osm_id=34),
    ]
    isl.islands(
        features=features,
        lat=0.0,
        lon=0.0,
        crs=32631,
        radius_m=2500.0,
        names={"0.0,0.0": "__PROBE_LONG__"},
    )


def test_probe_wide_water_is_not_artificial_cut():
    n = 120
    cell = 10.0
    half = n * cell / 2.0
    xs = (np.arange(n) + 0.5) * cell - half
    ys = half - (np.arange(n) + 0.5) * cell
    x, y = np.meshgrid(xs, ys)

    island = (np.abs(x) < 100.0) & (np.abs(y) < 100.0)
    in_water_box = (np.abs(x) < 300.0) & (np.abs(y) < 300.0)
    water = in_water_box & ~island

    isl.islands_from_mask(
        water=water,
        n=n,
        cell_m=cell,
        x0=0.0,
        y0=0.0,
        crs=32631,
        lat=0.0,
        lon=0.0,
        features=(),
        names={"0.0,0.0": "__PROBE_WIDE__"},
    )


def test_probe_narrow_channel():
    n = 120
    cell = 10.0
    half = n * cell / 2.0
    xs = (np.arange(n) + 0.5) * cell - half
    ys = half - (np.arange(n) + 0.5) * cell
    x, y = np.meshgrid(xs, ys)

    island = (np.abs(x) < 100.0) & (np.abs(y) < 100.0)
    in_water_box = (np.abs(x) < 300.0) & (np.abs(y) < 300.0)
    water = in_water_box & ~island
    channel = (np.abs(x + 5.0) < 1.0) & (np.abs(y) < 100.0)
    water = water | channel

    isl.islands_from_mask(
        water=water,
        n=n,
        cell_m=cell,
        x0=0.0,
        y0=0.0,
        crs=32631,
        lat=0.0,
        lon=0.0,
        features=(),
        names={"0.0,0.0": "__PROBE_NARROW__"},
    )


def test_probe_island_touching_circle_edge():
    n = 100
    cell = 30.0
    half = n * cell / 2.0
    xs = (np.arange(n) + 0.5) * cell - half
    ys = half - (np.arange(n) + 0.5) * cell
    x, y = np.meshgrid(xs, ys)

    circle = np.hypot(x, y) <= 1500.0
    disc = (x - 1000.0) ** 2 + (y - 1000.0) ** 2 <= 250.0 ** 2
    clipped_land = disc & circle

    water = np.ones((n, n), dtype=bool)
    water[clipped_land] = False

    isl.islands_from_mask(
        water=water,
        n=n,
        cell_m=cell,
        x0=0.0,
        y0=0.0,
        crs=32631,
        lat=0.0,
        lon=0.0,
        features=(),
        names={"0.0,0.0": "__PROBE_EDGE__"},
    )
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "Линия русла с тегом width растеризуется только вокруг её вершин, а не вдоль отрезков: между далёкими вершинами вода не появляется, поэтому линия не разделяет остров.",
  "REQ-0002#C3": "Проверка касания края окна проверяет только прямоугольные края растровой сетки (строки/столбцы 0 и n-1), но не границу круговой области выборки. Суша, обрезанная границей круга, может приниматься за остров.",
  "REQ-0004#C1": "ring_of ищет воду только по расстоянию до вершин feature.coords и не учитывает длинные стороны полигонов; у полигона с редкими вершинами окружающая вода не попадает в ring_of.",
  "REQ-0004#C2": "sea_polygons участвуют в растеризации маски воды, но не добавляются в features и потому никогда не попадают в ring_of. sea_share остаётся нулевым, а роли offshore/at_mouth по морю не назначаются.",
  "REQ-0005#C1": "channel_width_m вычисляется по water_dt в первой прибрежной водной ячейке, где расстояние до суши всегда равно одной ячейке. Поэтому channel_width_m фактически равен cell_m независимо от реальной ширины воды: при cell_m=10 любой остров получает artificial_cut=true, включая остров в широком водоёме."
}
>>>
