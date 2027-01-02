<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 56941, "completion_tokens": 31452, "total_tokens": 88393, "prompt_tokens_details": {"cached_tokens": 44032}, "completion_tokens_details": {"reasoning_tokens": 18754}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.04187929, "allowance": 0.02512758, "tokens": {"input": 12909, "output": 31452, "reasoning": 18754, "cache_read": 44032, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Скрытая вода: теги culvert/covered/underground определяют подземный водоток; водоток, скрытый на 80% и более, не считается видимым и получает kind culvert, когда скрыт целиком.",
    "source": "README.md, раздел «Вода», строка «Скрытая вода»; src/geosite/water.py: is_hidden, measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "is_hidden возвращает истину для tunnel=culvert, covered=yes и location=underground и ложь для открытой воды.",
        "expect": [
          {"match": {"event": "WATER.IS_HIDDEN", "detail.actual": true}, "min": 1},
          {"none": {"event": "WATER.IS_HIDDEN", "detail.violation": true}}
        ]
      },
      {
        "id": "C2",
        "text": "При hidden_share >= 0.8 запись воды не видима; полностью скрытый водоток имеет kind=culvert.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.hidden_share_ge_08": true}, "min": 1},
          {"none": {"event": "WATER.METRIC", "detail.hidden_violation": true}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Куски одной реки с нормализованно совпадающим именем (включая River X / The X) склеиваются по ближайшим концам, если разрыв не больше 150 м; куски дальше 150 м и разные имена не склеиваются.",
    "source": "README.md, раздел «Вода» о склейке ways; src/geosite/water.py: merge_by_name",
    "claims": [
      {
        "id": "C1",
        "text": "Связные по концам куски одной реки не остаются разбитыми на лишние линии.",
        "expect": [
          {"none": {"event": "WATER.MERGE", "detail.extra_lines": {"gt": 0}}}
        ]
      },
      {
        "id": "C2",
        "text": "Несвязные куски и разные имена не склеиваются в меньшее число линий, чем допускают концы.",
        "expect": [
          {"none": {"event": "WATER.MERGE", "detail.missing_lines": {"gt": 0}}}
        ]
      },
      {
        "id": "C3",
        "text": "Есть подтверждённый случай успешной склейки нескольких кусков в одну линию.",
        "expect": [
          {"match": {"event": "WATER.MERGE", "detail.joined_multipiece": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Направление течения выбирается пятью правилами; в результате всегда есть flow_chosen, flow_rule и flow_confidence; правило 4 означает конфликт DEM и OSM, даёт low-уверенность и выбирает OSM; знак уклона DEM согласован с flow_dem_dir.",
    "source": "README.md, раздел «Вода», строка «Направление течения»",
    "claims": [
      {
        "id": "C1",
        "text": "Поля правила течения присутствуют и внутренне согласованы для каждого измеренного водотока.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.flow_rule_valid": true}, "min": 1},
          {"none": {"event": "WATER.METRIC", "detail.flow_violation": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Правило 4 (конфликт) всегда имеет confidence=low и выбирает OSM-направление.",
        "expect": [
          {"none": {"event": "WATER.METRIC", "detail.rule4_violation": true}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Изгиб определяется стороной участка относительно центра кривизны (inner/outer), радиус измеряется в метрах; прямой участок у участка — радиус больше 5 км или кривизна не определена.",
    "source": "README.md, раздел «Вода», строки «Обнимает или отворачивается» и «Прямой участок у участка»",
    "claims": [
      {
        "id": "C1",
        "text": "straight_at_site соответствует порогу радиуса 5 км для воды в пределах 2 км от участка.",
        "expect": [
          {"none": {"event": "WATER.METRIC", "detail.straight_violation": true}}
        ]
      },
      {
        "id": "C2",
        "text": "bend принимает только значения inner, outer или null.",
        "expect": [
          {"none": {"event": "WATER.METRIC", "detail.bend_invalid": true}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Петля задаётся отношением длины по руслу к разрыву при разнесении по длине не менее 1.5 км; петлёй считается только участок при ratio >= 3 и нахождении участка внутри контура (site_inside), иначе bend_kind=bend. В результате петли присутствует site_inside.",
    "source": "README.md, раздел «Вода», строки «Петля или изгиб» и «Излучина»",
    "claims": [
      {
        "id": "C1",
        "text": "У найденной пары gap/along/ratio согласованы и along не меньше 1500 м.",
        "expect": [
          {"none": {"event": "WATER.LOOP", "detail.found": true, "detail.ratio_violation": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Петля не должна обнаруживаться, когда участок находится снаружи контура петли.",
        "expect": [
          {"none": {"event": "WATER.LOOP", "detail.loop_outside": true}}
        ]
      },
      {
        "id": "C3",
        "text": "В описании петли присутствует поле site_inside.",
        "expect": [
          {"match": {"event": "WATER.LOOP", "detail.found": true, "detail.has_site_inside": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Если участок снаружи контура, bend_kind не может быть loop.",
        "expect": [
          {"none": {"event": "WATER.METRIC", "detail.loop_bend_outside_violation": true}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Водные врата: enclosure = mean(бортов)/(width/2), closure_index = enclosure/(1+enclosure) в [0,1); при двух упёршихся сторонах closure_index=null и closure_reason=flat_valley; width_capped соответствует ненулевому capped_sides; closure_confidence всегда пишется и равна low при упоре или enclosure<0.05, high при enclosure>=0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md; docs/calc/invariants.md I-10",
    "claims": [
      {
        "id": "C1",
        "text": "Формулы enclosure и closure_index и диапазон closure_index соблюдаются.",
        "expect": [
          {"none": {"event": "WATER.MOUTH", "detail.present": true, "detail.formula_violation": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Флаг width_capped и причина flat_valley при двух упорах согласованы с capped_sides.",
        "expect": [
          {"none": {"event": "WATER.MOUTH", "detail.present": true, "detail.cap_violation": true}}
        ]
      },
      {
        "id": "C3",
        "text": "closure_confidence присутствует у каждого результата водных врат.",
        "expect": [
          {"match": {"event": "WATER.MOUTH", "detail.present": true}, "min": 1},
          {"none": {"event": "WATER.MOUTH", "detail.present": true, "detail.confidence_missing": true}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Видимость ухода воды считается прямой видимостью по рельефу из точки участка с глазом 2 м; профиль не начинается вне сетки вместо участка.",
    "source": "README.md, раздел «Вода», строка «Видимость ухода воды»; docs/calc/water_mouth.md",
    "claims": [
      {
        "id": "C1",
        "text": "Линия видимости не начинается в точке вне DEM, где значение рельефа отсутствует.",
        "expect": [
          {"none": {"event": "WATER.LOS", "detail.start_value_nan": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Для линии видимости используется высота глаза 2 м.",
        "expect": [
          {"match": {"event": "WATER.LOS", "detail.eye_m": {"eq": 2.0}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Приливность определяется тегом OSM tidal у куска той же реки (включая алиасы имени), а при отсутствии тега — таблицей; без данных остаётся null.",
    "source": "README.md, раздел «Вода», строка «Приливность»; src/geosite/water.py: _resolve_tidal_by_tags",
    "claims": [
      {
        "id": "C1",
        "text": "Если у куска той же нормализованной реки есть тег tidal=yes/no, итоговый tidal совпадает с ним.",
        "expect": [
          {"none": {"event": "WATER.TIDAL", "detail.mismatch": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Проверка тегов приливности реально выполнялась хотя бы для одного водотока.",
        "expect": [
          {"match": {"event": "WATER.TIDAL", "detail.checked": {"gte": 1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "В water.geojson геометрия с тем же id, что у объекта воды в пакете, должна быть геометрией именно этого объекта, а не соседнего.",
    "source": "README.md, раздел «Вода» о water.geojson; src/geosite/cli.py: комментарий W7 в _measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "Минимальное расстояние от участка до геометрии совпадает с nearest_m объекта.",
        "expect": [
          {"none": {"event": "CLI.WATER", "detail.geometry_mismatch_count": {"gt": 0}}}
        ]
      },
      {
        "id": "C2",
        "text": "У каждого объекта воды есть геометрия с его id.",
        "expect": [
          {"none": {"event": "CLI.WATER", "detail.geometry_missing_count": {"gt": 0}}}
        ]
      },
      {
        "id": "C3",
        "text": "Сценарий измерения воды содержит как минимум два объекта для сопоставления геометрий.",
        "expect": [
          {"match": {"event": "CLI.WATER", "detail.water_count": {"gte": 2}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Слияния — это пересечения или общие узлы разных водотоков; для каждого указываются расстояние и гора, расстояние не превышает радиус поиска.",
    "source": "README.md, раздел «Вода», строка «Слияния»; src/geosite/water.py: find_confluences",
    "claims": [
      {
        "id": "C1",
        "text": "Все записи слияний полны и лежат в пределах заданного радиуса.",
        "expect": [
          {"none": {"event": "WATER.CONFLUENCE", "detail.invalid_count": {"gt": 0}}}
        ]
      },
      {
        "id": "C2",
        "text": "В тестах действительно найдено хотя бы одно слияние.",
        "expect": [
          {"match": {"event": "WATER.CONFLUENCE", "detail.total_links": {"gte": 1}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Ось по модели при отсутствии фасада направлена фасадом противоположно главной возвышенности мезо-охвата (кольцо 2–8 км).",
    "source": "README.md, раздел «Использование»: модель оси; src/geosite/cli.py: _model_facing",
    "claims": [
      {
        "id": "C1",
        "text": "Фасад по модели ровно противоположен направлению на сектор с максимальным превышением в кольце 2–8 км.",
        "expect": [
          {"match": {"event": "CLI.MODEL_FACING", "detail.diff_deg": {"gte": 0}}, "min": 1},
          {"none": {"event": "CLI.MODEL_FACING", "detail.diff_deg": {"gt": 0.1}}}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "В результате измерения воды одна река даёт одну запись, а список отсортирован по nearest_m.",
    "source": "src/geosite/water.py: measure_water, _one_entry_per_name",
    "claims": [
      {
        "id": "C1",
        "text": "Среди итоговых записей нет повторяющихся имён/идентификаторов.",
        "expect": [
          {"none": {"event": "WATER.MEASURE", "detail.duplicate_names": {"gt": 0}}}
        ]
      },
      {
        "id": "C2",
        "text": "Итоговый список отсортирован по возрастанию nearest_m.",
        "expect": [
          {"none": {"event": "WATER.MEASURE", "detail.sort_violation": true}}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Поле flow_agree у конкретного водотока означает согласие DEM-направления и OSM-направления этого водотока; при отсутствии одного из направлений оно не подменяется общим порогом по всем way.",
    "source": "смысл пользовательского поля flow_agree в выводе geosite water; src/geosite/water.py: measure_feature, measure_water",
    "claims": [
      {
        "id": "C1",
        "text": "flow_agree каждого водотока не перезаписывается общим логическим порогом доли way.",
        "expect": [
          {"match": {"event": "WATER.MEASURE", "detail.flow_agree_checked": {"gte": 1}}, "min": 1},
          {"none": {"event": "WATER.MEASURE", "detail.flow_agree_violation": {"gt": 0}}}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Профиль водных врат строится поперёк течения в точке выхода воды, а не поперёк хорды от ближайшей к участку точки русла к точке выхода.",
    "source": "docs/calc/water_mouth.md, шаг 1; README.md, строка «Водные врата»",
    "claims": [
      {
        "id": "C1",
        "text": "Угол между направлением профиля и локальной касательной русла в точке выхода не превышает 15°.",
        "expect": [
          {"match": {"event": "WATER.METRIC", "detail.profile_angle_deg": {"gte": 0}}, "min": 1},
          {"none": {"event": "WATER.METRIC", "detail.profile_angle_deg": {"gt": 15}}}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from __future__ import annotations

import math
import numpy as np

from probe import emit


def _get(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _num(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _hidden_by_tags(tags: dict) -> bool:
    tags = tags or {}
    if str(tags.get("tunnel") or "").lower() == "culvert":
        return True
    if str(tags.get("covered") or "").lower() in {"yes", "culvert"}:
        return True
    return str(tags.get("location") or "").lower() == "underground"


def prove_is_hidden(args, result):
    tags = args.get("tags") or {}
    expected = _hidden_by_tags(tags)
    actual = bool(result)
    emit(
        "WATER.IS_HIDDEN",
        req=["REQ-0001"],
        detail={"actual": actual, "expected": expected, "violation": actual != expected},
    )


def prove_merge_by_name(args, result):
    from geosite import geo, hydronym

    features = list(args.get("features") or [])
    max_gap = _num(args.get("max_gap_m", 150.0), 150.0)
    eligible_kinds = {"river", "stream", "canal", "lake", "sea", "dock"}
    eligible = [f for f in features if _get(f, "kind") in eligible_kinds]

    groups = {}
    for idx, f in enumerate(eligible):
        name = None
        try:
            name = hydronym.normalize_name(_get(f, "name"))
        except Exception:
            name = None
        key = name or f"#{_get(f, 'osm_id', idx)}"
        groups.setdefault(key, []).append(f)

    def endpoints(f):
        coords = _get(f, "coords") or []
        if not coords:
            return []
        return [coords[0], coords[-1]]

    def hav(a, b):
        return geo.haversine_m(float(a[1]), float(a[0]), float(b[1]), float(b[0]))

    expected = 0
    for items in groups.values():
        n = len(items)
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        eps = [endpoints(f) for f in items]
        for i in range(n):
            for j in range(i + 1, n):
                linked = False
                for a in eps[i]:
                    for b in eps[j]:
                        if hav(a, b) <= max_gap + 1e-6:
                            linked = True
                            break
                    if linked:
                        break
                if linked:
                    union(i, j)
        expected += len({find(i) for i in range(n)})

    actual = len(result or [])
    extra = max(actual - expected, 0)
    missing = max(expected - actual, 0)
    joined_multipiece = len(eligible) > actual and extra == 0 and missing == 0
    emit(
        "WATER.MERGE",
        req=["REQ-0002"],
        detail={
            "input_count": len(eligible),
            "expected_lines": expected,
            "actual_lines": actual,
            "extra_lines": extra,
            "missing_lines": missing,
            "joined_multipiece": bool(joined_multipiece),
        },
    )


def prove_detect_loop(args, result):
    if result is None:
        emit("WATER.LOOP", req=["REQ-0005"], detail={"found": False})
        return

    gap = _num(_get(result, "gap_m"))
    along = _num(_get(result, "along_m"))
    ratio = _num(_get(result, "ratio"))
    is_loop = bool(_get(result, "is_loop", False))
    site_position = _get(result, "site_position")
    has_site_inside = isinstance(result, dict) and "site_inside" in result

    ratio_violation = False
    if gap <= 0.0:
        ratio_violation = True
    else:
        # gap_m и along_m округлены до 0.1 м, ratio — до 0.01.
        # Проверяем пересечение интервалов, а не точное равенство после округления:
        # при малом gap округление gap на 0.1 м сильно меняет along/gap.
        g_lo = max(gap - 0.051, 1e-9)
        g_hi = gap + 0.051
        a_lo = max(along - 0.051, 0.0)
        a_hi = along + 0.051
        r_min = a_lo / g_hi
        r_max = a_hi / g_lo
        r_lo = ratio - 0.011
        r_hi = ratio + 0.011
        ratio_violation = (r_hi < r_min) or (r_lo > r_max)

    along_ok = along >= 1499.9
    loop_outside = is_loop and site_position != "inside"

    emit(
        "WATER.LOOP",
        req=["REQ-0005"],
        detail={
            "found": True,
            "is_loop": is_loop,
            "site_position": site_position,
            "has_site_inside": bool(has_site_inside),
            "ratio_violation": bool(ratio_violation or not along_ok),
            "loop_outside": bool(loop_outside),
        },
    )


def _profile_angle(feature, site_xy, epsg, radius_m, flow_chosen):
    from geosite import water

    coords = _get(feature, "coords") or []
    if len(coords) < 2:
        return None
    pts = water.to_utm(list(coords), epsg) - site_xy
    infos = []
    for k in range(len(pts) - 1):
        a, b = pts[k], pts[k + 1]
        da = float(np.hypot(a[0], a[1]))
        db = float(np.hypot(b[0], b[1]))
        if (da - radius_m) * (db - radius_m) > 0:
            continue
        lo, hi = 0.0, 1.0
        sign_a = da - radius_m
        for _ in range(30):
            mid = (lo + hi) / 2.0
            m = a + (b - a) * mid
            dm = float(np.hypot(m[0], m[1]))
            if (dm - radius_m) * sign_a > 0:
                lo = mid
            else:
                hi = mid
        t = (lo + hi) / 2.0
        point = a + (b - a) * t
        tangent = b - a
        infos.append((point, tangent))
    if not infos:
        return None

    point, tangent = infos[0] if flow_chosen == "downstream_toward_start" else infos[-1]
    dists = water._segment_distances(pts, np.zeros(2))
    nearest_seg = int(np.argmin(dists))
    i = min(max(nearest_seg, 1), len(pts) - 2)
    chord = point - pts[i]
    nt = float(np.hypot(tangent[0], tangent[1]))
    nc = float(np.hypot(chord[0], chord[1]))
    if nt <= 1e-9 or nc <= 1e-9:
        return None
    cos_v = abs(float(np.dot(tangent, chord)) / (nt * nc))
    cos_v = max(0.0, min(1.0, cos_v))
    return round(float(math.degrees(math.acos(cos_v))), 1)


def prove_measure_feature(args, result):
    if result is None:
        return

    feature = args.get("feature")
    tags = _get(feature, "tags", {}) or {}
    hidden_attr = bool(_get(feature, "hidden", False))
    hidden_tag = _hidden_by_tags(tags)
    hidden_share = _get(feature, "hidden_share", None)
    hidden_share_ge_08 = hidden_share is not None and _num(hidden_share) >= 0.8

    kind = _get(result, "kind")
    kind_violation = (hidden_attr or hidden_tag) and kind != "culvert"
    visible_violation = hidden_share_ge_08 and _get(result, "visible") is not False
    hidden_violation = bool(kind_violation or visible_violation)

    nearest = _num(_get(result, "nearest_m"))
    radius = _get(result, "curvature_radius_m")
    straight_violation = False
    in_radius = _num(args.get("in_radius_m", 2000.0), 2000.0)
    if nearest < in_radius:
        expected_straight = radius is None or _num(radius) > 5000.0
        if bool(_get(result, "straight_at_site")) != expected_straight:
            straight_violation = True

    bend = _get(result, "bend")
    bend_invalid = bend not in {None, "inner", "outer"}

    loop = _get(result, "loop")
    site_position = _get(result, "site_position")
    bend_kind = _get(result, "bend_kind")
    loop_bend_outside_violation = bool(loop) and site_position != "inside" and bend_kind == "loop"

    rule = _get(result, "flow_rule")
    conf = _get(result, "flow_confidence")
    flow_osm = _get(result, "flow_osm_dir")
    flow_dem = _get(result, "flow_dem_dir")
    flow_chosen = _get(result, "flow_chosen")
    snr = _get(result, "dem_slope_snr")
    slope = _get(result, "dem_slope_m_per_km")

    flow_violation = False
    if not isinstance(rule, int) or rule < 0 or rule > 5:
        flow_violation = True
    if conf not in {"low", "medium", "high"}:
        flow_violation = True
    if rule == 3:
        if not (snr is not None and _num(snr) >= 3.0 and flow_dem == flow_osm
                and flow_chosen == flow_dem and conf == "high"):
            flow_violation = True
    if rule == 4:
        if not (snr is not None and _num(snr) >= 3.0 and flow_dem != flow_osm
                and flow_chosen == flow_osm and conf == "low"):
            flow_violation = True
    if rule == 2 and _get(result, "tidal") is True:
        if flow_chosen != flow_osm or conf != "medium":
            flow_violation = True
    if flow_dem is not None and slope is not None and abs(_num(slope)) > 1e-9:
        expected_dir = "downstream_toward_end" if _num(slope) < 0 else "downstream_toward_start"
        if flow_dem != expected_dir:
            flow_violation = True
    rule4_violation = bool(rule == 4 and flow_violation)

    mouth = _get(result, "water_mouth")
    mouth_conf_missing = bool(mouth) and (
        ("closure_index" in mouth) or ("enclosure" in mouth)
    ) and mouth.get("closure_confidence") is None

    profile_angle = None
    if mouth and args.get("grid") is not None:
        try:
            site_xy = np.asarray(args.get("site_xy"), dtype=float)
            profile_angle = _profile_angle(
                feature,
                site_xy,
                int(args.get("epsg")),
                _num(args.get("meso_radius_m", 8000.0), 8000.0),
                flow_chosen,
            )
        except Exception:
            profile_angle = None

    detail = {
        "hidden_share_ge_08": bool(hidden_share_ge_08),
        "hidden_violation": hidden_violation,
        "straight_violation": bool(straight_violation),
        "bend_invalid": bool(bend_invalid),
        "loop_bend_outside_violation": bool(loop_bend_outside_violation),
        "flow_violation": bool(flow_violation),
        "flow_rule_valid": bool(not flow_violation),
        "rule4_violation": rule4_violation,
        "mouth_present": bool(mouth),
        "mouth_conf_missing": bool(mouth_conf_missing),
    }
    if profile_angle is not None:
        detail["profile_angle_deg"] = profile_angle
    emit("WATER.METRIC", req=["REQ-0001", "REQ-0003", "REQ-0004", "REQ-0005", "REQ-0014"], detail=detail)


def prove_water_mouth(args, result):
    if result is None:
        emit("WATER.MOUTH", req=["REQ-0006"], detail={"present": False})
        return

    width = _num(_get(result, "width_m"))
    left = _num(_get(result, "left_hill_m"))
    right = _num(_get(result, "right_hill_m"))
    capped = int(_get(result, "capped_sides", 0) or 0)
    width_capped = bool(_get(result, "width_capped", False))
    encl = _get(result, "enclosure", None)
    closure = _get(result, "closure_index", None)
    reason = _get(result, "closure_reason", None)
    conf = _get(result, "closure_confidence", None)

    cap_violation = width_capped != (capped > 0)
    if capped >= 2 and (closure is not None or reason != "flat_valley"):
        cap_violation = True

    formula_violation = False
    confidence_missing = conf is None

    if closure is not None and not (0.0 <= _num(closure) < 1.0):
        formula_violation = True

    if capped >= 2:
        if conf is not None and conf != "low":
            formula_violation = True
    else:
        half = width / 2.0
        if half <= 1.0:
            expected_encl = 99.0
            expected_closure = 1.0
        else:
            expected_encl = (left + right) / 2.0 / half
            expected_closure = expected_encl / (1.0 + expected_encl)
        if encl is None:
            formula_violation = True
        else:
            tol_e = 0.03 + 0.002 * abs(expected_encl)
            if abs(_num(encl) - expected_encl) > tol_e:
                formula_violation = True
        if closure is None:
            formula_violation = True
        elif abs(_num(closure) - round(expected_closure, 3)) > 0.01:
            formula_violation = True
        if conf is not None:
            expected_conf = "low" if (capped > 0 or (encl is not None and _num(encl) < 0.05)) else (
                "high" if (encl is not None and _num(encl) >= 0.2) else "medium"
            )
            if conf != expected_conf:
                formula_violation = True

    emit(
        "WATER.MOUTH",
        req=["REQ-0006"],
        detail={
            "present": True,
            "formula_violation": bool(formula_violation),
            "cap_violation": bool(cap_violation),
            "confidence_missing": bool(confidence_missing),
            "width_capped": width_capped,
            "capped_sides": capped,
        },
    )


def prove_line_of_sight(args, result):
    grid = args.get("grid")
    start = args.get("start")
    end = args.get("end")

    def z_at(pt):
        if grid is None or pt is None:
            return float("nan")
        try:
            return float(grid.point_value(float(pt[0]), float(pt[1])))
        except Exception:
            return float("nan")

    z0 = z_at(start)
    z1 = z_at(end)
    eye = _num(args.get("eye_m", 2.0), 2.0)
    emit(
        "WATER.LOS",
        req=["REQ-0007"],
        detail={
            "start_value_nan": not math.isfinite(z0),
            "end_value_nan": not math.isfinite(z1),
            "eye_m": eye,
            "result_is_none": result is None,
        },
    )


def prove_tidal_by_tags(args, result):
    from geosite import hydronym, water

    metrics = list(args.get("metrics") or [])
    features = list(args.get("features") or [])
    epsg = args.get("epsg")
    site_xy = np.asarray(args.get("site_xy"), dtype=float)

    tagged = []
    for f in features:
        tags = _get(f, "tags", {}) or {}
        raw = str(tags.get("tidal") or "").lower()
        if raw not in {"yes", "no"}:
            continue
        coords = _get(f, "coords") or []
        if len(coords) < 1:
            continue
        try:
            norm = hydronym.normalize_name(_get(f, "name"))
        except Exception:
            norm = None
        if not norm:
            continue
        try:
            pts = water.to_utm(list(coords), int(epsg)) - site_xy
            dist = float(np.hypot(pts[:, 0], pts[:, 1]).min())
        except Exception:
            continue
        tagged.append((norm, dist, raw == "yes"))

    if not tagged:
        return

    checked = 0
    mismatches = 0
    sample = ""
    for m in metrics:
        try:
            norm = hydronym.normalize_name(_get(m, "name"))
        except Exception:
            norm = None
        if not norm:
            continue
        cand = [item for item in tagged if item[0] == norm]
        if not cand:
            continue
        checked += 1
        cand.sort(key=lambda item: item[1])
        expected = cand[0][2]
        actual = _get(m, "tidal", None)
        if actual is not expected:
            mismatches += 1
            if not sample:
                sample = f"{_get(m, 'name')}: {actual!r} != {expected!r}"

    emit(
        "WATER.TIDAL",
        req=["REQ-0008"],
        detail={
            "checked": checked,
            "mismatch_count": mismatches,
            "mismatch": mismatches > 0,
            "sample": sample,
        },
    )


def prove_cli_measure_water(args, result):
    from geosite import geo, water

    if not isinstance(result, dict):
        return

    objects = result.get("water") or []
    geoms = result.get("water_geometry") or {}

    missing = 0
    mismatch = 0
    max_err = 0.0

    measured = args.get("measured")
    site_xy = None
    if isinstance(measured, dict):
        try:
            site_xy = np.array([_num(measured.get("x0")), _num(measured.get("y0"))])
        except Exception:
            site_xy = None

    epsg = args.get("epsg")
    if epsg is None:
        r = args.get("r")
        try:
            lat = float(_get(r, "lat"))
            lon = float(_get(r, "lon"))
            epsg = geo.utm_epsg(lat, lon)
        except Exception:
            epsg = None
    try:
        epsg = int(epsg) if epsg is not None else None
    except Exception:
        epsg = None

    for obj in objects:
        oid = _get(obj, "id")
        nearest = _num(_get(obj, "nearest_m"))
        coords = geoms.get(oid)
        if not coords:
            missing += 1
            continue
        if site_xy is None or epsg is None:
            continue
        try:
            pts = water.to_utm(list(coords), epsg) - site_xy
            dist = float(np.hypot(pts[:, 0], pts[:, 1]).min())
        except Exception:
            missing += 1
            continue
        err = abs(dist - nearest)
        max_err = max(max_err, err)
        if err > 5.0:
            mismatch += 1

    emit(
        "CLI.WATER",
        req=["REQ-0009"],
        detail={
            "water_count": len(objects),
            "water_count_measured": result.get("water_count", len(objects)),
            "geometry_count": len(geoms),
            "geometry_missing_count": missing,
            "geometry_mismatch_count": mismatch,
            "max_geometry_distance_error_m": round(max_err, 3),
        },
    )


def prove_find_confluences(args, result):
    radius = _num(args.get("radius_m", 8000.0), 8000.0)
    total = 0
    invalid = 0
    if isinstance(result, dict):
        for items in result.values():
            for item in items or []:
                total += 1
                dist = _get(item, "dist_m")
                ok = (
                    dist is not None
                    and _num(dist) <= radius + 0.1
                    and bool(_get(item, "mountain"))
                    and bool(_get(item, "kind"))
                    and bool(_get(item, "with"))
                )
                if not ok:
                    invalid += 1
    emit(
        "WATER.CONFLUENCE",
        req=["REQ-0010"],
        detail={"total_links": total, "invalid_count": invalid},
    )


def prove_measure_water(args, result):
    from geosite import hydronym

    metrics = list(result or [])
    keys = []
    for m in metrics:
        try:
            key = hydronym.normalize_name(_get(m, "name")) or _get(m, "id")
        except Exception:
            key = _get(m, "id")
        keys.append(key)
    duplicate_names = len(keys) - len(set(keys))

    sort_violation = False
    prev = None
    for m in metrics:
        cur = _num(_get(m, "nearest_m"))
        if prev is not None and cur < prev - 1e-6:
            sort_violation = True
        prev = cur

    checked = 0
    flow_agree_violation = 0
    for m in metrics:
        if _get(m, "kind") not in {"river", "stream", "canal"}:
            continue
        checked += 1
        osm = _get(m, "flow_osm_dir")
        dem = _get(m, "flow_dem_dir")
        expected = (dem == osm) if (dem is not None and osm is not None) else None
        actual = _get(m, "flow_agree", None)
        if actual != expected:
            flow_agree_violation += 1

    emit(
        "WATER.MEASURE",
        req=["REQ-0012", "REQ-0013"],
        detail={
            "count": len(metrics),
            "duplicate_names": duplicate_names,
            "sort_violation": bool(sort_violation),
            "flow_agree_checked": checked,
            "flow_agree_violation": flow_agree_violation,
        },
    )


def prove_model_facing(args, result):
    from geosite import geo

    measured = args.get("measured") or {}
    sectors = measured.get("sectors") or []
    if not sectors or result is None:
        return
    best = max(sectors, key=lambda s: s["rings"][2]["max_rel_elev_m"])
    idx = geo.MOUNTAINS.index(best["mountain"])
    expected = geo.normalize_deg(idx * 15.0 + 180.0)
    actual = _num(result[0] if isinstance(result, (tuple, list)) else result)
    diff = abs((actual - expected + 180.0) % 360.0 - 180.0)
    emit(
        "CLI.MODEL_FACING",
        req=["REQ-0011"],
        detail={"actual": round(actual, 3), "expected": round(expected, 3), "diff_deg": round(diff, 4)},
    )


PROVE = {
    "geosite.water:is_hidden": prove_is_hidden,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:_line_of_sight": prove_line_of_sight,
    "geosite.water:_resolve_tidal_by_tags": prove_tidal_by_tags,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.cli:_measure_water": prove_cli_measure_water,
    "geosite.cli:_model_facing": prove_model_facing,
}
>>>

<<<FILE test_scenario.py
from __future__ import annotations

import json
import math
from types import SimpleNamespace

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import cli, geo, water
from geosite.dem import DemGrid


def _site_xy(lat: float, lon: float, epsg: int) -> np.ndarray:
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    x, y = tr.transform(lon, lat)
    return np.array([x, y])


def _from_rel(site_xy: np.ndarray, epsg: int, rel: list[tuple[float, float]]) -> list[tuple[float, float]]:
    inv = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)
    out = []
    for dx, dy in rel:
        lon, lat = inv.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        out.append((float(lon), float(lat)))
    return out


def _feature(name: str, coords: list[tuple[float, float]], kind: str = "river", tags: dict | None = None) -> water.Feature:
    return water.Feature(
        osm_id=1,
        osm_type="way",
        name=name,
        kind=kind,
        tags=tags or {"waterway": kind},
        coords=coords,
        closed=False,
    )


def _flat_grid(site_xy: np.ndarray, epsg: int, n: int = 401, res: float = 50.0) -> DemGrid:
    data = np.full((n, n), 100.0, dtype="float32")
    center = n * res / 2.0
    affine = Affine(
        res, 0, float(site_xy[0]) - center,
        0, -res, float(site_xy[1]) + center,
    )
    return DemGrid(data, affine, f"EPSG:{epsg}", res)


def _ring_with_neck() -> np.ndarray:
    pts = []
    angle = 0.0
    while angle <= 360.0:
        a = math.radians(angle)
        pts.append((1200.0 * math.sin(a), 1200.0 * (1.0 - math.cos(a))))
        angle += 6.0
    pts.append((125.0, -125.0))
    return np.array(pts, dtype=float)


def test_merge_head_attach_probe():
    # Второй кусок примыкает к началу длинного, а не к его хвосту.
    a = _feature("ProbeHead", [(-0.100, 51.500), (-0.090, 51.500)])
    b = _feature("ProbeHead", [(-0.102, 51.500), (-0.100, 51.500)])
    water.merge_by_name(features=[a, b])


def test_loop_outside_through_measure_feature_probe():
    lat, lon = 51.5, 0.0
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _site_xy(lat, lon, epsg)
    ring = _ring_with_neck() - np.array([0.0, -600.0])
    coords = _from_rel(site_xy, epsg, [(float(x), float(y)) for x, y in ring])
    feature = _feature("LoopProbe", coords)
    water.measure_feature(
        feature=feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=None,
    )


def test_line_of_sight_from_site_probe():
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _site_xy(lat, lon, epsg)
    grid = _flat_grid(site_xy, epsg)
    rel = [(0.0, -1000.0 + i * 1000.0) for i in range(11)]
    coords = _from_rel(site_xy, epsg, rel)
    feature = _feature("LOSProbe", coords)
    water.measure_feature(
        feature=feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        meso_radius_m=8000.0,
    )


def test_mouth_profile_curved_probe():
    lat, lon = 51.5, -0.1
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _site_xy(lat, lon, epsg)
    grid = _flat_grid(site_xy, epsg)
    rel = [
        (0.0, -1000.0), (0.0, 0.0), (0.0, 2000.0), (0.0, 4000.0),
        (0.0, 6000.0), (0.0, 7500.0), (1000.0, 7800.0),
        (2000.0, 7900.0), (3000.0, 7950.0), (4000.0, 8000.0),
    ]
    coords = _from_rel(site_xy, epsg, rel)
    feature = _feature("CurvedMouthProbe", coords)
    water.measure_feature(
        feature=feature,
        site_xy=site_xy,
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        meso_radius_m=8000.0,
    )


def test_measure_water_geometry_and_tidal_alias_probe():
    """Сценарий для сверки water_geometry с id объектов.

    Четыре независимых водотока проходят сквозь круг 2 км (crossings_2km >= 2),
    идут с разными nearest_m и нарочно вставлены в порядке, не совпадающем
    с сортировкой по близости. Плюс пара «River/The Tideprobe» с тегом tidal
    и примыканием (склейка в одну линию).
    """
    lat, lon = 52.1234, 13.5678
    epsg = geo.utm_epsg(lat, lon)
    site_xy = _site_xy(lat, lon, epsg)

    # (name, rel_coords, extra_tags) — порядок: Delta (500), Alpha (300), Beta (400), Tideprobe (600)
    specs = [
        ("Probe Delta", [(-2500.0, -500.0), (0.0, -500.0), (2500.0, -500.0)], {}),
        ("Probe Alpha", [(-2500.0, -300.0), (0.0, -300.0), (2500.0, -300.0)], {}),
        ("Probe Beta", [(-2500.0, -400.0), (0.0, -400.0), (2500.0, -400.0)], {}),
        ("River Tideprobe", [(-2500.0, -600.0), (0.0, -600.0)], {}),
        ("The Tideprobe", [(0.0, -600.0), (2500.0, -600.0)], {"tidal": "yes"}),
    ]

    elements = []
    for idx, (name, rel, extra_tags) in enumerate(specs, start=1):
        coords = _from_rel(site_xy, epsg, rel)
        tags = {"waterway": "river", "name": name}
        tags.update(extra_tags)
        elements.append({
            "type": "way",
            "id": idx,
            "geometry": [{"lon": float(lo), "lat": float(la)} for lo, la in coords],
            "tags": tags,
        })
    payload = {"elements": elements}

    path = water._cache_path(lat, lon, 8000)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")
    grid = _flat_grid(site_xy, epsg)
    try:
        r = SimpleNamespace(
            lat=lat, lon=lon, display_name="probe", input="probe",
            kind="point", resolved_by="test", alternatives=[], precision="point",
        )
        measured = {"x0": float(site_xy[0]), "y0": float(site_xy[1]), "grid_macro": grid}
        cli._measure_water(r=r, measured=measured, epsg=epsg)
    finally:
        try:
            path.unlink()
        except FileNotFoundError:
            pass

    water.measure_water(
        lat=lat,
        lon=lon,
        epsg=epsg,
        grid=grid,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )


def test_model_facing_probe():
    sectors = []
    for idx, name in enumerate(geo.MOUNTAINS):
        rings = [{"max_rel_elev_m": 0.0} for _ in range(4)]
        if idx == 5:
            rings[2]["max_rel_elev_m"] = 123.0
        sectors.append({"mountain": name, "rings": rings})
    cli._model_facing(measured={"sectors": sectors})
>>>

<<<FILE bugs.json
{
  "REQ-0002#C1": "merge_by_name сшивает новый кусок только с хвостом текущей цепи и не проверяет её начало: кусок, примыкающий к началу длинной линии, остаётся отдельным.",
  "REQ-0005#C2": "_detect_loop выставляет is_loop=true и при site_position вне контура (outside_convex/outside_concave), хотя петлёй обещан только участок внутри контура.",
  "REQ-0005#C3": "Результат _detect_loop не содержит поля site_inside, на которое опирается пользовательское описание петли и golden-проверка.",
  "REQ-0005#C4": "measure_feature ставит bend_kind=loop для найденной _detect_loop петли даже тогда, когда site_position показывает, что участок снаружи контура.",
  "REQ-0007#C1": "measure_feature вызывает _line_of_sight с началом в np.zeros(2), а не в site_xy; в UTM-сетке это точка вне DEM, поэтому видимость ухода обычно получается null.",
  "REQ-0008#C1": "_resolve_tidal_by_tags сравнивает имена feature.name != metric.name буквально, поэтому тег tidal у алиаса («The X» против «River X») теряется после склейки по нормализованному имени.",
  "REQ-0009#C1": "_measure_water строит water_geometry через zip(metrics, merge_by_name(features)), но metrics отсортированы по близости и объединены по имени, а merged-линии идут в другом порядке; id получают геометрию чужих водотоков.",
  "REQ-0013#C1": "measure_water перезаписывает per-feature flow_agree логическим значением (flow_share >= 0.6) от общей доли way, хотя общая доля уже пишется в flow_ways_share; при отсутствии DEM-направления flow_agree становится false вместо null.",
  "REQ-0014#C1": "_water_mouth получает flow_pt = pts[ближайшая к участку точка], поэтому профиль строится перпендикулярно хорде от этой точки к выходу из круга 8 км, а не локальному течению в точке выхода; на изогнутом русле врата измеряются не поперёк течения."
}
>>>
