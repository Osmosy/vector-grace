<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 54470, "completion_tokens": 62329, "total_tokens": 116799, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 52655}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0455679, "allowance": 0.02734074, "tokens": {"input": 54470, "output": 62329, "reasoning": 52655, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Для видимого водотока вход и выход не могут приходиться на одну гору; исключения только: скрытая вода (hidden_share >= 0.8 или visible: false), наличие петли и менее двух пересечений круга 2 км.",
    "source": "docs/calc/invariants.md, раздел I-07",
    "claims": [
      {
        "id": "C1",
        "text": "Если видимый водоток с crossings_2km >= 2 и без петли не скрыт по документированным признакам, но in_mountain == out_mountain, validate обязан вернуть нарушение I-07.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.I07_CASE"
            },
            "min": 1
          },
          {
            "none": {
              "event": "VALIDATE.I07_CASE",
              "detail.reported": {
                "eq": false
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Петля признаётся только при одновременном выполнении трёх условий: ratio >= 3, поворот >= 180° и площадь кольца >= 0.05·gap². Пакет с петлёй, нарушающей любое из этих условий, не должен проходить validate.",
    "source": "README.md, таблица «Вода»; src/geosite/validate.py, I-05",
    "claims": [
      {
        "id": "C1",
        "text": "Петля с ratio >= 3, но с поворотом < 180° или площадью < 0.05·gap² должна давать I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.I05_CASE"
            },
            "min": 1
          },
          {
            "none": {
              "event": "VALIDATE.I05_CASE",
              "detail.reported": {
                "eq": false
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Если при измерении водных врат оба борта упёрлись в предел (capped_sides == 2), closure_index должен быть null; ненулевой closure_index в таком пакете является нарушением I-04.",
    "source": "docs/calc/water_mouth.md, п. 6; src/geosite/validate.py, I-04",
    "claims": [
      {
        "id": "C1",
        "text": "Пакет с capped_sides == 2 и непустым closure_index должен получать I-04.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.I04_CASE"
            },
            "min": 1
          },
          {
            "none": {
              "event": "VALIDATE.I04_CASE",
              "detail.reported": {
                "eq": false
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Поля с эвристикой обязаны нести парную уверенность: flow_chosen — flow_confidence, closure_index/enclosure — closure_confidence; уверенность должна быть значением low/medium/high, а не отсутствовать или быть null.",
    "source": "docs/calc/invariants.md, I-10; docs/calc/water_mouth.md",
    "claims": [
      {
        "id": "C1",
        "text": "Если у эвристического поля confidence отсутствует, равен null или не входит в {low, medium, high}, validate должен сообщить I-10.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.I10_CASE"
            },
            "min": 1
          },
          {
            "none": {
              "event": "VALIDATE.I10_CASE",
              "detail.reported": {
                "eq": false
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Контур водоёма не является руслом: для площадной геометрии вид должен описывать поверхность воды (lake/dock/sea), а не river/stream/canal.",
    "source": "src/geosite/water.py, комментарий _kind_of и _geom_of (E-018)",
    "claims": [
      {
        "id": "C1",
        "text": "Среди площадных объектов, разобранных parse_features, не должно встречаться kind из {river, stream, canal}.",
        "expect": [
          {
            "match": {
              "event": "WATER.PARSE_AREA"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.PARSE_AREA",
              "detail.kind": {
                "in": [
                  "river",
                  "stream",
                  "canal"
                ]
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Видимость ухода воды измеряется прямой видимостью по рельефу из точки участка с глазом 2 м; при наличии DEM и водных врат результат outflow_visible должен быть булевым, а не отсутствующим.",
    "source": "README.md, таблица воды, строка «Видимость ухода воды»",
    "claims": [
      {
        "id": "C1",
        "text": "При переданном DEM и непустом water_mouth measure_feature не должен возвращать outflow_visible = None при наличии данных рельефа в точке.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH_VISIBILITY"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH_VISIBILITY",
              "detail.visible_state": {
                "eq": "none"
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Водные врата: при обоих упёршихся бортах closure_index = null и closure_reason = flat_valley; enclosure = mean(left_hill_m, right_hill_m) / (width_m / 2) как поле уклона бортов.",
    "source": "docs/calc/water_mouth.md, пп. 2–6",
    "claims": [
      {
        "id": "C1",
        "text": "При capped_sides == 2 должны выставляться closure_index = null, closure_reason = flat_valley, width_capped = true.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH.CAPPED_TWO",
              "detail.closure_is_none": {
                "eq": true
              },
              "detail.reason": {
                "eq": "flat_valley"
              },
              "detail.width_capped": {
                "eq": true
              },
              "detail.capped_sides": {
                "eq": 2
              }
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При числовых width_m, left_hill_m, right_hill_m поле enclosure должно соответствовать формуле (left + right) / width, в том числе когда оба борта упёрлись в предел.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH.ENCLOSURE"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH.ENCLOSURE",
              "detail.matches": {
                "eq": false
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "В выборку площадной воды входят замкнутые полигоны OSM, размеченные в том числе landuse=reservoir и landuse=basin.",
    "source": "docs/calc/water_share.md, раздел «Как считается теперь»",
    "claims": [
      {
        "id": "C1",
        "text": "Overpass-запрос воды должен запрашивать landuse=reservoir и landuse=basin.",
        "expect": [
          {
            "match": {
              "event": "WATER.QUERY",
              "detail.has_landuse_reservoir": {
                "eq": true
              },
              "detail.has_landuse_basin": {
                "eq": true
              }
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Профиль водных врат проводится поперёк течения в точке выхода воды из круга 8 км, то есть перпендикулярно локальному направлению русла в точке выхода.",
    "source": "docs/calc/water_mouth.md, п. 1",
    "claims": [
      {
        "id": "C1",
        "text": "Ширина врат, посчитанная кодом, должна совпадать с профилем, построенным перпендикулярно локальному касательному русла в точке выхода, а не хорде от ближайшей к участку точки.",
        "expect": [
          {
            "match": {
              "event": "WATER.MOUTH_TANGENT"
            },
            "min": 1
          },
          {
            "none": {
              "event": "WATER.MOUTH_TANGENT",
              "detail.matches": {
                "eq": false
              }
            }
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Слияния реки собираются по всем её кускам в пределах радиуса выборки, а не только по кускам ближе 3 км к участку; затем они сворачиваются в одну запись реки.",
    "source": "README.md, таблица воды, строка «Слияния»; tests/test_water.py, test_confluence_found_on_second_chunk_of_same_river",
    "claims": [
      {
        "id": "C1",
        "text": "Если у реки есть кусок в 5 км от участка, пересекающийся с притоком в пределах 8 км, слияние должно попасть в запись этой реки.",
        "expect": [
          {
            "match": {
              "event": "WATER.METRIC",
              "detail.name": {
                "eq": "ProbeConfluenceRiver"
              },
              "detail.confluence_count": {
                "gte": 1
              }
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

import numpy as np
from probe import emit
from pyproj import Transformer

_VALID_CONFIDENCE = {"low", "medium", "high"}
_TRANSFORMERS: dict[int, Transformer] = {}


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and not (
        isinstance(value, float) and math.isnan(value)
    )


def _first_pack(args):
    if isinstance(args, dict):
        if isinstance(args.get("pack"), dict):
            return args["pack"]
        for value in args.values():
            if isinstance(value, dict) and ("water" in value or "sectors" in value):
                return value
    return None


def prove_validate(args, result):
    pack = _first_pack(args)
    if not isinstance(pack, dict):
        return
    violations = result if isinstance(result, list) else []

    def reported(code: str, prefix: str) -> bool:
        for item in violations:
            if not isinstance(item, dict):
                continue
            if item.get("code") == code and str(item.get("path", "")).startswith(prefix):
                return True
        return False

    waters = pack.get("water") or []
    if not isinstance(waters, list):
        return

    for index, water in enumerate(waters):
        if not isinstance(water, dict):
            continue
        base = f"water[{index}]"

        # I-07: явные исключения по документации.
        if water.get("visible") is True:
            hidden_share = water.get("hidden_share")
            hidden_by_share = _is_number(hidden_share) and float(hidden_share) >= 0.8
            hidden_exception = hidden_by_share or water.get("visible") is False
            crossings = water.get("crossings_2km")
            crossings_ok = _is_number(crossings) and float(crossings) >= 2
            same_mountain = (
                water.get("in_mountain") is not None
                and water.get("in_mountain") == water.get("out_mountain")
            )
            required = (
                same_mountain
                and not hidden_exception
                and not water.get("loop")
                and crossings_ok
            )
            if required:
                emit(
                    "VALIDATE.I07_CASE",
                    req=["REQ-0001"],
                    detail={
                        "index": index,
                        "reported": reported("I-07", base + "."),
                    },
                )

        # I-05: все три критерия петли.
        loop = water.get("loop")
        if isinstance(loop, dict):
            ratio = loop.get("ratio")
            turn = loop.get("turn_deg")
            area_k = loop.get("area_k")
            ratio_ok = _is_number(ratio) and float(ratio) >= 3.0
            bad_turn = _is_number(turn) and float(turn) < 180.0
            bad_area = _is_number(area_k) and float(area_k) < 0.05
            if ratio_ok and (bad_turn or bad_area):
                emit(
                    "VALIDATE.I05_CASE",
                    req=["REQ-0002"],
                    detail={
                        "index": index,
                        "reported": reported("I-05", base + ".loop"),
                    },
                )

        # I-04: capped_sides == 2 требует closure_index = null.
        mouth = water.get("water_mouth")
        if isinstance(mouth, dict):
            closure = mouth.get("closure_index")
            capped_sides = mouth.get("capped_sides")
            if (
                closure is not None
                and _is_number(capped_sides)
                and int(capped_sides) >= 2
            ):
                emit(
                    "VALIDATE.I04_CASE",
                    req=["REQ-0003"],
                    detail={
                        "index": index,
                        "reported": reported("I-04", base + ".water_mouth"),
                    },
                )

        # I-10: парная уверенность должна присутствовать и быть допустимым значением.
        flow_present = water.get("flow_chosen") is not None
        if flow_present and water.get("flow_confidence") not in _VALID_CONFIDENCE:
            emit(
                "VALIDATE.I10_CASE",
                req=["REQ-0004"],
                detail={
                    "index": index,
                    "field": "flow",
                    "reported": reported("I-10", base + "."),
                },
            )
        if isinstance(mouth, dict):
            heuristic_present = (
                mouth.get("closure_index") is not None
                or mouth.get("enclosure") is not None
            )
            if heuristic_present and mouth.get("closure_confidence") not in _VALID_CONFIDENCE:
                emit(
                    "VALIDATE.I10_CASE",
                    req=["REQ-0004"],
                    detail={
                        "index": index,
                        "field": "water_mouth",
                        "reported": reported("I-10", base + "."),
                    },
                )


def prove_parse_features(args, result):
    if not isinstance(result, list):
        return
    for feature in result:
        if getattr(feature, "geom", None) != "area":
            continue
        tags = getattr(feature, "tags", {}) or {}
        emit(
            "WATER.PARSE_AREA",
            req=["REQ-0005"],
            detail={
                "kind": str(getattr(feature, "kind", "")),
                "closed": bool(getattr(feature, "closed", False)),
                "waterway": str(tags.get("waterway") or ""),
            },
        )


def prove__water_mouth(args, result):
    if not isinstance(result, dict):
        return

    capped_sides = result.get("capped_sides")
    if _is_number(capped_sides) and int(capped_sides) >= 2:
        emit(
            "WATER.MOUTH.CAPPED_TWO",
            req=["REQ-0007"],
            detail={
                "closure_is_none": result.get("closure_index") is None,
                "reason": str(result.get("closure_reason") or ""),
                "width_capped": bool(result.get("width_capped")),
                "capped_sides": int(capped_sides),
            },
        )

    width = result.get("width_m")
    left = result.get("left_hill_m")
    right = result.get("right_hill_m")
    if _is_number(width) and _is_number(left) and _is_number(right) and float(width) > 0.0:
        expected = (float(left) + float(right)) / float(width)
        actual = result.get("enclosure")
        matches = False
        if _is_number(actual):
            tolerance = max(0.01, abs(expected) * 0.05)
            matches = abs(float(actual) - expected) <= tolerance
        emit(
            "WATER.MOUTH.ENCLOSURE",
            req=["REQ-0007"],
            detail={
                "matches": bool(matches),
                "capped_sides": int(capped_sides) if _is_number(capped_sides) else None,
                "actual_is_none": actual is None,
            },
        )


def _forward_transformer(epsg: int) -> Transformer:
    tr = _TRANSFORMERS.get(int(epsg))
    if tr is None:
        tr = Transformer.from_crs("EPSG:4326", f"EPSG:{int(epsg)}", always_xy=True)
        _TRANSFORMERS[int(epsg)] = tr
    return tr


def _segment_distances(pts: np.ndarray) -> np.ndarray:
    a = pts[:-1]
    b = pts[1:]
    ab = b - a
    ap = -a
    denom = np.einsum("ij,ij->i", ab, ab)
    denom = np.where(denom == 0.0, 1e-9, denom)
    t = np.clip(np.einsum("ij,ij->i", ap, ab) / denom, 0.0, 1.0)
    proj = a + ab * t[:, None]
    return np.hypot(proj[:, 0], proj[:, 1])


def _circle_crossings(pts: np.ndarray, radius: float):
    out = []
    for idx, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        d = b - a
        aa = float(np.dot(d, d))
        if aa < 1e-12:
            continue
        bb = 2.0 * float(np.dot(a, d))
        cc = float(np.dot(a, a)) - radius * radius
        disc = bb * bb - 4.0 * aa * cc
        if disc < -1e-6:
            continue
        disc = max(0.0, disc)
        root = math.sqrt(disc)
        roots = [(-bb - root) / (2.0 * aa), (-bb + root) / (2.0 * aa)]
        last_t = None
        for t in roots:
            if -1e-7 <= t <= 1.0 + 1e-7:
                tc = min(1.0, max(0.0, t))
                if last_t is not None and abs(tc - last_t) < 1e-6:
                    continue
                last_t = tc
                point = a + d * tc
                out.append((point, idx, d))
    return out


def _half_width(grid, center: np.ndarray, perp: np.ndarray, sign: int, z0: float) -> float:
    half = 0.0
    for step in range(1, 61):
        d = float(step) * 50.0
        pos = center + perp * (sign * d)
        z = grid.point_value(float(pos[0]), float(pos[1]))
        if z is None or (isinstance(z, float) and math.isnan(z)):
            break
        zf = float(z)
        if math.isnan(zf):
            break
        half = d
        if zf - z0 > 20.0:
            # Максимум по оставшемуся профилю на ширину уже не влияет.
            return half
    return half


def _check_local_tangent(args, result):
    grid = args.get("grid") if isinstance(args, dict) else None
    if grid is None:
        return
    mouth = getattr(result, "water_mouth", None)
    coords = getattr(result, "coords", None)
    if not isinstance(mouth, dict) or not coords or len(coords) < 2:
        return
    site_xy = args.get("site_xy")
    epsg = args.get("epsg")
    if site_xy is None or epsg is None:
        return
    try:
        site_xy = np.asarray(site_xy, dtype=float)
        tr = _forward_transformer(int(epsg))
        lons = [float(c[0]) for c in coords]
        lats = [float(c[1]) for c in coords]
        xs, ys = tr.transform(lons, lats)
        pts = np.column_stack([np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)]) - site_xy
        if len(pts) < 2:
            return

        radius = float(args.get("meso_radius_m", 8000.0))
        crossings = _circle_crossings(pts, radius)
        if not crossings:
            return
        if len(crossings) == 1:
            chosen = crossings[0]
        elif getattr(result, "flow_chosen", None) == "downstream_toward_start":
            chosen = crossings[0]
        else:
            chosen = crossings[-1]

        exit_rel, _, tangent_vec = chosen
        distances = _segment_distances(pts)
        nearest = int(np.argmin(distances))
        i = min(max(nearest, 1), len(pts) - 2)
        flow_point = pts[i]

        chord = exit_rel - flow_point
        chord_norm = float(np.hypot(*chord))
        tangent_norm = float(np.hypot(*tangent_vec))
        if chord_norm < 1e-6 or tangent_norm < 1e-6:
            return
        tangent = tangent_vec / tangent_norm
        chord_u = chord / chord_norm
        dot = min(1.0, max(0.0, abs(float(np.dot(tangent, chord_u)))))
        angle_deg = math.degrees(math.acos(dot))
        if angle_deg < 15.0:
            return

        perp = np.array([-tangent[1], tangent[0]], dtype=float)
        abs_exit = exit_rel + site_xy
        z0 = grid.point_value(float(abs_exit[0]), float(abs_exit[1]))
        if z0 is None or math.isnan(float(z0)):
            return
        z0 = float(z0)

        width = _half_width(grid, abs_exit, perp, 1, z0) + _half_width(
            grid, abs_exit, perp, -1, z0
        )
        observed = mouth.get("width_m")
        if not _is_number(observed):
            return
        observed = float(observed)
        matches = abs(width - observed) <= max(1.0, 0.001 * abs(width))
        emit(
            "WATER.MOUTH_TANGENT",
            req=["REQ-0009"],
            detail={
                "matches": bool(matches),
                "angle_deg": round(float(angle_deg), 1),
                "expected_width_m": round(float(width), 1),
                "observed_width_m": round(observed, 1),
                "name": str(getattr(result, "name", "") or ""),
            },
        )
    except Exception:
        return


def prove_measure_feature(args, result):
    if result is None:
        return
    grid = args.get("grid") if isinstance(args, dict) else None
    if grid is not None and getattr(result, "water_mouth", None):
        value = getattr(result, "outflow_visible", None)
        if value is True:
            state = "true"
        elif value is False:
            state = "false"
        else:
            state = "none"
        emit(
            "WATER.MOUTH_VISIBILITY",
            req=["REQ-0006"],
            detail={
                "visible_state": state,
                "has_mouth": True,
            },
        )
    _check_local_tangent(args, result)


def prove_measure_water(args, result):
    if not isinstance(result, list):
        return
    for metric in result:
        name = getattr(metric, "name", None)
        if not name:
            continue
        confluences = getattr(metric, "confluences", None) or []
        emit(
            "WATER.METRIC",
            req=["REQ-0010"],
            detail={
                "name": str(name),
                "confluence_count": int(len(confluences)),
                "pieces": int(getattr(metric, "pieces", 1) or 1),
            },
        )


def prove__query(args, result):
    query = str(result or "")
    has_reservoir = ("landuse" in query and "reservoir" in query)
    has_basin = ("landuse" in query and "basin" in query)
    emit(
        "WATER.QUERY",
        req=["REQ-0008"],
        detail={
            "has_landuse_reservoir": bool(has_reservoir),
            "has_landuse_basin": bool(has_basin),
        },
    )


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.water:parse_features": prove_parse_features,
    "geosite.water:_water_mouth": prove__water_mouth,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:measure_water": prove_measure_water,
    "geosite.water:_query": prove__query,
}
>>>

<<<FILE test_scenario.py
from __future__ import annotations

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import validate as validate_mod
from geosite import water
from geosite.dem import DemGrid
from geosite.water import MergedLine

LAT = 51.5138
LON = -0.0984
EPSG = 32630


def _base_pack() -> dict:
    return {
        "schema": "site_pack/1",
        "query": {"input": "probe", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": EPSG},
        "orientation": {
            "facing_true_deg": 180.0,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "model",
            "confidence": "low",
            "near_boundary": False,
        },
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [
            {
                "mountain": "子",
                "from_deg": 352.5,
                "to_deg": 7.5,
                "rings": [
                    {
                        "r_km": [2.0, 8.0],
                        "max_rel_elev_m": 10.0,
                        "mean_rel_elev_m": 2.0,
                        "horizon_deg": 0.5,
                        "hill_share": 0.2,
                        "water_share": None,
                        "peaks": [],
                    }
                ],
            }
        ],
        "four_spirits": {
            "tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "dragon_vs_tiger": 1.0,
        },
        "water": [
            {
                "id": "osm-A-river",
                "name": "A",
                "kind": "river",
                "nearest_m": 500.0,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "bend": "outer",
                "crossings_2km": 2,
                "crossing_angle_deg": 90.0,
                "loop": None,
                "confluences": [],
                "flow_chosen": "downstream_toward_end",
                "flow_rule": 1,
                "flow_confidence": "high",
                "water_mouth": None,
            }
        ],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "7.0.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _site():
    forward = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
    inverse = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)
    x0, y0 = forward.transform(LON, LAT)
    return np.array([x0, y0], dtype=float), inverse


def _coords_from_relative(relative_points, site_xy, inverse):
    coords = []
    for dx, dy in relative_points:
        lon, lat = inverse.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        coords.append((float(lon), float(lat)))
    return coords


def _flat_grid(site_xy):
    res = 50.0
    n = 601
    half = n * res / 2.0
    aff = Affine(res, 0.0, float(site_xy[0] - half), 0.0, -res, float(site_xy[1] + half))
    data = np.full((n, n), 10.0, dtype="float32")
    return DemGrid(data, aff, f"EPSG:{EPSG}", res)


def _sloped_y_grid(site_xy, exit_y_abs):
    res = 50.0
    n = 601
    half = n * res / 2.0
    y_top = float(site_xy[1] + half)
    ys = y_top - (np.arange(n, dtype=float) + 0.5) * res
    row_values = 100.0 + 0.08 * np.abs(ys - float(exit_y_abs))
    data = np.repeat(row_values[:, None], n, axis=1).astype("float32")
    aff = Affine(res, 0.0, float(site_xy[0] - half), 0.0, -res, y_top)
    return DemGrid(data, aff, f"EPSG:{EPSG}", res)


def test_probe_validate_invariants():
    # I-07: документированное исключение — только hidden_share >= 0.8, а не 0.1.
    pack = _base_pack()
    pack["water"][0].update(
        {
            "visible": True,
            "hidden_share": 0.1,
            "in_mountain": "坤",
            "out_mountain": "坤",
            "crossings_2km": 2,
            "crossing_angle_deg": 90.0,
            "nearest_m": 500.0,
            "loop": None,
        }
    )
    validate_mod.validate(pack)

    # I-07: малый угол пересечения не является документированным исключением.
    pack = _base_pack()
    pack["water"][0].update(
        {
            "visible": True,
            "in_mountain": "坤",
            "out_mountain": "坤",
            "crossings_2km": 2,
            "crossing_angle_deg": 10.0,
            "nearest_m": 500.0,
            "loop": None,
        }
    )
    validate_mod.validate(pack)

    # I-05: нарушен только критерий поворота при достаточной площади.
    pack = _base_pack()
    pack["water"][0]["loop"] = {
        "gap_m": 500.0,
        "along_m": 3000.0,
        "ratio": 6.0,
        "turn_deg": 10.0,
        "area_k": 1.0,
        "site_inside": False,
    }
    validate_mod.validate(pack)

    # I-04: оба борта упёрлись, но width_capped не выставлен.
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "closure_confidence": "low",
        "width_capped": False,
        "capped_sides": 2,
        "width_m": 4000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    validate_mod.validate(pack)

    # I-10: ключ confidence есть, но значение null — это не уверенность.
    pack = _base_pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.01,
        "enclosure": 0.01,
        "closure_confidence": None,
        "width_capped": False,
        "capped_sides": 0,
        "width_m": 4000.0,
    }
    validate_mod.validate(pack)


def test_probe_parse_closed_waterway():
    payload = {
        "elements": [
            {
                "type": "way",
                "id": 9001,
                "tags": {"waterway": "river", "name": "ClosedWaterway"},
                "geometry": [
                    {"lon": -0.1000, "lat": 51.5000},
                    {"lon": -0.0990, "lat": 51.5000},
                    {"lon": -0.0990, "lat": 51.5010},
                    {"lon": -0.1000, "lat": 51.5010},
                    {"lon": -0.1000, "lat": 51.5000},
                ],
            }
        ]
    }
    water.parse_features(payload)


def test_probe_query_for_area_tags():
    water._query(LAT, LON, 8000)


def test_probe_flat_mouth_and_visibility():
    site_xy, inverse = _site()
    grid = _flat_grid(site_xy)
    coords = _coords_from_relative([(-10000.0, 0.0), (10000.0, 0.0)], site_xy, inverse)
    feature = MergedLine(
        "probe-flat-river",
        "ProbeFlat",
        "river",
        coords,
        2,
        False,
        0.0,
        tags={"waterway": "river"},
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=grid,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )


def test_probe_curved_mouth_profile_uses_local_tangent():
    site_xy, inverse = _site()
    exit_y_abs = site_xy[1] + 8000.0
    grid = _sloped_y_grid(site_xy, exit_y_abs)
    coords = _coords_from_relative(
        [
            (-10000.0, 0.0),
            (-4000.0, 0.0),
            (-4000.0, 8000.0),
            (0.0, 8000.0),
        ],
        site_xy,
        inverse,
    )
    feature = MergedLine(
        "probe-curved-river",
        "ProbeCurved",
        "river",
        coords,
        4,
        False,
        0.0,
        tags={"waterway": "river"},
    )
    water.measure_feature(
        feature,
        site_xy=site_xy,
        lat=LAT,
        lon=LON,
        epsg=EPSG,
        grid=grid,
        in_radius_m=2000.0,
        meso_radius_m=8000.0,
    )


def test_probe_far_chunk_confluence():
    site_xy, inverse = _site()

    def make_way(osm_id: int, name: str, relative_points):
        geometry = []
        for lon, lat in _coords_from_relative(relative_points, site_xy, inverse):
            geometry.append({"lon": lon, "lat": lat})
        return {
            "type": "way",
            "id": osm_id,
            "tags": {"waterway": "river", "name": name},
            "geometry": geometry,
        }

    payload = {
        "elements": [
            make_way(7001, "ProbeConfluenceRiver", [(-1000.0, 0.0), (1000.0, 0.0)]),
            make_way(7002, "ProbeConfluenceRiver", [(4500.0, 0.0), (5500.0, 0.0)]),
            make_way(
                7003,
                "ProbeTributary",
                [(-1000.0, 1000.0), (5000.0, 1000.0), (5000.0, 0.0)],
            ),
        ]
    }

    water.measure_water(
        LAT,
        LON,
        epsg=EPSG,
        grid=None,
        site_xy=site_xy,
        radius_m=8000,
        allow_network=False,
        payload=payload,
    )
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "I-07 в validate.py сужает правило недокументированными условиями nearest < 3000 и crossing_angle_deg >= 30 и считает исключением любой ненулевой hidden_share, тогда как по документации скрытым является только hidden_share >= 0.8 или visible: false.",
  "REQ-0002#C1": "I-05 проверяет поворот и площадь только совместно: нарушение фиксируется, если одновременно turn_deg < 180 и area_k < 0.05. Нарушение только одного из этих критериев при ratio >= 3 пропускается.",
  "REQ-0003#C1": "I-04 срабатывает только при width_capped is True; при capped_sides >= 2 и непустом closure_index, но width_capped: false, нарушение не фиксируется, хотя документированное условие — именно capped_sides == 2.",
  "REQ-0004#C1": "I-10 проверяет только наличие ключа confidence, а не его значение: closure_confidence: null или flow_confidence: null считаются наличием уверенности.",
  "REQ-0005#C1": "parse_features/_kind_of помечает замкнутый waterway=river/stream/canal как площадную геометрию, но сохраняет вид river/stream/canal вместо поверхностного lake/dock/sea (E-018).",
  "REQ-0006#C1": "measure_feature вызывает _line_of_sight от абсолютной точки (0, 0) вместо site_xy, тогда как DEM и конец профиля заданы в абсолютных координатах UTM; при валидном DEM это даёт outflow_visible = None.",
  "REQ-0007#C2": "_water_mouth при capped_sides >= 2 оставляет enclosure = None, хотя документированная формула enclosure = mean(left_hill_m, right_hill_m) / (width_m / 2) задана до правила обнуления closure_index.",
  "REQ-0008#C1": "_query не запрашивает полигоны landuse=reservoir и landuse=basin, хотя они явно перечислены среди входных замкнутых полигонов для доли воды.",
  "REQ-0009#C1": "measure_feature передаёт в _water_mouth как flow_pt ближайшую к участку точку русла, поэтому профиль строится перпендикулярно хорде от неё к точке выхода, а не перпендикулярно локальному касательному русла в точке выхода из круга 8 км.",
  "REQ-0010#C1": "measure_water перед find_confluences отбрасывает куски линий дальше 3000 м от участка, поэтому слияние куска реки на 5 км с притоком внутри радиуса 8 км теряется, несмотря на обещание собирать слияния по всем кускам реки."
}
>>>
