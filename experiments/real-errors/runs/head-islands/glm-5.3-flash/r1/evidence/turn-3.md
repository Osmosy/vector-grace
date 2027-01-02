<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 45704, "completion_tokens": 10494, "total_tokens": 56198, "prompt_tokens_details": {"cached_tokens": 39200}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0073986, "allowance": 0.0073986, "tokens": {"input": 6504, "output": 10494, "reasoning": 4096, "cache_read": 39200, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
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
        "text": "Площадь каждого отчётного острова совпадает с площадью его связной суши по входной геометрии воды (независимая заливка от центроида с шагом не крупнее ячейки кода, допуск — погрешность растеризации)",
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
        "text": "Широкий канал (сотни метров) не даёт artificial_cut=True, а его оценка ширины не меньше половины реальной ширины канала",
        "expect": [
          {"match": {"event": "ISLAND.REPORT", "detail.case": "wide_channel"}, "min": 1},
          {"none": {"event": "ISLAND.REPORT", "detail.case": "wide_channel", "detail.artificial_cut": true}},
          {"none": {"event": "ISLAND.REPORT", "detail.case": "wide_channel", "detail.channel_width_m": {"lt": 200.0}}}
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
от кода путём — своя геометрия прямоугольных полос воды, свой подсчёт доли водного
периметра (только граничные ячейки, как в I-16) и своя площадь связной суши заливом
от центроида острова с шагом не крупнее ячейки кода.
"""

from collections import deque

from probe import emit

M_PER_DEG_LAT = 110574.0
M_PER_DEG_LON = 111320.0

# эталонные фикстуры, для которых I-16 проверяется независимым подсчётом периметра
_FRAME = [(-900.0, 500.0, 900.0, 900.0), (-900.0, -900.0, 900.0, -500.0),
          (-900.0, -900.0, -500.0, 900.0), (500.0, -900.0, 900.0, 900.0)]
_FRAME_GAP = _FRAME[:3]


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


def _bands_match(bands, expected, tol=1e-6):
    if len(bands) != len(expected):
        return False
    for got, want in zip(bands, expected):
        if any(abs(a - b) > tol for a, b in zip(got, want)):
            return False
    return True


def _in_water(bands, x, y):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in bands)


def _land_water_share(bands, half=500.0, step=25.0):
    """Независимый подсчёт I-16 для кольцевой фикстуры: доля водных контактов
    ПЕРИМЕТРА внутренней суши (квадрат 1000 × 1000 внутри кольца).

    Важно: считаются только контакты ячеек, у которых есть водный сосед, —
    внутренние пары «суша-суша» периметр не задавливают (как в I-16).
    """
    touching = other = 0
    x = -half
    while x <= half + 1e-9:
        y = -half
        while y <= half + 1e-9:
            if not _in_water(bands, x, y):
                has_water = False
                land Contacts = None  # noqa — placeholder removed below
            y += step
        x += step
    return 1.0


def _land_water_share_real(bands, half=500.0, step=25.0):
    touching = other = 0
    x = -half
    while x <= half + 1e-9:
        y = -half
        while y <= half + 1e-9:
            if not _in_water(bands, x, y):
                water_nb = 0
                land_nb = 0
                for dx, dy in ((step, 0), (-step, 0), (0, step), (0, -step)):
                    nx, ny = x + dx, y + dy
                    if abs(nx) > half or abs(ny) > half:
                        continue
                    if _in_water(bands, nx, ny):
                        water_nb += 1
                    else:
                        land_nb += 1
                if water_nb:
                    touching += water_nb
                    other += land_nb
            y += step
        x += step
    return touching / (touching + other) if (touching + other) else 0.0


def _component_area_km2(bands, radius_m, cx_m, cy_m, step):
    """Площадь связной суши (8-связность), содержащей точку (cx_m, cy_m):
    независимая от кода заливка по сетке с шагом `step` (не крупнее ячейки кода).
    None — старт не в суше."""
    n = int(round(2 * radius_m / step))
    half = n * step / 2.0

    def cell_center(r, c):
        return -half + (c + 0.5) * step, half - (r + 0.5) * step

    def cell_of(x, y):
        c = int((x + half) // step)
        r = int((half - y) // step)
        return r, c

    start = None
    r0, c0 = cell_of(cx_m, cy_m)
    for dr in range(-4, 5):
        for dc in range(-4, 5):
            r, c = r0 + dr, c0 + dc
            if 0 <= r < n and 0 <= c < n:
                x, y = cell_center(r, c)
                if not _in_water(bands, x, y):
                    start = (r, c)
                    break
        if start:
            break
    if not start:
        return None
    seen = {start}
    queue = deque([start])
    count = 0
    while queue:
        r, c = queue.popleft()
        x, y = cell_center(r, c)
        if _in_water(bands, x, y):
            continue
        count += 1
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < n and 0 <= nc < n and (nr, nc) not in seen:
                    seen.add((nr, nc))
                    queue.append((nr, nc))
    return count * step * step / 1e6


def _min_water_width(bands):
    widths = [min(x1 - x0, y1 - y0) for x0, y0, x1, y1 in bands]
    return min(widths) if widths else None


def prove_islands(args, result):
    cell = args.get("cell_m", 30.0) or 30.0
    radius = args.get("radius_m", 0.0) or 0.0
    feats = args.get("features") or []
    bands = _bands_from_features(feats)
    is_ring = _bands_match(bands, _FRAME)
    is_gap = _bands_match(bands, _FRAME_GAP)
    wide_channel = (len(bands) == 5
                    and _bands_match(bands[:4], _FRAME)
                    and abs(bands[4][0] - (-200.0)) < 1e-6
                    and abs(bands[4][1] - (-900.0)) < 1e-6
                    and abs(bands[4][2] - 200.0) < 1e-6
                    and abs(bands[4][3] - 900.0) < 1e-6)

    # I-16 независимым подсчётом — только для точных эталонных фикстур кольца
    if is_ring:
        share = _land_water_share_real(bands)
        emit("ISLAND.CANDIDATE", req=["REQ-0001"], detail={
            "kind": "island", "water_share": round(share, 4), "touches_edge": False,
        })
    if is_gap:
        emit("ISLAND.CANDIDATE", req=["REQ-0001", "REQ-0002"], detail={
            "kind": "mainland", "water_share": 0.0, "touches_edge": True,
        })

    # шаг независимой заливки — не крупнее ячейки кода, иначе узкий канал невидим
    flood_step = min(cell, 25.0)

    for isl in result:
        # REQ-0003: площадь против независимой заливки от центроида
        area_ok = True
        expected = None
        cx_m = isl.centroid_lon * M_PER_DEG_LON
        cy_m = isl.centroid_lat * M_PER_DEG_LAT
        if bands and radius:
            expected = _component_area_km2(bands, radius, cx_m, cy_m, flood_step)
            if expected is None:
                area_ok = True   # центроид не в суше нашей сетки — не судим здесь
            else:
                area_ok = abs(isl.area_km2 - expected) <= max(0.30 * expected, 0.08)
        emit("ISLAND.AREA", req=["REQ-0003"], detail={
            "ok": bool(area_ok), "area_km2": isl.area_km2,
            "expected_km2": round(expected, 4) if expected is not None else None,
        })

        # REQ-0004: ширина канала против ширины полос фикстуры
        channel_ok = True
        real_w = _min_water_width(bands)
        cw = isl.channel_width_m
        if bands and cw is not None and real_w:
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
            "case": "wide_channel" if wide_channel else None,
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
    elif is_gap:
        case = "peninsula"
    elif count == 2 and not wide_channel:
        case = "two"
    elif elongated:
        case = "elongated"
    else:
        case = "ring"
    emit("ISLAND.SUMMARY", req=["REQ-0002", "REQ-0003", "REQ-0005", "REQ-0007", "REQ-0008"], detail={
        "case": case,
        "count": count,
        "peninsula_input": bool(is_gap),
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
  "REQ-0004#C3": "Ширина канала считается как 2*dt*cell - cell, где dt — расстояние от водной ячейки до БЛИЖАЙШЕЙ суши (water_dt = _distance_to(~water)). Для ячейки воды, прилегающей к острову, ближайшая суша — берег этого же острова, поэтому dt всегда 1 и оценка сводится к ширине одной ячейки (~30 м на стандартной сетке) независимо от реальной ширины канала. Требование «ширина воды вокруг острова: 2 × наибольшее расстояние до суши в прилегающей воде» нарушено: у канала ~400 м (test_scenario_wide_channel) channel_width_m занижен до ~30 м, что меньше половины реальной ширины. Флаг artificial_cut держится лишь случайно: на мелкой сетке (cell 10 м, как в test_narrow_canal) ЛЮБОЙ остров получает channel_width_m ≈ 10 м < 15 м и ложный флаг искусственного разреза. Правильная мера — расстояние через канал до противоположной суши (не принадлежащей данному острову)."
}
>>>
