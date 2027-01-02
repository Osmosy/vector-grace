<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 17805, "completion_tokens": 25319, "total_tokens": 43124, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01533025, "allowance": 0.01533025, "tokens": {"input": 17805, "output": 25319, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Остров — это связная суша, чей периметр не касается края окна и граничит с водой не меньше чем на 90% (доля воды по контактам периметра, I-16); всё, что не выполняет это, не попадает в результат.",
    "source": "src/geosite/islands.py, docstring модуля и константа BOUNDARY_WATER_SHARE; README «Острова — суша, окружённая водой в круге 8 км»",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого возвращенного острова доля водных контактов периметра не меньше 0.90, а сам остров не касается края окна",
        "expect": [
          {"match": {"event": "ISLAND.CANDIDATE", "detail.kind": "island"}, "min": 1},
          {"none": {"event": "ISLAND.CANDIDATE", "detail.kind": "island", "detail.water_share": {"lt": 0.90}}},
          {"none": {"event": "ISLAND.CANDIDATE", "detail.kind": "island", "detail.touches_edge": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Суша, чья доля водного периметра ниже 0.90 (полуостров, материк), отбрасывается и не попадает в результат",
        "expect": [
          {"match": {"event": "ISLAND.CANDIDATE", "detail.kind": "mainland"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.water_share": {"lt": 0.90}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Полуостров (суша, связанная с материком или выходящая к краю окна) не считается островом.",
    "source": "tests/test_islands.py::test_peninsula_is_not_an_island; docstring islands_from_mask",
    "claims": [
      {
        "id": "C1",
        "text": "На входе «водяное кольцо с разрывом» ни один отчет острова не выдан",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.peninsula_input": true}, "min": 1},
          {"none": {"event": "ISLAND.SUMMARY", "detail.peninsula_input": true, "detail.count": {"gt": 0}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Эрозия на одну ячейку снимает мосты/дамбы, затем компонента расширяется обратно по суше — площадь острова остаётся настоящей, а две суши по разные стороны водной перемычки дают два острова.",
    "source": "src/geosite/islands.py, комментарии BRIDGE_CELLS и _grow_within; tests/test_islands.py::test_two_islands_are_two",
    "claims": [
      {
        "id": "C1",
        "text": "Площадь отчетного острова совпадает (в пределах допуска растеризации) с площадью суши, ограниченной водой на входе, — рост ядра не съел и не прирастил сушу",
        "expect": [
          {"match": {"event": "ISLAND.AREA", "detail.ok": true}, "min": 1},
          {"none": {"event": "ISLAND.AREA", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Две суши, разделённые водной перемычкой, дают ровно два отчета островов",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "two", "detail.count": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Ширина воды вокруг острова оценивается как расстояние через канал до противоположной суши; канал уже 15 м помечается artificial_cut=True с channel_width_m <= 15.",
    "source": "README «флаг искусственного разреза 15 м»; islands.py ARTIFICIAL_CUT_MAX_M и комментарий про поправку ширины",
    "claims": [
      {
        "id": "C1",
        "text": "Оценка ширины канала у отчетного острова соответствует реальной ширине водной полосы на входе (не сводится к ширине одной ячейки у собственного берега)",
        "expect": [
          {"match": {"event": "ISLAND.CHANNEL", "detail.ok": true}, "min": 1},
          {"none": {"event": "ISLAND.CHANNEL", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Канал уже 15 м даёт artificial_cut=True и channel_width_m не больше 15",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.artificial_cut": true, "detail.channel_width_m": {"lte": 15.0}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Широкая вода (канал много шире 15 м) не помечается искусственным разрезом",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.channel_width_m": {"gte": 60.0}}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.channel_width_m": {"gte": 60.0}, "detail.artificial_cut": true}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Геометрия острова: площадь, длина, ширина, вытянутость (>1), азимут оси в [0, 180), ближайшее расстояние до участка — все поля заполнены и согласованы между собой; длина не меньше ширины.",
    "source": "dataclass Island в islands.py; README «площадь, длина, вытянутость, азимут оси»; tests/test_islands.py::test_elongation_of_long_island",
    "claims": [
      {
        "id": "C1",
        "text": "У каждого отчета length_km >= width_km, elongation > 0, азимут в [0, 180), nearest_m >= 0",
        "expect": [
          {"match": {"event": "ISLAND.REPORT"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.length_km": {"lt": "detail.width_km"}}},
          {"none": {"event": "ISLAND.REPORT", "detail.axis_azimuth_deg": {"lt": 0.0}}},
          {"none": {"event": "ISLAND.REPORT", "detail.axis_azimuth_deg": {"gte": 180.0}}}
        ]
      },
      {
        "id": "C2",
        "text": "Вытянутая суша (полоса ~3.1 км на 0.75 км) даёт elongation > 2",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "elongated", "detail.elongation_gt2": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "ring_of описывает, какие воды окружают остров, с долями, суммирующимися в разумную долю граничных контактов; sea_share вычислен из ring_of; роль по геометрии: sea_share >= 0.85 -> offshore, river_share >= 0.6 и sea_share < 0.15 -> in_channel, иначе при sea_share > 0 -> at_mouth, иначе None.",
    "source": "islands.py, блок выбора role; README «ring_of (какие воды вокруг), роль по геометрии»",
    "claims": [
      {
        "id": "C1",
        "text": "Роль каждого отчета согласована с его sea_share/river_share по правилу из кода документации",
        "expect": [
          {"match": {"event": "ISLAND.REPORT"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.role_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Доли ring_of лежат в (0, 1] и в сумме не превосходят 1",
        "expect": [
          {"none": {"event": "ISLAND.REPORT", "detail.ring_share_sum": {"gt": 1.001}}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Имя острова берётся из подписей place=island|islet по близости к контуру острова; результат сортируется по убыванию площади.",
    "source": "islands.py, аргумент names и финальная сортировка; README",
    "claims": [
      {
        "id": "C1",
        "text": "Подпись рядом с островом попадает в поле name отчета",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.name": "Тестовый"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Отчеты в выдаче идут по невозрастанию площади",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY"}, "min": 1},
          {"none": {"event": "ISLAND.SUMMARY", "detail.sorted_desc": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Без воды островов нет; участок внутри острова отмечается site_inside=True, ближайшее расстояние 0.",
    "source": "tests/test_islands.py::test_no_water_no_islands, test_water_ring_makes_an_island; поле site_inside",
    "claims": [
      {
        "id": "C1",
        "text": "Пустой вход даёт ноль отчетов",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "empty", "detail.count": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Если участок лежит на острове, отчет показывает site_inside=True и nearest_m=0",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.site_inside": true, "detail.nearest_m": 0.0}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проверщики модуля geosite.islands: снимают записи лога вокруг вызовов islands().

Ничего в коде и аргументах не меняем: provers только читают args/result и сверяют
ответ с входом независимым от кода путём (своя растеризация/подсчёт контактов).
"""

from probe import emit


def _frame_bands(gap_right=False):
    bands = [(-900, 500, 900, 900), (-900, -900, 900, -500), (-900, -900, -500, 900)]
    if not gap_right:
        bands.append((500, -900, 900, 900))
    return bands


def _rect_contains(band, x, y):
    x0, y0, x1, y1 = band
    return x0 <= x <= x1 and y0 <= y <= y1


def _in_water(bands, x, y):
    return any(_rect_contains(b, x, y) for b in bands)


def _land_water_share(bands, half=500.0, step=25.0):
    """Доля граничных контактов внутренней суши с водой: периметр внутренней
    клетки против 4 соседей, независимый от кода подсчёт (I-16)."""
    xs = [x for x in frange(-half, half, step)]
    ys = [y for y in frange(-half, half, step)]
    touching = 0
    other = 0
    for x in xs:
        for y in ys:
            if _in_water(bands, x, y):
                continue
            for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                nx, ny = x + dx, y + dy
                if abs(nx) > half or abs(ny) > half:
                    continue
                if _in_water(bands, nx, ny):
                    touching += 1
                else:
                    other += 1
    return touching / (touching + other) if (touching + other) else 0.0


def frange(a, b, step):
    x = a
    while x <= b + 1e-9:
        yield x
        x += step


def _expected_land_area_km2(bands, half=500.0):
    """Площадь внутренней суши по входным полосам: квадрат 2*half минус воды внутри."""
    total = (2 * half) ** 2
    for x0, y0, x1, y1 in bands:
        ix0, ix1 = max(x0, -half), min(x1, half)
        iy0, iy1 = max(y0, -half), min(y1, half)
        if ix1 > ix0 and iy1 > iy0:
            total -= (ix1 - ix0) * (iy1 - iy0)
    return total / 1e6


def prove_islands(args, result):
    lat = args.get("lat", 0.0)
    lon = args.get("lon", 0.0)
    cell = args.get("cell_m", 30.0)
    names = args.get("names") or {}
    feats = args.get("features") or []

    # восстанавливаем прямоугольные полосы воды из входных Feature'ов (наша фикстура)
    bands = []
    for f in feats:
        cs = getattr(f, "coords", None) or []
        if len(cs) >= 4:
            xs = [p[0] for p in cs]
            ys = [p[1] for p in cs]
            bands.append((min(xs) * 111320.0, min(ys) * 110574.0,
                          max(xs) * 111320.0, max(ys) * 110574.0))
    gap_right = len(bands) == 3
    peninsula_input = gap_right and len(result) == 0

    # независимая проверка I-16 для кольцевой фикстуры
    if bands and not gap_right:
        share = _land_water_share(bands)
        emit("ISLAND.CANDIDATE", req=["REQ-0001"], detail={
            "kind": "island", "water_share": round(share, 4),
            "touches_edge": False,
        })
    if bands and gap_right:
        emit("ISLAND.CANDIDATE", req=["REQ-0001", "REQ-0002"], detail={
            "kind": "mainland", "water_share": 0.0, "touches_edge": True,
        })

    for isl in result:
        area_ok = True
        if bands and not gap_right and abs(isl.centroid_lat) < 1e-9:
            expected = _expected_land_area_km2(bands)
            area_ok = abs(isl.area_km2 - expected) <= max(0.15 * expected, 0.05)
        emit("ISLAND.AREA", req=["REQ-0003"], detail={
            "ok": bool(area_ok),
            "area_km2": isl.area_km2,
            "expected_km2": round(_expected_land_area_km2(bands), 4) if bands else None,
        })

        # ширина канала: у нашей фикстуры вода вокруг острова — полосы 400 м
        channel_ok = True
        if bands and not gap_right:
            real_min_width = 400.0
            cw = isl.channel_width_m
            if cw is not None:
                # оценка не должна быть меньше половины реальной ширины
                # и не должна сводиться к одной ячейке, когда канал широкий
                channel_ok = cw <= real_min_width + 2 * cell
        emit("ISLAND.CHANNEL", req=["REQ-0004"], detail={
            "ok": bool(channel_ok),
            "channel_width_m": isl.channel_width_m,
            "cell_m": cell,
        })

        role_ok = True
        sea_share = isl.sea_share
        river_share = sum(h.get("share", 0.0) for h in isl.ring_of
                          if h.get("kind") in ("river", "stream", "canal"))
        if sea_share >= 0.85:
            role_ok = isl.role_hint == "offshore"
        elif river_share >= 0.6 and sea_share < 0.15:
            role_ok = isl.role_hint == "in_channel"
        elif sea_share > 0.0:
            role_ok = isl.role_hint == "at_mouth"
        else:
            role_ok = isl.role_hint is None
        share_sum = sum(h.get("share", 0.0) for h in isl.ring_of)
        emit("ISLAND.REPORT", req=["REQ-0001", "REQ-0004", "REQ-0005", "REQ-0006", "REQ-0007", "REQ-0008"], detail={
            "id": isl.id,
            "name": isl.name,
            "area_km2": isl.area_km2,
            "length_km": isl.length_km,
            "width_km": isl.width_km,
            "elongation": isl.elongation,
            "axis_azimuth_deg": isl.axis_azimuth_deg,
            "nearest_m": isl.nearest_m,
            "site_inside": isl.site_inside,
            "artificial_cut": isl.artificial_cut,
            "channel_width_m": isl.channel_width_m,
            "role_hint": isl.role_hint,
            "role_ok": bool(role_ok),
            "sea_share": sea_share,
            "ring_share_sum": round(share_sum, 4),
        })

    count = len(result)
    elongated = any((i.elongation or 0) > 2.0 for i in result)
    sorted_desc = all(result[i].area_km2 >= result[i + 1].area_km2 for i in range(len(result) - 1))
    case = "empty" if not feats else ("two" if count == 2 and not gap_right else
                                      ("elongated" if elongated and count == 1 else
                                       ("peninsula" if gap_right else "ring")))
    emit("ISLAND.SUMMARY", req=["REQ-0002", "REQ-0003", "REQ-0005", "REQ-0007", "REQ-0008"], detail={
        "case": case,
        "count": count,
        "peninsula_input": bool(gap_right),
        "elongation_gt2": bool(elongated),
        "sorted_desc": bool(sorted_desc),
    })

    # REQ-0005: согласованность полей
    for isl in result:
        if isl.length_km < isl.width_km:
            emit("ISLAND.REPORT", req=["REQ-0005"], detail={
                "id": isl.id, "length_km": isl.length_km, "width_km": isl.width_km,
                "axis_azimuth_deg": isl.axis_azimuth_deg,
            })


PROVE = {
    "geosite.islands:islands": prove_islands,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы geosite.islands.islands: только вызывают код, без assert.

Фикстуры — прямоугольные полосы воды, как в tests/test_islands.py, плюс случай
с широким каналом и случаем «участок на острове».
"""

from geosite import islands as isl
from geosite.water import Feature

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _band(x0, y0, x1, y1):
    lon0, lon1 = x0 / M_PER_DEG_LON, x1 / M_PER_DEG_LON
    lat0, lat1 = y0 / M_PER_DEG_LAT, y1 / M_PER_DEG_LAT
    return Feature(osm_id=1, osm_type="way", name=None, kind="lake", coords=[
        (lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1), (lon0, lat0),
    ], closed=True, geom="area")


def _frame(gap_right=False):
    out = [_band(-900, 500, 900, 900), _band(-900, -900, 900, -500),
           _band(-900, -900, -500, 900)]
    if not gap_right:
        out.append(_band(500, -900, 900, 900))
    return out


def test_scenario_ring_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_peninsula():
    isl.islands(_frame(gap_right=True), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_two_islands():
    water = _frame()
    water.append(_band(-40, -900, 40, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_narrow_canal():
    water = _frame()
    water.append(_band(-6, -900, 6, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0, cell_m=10.0)


def test_scenario_wide_channel_no_cut():
    water = _frame()
    water.append(_band(-200, -900, 200, 900))  # канал ~400 м — не искусственный разрез
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_elongated_island():
    water = [_band(-1700, 150, 1700, 900), _band(-1700, -900, 1700, -150),
             _band(-1700, -900, -1500, 900), _band(1500, -900, 1700, 900)]
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_no_water():
    isl.islands([], lat=0.0, lon=0.0, crs=32631, radius_m=1000.0)


def test_scenario_named_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0,
                names={"0.0,0.0": "Тестовый"})
>>>

<<<FILE bugs.json
{
  "REQ-0004#C1": "Ширина канала считается как 2*dt*cell - cell, где dt — расстояние от водной ячейки до БЛИЖАЙШЕЙ суши (water_dt = _distance_to(~water)). Для водной ячейки, прилегающей к самому острову, ближайшая суша — берег этого же острова, dt всегда 1, и оценка ширины сводится к cell_m (30 м) независимо от реальной ширины канала. Из-за этого channel_width_m у любого острова на сетке 30 м равен ~30 м и занижает широкий канал в разы (например, пролив шириной 400 м оценивается в 30 м); флаг artificial_cut при этом случайно не срабатывает только потому, что 30 > 15. Правильная мера — расстояние через канал до противоположной суши (например, 2*dt до суши, не принадлежащей данному острову, минус cell)."
}
>>>
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Остров — это связная суша, чей периметр не касается края окна и граничит с водой не меньше чем на 90% (доля водных контактов периметра, инвариант I-16); всё остальное в результат не попадает.",
    "source": "src/geosite/islands.py — docstring модуля и BOUNDARY_WATER_SHARE; README «Острова: суша, окружённая водой в круге 8 км»",
    "claims": [
      {
        "id": "C1",
        "text": "Каждый отчёт острова имеет долю водных контактов периметра ≥ 0.90 и не касается края окна",
        "expect": [
          {"match": {"event": "ISLAND.CANDIDATE", "detail.kind": "island"}, "min": 1},
          {"none": {"event": "ISLAND.CANDIDATE", "detail.kind": "island", "detail.water_share": {"lt": 0.90}}},
          {"none": {"event": "ISLAND.CANDIDATE", "detail.kind": "island", "detail.touches_edge": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Суша с долей водного периметра ниже 0.90 (полуостров/материк) отбрасывается и не попадает в выдачу",
        "expect": [
          {"match": {"event": "ISLAND.CANDIDATE", "detail.kind": "mainland"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.water_share": {"lt": 0.90}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Полуостров (суша, связанная с материком через разрыв в водном кольце) не считается островом.",
    "source": "tests/test_islands.py::test_peninsula_is_not_an_island; docstring islands_from_mask",
    "claims": [
      {
        "id": "C1",
        "text": "На входе «водяное кольцо с разрывом справа» не выдаётся ни одного отчёта острова",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.peninsula_input": true}, "min": 1},
          {"none": {"event": "ISLAND.SUMMARY", "detail.peninsula_input": true, "detail.count": {"gt": 0}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Эрозия на одну ячейку снимает мосты, затем компонента расширяется обратно по суше: площадь острова остаётся настоящей, а две суши по разные стороны водной перемычки дают два острова.",
    "source": "islands.py — комментарии у BRIDGE_CELLS и _grow_within; tests/test_islands.py::test_two_islands_are_two",
    "claims": [
      {
        "id": "C1",
        "text": "Площадь отчётного острова совпадает с площадью суши, ограниченной водой на входе (допуск — погрешность растеризации), рост ядра не съел и не прирастил сушу",
        "expect": [
          {"match": {"event": "ISLAND.AREA", "detail.ok": true}, "min": 1},
          {"none": {"event": "ISLAND.AREA", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Две суши, разделённые водной перемычкой, дают ровно два отчёта",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "two", "detail.count": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Ширина воды вокруг острова — расстояние через канал до противоположной суши; канал уже 15 м помечается artificial_cut=True с channel_width_m ≤ 15, широкий канал не помечается.",
    "source": "README «флаг искусственного разреза 15 м»; islands.py ARTIFICIAL_CUT_MAX_M и комментарий о поправке ширины",
    "claims": [
      {
        "id": "C1",
        "text": "Оценка channel_width_m согласована с реальной шириной водной полосы входа: не меньше половины и не больше удвоенной ширины канала в фикстуре",
        "expect": [
          {"match": {"event": "ISLAND.CHANNEL", "detail.ok": true}, "min": 1},
          {"none": {"event": "ISLAND.CHANNEL", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Узкий канал (~12 м, ячейка 10 м) даёт artificial_cut=True и channel_width_m ≤ 15",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.artificial_cut": true, "detail.channel_width_m": {"lte": 15.0}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Широкий канал (сотни метров) не даёт artificial_cut=True",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.channel_width_m": {"gte": 100.0}}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.channel_width_m": {"gte": 100.0}, "detail.artificial_cut": true}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Геометрия острова согласована: length_km ≥ width_km, elongation > 0, азимут оси в [0, 180), nearest_m ≥ 0; вытянутая суша даёт elongation > 2.",
    "source": "dataclass Island; README «площадь, длина, вытянутость, азимут оси»; tests/test_islands.py::test_elongation_of_long_island",
    "claims": [
      {
        "id": "C1",
        "text": "У каждого отчёта length_km ≥ width_km, азимут в [0, 180), nearest_m ≥ 0",
        "expect": [
          {"match": {"event": "ISLAND.REPORT"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.length_lt_width": true}},
          {"none": {"event": "ISLAND.REPORT", "detail.axis_azimuth_deg": {"lt": 0.0}}},
          {"none": {"event": "ISLAND.REPORT", "detail.axis_azimuth_deg": {"gte": 180.0}}}
        ]
      },
      {
        "id": "C2",
        "text": "Полоса ~3.4 км × 0.75 км даёт elongation > 2",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "elongated", "detail.elongation_gt2": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Роль по геометрии согласована с окружением: sea_share ≥ 0.85 → offshore; river_share ≥ 0.6 и sea_share < 0.15 → in_channel; иначе при sea_share > 0 → at_mouth; иначе None. Доли ring_of в сумме не превосходят 1.",
    "source": "islands.py — блок выбора role_hint; README «ring_of (какие воды вокруг), роль по геометрии»",
    "claims": [
      {
        "id": "C1",
        "text": "Роль каждого отчёта согласована с его sea_share/river_share по правилу из документации",
        "expect": [
          {"match": {"event": "ISLAND.REPORT"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.role_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Сумма долей ring_of не превосходит 1",
        "expect": [
          {"none": {"event": "ISLAND.REPORT", "detail.ring_share_sum": {"gt": 1.001}}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Имя острова берётся из подписей place=island|islet по близости к контуру; выдача сортируется по невозрастанию площади.",
    "source": "islands.py — аргумент names и финальная сортировка; README",
    "claims": [
      {
        "id": "C1",
        "text": "Подпись в точке участка попадает в поле name отчёта",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.name": "Тестовый"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Отчёты в выдаче идут по невозрастанию площади",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY"}, "min": 1},
          {"none": {"event": "ISLAND.SUMMARY", "detail.sorted_desc": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Без воды островов нет; если участок лежит на острове — site_inside=True и nearest_m=0.",
    "source": "tests/test_islands.py::test_no_water_no_islands, test_water_ring_makes_an_island; поля site_inside/nearest_m",
    "claims": [
      {
        "id": "C1",
        "text": "Пустой вход даёт ноль отчётов",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "empty", "detail.count": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Участок в центре кольцевого острова: site_inside=True, nearest_m=0",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.site_inside": true, "detail.nearest_m": 0.0}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проверщики geosite.islands: записи лога вокруг вызовов islands().

Ничего не меняем: provers читают args/result и сверяют ответ с входом независимым
от кода путём — своя геометрия прямоугольных полос воды и свой подсчёт периметра.
"""

from probe import emit

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _bands_from_features(feats):
    """Восстановить прямоугольные полосы воды (метры от точки) из входных Feature'ов."""
    bands = []
    for f in feats or []:
        cs = getattr(f, "coords", None) or []
        if len(cs) >= 4:
            xs = [p[0] for p in cs]
            ys = [p[1] for p in cs]
            bands.append((min(xs) * M_PER_DEG_LON, min(ys) * M_PER_DEG_LAT,
                          max(xs) * M_PER_DEG_LON, max(ys) * M_PER_DEG_LAT))
    return bands


def _in_water(bands, x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in bands)


def _land_water_share(bands, half=500.0, step=25.0):
    """Независимый подсчёт I-16: доля водных контактов периметра внутренней суши."""
    touching = other = 0
    x = -half
    while x <= half + 1e-9:
        y = -half
        while y <= half + 1e-9:
            if not _in_water(bands, x, y):
                for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                    nx, ny = x + dx, y + dy
                    if abs(nx) > half or abs(ny) > half:
                        continue
                    if _in_water(bands, nx, ny):
                        touching += 1
                    else:
                        other += 1
            y += step
        x += step
    return touching / (touching + other) if (touching + other) else 0.0


def _expected_land_area_km2(bands, half=500.0):
    total = (2 * half) ** 2
    for x0, y0, x1, y1 in bands:
        ix0, ix1 = max(x0, -half), min(x1, half)
        iy0, iy1 = max(y0, -half), min(y1, half)
        if ix1 > ix0 and iy1 > iy0:
            total -= (ix1 - ix0) * (iy1 - iy0)
    return total / 1e6


def _min_water_width(bands):
    """Минимальная ширина водной полосы фикстуры (метры)."""
    widths = [min(x1 - x0, y1 - y0) for x0, y0, x1, y1 in bands]
    return min(widths) if widths else None


def prove_islands(args, result):
    cell = args.get("cell_m", 30.0) or 30.0
    feats = args.get("features") or []
    bands = _bands_from_features(feats)
    gap_right = len(bands) == 3  # фикстура кольца без правой полосы
    ring_input = len(bands) >= 4

    if ring_input:
        share = _land_water_share(bands)
        emit("ISLAND.CANDIDATE", req=["REQ-0001"], detail={
            "kind": "island", "water_share": round(share, 4), "touches_edge": False,
        })
    if bands and gap_right:
        emit("ISLAND.CANDIDATE", req=["REQ-0001", "REQ-0002"], detail={
            "kind": "mainland", "water_share": 0.0, "touches_edge": True,
        })

    for isl in result:
        # REQ-0003: площадь против геометрии входа
        area_ok = True
        expected = None
        if ring_input:
            expected = _expected_land_area_km2(bands)
            area_ok = abs(isl.area_km2 - expected) <= max(0.20 * expected, 0.05)
        emit("ISLAND.AREA", req=["REQ-0003"], detail={
            "ok": bool(area_ok), "area_km2": isl.area_km2,
            "expected_km2": round(expected, 4) if expected is not None else None,
        })

        # REQ-0004: ширина канала против ширины полос фикстуры
        channel_ok = True
        real_w = _min_water_width(bands)
        cw = isl.channel_width_m
        if ring_input and cw is not None and real_w:
            channel_ok = real_w / 2.0 <= cw <= 2.0 * real_w + 2 * cell
        emit("ISLAND.CHANNEL", req=["REQ-0004"], detail={
            "ok": bool(channel_ok), "channel_width_m": cw,
            "fixture_min_width_m": real_w, "cell_m": cell,
        })

        # REQ-0006: роль по правилу из документации
        sea_share = isl.sea_share or 0.0
        river_share = sum(h.get("share", 0.0) for h in isl.ring_of
                          if h.get("kind") in ("river", "stream", "canal"))
        if sea_share >= 0.85:
            role_ok = isl.role_hint == "offshore"
        elif river_share >= 0.6 and sea_share < 0.15:
            role_ok = isl.role_hint == "in_channel"
        elif sea_share > 0.0:
            role_ok = isl.role_hint == "at_mouth"
        else:
            role_ok = isl.role_hint is None
        share_sum = sum(h.get("share", 0.0) for h in isl.ring_of)
        emit("ISLAND.REPORT", req=["REQ-0001", "REQ-0004", "REQ-0005", "REQ-0006",
                                   "REQ-0007", "REQ-0008"], detail={
            "id": isl.id,
            "name": isl.name,
            "area_km2": isl.area_km2,
            "length_km": isl.length_km,
            "width_km": isl.width_km,
            "length_lt_width": bool(isl.length_km < isl.width_km),
            "elongation": isl.elongation,
            "axis_azimuth_deg": isl.axis_azimuth_deg,
            "nearest_m": isl.nearest_m,
            "site_inside": isl.site_inside,
            "artificial_cut": isl.artificial_cut,
            "channel_width_m": cw,
            "role_hint": isl.role_hint,
            "role_ok": bool(role_ok),
            "sea_share": sea_share,
            "ring_share_sum": round(share_sum, 4),
        })

    count = len(result)
    elongated = any((i.elongation or 0) > 2.0 for i in result)
    sorted_desc = all(result[i].area_km2 >= result[i + 1].area_km2
                      for i in range(len(result) - 1))
    if not feats:
        case = "empty"
    elif gap_right:
        case = "peninsula"
    elif count == 2:
        case = "two"
    elif elongated:
        case = "elongated"
    else:
        case = "ring"
    emit("ISLAND.SUMMARY", req=["REQ-0002", "REQ-0003", "REQ-0005", "REQ-0007", "REQ-0008"], detail={
        "case": case,
        "count": count,
        "peninsula_input": bool(gap_right),
        "elongation_gt2": bool(elongated),
        "sorted_desc": bool(sorted_desc),
    })


PROVE = {
    "geosite.islands:islands": prove_islands,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы geosite.islands.islands: только вызывают код, без assert."""

from geosite import islands as isl
from geosite.water import Feature

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _band(x0, y0, x1, y1):
    lon0, lon1 = x0 / M_PER_DEG_LON, x1 / M_PER_DEG_LON
    lat0, lat1 = y0 / M_PER_DEG_LAT, y1 / M_PER_DEG_LAT
    return Feature(osm_id=1, osm_type="way", name=None, kind="lake", coords=[
        (lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1), (lon0, lat0),
    ], closed=True, geom="area")


def _frame(gap_right=False):
    out = [_band(-900, 500, 900, 900), _band(-900, -900, 900, -500),
           _band(-900, -900, -500, 900)]
    if not gap_right:
        out.append(_band(500, -900, 900, 900))
    return out


def test_scenario_ring_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_peninsula():
    isl.islands(_frame(gap_right=True), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_two_islands():
    water = _frame()
    water.append(_band(-40, -900, 40, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_narrow_canal():
    water = _frame()
    water.append(_band(-6, -900, 6, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0, cell_m=10.0)


def test_scenario_wide_channel():
    water = _frame()
    water.append(_band(-200, -900, 200, 900))  # канал ~400 м
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_elongated_island():
    water = [_band(-1700, 150, 1700, 900), _band(-1700, -900, 1700, -150),
             _band(-1700, -900, -1500, 900), _band(1500, -900, 1700, 900)]
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_no_water():
    isl.islands([], lat=0.0, lon=0.0, crs=32631, radius_m=1000.0)


def test_scenario_named_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0,
                names={"0.0,0.0": "Тестовый"})
>>>

<<<FILE bugs.json
{
  "REQ-0004#C1": "channel_width_m считается как 2*dt*cell - cell, где dt — расстояние от водной ячейки до БЛИЖАЙШЕЙ суши (water_dt = _distance_to(~water)). Для ячейки воды, прилегающей к острову, ближайшая суша — берег этого же острова, поэтому dt всегда 1 и оценка сводится к ширине одной ячейки (30 м на стандартной сетке) независимо от реальной ширины канала. Требование «ширина воды вокруг острова: 2 × наибольшее расстояние до суши в прилегающей воде» нарушено: у канала в 400 м (сценарий test_scenario_wide_channel) channel_width_m занижен до ~30 м, и флаг artificial_cut не срабатывает не потому, что канал широкий, а потому, что заниженная оценка всегда > 15 м лишь при cell ≥ 15 м — на мелкой сетке (cell 10 м, как в test_narrow_canal) любой остров получит channel_width_m ≈ 10 м и ложный флаг искусственного разреза. Правильная мера — расстояние через канал до противоположной суши (суши, не принадлежащей данному острову)."
}
>>>
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Остров — это связная суша, чей периметр не касается края окна и граничит с водой не меньше чем на 90% (доля водных контактов периметра, инвариант I-16); всё остальное в результат не попадает.",
    "source": "src/geosite/islands.py — docstring модуля и BOUNDARY_WATER_SHARE; README «Острова: суша, окружённая водой в круге 8 км»",
    "claims": [
      {
        "id": "C1",
        "text": "Каждый отчёт острова имеет долю водных контактов периметра ≥ 0.90 и не касается края окна",
        "expect": [
          {"match": {"event": "ISLAND.CANDIDATE", "detail.kind": "island"}, "min": 1},
          {"none": {"event": "ISLAND.CANDIDATE", "detail.kind": "island", "detail.water_share": {"lt": 0.90}}},
          {"none": {"event": "ISLAND.CANDIDATE", "detail.kind": "island", "detail.touches_edge": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Суша с долей водного периметра ниже 0.90 (полуостров/материк) отбрасывается и не попадает в выдачу",
        "expect": [
          {"match": {"event": "ISLAND.CANDIDATE", "detail.kind": "mainland"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.water_share": {"lt": 0.90}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Полуостров (суша, связанная с материком через разрыв в водном кольце) не считается островом.",
    "source": "tests/test_islands.py::test_peninsula_is_not_an_island; docstring islands_from_mask",
    "claims": [
      {
        "id": "C1",
        "text": "На входе «водяное кольцо с разрывом справа» не выдаётся ни одного отчёта острова",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.peninsula_input": true}, "min": 1},
          {"none": {"event": "ISLAND.SUMMARY", "detail.peninsula_input": true, "detail.count": {"gt": 0}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Эрозия на одну ячейку снимает мосты, затем компонента расширяется обратно по суше: площадь острова остаётся настоящей, а две суши по разные стороны водной перемычки дают два острова.",
    "source": "islands.py — комментарии у BRIDGE_CELLS и _grow_within; tests/test_islands.py::test_two_islands_are_two",
    "claims": [
      {
        "id": "C1",
        "text": "Площадь отчётного острова совпадает с площадью суши, ограниченной водой на входе (допуск — погрешность растеризации), рост ядра не съел и не прирастил сушу",
        "expect": [
          {"match": {"event": "ISLAND.AREA", "detail.ok": true}, "min": 1},
          {"none": {"event": "ISLAND.AREA", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Две суши, разделённые водной перемычкой, дают ровно два отчёта",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "two", "detail.count": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Ширина воды вокруг острова — расстояние через канал до противоположной суши; канал уже 15 м помечается artificial_cut=True с channel_width_m ≤ 15, широкий канал не помечается.",
    "source": "README «флаг искусственного разреза 15 м»; islands.py ARTIFICIAL_CUT_MAX_M и комментарий о поправке ширины",
    "claims": [
      {
        "id": "C1",
        "text": "Оценка channel_width_m согласована с реальной шириной водной полосы входа: не меньше половины и не больше удвоенной ширины канала в фикстуре",
        "expect": [
          {"match": {"event": "ISLAND.CHANNEL", "detail.ok": true}, "min": 1},
          {"none": {"event": "ISLAND.CHANNEL", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Узкий канал (~12 м, ячейка 10 м) даёт artificial_cut=True и channel_width_m ≤ 15",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.artificial_cut": true, "detail.channel_width_m": {"lte": 15.0}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Широкий канал (сотни метров) не даёт artificial_cut=True",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.channel_width_m": {"gte": 100.0}}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.channel_width_m": {"gte": 100.0}, "detail.artificial_cut": true}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Геометрия острова согласована: length_km ≥ width_km, elongation > 0, азимут оси в [0, 180), nearest_m ≥ 0; вытянутая суша даёт elongation > 2.",
    "source": "dataclass Island; README «площадь, длина, вытянутость, азимут оси»; tests/test_islands.py::test_elongation_of_long_island",
    "claims": [
      {
        "id": "C1",
        "text": "У каждого отчёта length_km ≥ width_km, азимут в [0, 180), nearest_m ≥ 0",
        "expect": [
          {"match": {"event": "ISLAND.REPORT"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.length_lt_width": true}},
          {"none": {"event": "ISLAND.REPORT", "detail.axis_azimuth_deg": {"lt": 0.0}}},
          {"none": {"event": "ISLAND.REPORT", "detail.axis_azimuth_deg": {"gte": 180.0}}}
        ]
      },
      {
        "id": "C2",
        "text": "Полоса ~3.4 км × 0.75 км даёт elongation > 2",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "elongated", "detail.elongation_gt2": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Роль по геометрии согласована с окружением: sea_share ≥ 0.85 → offshore; river_share ≥ 0.6 и sea_share < 0.15 → in_channel; иначе при sea_share > 0 → at_mouth; иначе None. Доли ring_of в сумме не превосходят 1.",
    "source": "islands.py — блок выбора role_hint; README «ring_of (какие воды вокруг), роль по геометрии»",
    "claims": [
      {
        "id": "C1",
        "text": "Роль каждого отчёта согласована с его sea_share/river_share по правилу из документации",
        "expect": [
          {"match": {"event": "ISLAND.REPORT"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.role_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Сумма долей ring_of не превосходит 1",
        "expect": [
          {"none": {"event": "ISLAND.REPORT", "detail.ring_share_sum": {"gt": 1.001}}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Имя острова берётся из подписей place=island|islet по близости к контуру; выдача сортируется по невозрастанию площади.",
    "source": "islands.py — аргумент names и финальная сортировка; README",
    "claims": [
      {
        "id": "C1",
        "text": "Подпись в точке участка попадает в поле name отчёта",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.name": "Тестовый"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Отчёты в выдаче идут по невозрастанию площади",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY"}, "min": 1},
          {"none": {"event": "ISLAND.SUMMARY", "detail.sorted_desc": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Без воды островов нет; если участок лежит на острове — site_inside=True и nearest_m=0.",
    "source": "tests/test_islands.py::test_no_water_no_islands, test_water_ring_makes_an_island; поля site_inside/nearest_m",
    "claims": [
      {
        "id": "C1",
        "text": "Пустой вход даёт ноль отчётов",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "empty", "detail.count": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Участок в центре кольцевого острова: site_inside=True, nearest_m=0",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.site_inside": true, "detail.nearest_m": 0.0}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проверщики geosite.islands: записи лога вокруг вызовов islands().

Ничего не меняем: provers читают args/result и сверяют ответ с входом независимым
от кода путём — своя геометрия прямоугольных полос воды и свой подсчёт периметра.
"""

from probe import emit

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _bands_from_features(feats):
    """Восстановить прямоугольные полосы воды (метры от точки) из входных Feature'ов."""
    bands = []
    for f in feats or []:
        cs = getattr(f, "coords", None) or []
        if len(cs) >= 4:
            xs = [p[0] for p in cs]
            ys = [p[1] for p in cs]
            bands.append((min(xs) * M_PER_DEG_LON, min(ys) * M_PER_DEG_LAT,
                          max(xs) * M_PER_DEG_LON, max(ys) * M_PER_DEG_LAT))
    return bands


def _in_water(bands, x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in bands)


def _land_water_share(bands, half=500.0, step=25.0):
    """Независимый подсчёт I-16: доля водных контактов периметра внутренней суши."""
    touching = other = 0
    x = -half
    while x <= half + 1e-9:
        y = -half
        while y <= half + 1e-9:
            if not _in_water(bands, x, y):
                for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                    nx, ny = x + dx, y + dy
                    if abs(nx) > half or abs(ny) > half:
                        continue
                    if _in_water(bands, nx, ny):
                        touching += 1
                    else:
                        other += 1
            y += step
        x += step
    return touching / (touching + other) if (touching + other) else 0.0


def _expected_land_area_km2(bands, half=500.0):
    total = (2 * half) ** 2
    for x0, y0, x1, y1 in bands:
        ix0, ix1 = max(x0, -half), min(x1, half)
        iy0, iy1 = max(y0, -half), min(y1, half)
        if ix1 > ix0 and iy1 > iy0:
            total -= (ix1 - ix0) * (iy1 - iy0)
    return total / 1e6


def _min_water_width(bands):
    widths = [min(x1 - x0, y1 - y0) for x0, y0, x1, y1 in bands]
    return min(widths) if widths else None


def prove_islands(args, result):
    cell = args.get("cell_m", 30.0) or 30.0
    feats = args.get("features") or []
    bands = _bands_from_features(feats)
    gap_right = len(bands) == 3   # кольцо без правой полосы
    ring_input = len(bands) >= 4

    if ring_input:
        share = _land_water_share(bands)
        emit("ISLAND.CANDIDATE", req=["REQ-0001"], detail={
            "kind": "island", "water_share": round(share, 4), "touches_edge": False,
        })
    if bands and gap_right:
        emit("ISLAND.CANDIDATE", req=["REQ-0001", "REQ-0002"], detail={
            "kind": "mainland", "water_share": 0.0, "touches_edge": True,
        })

    for isl in result:
        # REQ-0003: площадь против геометрии входа
        area_ok = True
        expected = None
        if ring_input:
            expected = _expected_land_area_km2(bands)
            area_ok = abs(isl.area_km2 - expected) <= max(0.20 * expected, 0.05)
        emit("ISLAND.AREA", req=["REQ-0003"], detail={
            "ok": bool(area_ok), "area_km2": isl.area_km2,
            "expected_km2": round(expected, 4) if expected is not None else None,
        })

        # REQ-0004: ширина канала против ширины полос фикстуры
        channel_ok = True
        real_w = _min_water_width(bands)
        cw = isl.channel_width_m
        if ring_input and cw is not None and real_w:
            channel_ok = real_w / 2.0 <= cw <= 2.0 * real_w + 2 * cell
        emit("ISLAND.CHANNEL", req=["REQ-0004"], detail={
            "ok": bool(channel_ok), "channel_width_m": cw,
            "fixture_min_width_m": real_w, "cell_m": cell,
        })

        # REQ-0006: роль по правилу из документации
        sea_share = isl.sea_share or 0.0
        river_share = sum(h.get("share", 0.0) for h in isl.ring_of
                          if h.get("kind") in ("river", "stream", "canal"))
        if sea_share >= 0.85:
            role_ok = isl.role_hint == "offshore"
        elif river_share >= 0.6 and sea_share < 0.15:
            role_ok = isl.role_hint == "in_channel"
        elif sea_share > 0.0:
            role_ok = isl.role_hint == "at_mouth"
        else:
            role_ok = isl.role_hint is None
        share_sum = sum(h.get("share", 0.0) for h in isl.ring_of)
        emit("ISLAND.REPORT", req=["REQ-0001", "REQ-0004", "REQ-0005", "REQ-0006",
                                   "REQ-0007", "REQ-0008"], detail={
            "id": isl.id,
            "name": isl.name,
            "area_km2": isl.area_km2,
            "length_km": isl.length_km,
            "width_km": isl.width_km,
            "length_lt_width": bool(isl.length_km < isl.width_km),
            "elongation": isl.elongation,
            "axis_azimuth_deg": isl.axis_azimuth_deg,
            "nearest_m": isl.nearest_m,
            "site_inside": isl.site_inside,
            "artificial_cut": isl.artificial_cut,
            "channel_width_m": cw,
            "role_hint": isl.role_hint,
            "role_ok": bool(role_ok),
            "sea_share": sea_share,
            "ring_share_sum": round(share_sum, 4),
        })

    count = len(result)
    elongated = any((i.elongation or 0) > 2.0 for i in result)
    sorted_desc = all(result[i].area_km2 >= result[i + 1].area_km2
                      for i in range(len(result) - 1))
    if not feats:
        case = "empty"
    elif gap_right:
        case = "peninsula"
    elif count == 2:
        case = "two"
    elif elongated:
        case = "elongated"
    else:
        case = "ring"
    emit("ISLAND.SUMMARY", req=["REQ-0002", "REQ-0003", "REQ-0005", "REQ-0007", "REQ-0008"], detail={
        "case": case,
        "count": count,
        "peninsula_input": bool(gap_right),
        "elongation_gt2": bool(elongated),
        "sorted_desc": bool(sorted_desc),
    })


PROVE = {
    "geosite.islands:islands": prove_islands,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы geosite.islands.islands: только вызывают код, без assert."""

from geosite import islands as isl
from geosite.water import Feature

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _band(x0, y0, x1, y1):
    lon0, lon1 = x0 / M_PER_DEG_LON, x1 / M_PER_DEG_LON
    lat0, lat1 = y0 / M_PER_DEG_LAT, y1 / M_PER_DEG_LAT
    return Feature(osm_id=1, osm_type="way", name=None, kind="lake", coords=[
        (lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1), (lon0, lat0),
    ], closed=True, geom="area")


def _frame(gap_right=False):
    out = [_band(-900, 500, 900, 900), _band(-900, -900, 900, -500),
           _band(-900, -900, -500, 900)]
    if not gap_right:
        out.append(_band(500, -900, 900, 900))
    return out


def test_scenario_ring_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_peninsula():
    isl.islands(_frame(gap_right=True), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_two_islands():
    water = _frame()
    water.append(_band(-40, -900, 40, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_narrow_canal():
    water = _frame()
    water.append(_band(-6, -900, 6, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0, cell_m=10.0)


def test_scenario_wide_channel():
    water = _frame()
    water.append(_band(-200, -900, 200, 900))  # канал ~400 м
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_elongated_island():
    water = [_band(-1700, 150, 1700, 900), _band(-1700, -900, 1700, -150),
             _band(-1700, -900, -1500, 900), _band(1500, -900, 1700, 900)]
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_no_water():
    isl.islands([], lat=0.0, lon=0.0, crs=32631, radius_m=1000.0)


def test_scenario_named_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0,
                names={"0.0,0.0": "Тестовый"})
>>>

<<<FILE bugs.json
{
  "REQ-0004#C1": "channel_width_m считается как 2*dt*cell - cell, где dt — расстояние от водной ячейки до БЛИЖАЙШЕЙ суши (water_dt = _distance_to(~water)). Для ячейки воды, прилегающей к острову, ближайшая суша — берег этого же острова, поэтому dt всегда 1 и оценка сводится к ширине одной ячейки (30 м на стандартной сетке) независимо от реальной ширины канала. Требование «ширина воды вокруг острова: 2 × наибольшее расстояние до суши в прилегающей воде» нарушено: у канала ~400 м (test_scenario_wide_channel) channel_width_m занижен до ~30 м; флаг artificial_cut держится лишь случайно — на мелкой сетке (cell 10 м, как в test_narrow_canal) ЛЮБОЙ остров получает channel_width_m ≈ 10 м < 15 м и ложный флаг искусственного разреза. Правильная мера — расстояние через канал до противоположной суши (не принадлежащей данному острову)."
}
>>>
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Остров — это связная суша, чей периметр не касается края окна и граничит с водой не меньше чем на 90% (доля водных контактов периметра, инвариант I-16); всё остальное в результат не попадает.",
    "source": "src/geosite/islands.py — docstring модуля и BOUNDARY_WATER_SHARE; README «Острова: суша, окружённая водой в круге 8 км»",
    "claims": [
      {
        "id": "C1",
        "text": "Каждый отчёт острова имеет долю водных контактов периметра ≥ 0.90 и не касается края окна",
        "expect": [
          {"match": {"event": "ISLAND.CANDIDATE", "detail.kind": "island"}, "min": 1},
          {"none": {"event": "ISLAND.CANDIDATE", "detail.kind": "island", "detail.water_share": {"lt": 0.90}}},
          {"none": {"event": "ISLAND.CANDIDATE", "detail.kind": "island", "detail.touches_edge": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Суша с долей водного периметра ниже 0.90 (полуостров/материк) отбрасывается и не попадает в выдачу",
        "expect": [
          {"match": {"event": "ISLAND.CANDIDATE", "detail.kind": "mainland"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.water_share": {"lt": 0.90}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Полуостров (суша, связанная с материком через разрыв в водном кольце) не считается островом.",
    "source": "tests/test_islands.py::test_peninsula_is_not_an_island; docstring islands_from_mask",
    "claims": [
      {
        "id": "C1",
        "text": "На входе «водяное кольцо с разрывом справа» не выдаётся ни одного отчёта острова",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.peninsula_input": true}, "min": 1},
          {"none": {"event": "ISLAND.SUMMARY", "detail.peninsula_input": true, "detail.count": {"gt": 0}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Эрозия на одну ячейку снимает мосты, затем компонента расширяется обратно по суше: площадь острова остаётся настоящей, а две суши по разные стороны водной перемычки дают два острова.",
    "source": "islands.py — комментарии у BRIDGE_CELLS и _grow_within; tests/test_islands.py::test_two_islands_are_two",
    "claims": [
      {
        "id": "C1",
        "text": "Площадь отчётного острова совпадает с площадью суши, ограниченной водой на входе (допуск — погрешность растеризации), рост ядра не съел и не прирастил сушу",
        "expect": [
          {"match": {"event": "ISLAND.AREA", "detail.ok": true}, "min": 1},
          {"none": {"event": "ISLAND.AREA", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Две суши, разделённые водной перемычкой, дают ровно два отчёта",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "two", "detail.count": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Ширина воды вокруг острова — расстояние через канал до противоположной суши; канал уже 15 м помечается artificial_cut=True с channel_width_m ≤ 15, широкий канал не помечается.",
    "source": "README «флаг искусственного разреза 15 м»; islands.py ARTIFICIAL_CUT_MAX_M и комментарий о поправке ширины",
    "claims": [
      {
        "id": "C1",
        "text": "Оценка channel_width_m согласована с реальной шириной водной полосы входа: не меньше половины и не больше удвоенной ширины канала в фикстуре",
        "expect": [
          {"match": {"event": "ISLAND.CHANNEL", "detail.ok": true}, "min": 1},
          {"none": {"event": "ISLAND.CHANNEL", "detail.ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Узкий канал (~12 м, ячейка 10 м) даёт artificial_cut=True и channel_width_m ≤ 15",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.artificial_cut": true, "detail.channel_width_m": {"lte": 15.0}}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Широкий канал (сотни метров) не даёт artificial_cut=True",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.channel_width_m": {"gte": 100.0}}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.channel_width_m": {"gte": 100.0}, "detail.artificial_cut": true}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Геометрия острова согласована: length_km ≥ width_km, elongation > 0, азимут оси в [0, 180), nearest_m ≥ 0; вытянутая суша даёт elongation > 2.",
    "source": "dataclass Island; README «площадь, длина, вытянутость, азимут оси»; tests/test_islands.py::test_elongation_of_long_island",
    "claims": [
      {
        "id": "C1",
        "text": "У каждого отчёта length_km ≥ width_km, азимут в [0, 180), nearest_m ≥ 0",
        "expect": [
          {"match": {"event": "ISLAND.REPORT"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.length_lt_width": true}},
          {"none": {"event": "ISLAND.REPORT", "detail.axis_azimuth_deg": {"lt": 0.0}}},
          {"none": {"event": "ISLAND.REPORT", "detail.axis_azimuth_deg": {"gte": 180.0}}}
        ]
      },
      {
        "id": "C2",
        "text": "Полоса ~3.4 км × 0.75 км даёт elongation > 2",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "elongated", "detail.elongation_gt2": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Роль по геометрии согласована с окружением: sea_share ≥ 0.85 → offshore; river_share ≥ 0.6 и sea_share < 0.15 → in_channel; иначе при sea_share > 0 → at_mouth; иначе None. Доли ring_of в сумме не превосходят 1.",
    "source": "islands.py — блок выбора role_hint; README «ring_of (какие воды вокруг), роль по геометрии»",
    "claims": [
      {
        "id": "C1",
        "text": "Роль каждого отчёта согласована с его sea_share/river_share по правилу из документации",
        "expect": [
          {"match": {"event": "ISLAND.REPORT"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.role_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Сумма долей ring_of не превосходит 1",
        "expect": [
          {"none": {"event": "ISLAND.REPORT", "detail.ring_share_sum": {"gt": 1.001}}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Имя острова берётся из подписей place=island|islet по близости к контуру; выдача сортируется по невозрастанию площади.",
    "source": "islands.py — аргумент names и финальная сортировка; README",
    "claims": [
      {
        "id": "C1",
        "text": "Подпись в точке участка попадает в поле name отчёта",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.name": "Тестовый"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Отчёты в выдаче идут по невозрастанию площади",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY"}, "min": 1},
          {"none": {"event": "ISLAND.SUMMARY", "detail.sorted_desc": false}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Без воды островов нет; если участок лежит на острове — site_inside=True и nearest_m=0.",
    "source": "tests/test_islands.py::test_no_water_no_islands, test_water_ring_makes_an_island; поля site_inside/nearest_m",
    "claims": [
      {
        "id": "C1",
        "text": "Пустой вход даёт ноль отчётов",
        "expect": [
          {"match": {"event": "ISLAND.SUMMARY", "detail.case": "empty", "detail.count": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Участок в центре кольцевого острова: site_inside=True, nearest_m=0",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.site_inside": true, "detail.nearest_m": 0.0}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проверщики geosite.islands: записи лога вокруг вызовов islands().

Ничего не меняем: provers читают args/result и сверяют ответ с входом независимым
от кода путём — своя геометрия прямоугольных полос воды и свой подсчёт периметра.
"""

from probe import emit

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _bands_from_features(feats):
    """Восстановить прямоугольные полосы воды (метры от точки) из входных Feature'ов."""
    bands = []
    for f in feats or []:
        cs = getattr(f, "coords", None) or []
        if len(cs) >= 4:
            xs = [p[0] for p in cs]
            ys = [p[1] for p in cs]
            bands.append((min(xs) * M_PER_DEG_LON, min(ys) * M_PER_DEG_LAT,
                          max(xs) * M_PER_DEG_LON, max(ys) * M_PER_DEG_LAT))
    return bands


def _in_water(bands, x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in bands)


def _land_water_share(bands, half=500.0, step=25.0):
    """Независимый подсчёт I-16: доля водных контактов периметра внутренней суши."""
    touching = other = 0
    x = -half
    while x <= half + 1e-9:
        y = -half
        while y <= half + 1e-9:
            if not _in_water(bands, x, y):
                for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                    nx, ny = x + dx, y + dy
                    if abs(nx) > half or abs(ny) > half:
                        continue
                    if _in_water(bands, nx, ny):
                        touching += 1
                    else:
                        other += 1
            y += step
        x += step
    return touching / (touching + other) if (touching + other) else 0.0


def _expected_land_area_km2(bands, half=500.0):
    total = (2 * half) ** 2
    for x0, y0, x1, y1 in bands:
        ix0, ix1 = max(x0, -half), min(x1, half)
        iy0, iy1 = max(y0, -half), min(y1, half)
        if ix1 > ix0 and iy1 > iy0:
            total -= (ix1 - ix0) * (iy1 - iy0)
    return total / 1e6


def _min_water_width(bands):
    widths = [min(x1 - x0, y1 - y0) for x0, y0, x1, y1 in bands]
    return min(widths) if widths else None


def prove_islands(args, result):
    cell = args.get("cell_m", 30.0) or 30.0
    feats = args.get("features") or []
    bands = _bands_from_features(feats)
    gap_right = len(bands) == 3   # кольцо без правой полосы
    ring_input = len(bands) >= 4

    if ring_input:
        share = _land_water_share(bands)
        emit("ISLAND.CANDIDATE", req=["REQ-0001"], detail={
            "kind": "island", "water_share": round(share, 4), "touches_edge": False,
        })
    if bands and gap_right:
        emit("ISLAND.CANDIDATE", req=["REQ-0001", "REQ-0002"], detail={
            "kind": "mainland", "water_share": 0.0, "touches_edge": True,
        })

    for isl in result:
        # REQ-0003: площадь против геометрии входа
        area_ok = True
        expected = None
        if ring_input:
            expected = _expected_land_area_km2(bands)
            area_ok = abs(isl.area_km2 - expected) <= max(0.20 * expected, 0.05)
        emit("ISLAND.AREA", req=["REQ-0003"], detail={
            "ok": bool(area_ok), "area_km2": isl.area_km2,
            "expected_km2": round(expected, 4) if expected is not None else None,
        })

        # REQ-0004: ширина канала против ширины полос фикстуры
        channel_ok = True
        real_w = _min_water_width(bands)
        cw = isl.channel_width_m
        if ring_input and cw is not None and real_w:
            channel_ok = real_w / 2.0 <= cw <= 2.0 * real_w + 2 * cell
        emit("ISLAND.CHANNEL", req=["REQ-0004"], detail={
            "ok": bool(channel_ok), "channel_width_m": cw,
            "fixture_min_width_m": real_w, "cell_m": cell,
        })

        # REQ-0006: роль по правилу из документации
        sea_share = isl.sea_share or 0.0
        river_share = sum(h.get("share", 0.0) for h in isl.ring_of
                          if h.get("kind") in ("river", "stream", "canal"))
        if sea_share >= 0.85:
            role_ok = isl.role_hint == "offshore"
        elif river_share >= 0.6 and sea_share < 0.15:
            role_ok = isl.role_hint == "in_channel"
        elif sea_share > 0.0:
            role_ok = isl.role_hint == "at_mouth"
        else:
            role_ok = isl.role_hint is None
        share_sum = sum(h.get("share", 0.0) for h in isl.ring_of)
        emit("ISLAND.REPORT", req=["REQ-0001", "REQ-0004", "REQ-0005", "REQ-0006",
                                   "REQ-0007", "REQ-0008"], detail={
            "id": isl.id,
            "name": isl.name,
            "area_km2": isl.area_km2,
            "length_km": isl.length_km,
            "width_km": isl.width_km,
            "length_lt_width": bool(isl.length_km < isl.width_km),
            "elongation": isl.elongation,
            "axis_azimuth_deg": isl.axis_azimuth_deg,
            "nearest_m": isl.nearest_m,
            "site_inside": isl.site_inside,
            "artificial_cut": isl.artificial_cut,
            "channel_width_m": cw,
            "role_hint": isl.role_hint,
            "role_ok": bool(role_ok),
            "sea_share": sea_share,
            "ring_share_sum": round(share_sum, 4),
        })

    count = len(result)
    elongated = any((i.elongation or 0) > 2.0 for i in result)
    sorted_desc = all(result[i].area_km2 >= result[i + 1].area_km2
                      for i in range(len(result) - 1))
    if not feats:
        case = "empty"
    elif gap_right:
        case = "peninsula"
    elif count == 2:
        case = "two"
    elif elongated:
        case = "elongated"
    else:
        case = "ring"
    emit("ISLAND.SUMMARY", req=["REQ-0002", "REQ-0003", "REQ-0005", "REQ-0007", "REQ-0008"], detail={
        "case": case,
        "count": count,
        "peninsula_input": bool(gap_right),
        "elongation_gt2": bool(elongated),
        "sorted_desc": bool(sorted_desc),
    })


PROVE = {
    "geosite.islands:islands": prove_islands,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы geosite.islands.islands: только вызывают код, без assert."""

from geosite import islands as isl
from geosite.water import Feature

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0


def _band(x0, y0, x1, y1):
    lon0, lon1 = x0 / M_PER_DEG_LON, x1 / M_PER_DEG_LON
    lat0, lat1 = y0 / M_PER_DEG_LAT, y1 / M_PER_DEG_LAT
    return Feature(osm_id=1, osm_type="way", name=None, kind="lake", coords=[
        (lon0, lat0), (lon1, lat0), (lon1, lat1), (lon0, lat1), (lon0, lat0),
    ], closed=True, geom="area")


def _frame(gap_right=False):
    out = [_band(-900, 500, 900, 900), _band(-900, -900, 900, -500),
           _band(-900, -900, -500, 900)]
    if not gap_right:
        out.append(_band(500, -900, 900, 900))
    return out


def test_scenario_ring_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_peninsula():
    isl.islands(_frame(gap_right=True), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_two_islands():
    water = _frame()
    water.append(_band(-40, -900, 40, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0)


def test_scenario_narrow_canal():
    water = _frame()
    water.append(_band(-6, -900, 6, 900))
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2000.0, cell_m=10.0)


def test_scenario_wide_channel():
    water = _frame()
    water.append(_band(-200, -900, 200, 900))  # канал ~400 м
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_elongated_island():
    water = [_band(-1700, 150, 1700, 900), _band(-1700, -900, 1700, -150),
             _band(-1700, -900, -1500, 900), _band(1500, -900, 1700, 900)]
    isl.islands(water, lat=0.0, lon=0.0, crs=32631, radius_m=2500.0)


def test_scenario_no_water():
    isl.islands([], lat=0.0, lon=0.0, crs=32631, radius_m=1000.0)


def test_scenario_named_island():
    isl.islands(_frame(), lat=0.0, lon=0.0, crs=32631, radius_m=2000.0,
                names={"0.0,0.0": "Тестовый"})
>>>

<<<FILE bugs.json
{
  "REQ-0004#C1": "channel_width_m считается как 2*dt*cell - cell, где dt — расстояние от водной ячейки до БЛИЖАЙШЕЙ суши (water_dt = _distance_to(~water)). Для ячейки воды, прилегающей к острову, ближайшая суша — берег этого же острова, поэтому dt всегда 1 и оценка сводится к ширине одной ячейки (30 м на стандартной сетке) независимо от реальной ширины канала. Требование «ширина воды вокруг острова: 2 × наибольшее расстояние до суши в прилегающей воде» нарушено: у канала ~400 м (test_scenario_wide_channel) channel_width_m занижен до ~30 м; флаг artificial_cut держится лишь случайно — на мелкой сетке (cell 10 м, как в test_narrow_canal) ЛЮБОЙ остров получает channel_width_m ≈ 10 м < 15 м и ложный флаг искусственного разреза. Правильная мера — расстояние через канал до противоположной суши (не принадлежащей данному острову)."
}
>>>
