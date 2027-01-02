<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 12198, "completion_tokens": 48643, "total_tokens": 60841, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 256, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 36441, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.06195574, "allowance": 0.03717344, "tokens": {"input": 11942, "output": 48643, "reasoning": 36441, "cache_read": 256, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Петля признаётся только при ratio >= 3 и нахождении участка внутри её контура (site_inside=true); иначе это изгиб. Валидатор обязан сигнализировать I-05, если критерий петли нарушен.",
    "source": "README.md, раздел «Вода», строка «Петля или изгиб»; src/geosite/validate.py, CODES I-05",
    "claims": [
      {
        "id": "C1",
        "text": "Петля с ratio >= 3, но site_inside=false получает нарушение I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.loop_high_ratio_not_inside": true,
              "detail.i05": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Петля без ratio или с ratio < 3 получает нарушение I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.loop_bad_ratio": true,
              "detail.i05": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Петля с ratio >= 3 и site_inside=true не получает I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.loop_valid": true,
              "detail.i05": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "closure_index принадлежит полуинтервалу [0, 1); при упоре обеих сторон замера в предел closure_index должен быть null с причиной flat_valley. Валидатор обязан проверять I-03/I-04 по фактическому числу упёршихся сторон.",
    "source": "docs/calc/water_mouth.md, пункты 5–6; src/geosite/validate.py, CODES I-03, I-04",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index=1.0 является нарушением I-03, так как 1 не входит в [0, 1).",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.closure_eq_one": true,
              "detail.i03": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Обе стороны упёрлись в предел, а closure_index задан — есть нарушение I-04.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.both_capped_closure_present": true,
              "detail.i04": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Если capped_sides >= 2, но width_capped не выставлен, заданный closure_index всё равно даёт I-04.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.both_capped_no_flag_closure": true,
              "detail.i04": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Корректный случай с двумя упёршимися сторонами, closure_index=null и причиной flat_valley не даёт I-04 и I-12.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.both_capped_consistent": true,
              "detail.i04": false,
              "detail.i12": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Все пользовательские расстояния должны быть неотрицательными, а ближайшая вода — не дальше радиуса выборки; нарушение даёт I-02.",
    "source": "README.md, таблица «Вода» (расстояния, слияния, четыре духа); src/geosite/validate.py, CODES I-02",
    "claims": [
      {
        "id": "C1",
        "text": "Отрицательное nearest_m даёт I-02.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.nearest_negative": true,
              "detail.i02": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "nearest_m больше радиуса выборки даёт I-02.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.nearest_beyond": true,
              "detail.i02": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Отрицательное расстояние слияния dist_m даёт I-02.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.confluence_distance_negative": true,
              "detail.i02": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Отрицательное расстояние четырёх духов dist_km даёт I-02.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.spirit_distance_negative": true,
              "detail.i02": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Валидатор проверяет допустимость имён гор, диапазон азимутов [0,360) и нахождение индексов и долей в [0,1]; нарушения имеют коды I-01 и I-03.",
    "source": "src/geosite/validate.py, docstring модуля и CODES I-01, I-03",
    "claims": [
      {
        "id": "C1",
        "text": "Недопустимое имя горы даёт I-01.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.bad_mountain": true,
              "detail.i01": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Азимут вне [0,360) даёт I-01.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.bad_azimuth": true,
              "detail.i01": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Доля hill_share/water_share вне [0,1] даёт I-03.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.share_out_of_range": true,
              "detail.i03": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Непрерывность духа вне [0,1] даёт I-03.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.continuity_out_of_range": true,
              "detail.i03": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Валидатор обнаруживает дубли слияний (I-06), проходящую реку с входом и выходом в одной горе (I-07) и выбранное направление течения без правила (I-08), но не считает нарушением два разных слияния.",
    "source": "README.md, раздел «Вода»; src/geosite/validate.py, CODES I-06–I-08",
    "claims": [
      {
        "id": "C1",
        "text": "Две записи слияния с тем же водотоком и расстояниями в пределах 50 м дают I-06.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.duplicate_confluence": true,
              "detail.i06": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Два слияния с тем же водотоком на существенно разных расстояниях не дают I-06.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.distinct_confluence": true,
              "detail.i06": false
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Проходящая река с одинаковыми in_mountain и out_mountain даёт I-07.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.passing_river_same_mountain": true,
              "detail.i07": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "flow_chosen без flow_rule даёт I-08.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.flow_chosen_without_rule": true,
              "detail.i08": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Валидатор проверяет диапазон высот и совпадение высоты участка с DEM в пределах 1 м; нарушения имеют код I-09.",
    "source": "src/geosite/validate.py, CODES I-09 и docstring validate()",
    "claims": [
      {
        "id": "C1",
        "text": "Высота участка вне допустимого диапазона даёт I-09.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.elev_out_of_range": true,
              "detail.i09": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Расхождение site.elev_m с переданной DEM-высотой больше 1 м даёт I-09.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.dem_mismatch": true,
              "detail.i09": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Низкая уверенность выбора направления течения должна сопровождаться предупреждением в quality.warnings; иначе валидатор выставляет I-10. При наличии предупреждения I-10 быть не должно.",
    "source": "src/geosite/validate.py, CODES I-10; README.md, раздел о направлении течения",
    "claims": [
      {
        "id": "C1",
        "text": "flow_confidence=low без предупреждения о water.flow даёт I-10.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.low_flow_confidence": true,
              "detail.flow_warning_present": false,
              "detail.i10": true
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "flow_confidence=low с предупреждением о water.flow не даёт I-10.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.low_flow_confidence": true,
              "detail.flow_warning_present": true,
              "detail.i10": false
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Версии алгоритмов должны быть записаны в пакете; их отсутствие фиксируется нарушением I-11.",
    "source": "README.md, раздел «Защита от неверных расчётов»; src/geosite/validate.py, CODES I-11",
    "claims": [
      {
        "id": "C1",
        "text": "Пустой раздел algo даёт I-11.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.empty_algo": true,
              "detail.i11": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Нулевые значения измерений при выставленном флаге предела замера считаются нарушением I-12.",
    "source": "src/geosite/validate.py, CODES I-12; docs/calc/water_mouth.md",
    "claims": [
      {
        "id": "C1",
        "text": "Нулевое значение при width_capped/capped_sides даёт I-12.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.DONE",
              "detail.zero_with_cap": true,
              "detail.i12": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "apply_to_pack записывает результат проверки в quality: valid=false при наличии нарушений и сохраняет список нарушений.",
    "source": "src/geosite/validate.py, docstring apply_to_pack",
    "claims": [
      {
        "id": "C1",
        "text": "После применения непустого списка нарушений quality.valid=false и quality.violations не пуст.",
        "expect": [
          {
            "match": {
              "event": "APPLY.DONE",
              "detail.valid": false,
              "detail.violations_count": {"gt": 0}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "to_objects собирает по одному WaterObject на каждое измерение и сохраняет базовые пользовательские поля измерения.",
    "source": "src/geosite/water_pack.py, docstring модуля и to_objects",
    "claims": [
      {
        "id": "C1",
        "text": "Количество объектов совпадает с количеством измерений, базовые поля id/name/kind/расстояния/горы/изгиб сохраняются.",
        "expect": [
          {
            "match": {
              "event": "TO_OBJECTS.DONE",
              "detail.count_out": {"gte": 1},
              "detail.count_in": {"gte": 1},
              "detail.count_matches": true,
              "detail.basic_total": {"gte": 1},
              "detail.basic_all_preserved": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "WaterObject должен сохранять выбранное направление течения: flow_chosen, flow_rule и flow_confidence должны попадать из измерения в пакет.",
    "source": "README.md, строка о направлении течения: в пакете flow_chosen, flow_rule, flow_confidence",
    "claims": [
      {
        "id": "C1",
        "text": "flow_chosen, flow_rule и flow_confidence измерения присутствуют в собранном WaterObject без потери значений.",
        "expect": [
          {
            "match": {
              "event": "TO_OBJECTS.DONE",
              "detail.flow_total": {"gte": 1},
              "detail.flow_all_preserved": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "WaterObject.water_mouth должен сохранять метаданные водных врат: width_capped, capped_sides, closure_confidence и enclosure.",
    "source": "docs/calc/water_mouth.md, пункты 2, 4, 7; README.md, строка о водных вратах",
    "claims": [
      {
        "id": "C1",
        "text": "Метаданные упора, уверенности и уклона бортов измерения присутствуют в собранном WaterMouth.",
        "expect": [
          {
            "match": {
              "event": "TO_OBJECTS.DONE",
              "detail.cap_total": {"gte": 1},
              "detail.cap_all_preserved": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "WaterObject должен сохранять вид изгиба bend_kind из измерения, чтобы пользователь видел различие между bend и петлёй.",
    "source": "README.md, раздел «Вода», поле bend_kind",
    "claims": [
      {
        "id": "C1",
        "text": "bend_kind измерения сохраняется в собранном WaterObject.",
        "expect": [
          {
            "match": {
              "event": "TO_OBJECTS.DONE",
              "detail.bend_total": {"gte": 1},
              "detail.bend_all_preserved": true
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "water_mask возвращает булев растр формы сетки рельефа: пустой набор даёт пустую маску, линии отмечаются пикселями и расширяются на radius_px, невалидные замкнутые полигоны чинятся и всё равно растрируются.",
    "source": "src/geosite/water_pack.py, docstring water_mask",
    "claims": [
      {
        "id": "C1",
        "text": "Пустой набор объектов даёт булев массив формы сетки без единого отмеченного пикселя.",
        "expect": [
          {
            "match": {
              "event": "WATER_MASK.DONE",
              "detail.has_features": false,
              "detail.shape_matches": true,
              "detail.is_bool": true,
              "detail.nonzero_pixels": 0
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Линия при radius_px=2 отмечает существенно больше пикселей, чем одна нерасширенная линия.",
        "expect": [
          {
            "match": {
              "event": "WATER_MASK.DONE",
              "detail.has_features": true,
              "detail.has_closed": false,
              "detail.radius_px": 2,
              "detail.shape_matches": true,
              "detail.nonzero_pixels": {"gte": 40}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Невалидный замкнутый полигон после починки даёт ненулевые пиксели маски.",
        "expect": [
          {
            "match": {
              "event": "WATER_MASK.DONE",
              "detail.has_closed": true,
              "detail.radius_px": 0,
              "detail.shape_matches": true,
              "detail.nonzero_pixels": {"gt": 0}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "sector_water_share возвращает доли воды по всем 24 горам для заданного кольца, в пределах [0,1], с учётом границ секторов и перехода через 0/360°.",
    "source": "src/geosite/water_pack.py, docstring sector_water_share; README.md, описание 24 гор",
    "claims": [
      {
        "id": "C1",
        "text": "Результат содержит все 24 горы, доли в [0,1] и совпадает с независимым подсчётом по кольцу и азимутам, включая сектор 子 около 0°.",
        "expect": [
          {
            "match": {
              "event": "SECTOR_WATER.DONE",
              "detail.n_sectors": 24,
              "detail.names_match": true,
              "detail.fractions_unit": true,
              "detail.independent_match": true,
              "detail.nonzero_sector_count": {"gte": 1}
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

_MISSING = object()


def _get(obj, key, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _num(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        value = float(value)
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    return None


def _has_code(violations, code):
    if not isinstance(violations, list):
        return False
    return any(isinstance(item, dict) and item.get("code") == code for item in violations)


def prove_validate(args, result):
    pack = args.get("pack") or {}
    violations = result if isinstance(result, list) else []
    radius_m = _num(args.get("radius_m"))
    if radius_m is None:
        radius_m = 20000.0
    dem_point = _num(args.get("dem_point"))

    sectors = pack.get("sectors") or []
    waters = pack.get("water") or []
    spirits = pack.get("four_spirits") or {}
    quality = pack.get("quality") or {}
    warnings = [str(x) for x in (quality.get("warnings") or [])]
    algo = pack.get("algo") or {}

    loop_high_ratio_not_inside = False
    loop_bad_ratio = False
    loop_valid = False

    nearest_negative = False
    nearest_beyond = False
    confluence_distance_negative = False
    duplicate_confluence = False
    distinct_confluence = False
    passing_river_same_mountain = False
    flow_chosen_without_rule = False
    low_flow_confidence = False
    closure_eq_one = False
    both_capped_closure_present = False
    both_capped_no_flag_closure = False
    both_capped_consistent = False
    zero_with_cap = False

    for water in waters:
        if not isinstance(water, dict):
            continue

        nearest = _num(water.get("nearest_m"))
        if nearest is not None:
            if nearest < 0:
                nearest_negative = True
            if nearest > radius_m:
                nearest_beyond = True

        loop = water.get("loop")
        if isinstance(loop, dict):  # loop object present
            ratio = _num(loop.get("ratio"))
            if ratio is None or ratio < 3.0:
                loop_bad_ratio = True
            else:
                if loop.get("site_inside") is True:
                    loop_valid = True
                else:
                    loop_high_ratio_not_inside = True

        confluences = water.get("confluences") or []
        conf_data = []
        for confluence in confluences:
            if not isinstance(confluence, dict):
                continue
            dist = _num(confluence.get("dist_m"))
            if dist is not None and dist < 0:
                confluence_distance_negative = True
            other = str(confluence.get("with"))
            conf_data.append((other, dist if dist is not None else 0.0))
        for i in range(len(conf_data)):
            for j in range(i + 1, len(conf_data)):
                other_i, dist_i = conf_data[i]
                other_j, dist_j = conf_data[j]
                if other_i == other_j and abs(dist_i - dist_j) < 50.0:
                    duplicate_confluence = True
                else:
                    distinct_confluence = True

        crossings = _num(water.get("crossings_2km")) or 0.0
        angle = _num(water.get("crossing_angle_deg")) or 0.0
        in_m = water.get("in_mountain")
        out_m = water.get("out_mountain")
        if (water.get("kind") == "river"
                and nearest is not None and nearest < 3000.0
                and crossings >= 2.0
                and angle >= 30.0
                and in_m is not None and in_m == out_m):
            passing_river_same_mountain = True

        if water.get("flow_chosen") and water.get("flow_rule") is None:
            flow_chosen_without_rule = True

        if water.get("flow_confidence") == "low":
            low_flow_confidence = True

        mouth = water.get("water_mouth")
        if isinstance(mouth, dict) and mouth:
            closure = _num(mouth.get("closure_index"))
            capped_sides = _num(mouth.get("capped_sides")) or 0.0
            capped_flag = mouth.get("width_capped") is True

            if closure is not None and abs(closure - 1.0) < 1e-12:
                closure_eq_one = True

            if capped_sides >= 2.0 and closure is not None:
                both_capped_closure_present = True
                if not capped_flag:
                    both_capped_no_flag_closure = True

            if (capped_sides >= 2.0
                    and closure is None
                    and mouth.get("closure_reason") == "flat_valley"
                    and capped_flag):
                both_capped_consistent = True

            cap_any = capped_flag or capped_sides > 0.0
            if cap_any:
                for key in ("closure_index", "width_m", "left_hill_m", "right_hill_m"):
                    val = _num(mouth.get(key))
                    if val is not None and abs(val) < 1e-12:
                        zero_with_cap = True

    bad_mountain = False
    bad_azimuth = False
    share_out_of_range = False
    for sector in sectors:
        if not isinstance(sector, dict):
            continue
        name = sector.get("mountain")
        if name not in set(__import__("geosite.geo", fromlist=["MOUNTAINS"]).MOUNTAINS):
            bad_mountain = True
        for key in ("from_deg", "to_deg"):
            deg = _num(sector.get(key))
            if deg is None or not (0.0 <= deg < 360.0):
                bad_azimuth = True
        for ring in sector.get("rings") or []:
            if not isinstance(ring, dict):
                continue
            for key in ("water_share", "hill_share"):
                val = _num(ring.get(key))
                if val is not None and not (0.0 <= val <= 1.0):
                    share_out_of_range = True

    continuity_out_of_range = False
    spirit_distance_negative = False
    for key in ("tortoise", "bird", "dragon", "tiger"):
        spirit = spirits.get(key) or {}
        if not isinstance(spirit, dict):
            continue
        cont = _num(spirit.get("continuity"))
        if cont is not None and not (0.0 <= cont <= 1.0):
            continuity_out_of_range = True
        dist_km = _num(spirit.get("dist_km"))
        if dist_km is not None and dist_km < 0.0:
            spirit_distance_negative = True

    site = pack.get("site") or {}
    elev = _num(site.get("elev_m"))
    elev_out_of_range = elev is not None and not (-430.0 <= elev <= 8850.0)
    dem_mismatch = (elev is not None and dem_point is not None
                    and abs(elev - dem_point) > 1.0)

    flow_warning_present = any(
        ("water.flow" in item or "flow_conflict" in item) for item in warnings
    )
    empty_algo = len(algo) == 0

    detail = {
        "i01": _has_code(violations, "I-01"),
        "i02": _has_code(violations, "I-02"),
        "i03": _has_code(violations, "I-03"),
        "i04": _has_code(violations, "I-04"),
        "i05": _has_code(violations, "I-05"),
        "i06": _has_code(violations, "I-06"),
        "i07": _has_code(violations, "I-07"),
        "i08": _has_code(violations, "I-08"),
        "i09": _has_code(violations, "I-09"),
        "i10": _has_code(violations, "I-10"),
        "i11": _has_code(violations, "I-11"),
        "i12": _has_code(violations, "I-12"),
        "loop_high_ratio_not_inside": loop_high_ratio_not_inside,
        "loop_bad_ratio": loop_bad_ratio,
        "loop_valid": loop_valid,
        "closure_eq_one": closure_eq_one,
        "both_capped_closure_present": both_capped_closure_present,
        "both_capped_no_flag_closure": both_capped_no_flag_closure,
        "both_capped_consistent": both_capped_consistent,
        "nearest_negative": nearest_negative,
        "nearest_beyond": nearest_beyond,
        "confluence_distance_negative": confluence_distance_negative,
        "spirit_distance_negative": spirit_distance_negative,
        "bad_mountain": bad_mountain,
        "bad_azimuth": bad_azimuth,
        "share_out_of_range": share_out_of_range,
        "continuity_out_of_range": continuity_out_of_range,
        "duplicate_confluence": duplicate_confluence,
        "distinct_confluence": distinct_confluence,
        "passing_river_same_mountain": passing_river_same_mountain,
        "flow_chosen_without_rule": flow_chosen_without_rule,
        "elev_out_of_range": elev_out_of_range,
        "dem_mismatch": dem_mismatch,
        "low_flow_confidence": low_flow_confidence,
        "flow_warning_present": flow_warning_present,
        "empty_algo": empty_algo,
        "zero_with_cap": zero_with_cap,
    }
    emit(
        "VALIDATE.DONE",
        req=[
            "REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004",
            "REQ-0005", "REQ-0006", "REQ-0007", "REQ-0008", "REQ-0009",
        ],
        detail=detail,
    )


def prove_apply(args, result):
    quality = _get(result, "quality", {}) or {}
    violations = _get(quality, "violations", []) or []
    emit(
        "APPLY.DONE",
        req=["REQ-0010"],
        detail={
            "valid": _get(quality, "valid", None),
            "violations_count": len(violations) if hasattr(violations, "__len__") else 0,
        },
    )


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    objects = result or []

    count_in = len(metrics) if hasattr(metrics, "__len__") else 0
    count_out = len(objects) if hasattr(objects, "__len__") else 0
    count_matches = count_in == count_out

    basic_keys = (
        "id", "name", "kind", "nearest_m", "in_mountain", "out_mountain",
        "bend", "straight_at_site", "tidal", "outflow_visible",
        "curvature_radius_m", "flow_ways_share", "crossings_2km",
        "crossing_angle_deg",
    )
    flow_keys = ("flow_chosen", "flow_rule", "flow_confidence")
    mouth_meta_keys = (
        "width_capped", "capped_sides", "closure_confidence", "enclosure",
    )

    basic_total = 0
    basic_matched = 0
    flow_total = 0
    flow_matched = 0
    cap_total = 0
    cap_matched = 0
    bend_total = 0
    bend_matched = 0

    pairs = zip(metrics, objects)
    for metric, obj in pairs:
        for key in basic_keys:
            expected = _get(metric, key, _MISSING)
            if expected is _MISSING:
                continue
            basic_total += 1
            actual = _get(obj, key, _MISSING)
            if actual is not _MISSING and actual == expected:
                basic_matched += 1

        for key in flow_keys:
            expected = _get(metric, key, _MISSING)
            if expected is _MISSING or expected is None:
                continue
            flow_total += 1
            actual = _get(obj, key, _MISSING)
            if actual is not _MISSING and actual == expected:
                flow_matched += 1

        input_mouth = _get(metric, "water_mouth", None)
        output_mouth = _get(obj, "water_mouth", None)
        if input_mouth is not None:
            for key in mouth_meta_keys:
                expected = _get(input_mouth, key, _MISSING)
                if expected is _MISSING or expected is None:
                    continue
                cap_total += 1
                actual = _get(output_mouth, key, _MISSING)
                if actual is not _MISSING and actual == expected:
                    cap_matched += 1

        expected_bend = _get(metric, "bend_kind", _MISSING)
        if expected_bend is not _MISSING and expected_bend is not None:
            bend_total += 1
            actual_bend = _get(obj, "bend_kind", _MISSING)
            if actual_bend is not _MISSING and actual_bend == expected_bend:
                bend_matched += 1

    detail = {
        "count_in": count_in,
        "count_out": count_out,
        "count_matches": count_matches,
        "basic_total": basic_total,
        "basic_matched": basic_matched,
        "basic_all_preserved": basic_total > 0 and basic_matched == basic_total,
        "flow_total": flow_total,
        "flow_matched": flow_matched,
        "flow_all_preserved": flow_total > 0 and flow_matched == flow_total,
        "cap_total": cap_total,
        "cap_matched": cap_matched,
        "cap_all_preserved": cap_total > 0 and cap_matched == cap_total,
        "bend_total": bend_total,
        "bend_matched": bend_matched,
        "bend_all_preserved": bend_total > 0 and bend_matched == bend_total,
    }
    emit("TO_OBJECTS.DONE", req=["REQ-0011", "REQ-0012", "REQ-0013", "REQ-0014"], detail=detail)


def prove_water_mask(args, result):
    features = args.get("features") or []
    grid = args.get("grid")
    radius_px = args.get("radius_px", 1)
    try:
        radius_px = int(radius_px)
    except Exception:
        radius_px = -1

    arr = np.asarray(result)
    grid_data = _get(grid, "data", None)
    grid_shape = tuple(grid_data.shape) if grid_data is not None and hasattr(grid_data, "shape") else None
    shape_matches = grid_shape is not None and tuple(arr.shape) == grid_shape
    is_bool = str(arr.dtype) == "bool"
    nonzero_pixels = int(arr.astype(bool).sum()) if arr.size else 0

    has_features = len(features) > 0
    has_closed = False
    for feature in features:
        coords = _get(feature, "coords", None) or []
        if len(coords) > 3:
            first = coords[0]
            last = coords[-1]
            if first[0] == last[0] and first[1] == last[1]:
                has_closed = True
                break

    emit(
        "WATER_MASK.DONE",
        req=["REQ-0015"],
        detail={
            "has_features": has_features,
            "has_closed": has_closed,
            "radius_px": radius_px,
            "shape_matches": bool(shape_matches),
            "is_bool": bool(is_bool),
            "nonzero_pixels": nonzero_pixels,
        },
    )


def prove_sector_water_share(args, result):
    mask = np.asarray(args.get("mask"), dtype=bool).ravel()
    frame = args.get("frame")
    bearing = np.asarray(_get(frame, "bearing", []), dtype=float).ravel()
    dist = np.asarray(_get(frame, "dist", []), dtype=float).ravel()
    valid = np.asarray(_get(frame, "valid", []), dtype=bool).ravel()

    ring_km = args.get("ring_km") or (0.0, 0.0)
    r0 = float(ring_km[0]) * 1000.0
    r1 = float(ring_km[1]) * 1000.0

    from geosite import geo
    names = list(geo.MOUNTAINS)

    ring_mask = (dist >= r0) & (dist < r1) & valid
    counts = [0] * 24
    water_counts = [0] * 24

    n = min(len(mask), len(bearing), len(dist), len(valid))
    for i in range(n):
        if not ring_mask[i]:
            continue
        b = float(bearing[i]) % 360.0
        idx = int(math.floor((b + 7.5) / 15.0)) % 24
        counts[idx] += 1
        if mask[i]:
            water_counts[idx] += 1

    expected = {}
    for idx, name in enumerate(names):
        expected[name] = round(water_counts[idx] / counts[idx], 3) if counts[idx] else 0.0

    result_dict = result if isinstance(result, dict) else {}
    names_match = set(result_dict.keys()) == set(names)
    fractions_unit = True
    independent_match = names_match
    nonzero_sector_count = 0

    for name in names:
        value = result_dict.get(name)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            if not (0.0 <= float(value) <= 1.0):
                fractions_unit = False
            if float(value) > 0.0:
                nonzero_sector_count += 1
        else:
            fractions_unit = False
            independent_match = False
            continue
        if abs(round(float(value), 6) - round(float(expected.get(name, 0.0)), 6)) > 1e-9:
            independent_match = False

    emit(
        "SECTOR_WATER.DONE",
        req=["REQ-0016"],
        detail={
            "n_sectors": len(result_dict),
            "names_match": names_match,
            "fractions_unit": fractions_unit,
            "independent_match": independent_match,
            "nonzero_sector_count": nonzero_sector_count,
        },
    )


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.validate:apply_to_pack": prove_apply,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:water_mask": prove_water_mask,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import validate as V
from geosite.water_pack import sector_water_share, to_objects, water_mask


def _pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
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
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def test_loop_high_ratio_outside_contour():
    pack = _pack()
    pack["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "site_inside": False,
    }
    V.validate(pack)


def test_closure_index_equal_one():
    pack = _pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 1.0,
        "width_capped": False,
        "capped_sides": 0,
        "width_m": 5000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack)


def test_capped_sides_without_width_capped_flag():
    pack = _pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "width_capped": False,
        "capped_sides": 2,
        "width_m": 6000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack)


def test_consistent_both_sides_capped_null_closure():
    pack = _pack()
    pack["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": None,
        "width_capped": True,
        "capped_sides": 2,
        "width_m": 6000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
        "closure_reason": "flat_valley",
    }
    V.validate(pack)


def test_negative_confluence_distance():
    pack = _pack()
    pack["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": -5.0, "mountain": "卯"}
    ]
    V.validate(pack)


def test_negative_spirit_distance():
    pack = _pack()
    pack["four_spirits"]["tiger"]["dist_km"] = -2.0
    V.validate(pack)


def test_spirit_continuity_out_of_range():
    pack = _pack()
    pack["four_spirits"]["tortoise"]["continuity"] = 1.5
    V.validate(pack)


def test_to_objects_preserves_measurements():
    metric = SimpleNamespace(
        id="osm-T-river",
        name="Thames",
        kind="river",
        order=None,
        in_mountain="坤",
        out_mountain="辰",
        nearest_m=463.6,
        bend="outer",
        bend_kind="loop",
        straight_at_site=False,
        tidal=True,
        confluences=[{"with": "osm-B-river", "dist_m": 100.0, "mountain": "卯"}],
        water_mouth={
            "mountain": "乙",
            "closure_index": 0.25,
            "width_m": 5000.0,
            "left_hill_m": 10.0,
            "right_hill_m": 20.0,
            "width_capped": True,
            "capped_sides": 1,
            "closure_confidence": "low",
            "enclosure": 0.333333,
            "closure_reason": None,
        },
        outflow_visible=False,
        curvature_radius_m=8000.0,
        loop=None,
        between_branches=None,
        flow_ways_share=0.85,
        crossings_2km=2,
        crossing_angle_deg=75.0,
        flow_dem_dir=None,
        flow_osm_dir=None,
        flow_agree=None,
        flow_chosen="downstream_toward_end",
        flow_rule=2,
        flow_confidence="medium",
        source=None,
    )
    to_objects([metric])


def _mask_grid():
    epsg = 32631
    forward = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    inverse = Transformer.from_crs(f"EPSG:{epsg}", "EPSG:4326", always_xy=True)

    cx, cy = forward.transform(0.0, 0.0)
    n = 20
    res = 20.0
    x0 = cx - 200.0
    y0 = cy - 200.0
    data = np.zeros((n, n), dtype="float32")
    transform = Affine(res, 0.0, x0, 0.0, -res, y0 + n * res)
    grid = SimpleNamespace(data=data, transform=transform)
    site_xy = np.array([cx, cy])
    return epsg, inverse, cx, cy, grid, site_xy


def test_water_mask_empty_line_and_invalid_polygon():
    epsg, inverse, cx, cy, grid, site_xy = _mask_grid()

    water_mask(
        [],
        epsg=epsg,
        site_xy=site_xy,
        grid=grid,
        radius_px=1,
    )

    p_left = inverse.transform(cx - 180.0, cy)
    p_right = inverse.transform(cx + 180.0, cy)
    line_feature = SimpleNamespace(coords=[p_left, p_right])
    water_mask(
        [line_feature],
        epsg=epsg,
        site_xy=site_xy,
        grid=grid,
        radius_px=2,
    )

    p0 = inverse.transform(cx - 100.0, cy - 100.0)
    p1 = inverse.transform(cx + 100.0, cy + 100.0)
    p2 = inverse.transform(cx - 100.0, cy + 100.0)
    p3 = inverse.transform(cx + 100.0, cy - 100.0)
    polygon_feature = SimpleNamespace(coords=[p0, p1, p2, p3, p0])
    water_mask(
        [polygon_feature],
        epsg=epsg,
        site_xy=site_xy,
        grid=grid,
        radius_px=0,
    )


def test_sector_water_share_wraparound_and_ring_filter():
    bearings = list(np.arange(24, dtype=float) * 15.0)
    dists = [3000.0] * 24
    valid = [True] * 24
    mask_values = [False] * 24

    mask_values[0] = True
    mask_values[23] = True

    bearings.extend([0.0, 345.0, 180.0])
    dists.extend([1000.0, 9000.0, 3000.0])
    valid.extend([True, True, False])
    mask_values.extend([True, True, True])

    mask = np.asarray(mask_values, dtype=bool)
    frame = SimpleNamespace(
        bearing=np.asarray(bearings, dtype=float),
        dist=np.asarray(dists, dtype=float),
        valid=np.asarray(valid, dtype=bool),
    )
    sector_water_share(mask, frame, ring_km=(2.0, 8.0))
>>>
<<<FILE bugs.json
{
  "REQ-0001#C1": "validate() проверяет у loop только ratio >= 3 и не требует site_inside=true; поэтому петля с ratio >= 3 вне контура не получает I-05.",
  "REQ-0002#C1": "validate() принимает closure_index=1.0, проверяя 0 <= closure_index <= 1.0, хотя по формуле поле должно лежать в [0, 1).",
  "REQ-0002#C3": "I-04 в validate() срабатывает только при width_capped is True и не срабатывает по факту capped_sides >= 2, если флаг width_capped не выставлен.",
  "REQ-0003#C3": "I-02 в validate() проверяется только для nearest_m воды и не проверяет отрицательные dist_m у слияний.",
  "REQ-0003#C4": "I-02 в validate() не проверяет отрицательные расстояния dist_km у четырёх духов.",
  "REQ-0012#C1": "to_objects() не передаёт в WaterObject поля flow_chosen, flow_rule и flow_confidence из WaterMetrics, поэтому выбранное направление течения теряется при сборке пакета.",
  "REQ-0013#C1": "to_objects() копирует из water_mouth только mountain, closure_index, width_m, left_hill_m и right_hill_m, теряя width_capped, capped_sides, closure_confidence и enclosure.",
  "REQ-0014#C1": "to_objects() не передаёт bend_kind из WaterMetrics в WaterObject, поэтому вид изгиба теряется при сборке пакета."
}
>>>
