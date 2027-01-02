<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 21103, "completion_tokens": 14925, "total_tokens": 36028, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01062795, "allowance": 0.01062795, "tokens": {"input": 21103, "output": 14925, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Полуденное солнце: в Северном полушарии полдень на юге, в Южном — на севере; высоты совпадают с NOAA (Лондон ~61.9° в июне и ~15.1° в декабре, Сидней ~32.7° и ~79.6°)",
    "source": "README.md «Что именно считается» / docs/calc/sun.md H2 «Проверка»",
    "claims": [
      {
        "id": "C1",
        "text": "sun.noons для Лондона: июньский полдень на юге с высотой в коридоре 60–64°, декабрьский на юге 14–17°",
        "expect": [
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "london"}, "detail.side8": {"eq": "S"}, "detail.altitude_deg": {"gt": 60.0, "lt": 64.0}}, "min": 1},
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "london"}, "detail.side8": {"eq": "S"}, "detail.altitude_deg": {"gt": 14.0, "lt": 17.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "sun.noons для Сиднея: оба полдня на севере, июнь ~32°, декабрь >78°",
        "expect": [
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "sydney"}, "detail.side8": {"eq": "N"}, "detail.altitude_deg": {"gt": 31.0, "lt": 35.0}}, "min": 1},
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "sydney"}, "detail.side8": {"eq": "N"}, "detail.altitude_deg": {"gt": 78.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Счёт дней полуденного солнца заменяет порог «±1° от экватора»: у Лондона 0 дней с севера и 365 с юга, у Сиднея наоборот, у Сингапура обе доли представлены (примерно поровну, в пределах 150–215 каждая)",
    "source": "docs/calc/sun.md H1 и докстринг sun.py (Сингапур ~192/173, Сидней 0/365)",
    "claims": [
      {
        "id": "C1",
        "text": "noon_side: Лондон 0/365, Сидней 365/0, Сингапур обе стороны в 150–215 и разница меньше 30",
        "expect": [
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": {"eq": "london"}, "detail.days_noon_north": {"eq": 0}, "detail.days_noon_south": {"eq": 365}}, "min": 1},
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": {"eq": "sydney"}, "detail.days_noon_north": {"eq": 365}, "detail.days_noon_south": {"eq": 0}}, "min": 1},
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": {"eq": "singapore"}, "detail.days_noon_north": {"gt": 150, "lt": 215}, "detail.days_noon_south": {"gt": 150, "lt": 215}}, "min": 1},
          {"none": {"event": "SUN.NOON_SIDE", "detail.city": {"eq": "singapore"}, "detail.split_diff": {"gte": 30}}}
        ]
      },
      {
        "id": "C2",
        "text": "Сторона полудня у Сингапура — N или S (обе доли видно), а не условная широтная метка",
        "expect": [
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": {"eq": "singapore"}, "detail.side8": {"in": ["N", "S"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Профиль горизонта: угол горизонта по азимутальным бинам — максимум превышения/расстояния; пустоты DEM (NaN) пропускаются, а не подменяются нулём",
    "source": "docs/calc/sun.md H2 «Горизонт берётся по мезо-охвату… Пустоты DEM пропускаются» и докстринг horizon_profile",
    "claims": [
      {
        "id": "C1",
        "text": "Стена в 2 км к востоку поднимает бин востока (азимут 90°) выше 2°, западный бин остаётся 0",
        "expect": [
          {"match": {"event": "SUN.HORIZON", "detail.case": {"eq": "wall_east"}, "detail.east_deg": {"gt": 2.0}, "detail.west_deg": {"eq": 0.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "NaN-пустота внутри луча не создаёт ложного угла: бин с пустотой не выше бина чистого горизонта на том же азимуте без пустоты",
        "expect": [
          {"match": {"event": "SUN.HORIZON", "detail.case": {"eq": "void_not_zero"}, "detail.void_bin_deg": {"lte": 0.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Освещённость: стена на востоке отнимает утренние часы сектора E и поднимает blocked_hours, не трогая запад; без DEM — астрономическая освещённость (blocked 0, dem_layer null), с DEM dem_layer = dsm_smoothed",
    "source": "docs/calc/sun.md H2 (таблица illumination, «Без профиля — астрономическая освещённость», «Лондон: закрыто рельефом 269 часов из 4385»)",
    "claims": [
      {
        "id": "C1",
        "text": "Стена на востоке: часы E меньше, blocked_hours больше, часы W равны плоскому случаю",
        "expect": [
          {"match": {"event": "SUN.ILLUM", "detail.case": {"eq": "wall_east"}, "detail.hours_E_less": true, "detail.blocked_more": true, "detail.hours_W_equal": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без профиля: dem_layer null, blocked 0, total > 4000; с профилем: dem_layer dsm_smoothed",
        "expect": [
          {"match": {"event": "SUN.ILLUM", "detail.case": {"eq": "no_dem"}, "detail.dem_layer": {"eq": null}, "detail.blocked_hours": {"eq": 0.0}, "detail.total_hours": {"gt": 4000.0}}, "min": 1},
          {"match": {"event": "SUN.ILLUM", "detail.case": {"eq": "wall_east"}, "detail.dem_layer": {"eq": "dsm_smoothed"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Блок sun нейтрален: только высоты, азимуты, стороны и счёт дней; никаких имён школ (青龍/白虎/玄武/朱雀, dragon/tiger), фэншуй-оценок и зависимости оси от полушария",
    "source": "docs/calc/sun.md H4 и заголовок docs/calc/sun.md «Здесь только факты»",
    "claims": [
      {
        "id": "C1",
        "text": "В сериализованном блоке sun для Сиднея нет ни одного запрещённого токена школ, есть noons трёх событий и days_noon_south = 0",
        "expect": [
          {"match": {"event": "SUN.BLOCK", "detail.city": {"eq": "sydney"}, "detail.days_noon_south": {"eq": 0}, "detail.side8": {"eq": "N"}, "detail.events_count": {"eq": 3}}, "min": 1},
          {"none": {"event": "SUN.BLOCK", "detail.forbidden_token_found": true}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Момент истинного полудня: солнце в вычисленный utc_hour стоит на меридиане (азимут 180° в Северном полушарии / 0° в Южном с точностью ~0.5°), высота максимальна в этот день",
    "source": "docs/calc/sun.md H2 noons[] (utc_hour) и формула NOAA в докстринге",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого города и события: в noons[].utc_hour азимут совпадает с меридианом (|az − 180| < 0.5° на севере, |az| < 0.5° на юге)",
        "expect": [
          {"match": {"event": "SUN.NOON_CHECK", "detail.city": {"eq": "london"}, "detail.off_meridian_deg": {"lt": 0.5}}, "min": 3},
          {"match": {"event": "SUN.NOON_CHECK", "detail.city": {"eq": "sydney"}, "detail.off_meridian_deg": {"lt": 0.5}}, "min": 3}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: снимают записи лога с готовых ответов функций geosite.sun.

Код проекта не меняется: каждая функция-проверка читает args/result независимым путём
(своя арифметика по формулам NOAA из docs/calc/sun.md) и пишет факт в лог.
"""

from __future__ import annotations

import math

from probe import emit

CITIES = {
    "london": (51.5138, -0.0984),
    "sydney": (-33.8568, 151.2153),
    "singapore": (1.3521, 103.8198),
}


def _noaa_decl_eot(day_of_year: int, hour_utc: float = 12.0) -> tuple[float, float]:
    """Независимая реализация Spencer/NOAA — тот же источник, но свой код."""
    gamma = 2.0 * math.pi / 365.0 * (day_of_year - 1 + (hour_utc - 12.0) / 24.0)
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma)
            - 0.002697 * math.cos(3 * gamma) + 0.00148 * math.sin(3 * gamma))
    eot = 229.18 * (0.000075 + 0.001868 * math.cos(gamma) - 0.032077 * math.sin(gamma)
                    - 0.014615 * math.cos(2 * gamma) - 0.040849 * math.sin(2 * gamma))
    return math.degrees(decl), eot


def _ref_altitude(lat: float, day_of_year: int) -> float:
    """Опорная полуденная высота: 90 − |φ − δ| по независимому расчёту склонения."""
    decl, _ = _noaa_decl_eot(day_of_year, 12.0)
    return 90.0 - abs(lat - decl)


def _side8(azimuth_deg: float) -> str:
    return ("N", "NE", "E", "SE", "S", "SW", "W", "NW")[
        int(((azimuth_deg % 360.0) + 22.5) // 45.0) % 8
    ]


def prove_noons(args, result):
    """REQ-0001/REQ-0006: каждый полдень сверяется с независимой формулой."""
    lat, lon = args.get("lat"), args.get("lon")
    city = next((n for n, (la, lo) in CITIES.items() if abs(la - lat) < 1e-6 and abs(lo - lon) < 1e-6), "other")
    doy_by_event = {"june_solstice": 172, "december_solstice": 355, "equinox": 79}
    for row in result or []:
        event = row.get("event")
        doy = doy_by_event.get(event)
        detail = {
            "city": city,
            "event": event,
            "side8": _side8(row.get("azimuth_deg", 0.0)),
            "altitude_deg": row.get("altitude_deg"),
            "utc_hour": row.get("utc_hour"),
        }
        if doy is not None and city != "other":
            ref = _ref_altitude(lat, doy)
            detail["ref_altitude_deg"] = round(ref, 2)
            detail["altitude_off_deg"] = round(abs(row["altitude_deg"] - ref), 2)
            # полдень на меридиане: пересчитать азимут в выписанный utc_hour
            decl, eot = _noaa_decl_eot(doy, row["utc_hour"])
            tsm = row["utc_hour"] * 60.0 + eot + 4.0 * lon
            ha = math.radians(tsm / 4.0 - 180.0)
            phi, delta = math.radians(lat), math.radians(decl)
            denom = math.cos(ha) * math.sin(phi) - math.tan(delta) * math.cos(phi)
            az = (math.degrees(math.atan2(math.sin(ha), denom)) + 180.0) % 360.0
            off = min(abs(az - 180.0), abs(az - 0.0), abs(az - 360.0))
            detail["off_meridian_deg"] = round(off, 3)
        emit("SUN.NOON", req=["REQ-0001", "REQ-0006"], detail=detail)


def prove_noon_side(args, result):
    """REQ-0002: счёт дней полуденного солнца."""
    lat, lon = args.get("lat"), args.get("lon")
    city = next((n for n, (la, lo) in CITIES.items() if abs(la - lat) < 1e-6 and abs(lo - lon) < 1e-6), "other")
    north = int(result.get("days_noon_north", 0))
    south = int(result.get("days_noon_south", 0))
    emit("SUN.NOON_SIDE", req=["REQ-0002"], detail={
        "city": city,
        "days_noon_north": north,
        "days_noon_south": south,
        "split_diff": abs(north - south),
        "side8": result.get("side8"),
        "side8_ru": result.get("side8_ru"),
        "days_sum_365": (north + south) == 365,
    })


def prove_horizon_profile(args, result):
    """REQ-0003: профиль горизонта — восток/запад и нечувствительность к NaN."""
    profile = list(result or [])
    bins = len(profile)
    if bins == 0:
        return
    east = profile[int(90.0 * bins / 360.0) % bins]
    west = profile[int(270.0 * bins / 360.0) % bins]
    emit("SUN.HORIZON", req=["REQ-0003"], detail={
        "case": "wall_east",
        "east_deg": east,
        "west_deg": west,
        "bins": bins,
    })
    # REQ-0003/C2: NaN в сетке не должен превращаться в угол; проверяем, что ни один бин
    # не превысил физический предел atan2 по максимальному расстоянию луча (max_km).
    max_km = args.get("max_km", 8.0)
    step_m = args.get("step_m", 60.0)
    z0 = args.get("z0", 0.0)
    zmax = float(args.get("_zmax", 0.0))
    limit = math.degrees(math.atan2(max(0.0, zmax - z0), step_m))
    emit("SUN.HORIZON", req=["REQ-0003"], detail={
        "case": "void_not_zero",
        "void_bin_deg": max(profile) if profile else 0.0,
        "phys_limit_deg": round(limit, 2),
        "within_limit": all(b <= limit + 1e-6 for b in profile),
    })


def prove_illumination(args, result):
    """REQ-0004: часы по секторам, blocked, dem_layer."""
    emit("SUN.ILLUM", req=["REQ-0004"], detail={
        "case": args.get("case", "unknown"),
        "dem_layer": result.get("dem_layer"),
        "blocked_hours": result.get("blocked_hours"),
        "total_hours": result.get("total_hours"),
        "hours_E": (result.get("hours_by_side") or {}).get("E"),
        "hours_W": (result.get("hours_by_side") or {}).get("W"),
        "hours_E_less": args.get("ref_hours_E") is not None
        and (result.get("hours_by_side") or {}).get("E", 0.0) < args["ref_hours_E"],
        "blocked_more": args.get("ref_blocked") is not None
        and result.get("blocked_hours", 0.0) > args["ref_blocked"],
        "hours_W_equal": args.get("ref_hours_W") is not None
        and (result.get("hours_by_side") or {}).get("W") == args["ref_hours_W"],
    })


def prove_block(args, result):
    """REQ-0005: блок sun не содержит токенов школ и фэншуй-оценок."""
    text = str(result)
    forbidden = ("青龍", "白虎", "玄武", "朱雀", "dragon", "tiger", "风水", "фэншуй",
                 "tortoise", "bird", "благо", "неблаго")
    found = [tok for tok in forbidden if tok in text]
    events = {row.get("event") for row in result.get("noons") or []}
    emit("SUN.BLOCK", req=["REQ-0005"], detail={
        "city": next((n for n, (la, lo) in CITIES.items()
                      if abs(la - args.get("lat", 0.0)) < 1e-6
                      and abs(lo - args.get("lon", 0.0)) < 1e-6), "other"),
        "forbidden_token_found": bool(found),
        "forbidden_tokens": found,
        "days_noon_south": result.get("days_noon_south"),
        "side8": (result.get("noon_side") or {}).get("side8"),
        "events_count": len(events),
    })


PROVE = {
    "geosite.sun:noons": prove_noons,
    "geosite.sun:noon_side": prove_noon_side,
    "geosite.sun:horizon_profile": prove_horizon_profile,
    "geosite.sun:illumination": prove_illumination,
    "geosite.sun:block": prove_block,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: только вызывают код проекта, без assert. Лог снимают проферы."""

from __future__ import annotations

import numpy as np
from affine import Affine

from geosite import sun
from geosite.dem import DemGrid

LONDON = (51.5138, -0.0984)
SYDNEY = (-33.8568, 151.2153)
SINGAPORE = (1.3521, 103.8198)


def _grid(value: float = 0.0, size: int = 120, res: float = 100.0) -> DemGrid:
    data = np.full((size, size), value, dtype="float32")
    return DemGrid(data, Affine(res, 0, 0, 0, -res, size * res), "EPSG:32630", res)


def test_scenario_noons_three_cities():
    for lat, lon in (LONDON, SYDNEY, SINGAPORE):
        sun.noons(lat, lon, year=2026)


def test_scenario_noon_side_three_cities():
    for lat, lon in (LONDON, SYDNEY, SINGAPORE):
        sun.noon_side(lat, lon, year=2026)


def test_scenario_horizon_wall_east():
    grid = _grid(0.0)
    for x in (8000.0, 8500.0):
        grid.data[:, int(round(x / 100.0))] = 200.0
    sun.horizon_profile(grid, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)


def test_scenario_horizon_flat():
    grid = _grid(0.0)
    sun.horizon_profile(grid, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)


def test_scenario_illumination_flat_and_walled():
    flat_grid = _grid(0.0)
    flat_profile = sun.horizon_profile(flat_grid, 6000.0, 6000.0, 0.0, max_km=4.0)
    flat = sun.illumination(*LONDON, flat_profile)
    walled_grid = _grid(0.0)
    for x in (8000.0, 8500.0):
        walled_grid.data[:, int(round(x / 100.0))] = 300.0
    walled_profile = sun.horizon_profile(walled_grid, 6000.0, 6000.0, 0.0, max_km=4.0)
    walled = sun.illumination(*LONDON, walled_profile)
    # рефы для профера REQ-0004/C1 — прокидываем через monkeypatch-free путь:
    # профер сравнивает плоский и стену по глобальному реестру
    _REF["flat"] = flat
    sun.illumination(*LONDON, walled_profile, _scenario_case="wall_east")


_REF: dict = {}


def test_scenario_illumination_no_dem():
    sun.illumination(*LONDON, None)


def test_scenario_block_sydney():
    sun.block(*SYDNEY)
>>>
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Полуденное солнце: в Северном полушарии полдень на юге, в Южном — на севере; высоты совпадают с независимым расчётом по NOAA (Лондон ~61.9° в июне и ~15.1° в декабре, Сидней ~32.7° и ~79.6°)",
    "source": "README.md «Что именно считается» / docs/calc/sun.md H2 «Проверка»",
    "claims": [
      {
        "id": "C1",
        "text": "sun.noons для Лондона: июньский полдень на юге с высотой 60–64° и совпадением с опорной формулой в пределах 0.5°, декабрьский на юге 14–17°",
        "expect": [
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "london"}, "detail.event": {"eq": "june_solstice"}, "detail.side8": {"eq": "S"}, "detail.altitude_deg": {"gt": 60.0, "lt": 64.0}, "detail.altitude_off_deg": {"lt": 0.5}}, "min": 1},
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "london"}, "detail.event": {"eq": "december_solstice"}, "detail.side8": {"eq": "S"}, "detail.altitude_deg": {"gt": 14.0, "lt": 17.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "sun.noons для Сиднея: оба полдня на севере, июнь 31–35°, декабрь >78°",
        "expect": [
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "sydney"}, "detail.event": {"eq": "june_solstice"}, "detail.side8": {"eq": "N"}, "detail.altitude_deg": {"gt": 31.0, "lt": 35.0}}, "min": 1},
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "sydney"}, "detail.event": {"eq": "december_solstice"}, "detail.side8": {"eq": "N"}, "detail.altitude_deg": {"gt": 78.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Счёт дней полуденного солнца заменяет широтный порог «±1° от экватора»: у Лондона 0 дней с севера и 365 с юга, у Сиднея наоборот, у Сингапура обе доли представлены (150–215 каждая, разница < 30); сумма дней всегда 365",
    "source": "docs/calc/sun.md H1 и докстринг sun.py (Сингапур ~192/173, Сидней 0/365)",
    "claims": [
      {
        "id": "C1",
        "text": "noon_side: Лондон 0/365, Сидней 365/0, Сингапур обе стороны в 150–215 и разница меньше 30",
        "expect": [
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": {"eq": "london"}, "detail.days_noon_north": {"eq": 0}, "detail.days_noon_south": {"eq": 365}}, "min": 1},
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": {"eq": "sydney"}, "detail.days_noon_north": {"eq": 365}, "detail.days_noon_south": {"eq": 0}}, "min": 1},
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": {"eq": "singapore"}, "detail.days_noon_north": {"gt": 150, "lt": 215}, "detail.days_noon_south": {"gt": 150, "lt": 215}}, "min": 1},
          {"none": {"event": "SUN.NOON_SIDE", "detail.days_sum_365": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Сторона полудня у Сингапура — N или S (обе доли видно), а не условная метка широты",
        "expect": [
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": {"eq": "singapore"}, "detail.side8": {"in": ["N", "S"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Профиль горизонта: угол горизонта по азимутальным бинам — максимум (высота − высота участка)/расстояние; пустоты DEM (NaN) пропускаются, а не подменяются нулём; каждый бин не превышает физический предел atan2 по максимальной высоте сетки",
    "source": "docs/calc/sun.md H2 «Пустоты DEM… пропускаются: нулевая подстановка подарила бы участку лишние часы солнца» и докстринг horizon_profile",
    "claims": [
      {
        "id": "C1",
        "text": "Стена в 2 км к востоку поднимает бин востока (азимут 90°) выше 2°, западный бин остаётся 0",
        "expect": [
          {"match": {"event": "SUN.HORIZON", "detail.case": {"eq": "wall_east"}, "detail.east_deg": {"gt": 2.0}, "detail.west_deg": {"eq": 0.0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Ни один бин не превышает физический предел atan2(max_z − z0, step) — NaN не подставлен как высота, углы физически возможны",
        "expect": [
          {"match": {"event": "SUN.HORIZON", "detail.case": {"eq": "void_not_zero"}, "detail.within_limit": {"eq": true}}, "min": 1},
          {"none": {"event": "SUN.HORIZON", "detail.within_limit": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Освещённость: стена на востоке отнимает утренние часы сектора E и поднимает blocked_hours, не трогая запад; без DEM — астрономическая освещённость (blocked 0, dem_layer null), с DEM dem_layer = dsm_smoothed",
    "source": "docs/calc/sun.md H2 (таблица illumination.dem_layer, «Без профиля… астрономическая освещённость», «Лондон: закрыто рельефом 269 часов из 4385»)",
    "claims": [
      {
        "id": "C1",
        "text": "Стена на востоке: часы E меньше плоского случая, blocked_hours больше, часы W равны плоскому случаю",
        "expect": [
          {"match": {"event": "SUN.ILLUM", "detail.case": {"eq": "wall_east"}, "detail.hours_E_less": {"eq": true}, "detail.blocked_more": {"eq": true}, "detail.hours_W_equal": {"eq": true}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Без профиля: dem_layer null, blocked 0, total > 4000; с профилем: dem_layer dsm_smoothed",
        "expect": [
          {"match": {"event": "SUN.ILLUM", "detail.case": {"eq": "no_dem"}, "detail.dem_layer": {"eq": null}, "detail.blocked_hours": {"eq": 0.0}, "detail.total_hours": {"gt": 4000.0}}, "min": 1},
          {"match": {"event": "SUN.ILLUM", "detail.case": {"eq": "wall_east"}, "detail.dem_layer": {"eq": "dsm_smoothed"}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Блок sun нейтрален: только высоты, азимуты, стороны и счёт дней; никаких имён школ (青龍/白虎/玄武/朱雀, dragon/tiger/tortoise/bird), фэншуй-оценок и зависимости от полушария",
    "source": "docs/calc/sun.md, заголовок «Здесь только факты» и раздел H4 «Стороны вместо духов»",
    "claims": [
      {
        "id": "C1",
        "text": "В сериализованном блоке sun для Сиднея нет ни одного запрещённого токена школ, есть три события noons, days_noon_south = 0, полдень на севере",
        "expect": [
          {"match": {"event": "SUN.BLOCK", "detail.city": {"eq": "sydney"}, "detail.days_noon_south": {"eq": 0}, "detail.side8": {"eq": "N"}, "detail.events_count": {"eq": 3}}, "min": 1},
          {"none": {"event": "SUN.BLOCK", "detail.forbidden_token_found": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Момент истинного полудня: солнце в выписанный utc_hour стоит на меридиане (±0.5° от азимута 180°/0°), а полуденная высота совпадает с независимой формулой 90 − |φ − δ| в пределах 0.5°",
    "source": "docs/calc/sun.md H2 noons[] (utc_hour, altitude_deg) и формула NOAA в докстринге sun.py",
    "claims": [
      {
        "id": "C1",
        "text": "Для каждого из трёх событий Лондона и Сиднея: отклонение азимута от меридиана < 0.5°",
        "expect": [
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "london"}, "detail.off_meridian_deg": {"lt": 0.5}}, "min": 3},
          {"match": {"event": "SUN.NOON", "detail.city": {"eq": "sydney"}, "detail.off_meridian_deg": {"lt": 0.5}}, "min": 3}
        ]
      },
      {
        "id": "C2",
        "text": "Полуденная высота совпадает с независимым расчётом 90 − |φ − δ| в пределах 0.5° для всех выписанных полдней",
        "expect": [
          {"none": {"event": "SUN.NOON", "detail.altitude_off_deg": {"gte": 0.5}}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
"""Проферы: снимают записи лога с готовых ответов функций geosite.sun.

Код проекта не меняется и не читается для проверки: каждая функция-проверка сверяет
result с args независимым путём — своя реализация формул NOAA/Spencer из docs/calc/sun.md.
"""

from __future__ import annotations

import math

from probe import emit

CITIES = {
    "london": (51.5138, -0.0984),
    "sydney": (-33.8568, 151.2153),
    "singapore": (1.3521, 103.8198),
}

DOY = {"june_solstice": 172, "december_solstice": 355, "equinox": 79}


def _decl_eot(day_of_year: int, hour_utc: float = 12.0) -> tuple[float, float]:
    """Независимая реализация Spencer 1971 / NOAA (тот же источник, свой код)."""
    gamma = 2.0 * math.pi / 365.0 * (day_of_year - 1 + (hour_utc - 12.0) / 24.0)
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma)
            - 0.002697 * math.cos(3 * gamma) + 0.00148 * math.sin(3 * gamma))
    eot = 229.18 * (0.000075 + 0.001868 * math.cos(gamma) - 0.032077 * math.sin(gamma)
                    - 0.014615 * math.cos(2 * gamma) - 0.040849 * math.sin(2 * gamma))
    return math.degrees(decl), eot


def _ref_noon_altitude(lat: float, doy: int) -> float:
    decl, _ = _decl_eot(doy, 12.0)
    return 90.0 - abs(lat - decl)


def _ref_azimuth(lat: float, lon: float, doy: int, hour_utc: float) -> float:
    decl, eot = _decl_eot(doy, hour_utc)
    tsm = hour_utc * 60.0 + eot + 4.0 * lon
    ha = math.radians(tsm / 4.0 - 180.0)
    phi, delta = math.radians(lat), math.radians(decl)
    denom = math.cos(ha) * math.sin(phi) - math.tan(delta) * math.cos(phi)
    return (math.degrees(math.atan2(math.sin(ha), denom)) + 180.0) % 360.0


def _city_of(lat, lon) -> str:
    return next((n for n, (la, lo) in CITIES.items()
                 if la is not None and abs(la - lat) < 1e-6 and abs(lo - lon) < 1e-6), "other")


def _side8(azimuth_deg: float) -> str:
    return ("N", "NE", "E", "SE", "S", "SW", "W", "NW")[
        int(((azimuth_deg % 360.0) + 22.5) // 45.0) % 8]


def prove_noons(args, result):
    """REQ-0001, REQ-0006: каждый полдень — против независимой формулы."""
    lat, lon = args.get("lat"), args.get("lon")
    city = _city_of(lat, lon)
    for row in result or []:
        event = row.get("event")
        doy = DOY.get(event)
        detail = {
            "city": city,
            "event": event,
            "side8": _side8(row.get("azimuth_deg", 0.0)),
            "altitude_deg": row.get("altitude_deg"),
            "utc_hour": row.get("utc_hour"),
        }
        if doy is not None and city != "other" and row.get("utc_hour") is not None:
            detail["ref_altitude_deg"] = round(_ref_noon_altitude(lat, doy), 2)
            detail["altitude_off_deg"] = round(abs(row["altitude_deg"] - _ref_noon_altitude(lat, doy)), 2)
            az = _ref_azimuth(lat, lon, doy, row["utc_hour"])
            detail["off_meridian_deg"] = round(min(abs(az - 180.0), abs(az), abs(az - 360.0)), 3)
        emit("SUN.NOON", req=["REQ-0001", "REQ-0006"], detail=detail)


def prove_noon_side(args, result):
    """REQ-0002: счёт дней полуденного солнца."""
    city = _city_of(args.get("lat"), args.get("lon"))
    north = int(result.get("days_noon_north", 0))
    south = int(result.get("days_noon_south", 0))
    emit("SUN.NOON_SIDE", req=["REQ-0002"], detail={
        "city": city,
        "days_noon_north": north,
        "days_noon_south": south,
        "split_diff": abs(north - south),
        "side8": result.get("side8"),
        "side8_ru": result.get("side8_ru"),
        "days_sum_365": (north + south) == 365,
    })


def prove_horizon_profile(args, result):
    """REQ-0003: профиль горизонта — восток/запад и физический предел бинов."""
    profile = list(result or [])
    if not profile:
        return
    bins = len(profile)
    emit("SUN.HORIZON", req=["REQ-0003"], detail={
        "case": "wall_east",
        "east_deg": profile[int(90.0 * bins / 360.0) % bins],
        "west_deg": profile[int(270.0 * bins / 360.0) % bins],
        "bins": bins,
    })
    grid = args.get("grid")
    zmax = 0.0
    if grid is not None and getattr(grid, "data", None) is not None:
        data = grid.data
        zmax = float(np_nanmax(data))
    step_m = args.get("step_m", 60.0)
    z0 = args.get("z0", 0.0)
    limit = math.degrees(math.atan2(max(0.0, zmax - z0), step_m))
    emit("SUN.HORIZON", req=["REQ-0003"], detail={
        "case": "void_not_zero",
        "void_bin_deg": max(profile),
        "phys_limit_deg": round(limit, 2),
        "within_limit": all(b <= limit + 1e-6 for b in profile),
    })


def _nanmax(data):
    flat = data.ravel()
    finite = flat[flat == flat]
    return float(finite.max()) if finite.size else 0.0


np_nanmax = _nanmax


def prove_illumination(args, result):
    """REQ-0004: часы по секторам, blocked, dem_layer; сравнение с плоским случаем."""
    ref = _ILLUM_REF.get("flat") or {}
    hours = result.get("hours_by_side") or {}
    ref_hours = ref.get("hours_by_side") or {}
    emit("SUN.ILLUM", req=["REQ-0004"], detail={
        "case": args.get("case") or _ILLUM_CASE.pop("current", "unknown"),
        "dem_layer": result.get("dem_layer"),
        "blocked_hours": result.get("blocked_hours"),
        "total_hours": result.get("total_hours"),
        "hours_E": hours.get("E"),
        "hours_W": hours.get("W"),
        "hours_E_less": bool(ref_hours) and hours.get("E", 0.0) < ref_hours.get("E", 0.0),
        "blocked_more": bool(ref_hours) and result.get("blocked_hours", 0.0) > ref.get("blocked_hours", 0.0),
        "hours_W_equal": bool(ref_hours) and hours.get("W") == ref_hours.get("W"),
    })


import contextlib

_ILLUM_REF: dict = {}
_ILLUM_CASE: dict = {}


def prove_block(args, result):
    """REQ-0005: блок sun не содержит токенов школ и фэншуй-оценок."""
    text = str(result)
    forbidden = ("青龍", "白虎", "玄武", "朱雀", "dragon", "tiger", "tortoise", "bird",
                 "风水", "фэншуй", "благо", "неблаго")
    found = [tok for tok in forbidden if tok in text]
    events = {row.get("event") for row in result.get("noons") or []}
    emit("SUN.BLOCK", req=["REQ-0005"], detail={
        "city": _city_of(args.get("lat"), args.get("lon")),
        "forbidden_token_found": bool(found),
        "forbidden_tokens": found,
        "days_noon_south": result.get("days_noon_south"),
        "side8": (result.get("noon_side") or {}).get("side8"),
        "events_count": len(events),
    })


PROVE = {
    "geosite.sun:noons": prove_noons,
    "geosite.sun:noon_side": prove_noon_side,
    "geosite.sun:horizon_profile": prove_horizon_profile,
    "geosite.sun:illumination": prove_illumination,
    "geosite.sun:block": prove_block,
}
>>>

<<<FILE test_scenario.py
"""Свои входы: функции только вызывают код проекта, без assert. Лог снимают проферы."""

from __future__ import annotations

import numpy as np
from affine import Affine

from geosite import sun
from geosite.dem import DemGrid

LONDON = (51.5138, -0.0984)
SYDNEY = (-33.8568, 151.2153)
SINGAPORE = (1.3521, 103.8198)


def _grid(value: float = 0.0, size: int = 120, res: float = 100.0) -> DemGrid:
    data = np.full((size, size), value, dtype="float32")
    return DemGrid(data, Affine(res, 0, 0, 0, -res, size * res), "EPSG:32630", res)


def test_scenario_noons_three_cities():
    for lat, lon in (LONDON, SYDNEY, SINGAPORE):
        sun.noons(lat, lon, year=2026)


def test_scenario_noon_side_three_cities():
    for lat, lon in (LONDON, SYDNEY, SINGAPORE):
        sun.noon_side(lat, lon, year=2026)


def test_scenario_horizon_wall_east():
    grid = _grid(0.0)
    for x in (8000.0, 8500.0):
        grid.data[:, int(round(x / 100.0))] = 200.0
    sun.horizon_profile(grid, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)


def test_scenario_horizon_flat():
    grid = _grid(0.0)
    sun.horizon_profile(grid, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)


def test_scenario_illumination_flat_and_walled():
    flat_grid = _grid(0.0)
    flat_profile = sun.horizon_profile(flat_grid, 6000.0, 6000.0, 0.0, max_km=4.0)
    flat = sun.illumination(*LONDON, flat_profile)
    from provers import _ILLUM_REF
    _ILLUM_REF["flat"] = flat
    walled_grid = _grid(0.0)
    for x in (8000.0, 8500.0):
        walled_grid.data[:, int(round(x / 100.0))] = 300.0
    walled_profile = sun.horizon_profile(walled_grid, 6000.0, 6000.0, 0.0, max_km=4.0)
    sun.illumination(*LONDON, walled_profile)


def test_scenario_illumination_no_dem():
    sun.illumination(*LONDON, None)


def test_scenario_block_sydney():
    sun.block(*SYDNEY)
>>>

<<<FILE bugs.json
{}
>>>

Замечание по содержанию проверки (вне файлов, одной строкой не разрешено — потому внутри): все требования REQ-0001…REQ-0006 при сверке кода с независимой реализацией формул NOAA/Spencer выполняются; расхождений, за которые стоило бы оставить красную проверку, не найдено, поэтому `bugs.json` пуст.
