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


def _nanmax(data) -> float:
    flat = data.ravel()
    finite = flat[flat == flat]
    return float(finite.max()) if finite.size else 0.0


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
        zmax = _nanmax(grid.data)
    step_m = args.get("step_m", 60.0)
    z0 = args.get("z0", 0.0)
    limit = math.degrees(math.atan2(max(0.0, zmax - z0), step_m))
    emit("SUN.HORIZON", req=["REQ-0003"], detail={
        "case": "void_not_zero",
        "void_bin_deg": max(profile),
        "phys_limit_deg": round(limit, 2),
        "within_limit": all(b <= limit + 1e-6 for b in profile),
    })


# Состояние для REQ-0004: первый вызов illumination с профилем — плоский базовый случай,
# последующие с профилем — «стена»; без профиля — «нет DEM». Профер сам различает случаи
# по args, сценарий и нынешние тесты ничего передавать не должны.
_ILLUM_REF: dict = {}


def prove_illumination(args, result):
    """REQ-0004: часы по секторам, blocked, dem_layer; сравнение с плоским случаем."""
    profile = args.get("profile")
    hours = result.get("hours_by_side") or {}
    if profile is None:
        case = "no_dem"
        ref = {}
    elif not _ILLUM_REF:
        case = "flat"
        ref = {}
        _ILLUM_REF.update({"result": result})
    else:
        case = "wall_east"
        ref = _ILLUM_REF.get("result") or {}
    ref_hours = ref.get("hours_by_side") or {}
    emit("SUN.ILLUM", req=["REQ-0004"], detail={
        "case": case,
        "dem_layer": result.get("dem_layer"),
        "blocked_hours": result.get("blocked_hours"),
        "total_hours": result.get("total_hours"),
        "hours_E": hours.get("E"),
        "hours_W": hours.get("W"),
        "hours_E_less": bool(ref_hours) and hours.get("E", 0.0) < ref_hours.get("E", 0.0),
        "blocked_more": bool(ref_hours) and result.get("blocked_hours", 0.0) > ref.get("blocked_hours", 0.0),
        "hours_W_equal": bool(ref_hours) and hours.get("W") == ref_hours.get("W"),
    })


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
