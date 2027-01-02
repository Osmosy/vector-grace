<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 33381, "completion_tokens": 14808, "total_tokens": 48189, "prompt_tokens_details": {"cached_tokens": 22272}, "completion_tokens_details": {"reasoning_tokens": 3961}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01061797, "allowance": 0.00637078, "tokens": {"input": 11109, "output": 14808, "reasoning": 3961, "cache_read": 22272, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Солнечные полудни считаются по NOAA без сети: высота и азимут лежат в допустимых пределах, для Лондона полуденное солнце на юге с ожидаемыми высотами, для Сиднея на севере с ожидаемыми высотами; число дней с полуденным солнцем на севере и юге и распределение по 8 сторонам согласованы.",
    "source": "src/geosite/sun.py (position, noons, noon_side); docs/calc/sun.md H2; tests/test_sun.py",
    "claims": [
      {
        "id": "C1",
        "text": "Каждая посчитанная строка полудня имеет корректные высоту, азимут, гору и 8-сторону.",
        "expect": [
          {"match": {"event": "SUN.NOON_ROW", "detail.valid": true}, "min": 1},
          {"none": {"event": "SUN.NOON_ROW", "detail.valid": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Вызов noons возвращает три события: два солнцестояния и равноденствие.",
        "expect": [
          {"match": {"event": "SUN.NOONS", "detail.has_three": true}, "min": 1},
          {"match": {"event": "SUN.NOONS", "detail.valid": true}, "min": 1},
          {"none": {"event": "SUN.NOONS", "detail.valid": false}}
        ]
      },
      {
        "id": "C3",
        "text": "В Лондоне в июньское солнцестояние полдень на юге, высота около 62 градусов.",
        "expect": [
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "london", "detail.event": "june_solstice", "detail.side8": "S"}, "min": 1},
          {"none": {"event": "SUN.NOON_ROW", "detail.city": "london", "detail.event": "june_solstice", "detail.side8": {"ne": "S"}}},
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "london", "detail.event": "june_solstice", "detail.altitude_deg": {"gt": 60}}, "min": 1},
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "london", "detail.event": "june_solstice", "detail.altitude_deg": {"lt": 64}}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "В Лондоне в декабрьское солнцестояние полдень на юге, высота около 15 градусов.",
        "expect": [
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "london", "detail.event": "december_solstice", "detail.side8": "S"}, "min": 1},
          {"none": {"event": "SUN.NOON_ROW", "detail.city": "london", "detail.event": "december_solstice", "detail.side8": {"ne": "S"}}},
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "london", "detail.event": "december_solstice", "detail.altitude_deg": {"gt": 14}}, "min": 1},
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "london", "detail.event": "december_solstice", "detail.altitude_deg": {"lt": 17}}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "В Сиднее полуденное солнце на севере: в июне около 33 градусов, в декабре около 80 градусов.",
        "expect": [
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "sydney", "detail.event": "june_solstice", "detail.side8": "N"}, "min": 1},
          {"none": {"event": "SUN.NOON_ROW", "detail.city": "sydney", "detail.event": "june_solstice", "detail.side8": {"ne": "N"}}},
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "sydney", "detail.event": "june_solstice", "detail.altitude_deg": {"gt": 31}}, "min": 1},
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "sydney", "detail.event": "june_solstice", "detail.altitude_deg": {"lt": 35}}, "min": 1},
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "sydney", "detail.event": "december_solstice", "detail.side8": "N"}, "min": 1},
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "sydney", "detail.event": "december_solstice", "detail.altitude_deg": {"gt": 78}}, "min": 1},
          {"match": {"event": "SUN.NOON_ROW", "detail.city": "sydney", "detail.event": "december_solstice", "detail.altitude_deg": {"lt": 81}}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "Счёт дней полуденного солнца: у Лондона 0/365, у Сиднея 365/0, у Сингапура обе стороны представлены и различие умеренное.",
        "expect": [
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": "london", "detail.days_north": 0, "detail.days_south": 365}, "min": 1},
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": "sydney", "detail.days_north": 365, "detail.days_south": 0}, "min": 1},
          {"match": {"event": "SUN.NOON_SIDE", "detail.city": "singapore", "detail.days_north": {"gt": 150}, "detail.days_south": {"gt": 150}, "detail.balance_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C7",
        "text": "Выбранная сторона полудня является максимумом распределения, а сумма дней по сторонам равна числу дней.",
        "expect": [
          {"match": {"event": "SUN.NOON_SIDE", "detail.valid": true}, "min": 1},
          {"none": {"event": "SUN.NOON_SIDE", "detail.valid": false}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Вспомогательные величины солнечного расчёта: сторона света по азимуту определяется однозначно, момент истинного полудня по UTC конечен и сдвигается по долготе с правильным знаком.",
    "source": "src/geosite/sun.py (side8, solar_noon_hour); docs/calc/sun.md H2",
    "claims": [
      {
        "id": "C1",
        "text": "side8 возвращает имя одного из восьми секторов, соответствующее азимуту.",
        "expect": [
          {"match": {"event": "SUN.SIDE8", "detail.valid": true}, "min": 1},
          {"none": {"event": "SUN.SIDE8", "detail.valid": false}}
        ]
      },
      {
        "id": "C2",
        "text": "solar_noon_hour конечен, лежит около 12 − lon/15 часов UTC и правильно сдвигается для восточной и западной долготы.",
        "expect": [
          {"match": {"event": "SUN.NOON_TIME", "detail.finite": true}, "min": 1},
          {"none": {"event": "SUN.NOON_TIME", "detail.finite": false}},
          {"match": {"event": "SUN.NOON_TIME", "detail.abs_error_hours": {"lt": 0.6}}, "min": 1},
          {"none": {"event": "SUN.NOON_TIME", "detail.shift_ok": false}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Профиль горизонта строится по азимутальным бинам как максимальный угол возвышения рельефа; пустоты DEM (NaN) пропускаются, направление на восток соответствует восточной оси сетки, число бинов по умолчанию/при bins=72 равно 72.",
    "source": "src/geosite/sun.py (horizon_profile); docs/calc/sun.md H2",
    "claims": [
      {
        "id": "C1",
        "text": "Профиль горизонта непуст, все его значения конечны.",
        "expect": [
          {"match": {"event": "SUN.HORIZON", "detail.nonempty": true, "detail.all_finite": true}, "min": 1},
          {"none": {"event": "SUN.HORIZON", "detail.all_finite": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Профиль с 72 бинами содержит 72 значения.",
        "expect": [
          {"match": {"event": "SUN.HORIZON", "detail.n_bins": 72}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Стена на востоке поднимает восточный бин и не поднимает западный.",
        "expect": [
          {"match": {"event": "SUN.HORIZON", "detail.east_gt2": true, "detail.west_zero": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "NaN-участки DEM не дают бесконечных или NaN значений профиля.",
        "expect": [
          {"match": {"event": "SUN.HORIZON", "detail.grid_has_nan": true, "detail.all_finite": true}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Если все точки рельефа ниже участка, максимальный угол горизонта должен быть отрицательным, а не подменяться нулём.",
        "expect": [
          {"match": {"event": "SUN.HORIZON", "detail.terrain_all_below": true}, "min": 1},
          {"none": {"event": "SUN.HORIZON", "detail.terrain_all_below": true, "detail.max_lt_zero": false}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Годовое прямое солнечное освещение считается по 8 секторам с учётом профиля горизонта; без DEM рельеф не мешает, blocked_hours=0 и dem_layer=null; положительный профиль отнимает соответствующие часы; сумма видимых и заблокированных часов согласуется с астрономическим total_hours.",
    "source": "src/geosite/sun.py (illumination); docs/calc/sun.md H2",
    "claims": [
      {
        "id": "C1",
        "text": "В каждом результате восемь секторов, часы неотрицательны и баланс видимых, заблокированных и полных часов соблюдён.",
        "expect": [
          {"match": {"event": "SUN.ILLUM", "detail.valid": true}, "min": 1},
          {"none": {"event": "SUN.ILLUM", "detail.valid": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Без профиля DEM горизонт не применяется: dem_layer отсутствует, blocked_hours=0, астрономических часов больше 4000.",
        "expect": [
          {"match": {"event": "SUN.ILLUM", "detail.profile_kind": "none", "detail.dem_is_none": true, "detail.blocked_zero": true, "detail.total_gt4000": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Нулевой профиль не блокирует солнце и даёт более 4000 астрономических часов.",
        "expect": [
          {"match": {"event": "SUN.ILLUM", "detail.profile_kind": "zero", "detail.blocked_zero": true, "detail.total_gt4000": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Профиль, закрывающий весь небосвод, блокирует практически все часы выше горизонта.",
        "expect": [
          {"match": {"event": "SUN.ILLUM", "detail.profile_kind": "high", "detail.visible_sum_lt1": true, "detail.blocked_gt4000": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Блок sun пакета содержит полудни, сторону полудня, счёт дней и освещённость; без DEM освещённость имеет dem_layer=null; при переданном профиле DEM слой горизонта сохраняется в результате.",
    "source": "src/geosite/sun.py (block); docs/calc/sun.md H2; tests/test_sun.py",
    "claims": [
      {
        "id": "C1",
        "text": "Результат block содержит обязательные поля, три полудня и согласованный счёт дней.",
        "expect": [
          {"match": {"event": "SUN.BLOCK", "detail.has_required": true, "detail.noons_three": true, "detail.days_sum_365": true}, "min": 1},
          {"none": {"event": "SUN.BLOCK", "detail.has_required": false}}
        ]
      },
      {
        "id": "C2",
        "text": "Для Сиднея без DEM полдень на севере, дней с южным полуднем нет, слой горизонта null.",
        "expect": [
          {"match": {"event": "SUN.BLOCK", "detail.city": "sydney", "detail.side8": "N", "detail.days_south": 0, "detail.illum_dem_none": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При переданном DEM-профиле с указанным слоем dsm_smoothed он отражается в illumination.dem_layer.",
        "expect": [
          {"match": {"event": "SUN.BLOCK", "detail.city": "london", "detail.illum_dem": "dsm_smoothed"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Сборка пакета пишет site_pack.json со схемой site_pack/2 и 24 секторами, а также схемы figures/rose24.svg и figures/horizon.svg.",
    "source": "README.md (Что делает, Использование); tests/test_pack.py (test_pack_roundtrip)",
    "claims": [
      {
        "id": "C1",
        "text": "Записанный site_pack.json имеет схему site_pack/2 и ровно 24 сектора.",
        "expect": [
          {"match": {"event": "PACK.BUILD", "detail.schema_ok": true, "detail.sectors24": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Пакет и обе обещанные схемы роза/горизонт существуют на диске.",
        "expect": [
          {"match": {"event": "PACK.BUILD", "detail.site_pack_exists": true, "detail.rose_exists": true, "detail.horizon_exists": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Блок algo пакета содержит версии, совпадающие с ALGO модулей кода (I-11).",
    "source": "docs/calc/invariants.md I-11; tests/test_pack.py (test_algo_is_built_from_module_versions)",
    "claims": [
      {
        "id": "C1",
        "text": "algo в записанном пакете совпадает с ALGO модуля geosite.pack.",
        "expect": [
          {"match": {"event": "PACK.BUILD", "detail.algo_ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Поля с эвристикой сопровождаются парной уверенностью: flow_chosen — flow_confidence, water_mouth.closure_index и enclosure — closure_confidence (I-10).",
    "source": "docs/calc/invariants.md I-10; tests/test_pack.py (test_mouth_confidence_reaches_pack)",
    "claims": [
      {
        "id": "C1",
        "text": "У водных врат с closure_index/enclosure присутствует closure_confidence.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.pair_ok": true}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.pair_ok": false}}
        ]
      },
      {
        "id": "C2",
        "text": "У выбранного направления течения present flow_confidence.",
        "expect": [
          {"match": {"event": "WATER.FLOW", "detail.pair_ok": true}, "min": 1},
          {"none": {"event": "WATER.FLOW", "detail.pair_ok": false}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Геоданные не присваивают имена школ и духов: блок sun и пакет используют нейтральные стороны back/front/left/right и не содержат названий 青龍/白虎/玄武/朱雀, dragon, tiger, фэншуй.",
    "source": "docs/calc/sun.md H4; src/geosite/sun.py; tests/test_pack.py; tests/test_sun.py",
    "claims": [
      {
        "id": "C1",
        "text": "Результат sun.block свободен от школьных имён и толкований.",
        "expect": [
          {"match": {"event": "SUN.BLOCK", "detail.school_free": true}, "min": 1},
          {"none": {"event": "SUN.BLOCK", "detail.school_free": false}}
        ]
      },
      {
        "id": "C2",
        "text": "В пакете four_spirits использует нейтральные имена и не содержит старых dragon/tiger/tortoise/bird.",
        "expect": [
          {"match": {"event": "PACK.BUILD", "detail.neutral_spirit_names": true}, "min": 1},
          {"none": {"event": "PACK.BUILD", "detail.neutral_spirit_names": false}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "I-07a: видимое линейное русло ближе 3 км, не петля, с длиной в круге 2 км не меньше 500 м и углом между входом и выходом не меньше 30°, не может иметь одинаковые in_mountain и out_mountain.",
    "source": "docs/calc/invariants.md I-07а",
    "claims": [
      {
        "id": "C1",
        "text": "Среди проверенных водных объектов нет нарушения I-07a.",
        "expect": [
          {"match": {"event": "WATER.I07", "detail.checked": true}, "min": 1},
          {"none": {"event": "WATER.I07", "detail.violation": true}}
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from __future__ import annotations

import json
import math
import os

from probe import emit


def _get(obj, name, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _finite(v):
    try:
        f = float(v)
    except Exception:
        return None
    return f if math.isfinite(f) else None


def _city(lat, lon):
    try:
        lat = float(lat)
        lon = float(lon)
    except Exception:
        return "other"
    if abs(lat - 51.5138) < 0.08 and abs(lon + 0.0984) < 0.15:
        return "london"
    if abs(lat + 33.8568) < 0.12 and abs(lon - 151.2153) < 0.25:
        return "sydney"
    if abs(lat - 1.3521) < 0.12 and abs(lon - 103.8198) < 0.25:
        return "singapore"
    if abs(lat - 64.1466) < 0.15 and abs(lon + 21.9426) < 0.25:
        return "reykjavik"
    return "other"


def _looks_like_metric(x):
    if isinstance(x, dict):
        return "kind" in x or "nearest_m" in x
    return hasattr(x, "kind") or hasattr(x, "nearest_m")


def _find_metrics(value, depth=0):
    if value is None or depth > 4:
        return None
    if isinstance(value, (list, tuple)):
        if value and any(_looks_like_metric(x) for x in value):
            return list(value)
        for item in value:
            found = _find_metrics(item, depth + 1)
            if found is not None:
                return found
        return None
    if isinstance(value, dict):
        for key in ("metrics", "water_metrics", "objects", "objs", "items", "args", "kwargs"):
            if key in value:
                found = _find_metrics(value[key], depth + 1)
                if found is not None:
                    return found
        for item in value.values():
            found = _find_metrics(item, depth + 1)
            if found is not None:
                return found
        return None
    if _looks_like_metric(value):
        return [value]
    return None


def _emit_i07(metrics):
    if metrics is None:
        return
    try:
        items = list(metrics)
    except Exception:
        return
    for m in items:
        kind = _get(m, "kind")
        geom = _get(m, "geom")
        if geom is not None:
            is_line = (geom == "line")
        else:
            is_line = kind in {"river", "stream", "canal", "drain", "ditch", "waterway", "culvert"}

        visible = _get(m, "visible", None)
        hidden_share = _finite(_get(m, "hidden_share", None))
        hidden = (visible is False) or (hidden_share is not None and hidden_share >= 0.8) \
            or kind == "culvert"

        nearest = _finite(_get(m, "nearest_m", None))
        loop_obj = _get(m, "loop", None)
        bend_kind = _get(m, "bend_kind", None)
        is_loop = (loop_obj is not None) or (bend_kind == "loop")
        length = _finite(_get(m, "length_2km_m", None))
        angle = _finite(_get(m, "crossing_angle_deg", None))
        inm = _get(m, "in_mountain", None)
        outm = _get(m, "out_mountain", None)

        applicable = bool(
            is_line and not hidden and nearest is not None and nearest < 3000.0
            and not is_loop and length is not None and length >= 500.0
            and angle is not None and angle >= 30.0
            and inm is not None and outm is not None
        )
        violation = bool(applicable and inm == outm)
        emit(
            "WATER.I07",
            req=["REQ-0010"],
            detail={
                "checked": True,
                "applicable": applicable,
                "violation": violation,
                "kind": str(kind or ""),
                "nearest_m": nearest if nearest is not None else -1.0,
                "length_2km_m": length if length is not None else -1.0,
                "angle_deg": angle if angle is not None else -1.0,
            },
        )


def prove_noons(args, result):
    rows = list(result or [])
    lat, lon = args.get("lat"), args.get("lon")
    city = _city(lat, lon)
    valid_all = True
    names = set()
    for row in rows:
        if not isinstance(row, dict):
            valid_all = False
            continue
        event_name = str(row.get("event", ""))
        names.add(event_name)
        alt = _finite(row.get("altitude_deg"))
        az = _finite(row.get("azimuth_deg"))
        utc = _finite(row.get("utc_hour"))
        side = row.get("side8")
        mountain = row.get("mountain")
        ok = (
            alt is not None and -90.0 <= alt <= 90.0
            and az is not None and 0.0 <= az < 360.000001
            and utc is not None and 0.0 <= utc <= 24.000001
            and isinstance(side, str) and len(side) > 0
            and isinstance(mountain, str) and len(mountain) > 0
        )
        valid_all = valid_all and ok
        emit(
            "SUN.NOON_ROW",
            req=["REQ-0001"],
            detail={
                "city": city,
                "event": event_name,
                "altitude_deg": alt if alt is not None else 0.0,
                "azimuth_deg": az if az is not None else 0.0,
                "utc_hour": utc if utc is not None else 0.0,
                "side8": str(side or ""),
                "mountain": str(mountain or ""),
                "valid": bool(ok),
            },
        )
    has_three = names == {"june_solstice", "december_solstice", "equinox"} and len(rows) == 3
    emit(
        "SUN.NOONS",
        req=["REQ-0001"],
        detail={"has_three": bool(has_three), "valid": bool(valid_all and has_three)},
    )


def prove_noon_side(args, result):
    result = result or {}
    lat, lon = args.get("lat"), args.get("lon")
    city = _city(lat, lon)
    days_n = int(result.get("days_noon_north", -1))
    days_s = int(result.get("days_noon_south", -1))
    by_side = result.get("by_side8") or {}
    try:
        by_values = [int(v) for v in by_side.values()]
        by_sum = sum(by_values)
    except Exception:
        by_values = []
        by_sum = -1
    side = result.get("side8")
    mountain = result.get("mountain")
    if by_side and by_values:
        max_count = max(by_values)
        argmax = {k for k, v in by_side.items() if int(v) == max_count}
        side_is_max = side in argmax
    else:
        side_is_max = False
    valid = (
        days_n >= 0 and days_s >= 0 and days_n + days_s == 365
        and by_sum == 365 and bool(side_is_max)
        and isinstance(mountain, str) and len(mountain) > 0
    )
    emit(
        "SUN.NOON_SIDE",
        req=["REQ-0001"],
        detail={
            "city": city,
            "days_north": days_n,
            "days_south": days_s,
            "days_sum": days_n + days_s,
            "by_side_sum": by_sum,
            "side8": str(side or ""),
            "mountain": str(mountain or ""),
            "side_is_argmax": bool(side_is_max),
            "balance_ok": bool(abs(days_n - days_s) < 30),
            "valid": bool(valid),
        },
    )


def prove_side8(args, result):
    az = args.get("azimuth_deg")
    if type(az) is not int:
        return
    labels = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
    center = {"N": 0.0, "NE": 45.0, "E": 90.0, "SE": 135.0,
              "S": 180.0, "SW": 225.0, "W": 270.0, "NW": 315.0}
    val = str(result or "")
    ok = val in labels
    if ok:
        diff = abs(((float(az) % 360.0) - center[val] + 180.0) % 360.0 - 180.0)
        ok = diff <= 22.5 + 1e-9
    emit("SUN.SIDE8", req=["REQ-0002"],
         detail={"azimuth_deg": float(az % 360), "side8": val, "valid": bool(ok)})


def prove_solar_noon(args, result):
    lat = _finite(args.get("lat"))
    lon = _finite(args.get("lon"))
    hour = _finite(result)
    if lat is None or lon is None or hour is None:
        return
    if abs(lat) > 1e-9 or abs(abs(lon) - 30.0) > 1e-9:
        return
    expected = 12.0 - lon / 15.0
    err = abs(hour - expected)
    emit(
        "SUN.NOON_TIME",
        req=["REQ-0002"],
        detail={
            "lon": lon,
            "hour_utc": hour,
            "expected_hour": expected,
            "abs_error_hours": err,
            "finite": True,
            "shift_ok": bool(err <= 0.6),
        },
    )


def _grid_stats(grid):
    data = _get(grid, "data", None)
    if data is None:
        return False, None
    try:
        import numpy as np
        arr = np.asarray(data, dtype=float)
        finite = arr[np.isfinite(arr)]
        has_nan = bool(np.any(~np.isfinite(arr)))
        mx = float(finite.max()) if finite.size else None
        return has_nan, mx
    except Exception:
        return False, None


def prove_horizon_profile(args, result):
    vals_raw = list(result or [])
    vals = []
    all_finite = True
    for v in vals_raw:
        f = _finite(v)
        if f is None:
            all_finite = False
        else:
            vals.append(f)
    nonempty = len(vals_raw) > 0
    n_bins = len(vals_raw)
    if vals:
        min_ang = min(vals)
        max_ang = max(vals)
        max_lt_zero = max_ang < -1e-9
    else:
        min_ang = 0.0
        max_ang = 0.0
        max_lt_zero = False

    z0 = _finite(args.get("z0"))
    has_nan, data_max = _grid_stats(args.get("grid"))
    terrain_all_below = bool(
        z0 is not None and data_max is not None and data_max < z0 - 1e-9
    )
    east_gt2 = bool(n_bins > 18 and vals and vals[18] > 2.0)
    west_zero = bool(n_bins > 54 and vals and abs(vals[54]) < 1e-9)
    emit(
        "SUN.HORIZON",
        req=["REQ-0003"],
        detail={
            "nonempty": bool(nonempty),
            "n_bins": int(n_bins),
            "all_finite": bool(all_finite),
            "min_angle_deg": float(min_ang),
            "max_angle_deg": float(max_ang),
            "max_lt_zero": bool(max_lt_zero),
            "grid_has_nan": bool(has_nan),
            "terrain_all_below": bool(terrain_all_below),
            "east_gt2": bool(east_gt2),
            "west_zero": bool(west_zero),
        },
    )


def prove_illumination(args, result):
    result = result or {}
    profile = args.get("profile", None)
    profile_kind = "none"
    if profile is not None:
        try:
            pv = [float(x) for x in profile]
            if pv and all(abs(x) < 1e-9 for x in pv):
                profile_kind = "zero"
            elif pv and all(x >= 89.0 for x in pv):
                profile_kind = "high"
            else:
                profile_kind = "other"
        except Exception:
            profile_kind = "other"

    hb = result.get("hours_by_side") or {}
    eight = isinstance(hb, dict) and len(hb) == 8
    vals = []
    finite_hours = True
    nonneg = True
    for v in (hb.values() if isinstance(hb, dict) else []):
        f = _finite(v)
        if f is None:
            finite_hours = False
        else:
            vals.append(f)
            if f < 0.0:
                nonneg = False
    sumh = sum(vals) if vals else 0.0
    total = _finite(result.get("total_hours"))
    blocked = _finite(result.get("blocked_hours"))
    total_f = total if total is not None else 0.0
    blocked_f = blocked if blocked is not None else 0.0
    dem = result.get("dem_layer", None)
    balance_ok = bool(
        total is not None and blocked is not None
        and abs((sumh + blocked_f) - total_f) <= 1.2
    )
    valid = bool(
        eight and finite_hours and nonneg and total is not None and total > 0.0
        and blocked is not None and balance_ok
    )
    emit(
        "SUN.ILLUM",
        req=["REQ-0004"],
        detail={
            "profile_kind": profile_kind,
            "valid": valid,
            "eight_sides": bool(eight),
            "hours_sum": float(sumh),
            "total_hours": float(total_f),
            "blocked_hours": float(blocked_f),
            "total_gt4000": bool(total_f > 4000.0),
            "blocked_gt4000": bool(blocked_f > 4000.0),
            "blocked_zero": bool(blocked is not None and abs(blocked_f) < 1e-9),
            "visible_sum_lt1": bool(sumh < 1.0),
            "dem_is_none": bool(dem is None),
            "dem_layer": "" if dem is None else str(dem),
        },
    )


def prove_block(args, result):
    result = result or {}
    required = (
        "source", "latitude_abs", "noons", "noon_side",
        "days_noon_north", "days_noon_south", "by_side8", "illumination",
    )
    has_required = all(k in result for k in required) if isinstance(result, dict) else False
    noons = result.get("noons") if isinstance(result, dict) else None
    noons_three = isinstance(noons, list) and len(noons) == 3
    dn = int(result.get("days_noon_north", 0)) if isinstance(result, dict) else 0
    ds = int(result.get("days_noon_south", 0)) if isinstance(result, dict) else 0
    noon_side = result.get("noon_side") or {}
    illum = result.get("illumination") or {}
    dem = illum.get("dem_layer", None) if isinstance(illum, dict) else None
    text = str(result)
    forbidden = ("青龍", "白虎", "玄武", "朱雀", "dragon", "tiger", "风水", "фэншуй")
    school_free = not any(word in text for word in forbidden)
    lat, lon = args.get("lat"), args.get("lon")
    emit(
        "SUN.BLOCK",
        req=["REQ-0005", "REQ-0009"],
        detail={
            "city": _city(lat, lon),
            "has_required": bool(has_required),
            "noons_three": bool(noons_three),
            "days_sum_365": bool(dn + ds == 365),
            "days_north": dn,
            "days_south": ds,
            "side8": str((noon_side or {}).get("side8", "")) if isinstance(noon_side, dict) else "",
            "illum_dem_none": bool(dem is None),
            "illum_dem": "" if dem is None else str(dem),
            "school_free": bool(school_free),
        },
    )


def prove_build_pack(args, result):
    out_dir = args.get("out_dir")
    payload = {}
    base = None
    try:
        if out_dir is not None:
            base = os.fspath(out_dir)
            path = os.path.join(base, "site_pack.json")
            if os.path.isfile(path):
                with open(path, "r", encoding="utf-8") as fh:
                    payload = json.load(fh)
    except Exception:
        payload = {}

    schema_ok = (
        payload.get("schema") == "site_pack/2"
        or payload.get("schema_id") == "site_pack/2"
    )
    sectors = payload.get("sectors") or []
    sectors24 = isinstance(sectors, list) and len(sectors) == 24

    site_pack_exists = False
    rose_exists = False
    horizon_exists = False
    if base is not None:
        site_pack_exists = os.path.isfile(os.path.join(base, "site_pack.json"))
        rose_exists = os.path.isfile(os.path.join(base, "figures", "rose24.svg"))
        horizon_exists = os.path.isfile(os.path.join(base, "figures", "horizon.svg"))

    spirits = payload.get("four_spirits") or {}
    neutral = False
    if isinstance(spirits, dict):
        keys = set(spirits.keys())
        required = {"back", "front", "left", "right", "left_vs_right"}
        old = {"tortoise", "bird", "dragon", "tiger", "dragon_vs_tiger"}
        neutral = required.issubset(keys) and not (keys & old)

    algo_ok = False
    algo = payload.get("algo")
    try:
        import geosite.pack as pack_mod
        expected = getattr(pack_mod, "ALGO", None)
        algo_ok = isinstance(algo, dict) and isinstance(expected, dict) and algo == expected
    except Exception:
        algo_ok = False

    emit(
        "PACK.BUILD",
        req=["REQ-0006", "REQ-0007", "REQ-0009"],
        detail={
            "schema_ok": bool(schema_ok),
            "sectors24": bool(sectors24),
            "site_pack_exists": bool(site_pack_exists),
            "rose_exists": bool(rose_exists),
            "horizon_exists": bool(horizon_exists),
            "neutral_spirit_names": bool(neutral),
            "algo_ok": bool(algo_ok),
        },
    )


def prove_to_objects(args, result):
    metrics = _find_metrics(args)
    _emit_i07(metrics)
    objects = result or []
    try:
        items = list(objects)
    except Exception:
        items = []
    for obj in items:
        mouth = _get(obj, "water_mouth", None)
        if mouth is not None:
            ci = _get(mouth, "closure_index", None)
            encl = _get(mouth, "enclosure", None)
            conf = _get(mouth, "closure_confidence", None)
            if ci is not None or encl is not None:
                pair_ok = ((ci is None) or (conf is not None)) and ((encl is None) or (conf is not None))
                emit(
                    "WATER.MOUTH",
                    req=["REQ-0008"],
                    detail={
                        "has_closure_index": bool(ci is not None),
                        "has_enclosure": bool(encl is not None),
                        "has_confidence": bool(conf is not None),
                        "pair_ok": bool(pair_ok),
                    },
                )
        flow = _get(obj, "flow_chosen", None)
        if flow is not None:
            fconf = _get(obj, "flow_confidence", None)
            emit(
                "WATER.FLOW",
                req=["REQ-0008"],
                detail={
                    "has_flow_chosen": True,
                    "has_confidence": bool(fconf is not None),
                    "pair_ok": bool(fconf is not None),
                },
            )


def prove_measure_water(args, result):
    _emit_i07(result)


PROVE = {
    "geosite.sun:noons": prove_noons,
    "geosite.sun:noon_side": prove_noon_side,
    "geosite.sun:side8": prove_side8,
    "geosite.sun:solar_noon_hour": prove_solar_noon,
    "geosite.sun:horizon_profile": prove_horizon_profile,
    "geosite.sun:illumination": prove_illumination,
    "geosite.sun:block": prove_block,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water:measure_water": prove_measure_water,
}
>>>
<<<FILE test_scenario.py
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
    transform = Affine(res, 0, 0, 0, -res, size * res)
    return DemGrid(data, transform, "EPSG:32630", res)


def test_sun_scenario_noon_facts():
    sun.noons(*LONDON, year=2026)
    sun.noons(*SYDNEY, year=2026)
    sun.noon_side(*LONDON, year=2026)
    sun.noon_side(*SYDNEY, year=2026)
    sun.noon_side(*SINGAPORE, year=2026)
    sun.position(*LONDON, 172, 12.0)


def test_sun_scenario_helpers():
    sun.side8(0)
    sun.side8(45)
    sun.side8(90)
    sun.side8(350)
    sun.solar_noon_hour(0.0, 30.0, 172)
    sun.solar_noon_hour(0.0, -30.0, 172)


def test_sun_scenario_horizon_and_voids():
    g = _grid(0.0)
    sun.horizon_profile(g, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)

    walled = _grid(0.0)
    for col in (80, 85):
        walled.data[:, col] = 200.0
    sun.horizon_profile(walled, 6000.0, 6000.0, 0.0, max_km=4.0, bins=72)

    holes = _grid(0.0)
    holes.data[:, 90:] = np.nan
    sun.horizon_profile(holes, 3000.0, 3000.0, 0.0, max_km=4.0, bins=72)

    elevated_site = _grid(0.0)
    sun.horizon_profile(elevated_site, 6000.0, 6000.0, 100.0, max_km=1.0, bins=72)


def test_sun_scenario_illumination():
    flat_profile = [0.0] * 72
    high_profile = [90.0] * 72
    sun.illumination(*LONDON, flat_profile, step_min=20, year=2026)
    sun.illumination(*LONDON, high_profile, step_min=20, year=2026)
    sun.illumination(*LONDON, None, step_min=20, year=2026)


def test_sun_scenario_block_with_dem():
    g = _grid(0.0)
    sun.block(
        *LONDON,
        grid=g,
        x0=6000.0,
        y0=6000.0,
        z0=0.0,
        max_km=4.0,
        year=2026,
        layer="dsm_smoothed",
    )
>>>
<<<FILE bugs.json
{
  "REQ-0003#C5": "horizon_profile инициализирует максимум лучом 0.0 и обновляет его только при angle > best, поэтому при участке выше всей окружающей местности (все валидные высоты ниже z0) возвращает 0° вместо отрицательного максимального угла горизонта; это расходится с обещанием «максимум (высота − высота участка) / расстояние»."
}
>>>
