<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 57934, "completion_tokens": 19846, "total_tokens": 77780, "prompt_tokens_details": {"cached_tokens": 41984}, "completion_tokens_details": {"reasoning_tokens": 4178}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.01442605, "allowance": 0.00865563, "tokens": {"input": 15950, "output": 19846, "reasoning": 4178, "cache_read": 41984, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "SRTM HGT читается как квадратная сетка int16 big-endian; -32768 означает отсутствие данных и превращается в NaN; валидные высоты сохраняются; transform привязан к имени тайла.",
    "source": "docs/calc/dem.md; src/geosite/dem.py:read_hgt",
    "claims": [
      {
        "id": "C1",
        "text": "После чтения HGT с -32768 все такие ячейки равны NaN, валидные значения сохранены, форма и origin transform соответствуют файлу.",
        "expect": [
          {
            "match": {
              "event": "DEM.HGT",
              "detail.raw_nodata_count": {"gt": 0},
              "detail.nodata_all_nan": {"eq": true},
              "detail.valid_preserved": {"eq": true},
              "detail.shape_ok": {"eq": true},
              "detail.origin_ok": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "По умолчанию берётся Copernicus; если основной источник недоступен, загружается SRTM, а фактический source и label записываются в результат.",
    "source": "docs/calc/dem.md; src/geosite/dem.py:load_dem",
    "claims": [
      {
        "id": "C1",
        "text": "При автоматическом выборе и падении основного источника результат помечен source=srtm с согласованным SRTM label.",
        "expect": [
          {
            "match": {
              "event": "DEM.LOAD",
              "detail.requested": {"eq": "auto"},
              "detail.source": {"eq": "srtm"},
              "detail.source_label_consistent": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Сглаживание макрорельефа убирает локальный выброс, сохраняя форму, transform, CRS и маску NaN.",
    "source": "README.md; src/geosite/dem.py:smooth",
    "claims": [
      {
        "id": "C1",
        "text": "Для сетки с одиночным пиком и NaN сглаживание уменьшает пик и сохраняет NaN, форму и привязку.",
        "expect": [
          {
            "match": {
              "event": "DEM.SMOOTH",
              "detail.peak_excess": {"gt": 100},
              "detail.has_nan": {"eq": true},
              "detail.shape_same": {"eq": true},
              "detail.nan_preserved": {"eq": true},
              "detail.transform_same": {"eq": true},
              "detail.crs_same": {"eq": true},
              "detail.spike_attenuated": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "gradient считает уклон в градусах и экспозицию как азимут ската от севера.",
    "source": "src/geosite/dem.py:gradient; тесты рельефа",
    "claims": [
      {
        "id": "C1",
        "text": "На наклонной плоскости рассчитанные уклон и экспозиция совпадают с независимой линейной подгонкой.",
        "expect": [
          {
            "match": {
              "event": "DEM.GRADIENT",
              "detail.planar_fit": {"eq": true},
              "detail.expected_slope_deg": {"gt": 5},
              "detail.slope_match": {"eq": true},
              "detail.aspect_match": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "tiles_for_bbox возвращает без дублей все тайлы, необходимые для покрытия заданного прямоугольника.",
    "source": "src/geosite/dem.py:tiles_for_bbox",
    "claims": [
      {
        "id": "C1",
        "text": "Список тайлов покрывает угловые ячейки bbox и не содержит повторов.",
        "expect": [
          {
            "match": {
              "event": "DEM.TILES",
              "detail.covers_required": {"eq": true},
              "detail.unique": {"eq": true},
              "detail.count": {"gte": 1}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "_dump_pack выдаёт валидный JSON, сохраняет воду и печатает каждый водный объект компактно одной строкой.",
    "source": "src/geosite/pack.py:_dump_pack",
    "claims": [
      {
        "id": "C1",
        "text": "Результат разбирается как JSON, массив water совпадает с исходным, а каждый его элемент присутствует в компактной строковой форме.",
        "expect": [
          {
            "match": {
              "event": "PACK.DUMP",
              "detail.has_water_count": {"gt": 1},
              "detail.json_valid": {"eq": true},
              "detail.water_roundtrip": {"eq": true},
              "detail.compact_water": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "_prune выбрасывает пустые поля и ставшие пустыми вложенные контейнеры, но сохраняет явный null для ключей из KEEP_NULL.",
    "source": "src/geosite/pack.py:_prune",
    "claims": [
      {
        "id": "C1",
        "text": "После рекурсивной чистки в результате нет пустых словарей и списков.",
        "expect": [
          {
            "match": {
              "event": "PACK.PRUNE",
              "detail.has_probe": {"eq": true},
              "detail.empty_container_count": {"eq": 0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Явный null в поле source сохраняется, обычный null удаляется, прочее значение сохраняется.",
        "expect": [
          {
            "match": {
              "event": "PACK.PRUNE",
              "detail.has_probe": {"eq": true},
              "detail.source_null_preserved": {"eq": true},
              "detail.ordinary_null_dropped": {"eq": true},
              "detail.keep_value_preserved": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "trim_water оставляет русла до 3 км включая нулевое расстояние, доки/моря до 2 км, прочую воду до 1 км и всё с найденными слияниями.",
    "source": "src/geosite/pack.py:trim_water, RIVER_KEEP_M, OTHER_KEEP_M, WATERBODY_KEEP_M",
    "claims": [
      {
        "id": "C1",
        "text": "Русло с nearest_m=0 остаётся в пакете.",
        "expect": [
          {
            "match": {
              "event": "PACK.TRIM",
              "detail.id": {"eq": "probe-river-zero"},
              "detail.expected_keep": {"eq": true},
              "detail.actual_keep": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Док в 1.8 км остаётся.",
        "expect": [
          {
            "match": {
              "event": "PACK.TRIM",
              "detail.id": {"eq": "probe-dock-1800"},
              "detail.expected_keep": {"eq": true},
              "detail.actual_keep": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Озеро в 1.5 км отбрасывается.",
        "expect": [
          {
            "match": {
              "event": "PACK.TRIM",
              "detail.id": {"eq": "probe-lake-1500"},
              "detail.expected_keep": {"eq": false},
              "detail.actual_keep": {"eq": false}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Далёкое русло со слияниями сохраняется.",
        "expect": [
          {
            "match": {
              "event": "PACK.TRIM",
              "detail.id": {"eq": "probe-far-conf"},
              "detail.expected_keep": {"eq": true},
              "detail.actual_keep": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "У площадного водного объекта удаляются речные поля, но сохраняются свойства самого водоёма.",
    "source": "src/geosite/pack.py:_strip_area_fields; README E-018",
    "claims": [
      {
        "id": "C1",
        "text": "У area-объекта удалены in_mountain и loop, но сохранены nearest_m и kind.",
        "expect": [
          {
            "match": {
              "event": "PACK.STRIP",
              "detail.is_area": {"eq": true},
              "detail.has_in_mountain": {"eq": false},
              "detail.has_loop": {"eq": false},
              "detail.kept_nearest": {"eq": true},
              "detail.kept_kind": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Речные поля length_2km_m и same_mountain_reason также удаляются у area-объекта.",
        "expect": [
          {
            "match": {
              "event": "PACK.STRIP",
              "detail.is_area": {"eq": true},
              "detail.input_has_length": {"eq": true},
              "detail.input_has_same_reason": {"eq": true},
              "detail.has_length": {"eq": false},
              "detail.has_same_reason": {"eq": false}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Атрибуция WorldCover добавляется только тогда, когда слой действительно считан.",
    "source": "src/geosite/pack.py:_attribution",
    "claims": [
      {
        "id": "C1",
        "text": "При наличии cover в атрибуции есть WorldCover.",
        "expect": [
          {
            "match": {
              "event": "PACK.ATTR",
              "detail.cover_truthy": {"eq": true},
              "detail.has_worldcover": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Без cover атрибуции WorldCover нет.",
        "expect": [
          {
            "match": {
              "event": "PACK.ATTR",
              "detail.cover_truthy": {"eq": false},
              "detail.has_worldcover": {"eq": false}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "build_pack записывает site_pack.json корректной схемы и фигуры, а атрибуция соответствует фактическому источнику рельефа.",
    "source": "README.md; src/geosite/pack.py:build_pack, _attribution",
    "claims": [
      {
        "id": "C1",
        "text": "site_pack.json записан со схемой, созданы роза, горизонт и отмывка.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILD",
              "detail.written": {"eq": true},
              "detail.schema_ok": {"eq": true},
              "detail.rose_exists": {"eq": true},
              "detail.horizon_exists": {"eq": true},
              "detail.hillshade_exists": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Для Copernicus в атрибуции есть Copernicus и нет SRTM.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILD",
              "detail.dem_source": {"eq": "copernicus"},
              "detail.has_copernicus_attr": {"eq": true},
              "detail.has_srtm_attr": {"eq": false}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Для SRTM в атрибуции есть SRTM и нет Copernicus.",
        "expect": [
          {
            "match": {
              "event": "PACK.BUILD",
              "detail.dem_source": {"eq": "srtm"},
              "detail.has_srtm_attr": {"eq": true},
              "detail.has_copernicus_attr": {"eq": false}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Петля допустима только при одновременном выполнении ratio >= 3, turn_deg >= 180 и area_k >= 0.05; иначе валидатор обязан выдать I-05.",
    "source": "README.md «Вода»; src/geosite/validate.py CODES I-05",
    "claims": [
      {
        "id": "C1",
        "text": "При ratio >= 3 и area_k >= 0.05, но turn_deg < 180, выдаётся I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.LOOP",
              "detail.ratio_ok": {"eq": true},
              "detail.turn_ok": {"eq": false},
              "detail.area_ok": {"eq": true},
              "detail.should_violation": {"eq": true},
              "detail.has_i05": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При ratio >= 3 и turn_deg >= 180, но area_k < 0.05, выдаётся I-05.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.LOOP",
              "detail.ratio_ok": {"eq": true},
              "detail.turn_ok": {"eq": true},
              "detail.area_ok": {"eq": false},
              "detail.should_violation": {"eq": true},
              "detail.has_i05": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Скрытой вода считается при visible=false или hidden_share >= 0.8; видимое русло с hidden_share < 0.8 участвует в I-07.",
    "source": "docs/calc/invariants.md I-07",
    "claims": [
      {
        "id": "C1",
        "text": "Видимое русло с hidden_share в интервале (0, 0.8) и одинаковыми горами входа/выхода получает I-07.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.I07",
              "detail.hidden_share_lt_threshold": {"eq": true},
              "detail.should_violation": {"eq": true},
              "detail.has_i07": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Русло с hidden_share >= 0.8 исключается из I-07.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.I07",
              "detail.hidden_share_ge_threshold": {"eq": true},
              "detail.should_violation": {"eq": false},
              "detail.has_i07": {"eq": false}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "I-07b даёт предупреждение для видимого объяснимого совпадения, но скрытая вода исключается из обеих проверок.",
    "source": "docs/calc/invariants.md I-07b",
    "claims": [
      {
        "id": "C1",
        "text": "Для видимого кандидата с причиной short/tangent предупреждение появляется.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.WARNINGS",
              "detail.visible_candidate": {"eq": true},
              "detail.visible_warning_count": {"gt": 0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Для скрытого кандидата предупреждение не появляется.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.WARNINGS",
              "detail.hidden_candidate": {"eq": true},
              "detail.hidden_warning_count": {"eq": 0}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Эвристические поля flow_chosen и water_mouth.closure_index/enclosure обязаны иметь парное поле уверенности, иначе I-10.",
    "source": "docs/calc/invariants.md I-10",
    "claims": [
      {
        "id": "C1",
        "text": "flow_chosen без flow_confidence даёт I-10.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.I10",
              "detail.missing_flow_conf": {"eq": true},
              "detail.has_i10": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "water_mouth с closure_index/enclosure без closure_confidence даёт I-10.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.I10",
              "detail.missing_mouth_conf": {"eq": true},
              "detail.has_i10": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Версия каждого модуля, записанная в algo пакета, сверяется с версией кода; расхождение — I-11.",
    "source": "docs/calc/invariants.md I-11; src/geosite/validate.py:CODE_VERSIONS",
    "claims": [
      {
        "id": "C1",
        "text": "Расхождение algo.water с версией кода даёт I-11 по algo.water.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.ALGO",
              "detail.water_present": {"eq": true},
              "detail.water_matches_code": {"eq": false},
              "detail.has_i11_water": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Расхождение algo.pack с ALGO_VERSION модуля pack даёт I-11 по algo.pack.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.ALGO",
              "detail.pack_present": {"eq": true},
              "detail.pack_matches_code": {"eq": false},
              "detail.has_i11_pack": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "При упёртом замере водных врат действуют I-04 и I-12: нельзя писать closure_index при двух упёртых сторонах и нельзя писать ноль при флаге предела.",
    "source": "src/geosite/validate.py CODES I-04/I-12; docs/calc/invariants.md",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index при width_capped=true и capped_sides=2 даёт I-04.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.MOUTH",
              "detail.should_i04": {"eq": true},
              "detail.has_i04": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Нулевая метрика врат при флаге предела даёт I-12.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.MOUTH",
              "detail.should_i12": {"eq": true},
              "detail.has_i12": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0018": {
    "text": "Повторяющиеся слияния одной пары на расстоянии менее 50 м дают I-06.",
    "source": "src/geosite/validate.py CODES I-06",
    "claims": [
      {
        "id": "C1",
        "text": "Дубли слияния распознаются как I-06.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.I06",
              "detail.should_duplicate": {"eq": true},
              "detail.has_i06": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0019": {
    "text": "flow_chosen без flow_rule является нарушением I-08.",
    "source": "src/geosite/validate.py CODES I-08",
    "claims": [
      {
        "id": "C1",
        "text": "Выбранное направление без правила даёт I-08.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.FLOW",
              "detail.should_i08": {"eq": true},
              "detail.has_i08": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0020": {
    "text": "Сумма долей покрова WorldCover (water_wc, built, tree, open) больше 1 является нарушением I-15.",
    "source": "src/geosite/validate.py:_check_water_calibration",
    "claims": [
      {
        "id": "C1",
        "text": "При сумме больше 1.001 выдаётся I-15 для land_cover.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.COVER",
              "detail.should_i15_cover": {"eq": true},
              "detail.has_i15_cover": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0021": {
    "text": "apply_to_pack записывает valid=false при наличии нарушений и сохраняет список нарушений в quality.",
    "source": "src/geosite/validate.py:apply_to_pack",
    "claims": [
      {
        "id": "C1",
        "text": "При непустом списке нарушений quality.valid становится false, а quality.violations совпадает со списком.",
        "expect": [
          {
            "match": {
              "event": "VALIDATE.APPLY",
              "detail.violations_count": {"gt": 0},
              "detail.valid_matches": {"eq": true},
              "detail.violations_recorded": {"eq": true}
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

import gzip
import json
import math
import os
from pathlib import Path

from probe import emit


def _as_float(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _obj_get(obj, key, default=None):
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _has_violation(violations, code, prefix=None, exact=None):
    for item in violations or []:
        if not isinstance(item, dict) or item.get("code") != code:
            continue
        path = str(item.get("path", ""))
        if prefix is not None and not path.startswith(prefix):
            continue
        if exact is not None and path != exact:
            continue
        return True
    return False


def _affine6(transform):
    return (
        float(transform.a),
        float(transform.b),
        float(transform.c),
        float(transform.d),
        float(transform.e),
        float(transform.f),
    )


def prove_read_hgt(args, result):
    import numpy as np

    path = Path(args.get("path"))
    with gzip.open(path, "rb") as fh:
        raw = fh.read()

    side = int(round(math.sqrt(len(raw) / 2)))
    vals = np.frombuffer(raw, dtype=">i2").reshape(side, side).astype(np.float64)
    data, transform = result
    arr = np.asarray(data)

    nodata = vals == -32768
    raw_nodata_count = int(np.sum(nodata))
    nodata_all_nan = bool(np.all(np.isnan(arr[nodata]))) if raw_nodata_count else True

    valid = ~nodata
    valid_preserved = bool(np.allclose(arr[valid], vals[valid], atol=1e-3)) if np.any(valid) else True
    shape_ok = tuple(arr.shape) == (side, side)

    name = path.name.split(".")[0]
    lat_floor = int(name[1:3]) * (1 if name[0] == "N" else -1)
    lon_floor = int(name[4:7]) * (1 if name[3] == "E" else -1)
    step = 1.0 / (side - 1) if side > 1 else 0.0
    origin_ok = bool(
        abs(float(transform.c) - lon_floor) < 1e-9
        and abs(float(transform.f) - (lat_floor + 1.0)) < 1e-9
        and abs(float(transform.a) - step) < 1e-9
        and float(transform.e) < 0
    )

    emit(
        "DEM.HGT",
        req=["REQ-0001"],
        detail={
            "raw_nodata_count": raw_nodata_count,
            "nodata_all_nan": nodata_all_nan,
            "valid_preserved": valid_preserved,
            "shape_ok": shape_ok,
            "origin_ok": origin_ok,
        },
    )


def prove_load_dem(args, result):
    from geosite import dem as dem_module

    requested_source = args.get("source")
    env_source = os.environ.get("GEOSITE_DEM")
    requested = str(requested_source or env_source or "auto").lower()
    source = getattr(result, "source", None)
    label = getattr(result, "label", "")
    expected = {
        "copernicus": dem_module.DEM_LABEL,
        "srtm": dem_module.SRTM_LABEL,
    }.get(source)
    source_label_consistent = expected is not None and label == expected

    emit(
        "DEM.LOAD",
        req=["REQ-0002"],
        detail={
            "requested": requested,
            "source": source,
            "source_label_consistent": source_label_consistent,
        },
    )


def prove_smooth(args, result):
    import numpy as np

    grid = args.get("grid")
    if grid is None or result is None:
        return
    src = np.asarray(grid.data)
    dst = np.asarray(result.data)
    if src.size == 0 or src.size > 200000 or dst.shape != src.shape:
        return

    finite = src[np.isfinite(src)]
    if finite.size == 0:
        return

    median = float(np.median(finite))
    peak_excess = float(np.max(finite) - median)
    has_nan = bool(np.any(np.isnan(src)))
    nan_preserved = bool(np.all(np.isnan(dst[np.isnan(src)]))) if has_nan else True
    shape_same = src.shape == dst.shape
    transform_same = bool(np.allclose(_affine6(grid.transform), _affine6(result.transform), atol=1e-12))
    crs_same = str(grid.crs) == str(result.crs)

    try:
        peak_flat = int(np.nanargmax(src))
        peak_index = np.unravel_index(peak_flat, src.shape)
        peak_before = float(src[peak_index])
        peak_after = float(dst[peak_index])
        spike_attenuated = bool(
            math.isfinite(peak_after)
            and abs(peak_after - median) < abs(peak_before - median)
        )
    except Exception:
        spike_attenuated = False

    emit(
        "DEM.SMOOTH",
        req=["REQ-0003"],
        detail={
            "peak_excess": peak_excess,
            "has_nan": has_nan,
            "shape_same": shape_same,
            "nan_preserved": nan_preserved,
            "transform_same": transform_same,
            "crs_same": crs_same,
            "spike_attenuated": spike_attenuated,
        },
    )


def prove_gradient(args, result):
    import numpy as np

    grid = args.get("grid")
    if grid is None or result is None:
        return
    z = np.asarray(grid.data, dtype="float64")
    if z.size == 0 or z.size > 50000:
        return

    slope_arr, aspect_arr = result
    slope_arr = np.asarray(slope_arr)
    aspect_arr = np.asarray(aspect_arr)

    mask = np.isfinite(z)
    if int(np.sum(mask)) < 8 or slope_arr.size == 0 or aspect_arr.size == 0:
        emit("DEM.GRADIENT", req=["REQ-0004"], detail={"planar_fit": False})
        return

    rows, cols = np.nonzero(mask)
    values = z[rows, cols]
    resolution = float(getattr(grid, "resolution_m", 1.0) or 1.0)
    x = cols.astype("float64") * resolution
    y = -rows.astype("float64") * resolution
    design = np.column_stack([x, y, np.ones_like(x)])

    coef, *_ = np.linalg.lstsq(design, values, rcond=None)
    a, b, _ = [float(v) for v in coef]
    predicted = design @ coef
    rmse = float(np.sqrt(np.mean((values - predicted) ** 2)))
    scale = max(1.0, float(np.max(np.abs(values))))
    planar_fit = rmse < max(1e-3, 1e-4 * scale)

    expected_slope = math.degrees(math.atan(math.hypot(a, b)))
    expected_aspect = math.degrees(math.atan2(-a, -b)) % 360.0

    mid_r, mid_c = z.shape[0] // 2, z.shape[1] // 2
    got_slope = float(slope_arr[mid_r, mid_c])
    got_aspect = float(aspect_arr[mid_r, mid_c])
    slope_match = bool(math.isfinite(got_slope) and abs(got_slope - expected_slope) <= 0.25)
    aspect_diff = abs((got_aspect - expected_aspect + 180.0) % 360.0 - 180.0)
    aspect_match = bool(math.isfinite(got_aspect) and aspect_diff <= 1.5)

    emit(
        "DEM.GRADIENT",
        req=["REQ-0004"],
        detail={
            "planar_fit": planar_fit,
            "expected_slope_deg": expected_slope,
            "slope_match": slope_match,
            "aspect_match": aspect_match,
        },
    )


def prove_tiles_for_bbox(args, result):
    lat_min = float(args.get("lat_min"))
    lat_max = float(args.get("lat_max"))
    lon_min = float(args.get("lon_min"))
    lon_max = float(args.get("lon_max"))
    tiles = [tuple(int(v) for v in item) for item in (result or [])]

    required = {
        (la, lo)
        for la in range(math.floor(lat_min), math.floor(lat_max) + 1)
        for lo in range(math.floor(lon_min), math.floor(lon_max) + 1)
    }
    actual = set(tiles)
    covers_required = required.issubset(actual)
    unique = len(tiles) == len(actual)

    emit(
        "DEM.TILES",
        req=["REQ-0005"],
        detail={
            "covers_required": covers_required,
            "unique": unique,
            "count": len(tiles),
        },
    )


def _count_empty_containers(value):
    total = 0
    if isinstance(value, dict):
        if not value:
            total += 1
        for item in value.values():
            total += _count_empty_containers(item)
    elif isinstance(value, list):
        if not value:
            total += 1
        for item in value:
            total += _count_empty_containers(item)
    return total


def prove_prune(args, result):
    value = args.get("value")
    if not isinstance(value, dict):
        return
    has_probe = all(k in value for k in ("probe_outer", "probe_list", "keep"))
    if not has_probe:
        return

    empty_count = _count_empty_containers(result)
    source_null_preserved = isinstance(result, dict) and "source" in result and result.get("source") is None
    ordinary_null_dropped = isinstance(result, dict) and "dropped" not in result
    keep_value_preserved = isinstance(result, dict) and result.get("keep") == value.get("keep")

    emit(
        "PACK.PRUNE",
        req=["REQ-0007"],
        detail={
            "has_probe": True,
            "empty_container_count": empty_count,
            "source_null_preserved": source_null_preserved,
            "ordinary_null_dropped": ordinary_null_dropped,
            "keep_value_preserved": keep_value_preserved,
        },
    )


def prove_dump_pack(args, result):
    payload = args.get("payload")
    if not isinstance(payload, dict) or payload.get("_probe") != "dump":
        return

    text = str(result)
    try:
        parsed = json.loads(text)
        json_valid = True
    except Exception:
        parsed = {}
        json_valid = False

    water = payload.get("water") or []
    water_roundtrip = json_valid and parsed.get("water") == water
    compact_water = bool(
        json_valid
        and all(
            json.dumps(item, ensure_ascii=False, separators=(",", ":")) in text
            for item in water
        )
    )

    emit(
        "PACK.DUMP",
        req=["REQ-0006"],
        detail={
            "has_water_count": len(water),
            "json_valid": json_valid,
            "water_roundtrip": water_roundtrip,
            "compact_water": compact_water,
        },
    )


def prove_attribution(args, result):
    cover = args.get("cover")
    cover_truthy = bool(cover)
    has_worldcover = any("WorldCover" in str(item) for item in (result or []))
    emit(
        "PACK.ATTR",
        req=["REQ-0010"],
        detail={
            "cover_truthy": cover_truthy,
            "has_worldcover": has_worldcover,
        },
    )


def prove_build_pack(args, result):
    out_dir = Path(args.get("out_dir"))
    pack_path = out_dir / "site_pack.json"
    figures_dir = out_dir / "figures"

    written = pack_path.exists()
    parsed = {}
    if written:
        try:
            parsed = json.loads(pack_path.read_text(encoding="utf-8"))
        except Exception:
            parsed = {}

    schema_expected = getattr(result, "schema_id", "site_pack/2")
    schema_ok = bool(written and parsed.get("schema") == schema_expected)
    rose_exists = (figures_dir / "rose24.svg").exists()
    horizon_exists = (figures_dir / "horizon.svg").exists()
    hillshade_exists = (figures_dir / "hillshade_macro.png").exists()

    dem_source = str(args.get("dem_source") or "copernicus")
    attribution = list(getattr(result, "attribution", []) or [])
    has_copernicus_attr = any("Copernicus" in str(item) for item in attribution)
    has_srtm_attr = any(("SRTM" in str(item) or "NASA/USGS" in str(item)) for item in attribution)

    emit(
        "PACK.BUILD",
        req=["REQ-0011"],
        detail={
            "written": written,
            "schema_ok": schema_ok,
            "rose_exists": rose_exists,
            "horizon_exists": horizon_exists,
            "hillshade_exists": hillshade_exists,
            "dem_source": dem_source,
            "has_copernicus_attr": has_copernicus_attr,
            "has_srtm_attr": has_srtm_attr,
        },
    )


def prove_trim_water(args, result):
    objects = list(args.get("objects") or [])
    kept = list(result or [])
    kept_ids = {str(_obj_get(item, "id")) for item in kept}

    for item in objects:
        wid = _obj_get(item, "id")
        if wid is None or not str(wid).startswith("probe-"):
            continue

        kind = str(_obj_get(item, "kind", "") or "")
        nearest = _as_float(_obj_get(item, "nearest_m"))
        effective_nearest = 1e9 if nearest is None else nearest
        confluences = _obj_get(item, "confluences", None)
        has_confluences = bool(confluences)

        is_watercourse = kind in {"river", "stream", "canal", "culvert"}
        if is_watercourse and effective_nearest <= 3000.0:
            expected = True
        elif kind in {"dock", "sea"} and effective_nearest <= 2000.0:
            expected = True
        elif effective_nearest <= 1000.0:
            expected = True
        elif has_confluences:
            expected = True
        else:
            expected = False

        actual = str(wid) in kept_ids or any(entry is item for entry in kept)
        emit(
            "PACK.TRIM",
            req=["REQ-0008"],
            detail={
                "id": str(wid),
                "kind": kind,
                "expected_keep": expected,
                "actual_keep": bool(actual),
                "has_confluences": has_confluences,
            },
        )


def prove_strip_area_fields(args, result):
    props = args.get("props")
    if not isinstance(props, dict):
        return
    wid = str(props.get("id", ""))
    if not wid.startswith("probe-"):
        return

    out = result if isinstance(result, dict) else {}
    is_area = props.get("geom") == "area"

    emit(
        "PACK.STRIP",
        req=["REQ-0009"],
        detail={
            "is_area": is_area,
            "input_has_length": "length_2km_m" in props,
            "input_has_same_reason": "same_mountain_reason" in props,
            "has_in_mountain": "in_mountain" in out,
            "has_loop": "loop" in out,
            "has_length": "length_2km_m" in out,
            "has_same_reason": "same_mountain_reason" in out,
            "kept_nearest": "nearest_m" in out,
            "kept_kind": "kind" in out,
        },
    )


def prove_validate(args, result):
    pack = args.get("pack") or {}
    violations = result or []
    waters = pack.get("water") or []

    for index, water in enumerate(waters):
        if not isinstance(water, dict):
            continue
        wid = water.get("id", "?")
        prefix = f"water[{index}]"

        loop = water.get("loop")
        if isinstance(loop, dict) and loop:
            ratio = _as_float(loop.get("ratio"))
            turn = _as_float(loop.get("turn_deg"))
            area = _as_float(loop.get("area_k"))
            ratio_ok = ratio is not None and ratio >= 3.0
            turn_ok = turn is not None and turn >= 180.0
            area_ok = area is not None and area >= 0.05
            should_violation = not (ratio_ok and turn_ok and area_ok)
            emit(
                "VALIDATE.LOOP",
                req=["REQ-0012"],
                detail={
                    "index": index,
                    "id": str(wid),
                    "ratio_ok": ratio_ok,
                    "turn_ok": turn_ok,
                    "area_ok": area_ok,
                    "should_violation": should_violation,
                    "has_i05": _has_violation(violations, "I-05", prefix=prefix),
                },
            )

        nearest = _as_float(water.get("nearest_m"))
        geom = water.get("geom", "line")
        visible_false = water.get("visible") is False
        hidden_share = _as_float(water.get("hidden_share"))
        hidden_ge = hidden_share is not None and hidden_share >= 0.8
        hidden_lt = hidden_share is not None and 0.0 < hidden_share < 0.8
        is_hidden = visible_false or hidden_ge

        length = _as_float(water.get("length_2km_m"))
        if length is not None:
            long_enough = length >= 500.0
        else:
            crossings = _as_float(water.get("crossings_2km"))
            long_enough = (crossings or 0.0) >= 2.0

        angle = _as_float(water.get("crossing_angle_deg")) or 0.0
        has_loop = bool(water.get("loop"))
        should_check = bool(
            nearest is not None
            and nearest < 3000.0
            and geom == "line"
            and not is_hidden
            and not has_loop
            and long_enough
            and angle >= 30.0
        )
        in_mountain = water.get("in_mountain")
        out_mountain = water.get("out_mountain")
        should_i07 = bool(
            should_check
            and in_mountain is not None
            and in_mountain == out_mountain
        )
        emit(
            "VALIDATE.I07",
            req=["REQ-0013"],
            detail={
                "index": index,
                "id": str(wid),
                "hidden_share_lt_threshold": hidden_lt,
                "hidden_share_ge_threshold": hidden_ge,
                "should_violation": should_i07,
                "has_i07": _has_violation(violations, "I-07", prefix=prefix),
            },
        )

        flow_present = "flow_chosen" in water
        missing_flow_conf = bool(flow_present and "flow_confidence" not in water)
        mouth = water.get("water_mouth")
        mouth_dict = mouth if isinstance(mouth, dict) else {}
        mouth_heuristic_present = (
            "closure_index" in mouth_dict or "enclosure" in mouth_dict
        )
        missing_mouth_conf = bool(
            mouth_heuristic_present and "closure_confidence" not in mouth_dict
        )
        emit(
            "VALIDATE.I10",
            req=["REQ-0015"],
            detail={
                "index": index,
                "id": str(wid),
                "missing_flow_conf": missing_flow_conf,
                "missing_mouth_conf": missing_mouth_conf,
                "has_i10": _has_violation(violations, "I-10", prefix=prefix),
            },
        )

        if mouth_dict:
            closure = _as_float(mouth_dict.get("closure_index"))
            capped = mouth_dict.get("width_capped")
            capped_sides = _as_float(mouth_dict.get("capped_sides")) or 0.0
            should_i04 = bool(
                closure is not None and capped is True and capped_sides >= 2.0
            )
            cap_active = capped is True or capped_sides > 0.0
            zero_metric = any(
                key in mouth_dict and _as_float(mouth_dict.get(key)) == 0.0
                for key in ("closure_index", "width_m", "left_hill_m", "right_hill_m")
            )
            should_i12 = bool(cap_active and zero_metric)
            emit(
                "VALIDATE.MOUTH",
                req=["REQ-0017"],
                detail={
                    "index": index,
                    "id": str(wid),
                    "should_i04": should_i04,
                    "has_i04": _has_violation(violations, "I-04", prefix=prefix),
                    "should_i12": should_i12,
                    "has_i12": _has_violation(violations, "I-12", prefix=prefix),
                },
            )

        confluences = water.get("confluences") or []
        seen = []
        should_duplicate = False
        for conf in confluences:
            if not isinstance(conf, dict):
                continue
            other = str(conf.get("with"))
            dist = _as_float(conf.get("dist_m")) or 0.0
            for previous_other, previous_dist in seen:
                if other == previous_other and abs(dist - previous_dist) < 50.0:
                    should_duplicate = True
            seen.append((other, dist))
        emit(
            "VALIDATE.I06",
            req=["REQ-0018"],
            detail={
                "index": index,
                "id": str(wid),
                "should_duplicate": should_duplicate,
                "has_i06": _has_violation(violations, "I-06", prefix=prefix),
            },
        )

        should_i08 = bool(water.get("flow_chosen") and water.get("flow_rule") is None)
        emit(
            "VALIDATE.FLOW",
            req=["REQ-0019"],
            detail={
                "index": index,
                "id": str(wid),
                "should_i08": should_i08,
                "has_i08": _has_violation(violations, "I-08", prefix=prefix),
            },
        )

    algo = pack.get("algo") or {}
    try:
        from geosite import pack as pack_module

        pack_code_version = getattr(pack_module, "ALGO_VERSION", None)
    except Exception:
        pack_code_version = None
    try:
        from geosite import water as water_module

        water_code_version = getattr(water_module, "ALGO_VERSION", None)
    except Exception:
        water_code_version = None

    pack_present = "pack" in algo
    pack_matches = bool(pack_present and algo.get("pack") == pack_code_version)
    water_present = "water" in algo
    water_matches = bool(water_present and algo.get("water") == water_code_version)

    emit(
        "VALIDATE.ALGO",
        req=["REQ-0016"],
        detail={
            "pack_present": pack_present,
            "pack_matches_code": pack_matches,
            "has_i11_pack": _has_violation(violations, "I-11", exact="algo.pack"),
            "water_present": water_present,
            "water_matches_code": water_matches,
            "has_i11_water": _has_violation(violations, "I-11", exact="algo.water"),
        },
    )

    cover = pack.get("land_cover") or {}
    total = 0.0
    for key in ("water_wc", "built", "tree", "open"):
        value = _as_float(cover.get(key))
        if value is not None:
            total += value
    should_i15_cover = total > 1.001
    has_i15_cover = _has_violation(violations, "I-15", exact="land_cover")
    emit(
        "VALIDATE.COVER",
        req=["REQ-0020"],
        detail={
            "should_i15_cover": should_i15_cover,
            "has_i15_cover": has_i15_cover,
        },
    )


def prove_warnings(args, result):
    pack = args.get("pack") or {}
    items = list(result or [])
    warnings_text = [str(item) for item in items]

    hidden_candidates = 0
    hidden_warnings = 0
    visible_candidates = 0
    visible_warnings = 0

    for water in pack.get("water") or []:
        if not isinstance(water, dict):
            continue
        reason = water.get("same_mountain_reason")
        if not reason or reason == "вне круга выборки":
            continue
        if water.get("geom", "line") != "line":
            continue
        nearest = _as_float(water.get("nearest_m"))
        if nearest is None or nearest >= 3000.0:
            continue

        wid = str(water.get("id") or "?")
        emitted_for_object = any(wid in text for text in warnings_text)

        hidden_share = _as_float(water.get("hidden_share"))
        hidden = water.get("visible") is False or (
            hidden_share is not None and hidden_share >= 0.8
        )

        if hidden:
            hidden_candidates += 1
            if emitted_for_object:
                hidden_warnings += 1
        else:
            visible_candidates += 1
            if emitted_for_object:
                visible_warnings += 1

    emit(
        "VALIDATE.WARNINGS",
        req=["REQ-0014"],
        detail={
            "hidden_candidate": hidden_candidates > 0,
            "hidden_warning_count": hidden_warnings,
            "visible_candidate": visible_candidates > 0,
            "visible_warning_count": visible_warnings,
        },
    )


def prove_apply_to_pack(args, result):
    pack = args.get("pack") or {}
    violations = args.get("violations") or []
    quality = pack.get("quality") or {}
    expected_valid = len(violations) == 0
    valid_matches = quality.get("valid") is expected_valid
    violations_recorded = quality.get("violations") == violations

    emit(
        "VALIDATE.APPLY",
        req=["REQ-0021"],
        detail={
            "violations_count": len(violations),
            "valid_matches": valid_matches,
            "violations_recorded": violations_recorded,
        },
    )


PROVE = {
    "geosite.dem:read_hgt": prove_read_hgt,
    "geosite.dem:load_dem": prove_load_dem,
    "geosite.dem:smooth": prove_smooth,
    "geosite.dem:gradient": prove_gradient,
    "geosite.dem:tiles_for_bbox": prove_tiles_for_bbox,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:_dump_pack": prove_dump_pack,
    "geosite.pack:_attribution": prove_attribution,
    "geosite.pack:build_pack": prove_build_pack,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:_strip_area_fields": prove_strip_area_fields,
    "geosite.validate:validate": prove_validate,
    "geosite.validate:warnings": prove_warnings,
    "geosite.validate:apply_to_pack": prove_apply_to_pack,
}
>>>
<<<FILE test_scenario.py
from __future__ import annotations

import copy
from types import SimpleNamespace

import numpy as np
from affine import Affine

from geosite import dem, pack as pack_mod, terrain
from geosite import validate as V
from geosite.dem import DemGrid


def _planar_grid():
    n = 51
    res = 50.0
    xs = (np.arange(n) + 0.5) * res
    ys = (n - np.arange(n) - 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = (100.0 + 0.1 * yy).astype("float32")
    return DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _spike_grid():
    n = 41
    res = 10.0
    z = np.zeros((n, n), dtype="float32")
    z[20, 20] = 1000.0
    z[5, 5] = np.nan
    return DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _flat_grid():
    n = 101
    res = 100.0
    z = np.zeros((n, n), dtype="float32")
    return DemGrid(z, Affine(res, 0, 0, 0, -res, n * res), "EPSG:32630", res)


def _base_pack():
    return {
        "schema": "site_pack/2",
        "query": {"input": "probe", "kind": "point", "resolved_by": "test"},
        "site": {
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 30.0,
            "precision": "point",
            "utm_epsg": 32630,
        },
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
            "back": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
            "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
            "left": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
            "right": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
            "left_vs_right": 1.0,
        },
        "water": [
            {
                "id": "osm-probe-river",
                "name": "Probe",
                "kind": "river",
                "nearest_m": 500.0,
                "geom": "line",
                "visible": True,
                "hidden_share": None,
                "in_mountain": "坤",
                "out_mountain": "辰",
                "bend": "outer",
                "crossings_2km": 2,
                "crossing_angle_deg": 90.0,
                "length_2km_m": 800.0,
                "loop": None,
                "confluences": [],
                "flow_chosen": "downstream_toward_end",
                "flow_rule": 1,
                "flow_confidence": "high",
                "water_mouth": None,
            }
        ],
        "quality": {"dem": "probe", "warnings": [], "notes": []},
        "algo": {**V.CODE_VERSIONS, "pack": pack_mod.ALGO_VERSION},
        "attribution": [],
    }


def test_scenario_dem_functions():
    dem.gradient(_planar_grid())
    dem.smooth(_spike_grid(), 30.0)
    dem.tiles_for_bbox(50.2, 51.8, -0.9, 0.8)


def test_scenario_pack_functions(tmp_path):
    pack_mod._prune(
        {
            "probe_outer": {"only_none": None},
            "probe_list": [{"only_none": None}],
            "source": None,
            "dropped": None,
            "keep": 7,
        }
    )

    pack_mod._dump_pack(
        {
            "_probe": "dump",
            "schema": "probe",
            "keep": 1,
            "water": [
                {"id": "a", "nearest_m": 1.0},
                {"id": "b", "nested": {"x": 2}},
            ],
        }
    )

    pack_mod._attribution({"resolution_m": 10})
    pack_mod._attribution(None)

    pack_mod._strip_area_fields(
        {
            "id": "probe-area",
            "geom": "area",
            "in_mountain": "子",
            "loop": {"ratio": 4.0},
            "flow_chosen": "x",
            "length_2km_m": 800.0,
            "same_mountain_reason": "короткий кусок",
            "nearest_m": 12.0,
            "kind": "dock",
            "name": "Probe",
        }
    )
    pack_mod._strip_area_fields(
        {"id": "probe-line", "geom": "line", "in_mountain": "子"}
    )

    objects = [
        SimpleNamespace(
            id="probe-river-zero",
            kind="river",
            nearest_m=0.0,
            confluences=[],
            geom="line",
            name="Zero",
        ),
        SimpleNamespace(
            id="probe-river-far",
            kind="river",
            nearest_m=2500.0,
            confluences=[],
            geom="line",
            name="Far",
        ),
        SimpleNamespace(
            id="probe-lake-1500",
            kind="lake",
            nearest_m=1500.0,
            confluences=[],
            geom="area",
            name="Lake",
        ),
        SimpleNamespace(
            id="probe-dock-1800",
            kind="dock",
            nearest_m=1800.0,
            confluences=[],
            geom="area",
            name="Dock",
        ),
        SimpleNamespace(
            id="probe-far-conf",
            kind="river",
            nearest_m=4000.0,
            confluences=[{"with": "x"}],
            geom="line",
            name="Joined",
        ),
    ]
    pack_mod.trim_water(objects)

    g = _flat_grid()
    frame = terrain.polar_frame(g, 5000.0, 5000.0)
    sectors = [
        {"mountain": sector.name, "rings": sector.rings}
        for sector in terrain.mountain_sectors(g, frame, 0.0)
    ]
    measured = {
        "elev_m": 0.0,
        "elev_meso_m": 0.0,
        "sectors": sectors,
        "grid_macro": g,
        "x0": 5000.0,
        "y0": 5000.0,
        "point": {
            "slope_deg": 0.0,
            "aspect_deg": 0.0,
            "shape": "плоско / уступ",
            "elev_m": 0.0,
        },
        "four_spirits": {
            "back": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "front": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "right": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.0},
            "left_vs_right": 0.0,
        },
        "dragon_vein": {
            "to_peak": None,
            "length_km": 0.0,
            "drop_m": 0.0,
            "bends": 0,
            "saddles": 0,
            "alive": False,
        },
    }
    pack_mod.build_pack(
        query={
            "input": "тест",
            "kind": "point",
            "resolved_by": "test",
            "alternatives": [],
        },
        site={
            "lat": 0.0,
            "lon": 0.0,
            "elev_m": 0.0,
            "precision": "point",
            "utm_epsg": 32630,
        },
        orientation={
            "facing_true_deg": 180.0,
            "declination_deg": None,
            "facing_mag_deg": None,
            "facing_mountain": "午",
            "sitting_mountain": "子",
            "source": "user_compass",
            "confidence": "high",
            "near_boundary": False,
        },
        chart_year={"value": 2026, "source": "current_year"},
        measured=measured,
        warnings=["тест"],
        notes=[],
        dem_resolution_m=100.0,
        out_dir=tmp_path / "srtm-pack",
        dem_source="srtm",
        dem_label=dem.SRTM_LABEL,
    )


def test_scenario_validate_rules():
    pack = _base_pack()
    pack["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 5000.0,
        "ratio": 5.0,
        "turn_deg": 90.0,
        "area_k": 0.2,
    }
    V.validate(pack)

    pack = _base_pack()
    pack["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 5000.0,
        "ratio": 5.0,
        "turn_deg": 200.0,
        "area_k": 0.01,
    }
    V.validate(pack)

    pack = _base_pack()
    water = pack["water"][0]
    water["out_mountain"] = water["in_mountain"]
    water["hidden_share"] = 0.1
    V.validate(pack)

    pack = _base_pack()
    water = pack["water"][0]
    water["out_mountain"] = water["in_mountain"]
    water["hidden_share"] = 0.9
    V.validate(pack)

    pack = _base_pack()
    pack["algo"]["pack"] = "0.0.1"
    V.validate(pack)

    pack = _base_pack()
    water = pack["water"][0]
    water["out_mountain"] = water["in_mountain"]
    water["hidden_share"] = 0.9
    water["same_mountain_reason"] = "короткий кусок"
    V.warnings(copy.deepcopy(pack))

    pack = _base_pack()
    water = pack["water"][0]
    water["out_mountain"] = water["in_mountain"]
    water["same_mountain_reason"] = "короткий кусок"
    V.warnings(copy.deepcopy(pack))
>>>
<<<FILE bugs.json
{
  "REQ-0007#C1": "В _prune пустота проверяется до рекурсивной чистки: словарь или список, ставший пустым после удаления None, остаётся в результате (например, {\"only_none\": null} превращается в {} и не удаляется).",
  "REQ-0008#C1": "В trim_water расстояние берётся как item.nearest_m or 1e9, поэтому nearest_m=0.0 становится 1e9 и водоток у самой точки ошибочно отбрасывается.",
  "REQ-0009#C2": "В AREA_DROP отсутствуют новые речные поля length_2km_m и same_mountain_reason, поэтому _strip_area_fields оставляет их у площадного водного объекта.",
  "REQ-0011#C3": "build_pack всегда использует ATTRIBUTION с Copernicus и не добавляет SRTM_ATTRIBUTION при dem_source='srtm'; атрибуция не соответствует фактическому источнику рельефа.",
  "REQ-0012#C1": "Проверка I-05 требует одновременно turn_deg < 180 и area_k < 0.05; при ratio >= 3 и area_k >= 0.05, но turn_deg < 180 нарушение I-05 не фиксируется.",
  "REQ-0012#C2": "Проверка I-05 не фиксирует петлю с ratio >= 3 и turn_deg >= 180, если area_k < 0.05, из-за условия AND вместо обязательности обоих критериев.",
  "REQ-0013#C1": "В I-07 исключение реализовано как not hidden_share, поэтому любое ненулевое hidden_share (< 0.8) отключает проверку видимого русла, хотя скрытой вода считается только при visible=false или hidden_share >= 0.8.",
  "REQ-0014#C2": "validate.warnings не исключает скрытую воду (visible=false или hidden_share >= 0.8): при наличии same_mountain_reason она всё равно попадает в quality.warnings, хотя I-07b не должен применяться к скрытой воде.",
  "REQ-0016#C2": "CODE_VERSIONS в validate не содержит модуль pack, поэтому расхождение algo.pack с pack.ALGO_VERSION не проверяется и I-11 по algo.pack не выдаётся."
}
>>>
