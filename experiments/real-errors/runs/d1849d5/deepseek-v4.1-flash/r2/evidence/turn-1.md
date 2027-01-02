<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 12198, "completion_tokens": 37366, "total_tokens": 49564, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 27687}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.0242493, "allowance": 0.01454958, "tokens": {"input": 12198, "output": 37366, "reasoning": 27687, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Валидатор принимает внутренне согласованный пакет без нарушений, а применение результата проверки записывает в пакет quality.valid=false и непустой quality.violations при наличии нарушений.",
    "source": "src/geosite/validate.py: docstring validate/apply_to_pack; README.md, раздел «Защита от неверных расчётов»",
    "claims": [
      {
        "id": "C1",
        "text": "Для чистого пакета проверка возвращает пустой список нарушений.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-CLEAN"},
              "detail.valid": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "После применения нарушений пакет помечается негодным и сохраняет список нарушений.",
        "expect": [
          {
            "match": {
              "event": {"eq": "APPLY.DONE"},
              "detail.case": {"eq": "PROBE-APPLY"},
              "detail.valid": {"eq": false},
              "detail.has_violations": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Инвариант I-01 не пропускает недопустимое имя горы или азимут вне диапазона [0, 360).",
    "source": "src/geosite/validate.py: CODES I-01; README.md, раздел «Что именно считается»",
    "claims": [
      {
        "id": "C1",
        "text": "Пакет с недопустимой горой получает нарушение I-01.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I01-MOUNTAIN"},
              "detail.has_I01": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Пакет с азимутом 400° получает нарушение I-01.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I01-AZIMUTH"},
              "detail.has_I01": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Инвариант I-02 не пропускает отрицательное расстояние до воды и расстояние больше радиуса выборки.",
    "source": "src/geosite/validate.py: CODES I-02; README.md, таблица воды, поле ближайшего расстояния",
    "claims": [
      {
        "id": "C1",
        "text": "Отрицательное nearest_m даёт нарушение I-02.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I02-NEG"},
              "detail.has_I02": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "nearest_m больше радиуса по умолчанию даёт нарушение I-02.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I02-FAR"},
              "detail.has_I02": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Инвариант I-03 не пропускает доли вне [0, 1] и closure_index вне полуинтервала [0, 1).",
    "source": "src/geosite/validate.py: CODES I-03; docs/calc/water_mouth.md, пункт 5",
    "claims": [
      {
        "id": "C1",
        "text": "hill_share=1.4 даёт нарушение I-03.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I03-SHARE"},
              "detail.has_I03": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "closure_index=1.0 должен давать нарушение I-03, поскольку допустим только [0, 1).",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I03-CLOSURE-ONE"},
              "detail.has_I03": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Инвариант I-04 не пропускает заданный closure_index, если измерение уперлось в предел с обеих сторон; при capped_sides == 2 значение обязано быть null с причиной flat_valley.",
    "source": "src/geosite/validate.py: CODES I-04; docs/calc/water_mouth.md, пункты 6–7; README.md, таблица воды, водные врата",
    "claims": [
      {
        "id": "C1",
        "text": "Закрытый индекс при width_capped=true и capped_sides=2 даёт нарушение I-04.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I04-CAPPED"},
              "detail.has_I04": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "При capped_sides=2 ненулевой closure_index должен давать нарушение I-04 независимо от дополнительного флага width_capped.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I04-NOFLAG"},
              "detail.has_I04": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Инвариант I-05 требует у петли отношение длины по руслу к разрыву не меньше 3 и допускает петлю только при нахождении участка внутри контура; иначе вода должна классифицироваться как изгиб.",
    "source": "src/geosite/validate.py: CODES I-05; README.md, таблица воды, строка «Петля или изгиб»",
    "claims": [
      {
        "id": "C1",
        "text": "Петля без ratio получает нарушение I-05.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I05-NORATIO"},
              "detail.has_I05": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Петля с ratio=1.5 получает нарушение I-05.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I05-SMALL"},
              "detail.has_I05": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Петля с ratio>=3, но site_inside=false должна считаться нарушением, поскольку петлёй такой участок быть не может.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I05-OUTSIDE"},
              "detail.has_I05": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Инвариант I-06 не пропускает дубли слияний с одним и тем же водотоком на близком расстоянии.",
    "source": "src/geosite/validate.py: CODES I-06; README.md, таблица воды, строка «Слияния»",
    "claims": [
      {
        "id": "C1",
        "text": "Два слияния с одним водотоком на расстояниях 500 и 510 м дают нарушение I-06.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I06-DUP"},
              "detail.has_I06": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Инвариант I-07 не пропускает проходящую возле участка реку, у которой вход и выход приходятся на одну и ту же гору.",
    "source": "src/geosite/validate.py: CODES I-07; README.md, таблица воды, строки 來水/去水 и направление течения",
    "claims": [
      {
        "id": "C1",
        "text": "Река с crossings_2km=2, углом 90° и одинаковыми in_mountain/out_mountain даёт нарушение I-07.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I07-SAME"},
              "detail.has_I07": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Инвариант I-08 не пропускает выбранное направление течения без указанного правила выбора.",
    "source": "src/geosite/validate.py: CODES I-08; README.md, таблица воды, строка «Направление течения»",
    "claims": [
      {
        "id": "C1",
        "text": "flow_chosen без flow_rule даёт нарушение I-08.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I08-NORULE"},
              "detail.has_I08": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Инвариант I-09 не пропускает высоты вне допустимого диапазона и расхождение высоты участка с DEM больше допустимого.",
    "source": "src/geosite/validate.py: CODES I-09",
    "claims": [
      {
        "id": "C1",
        "text": "Высота участка 12000 м даёт нарушение I-09.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I09-RANGE"},
              "detail.has_I09": {"eq": true}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Расхождение высоты участка с переданной высотой DEM даёт нарушение I-09.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I09-DEM"},
              "detail.has_I09": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Инвариант I-10 не пропускает низкую уверенность выбора направления течения без предупреждения в quality.warnings.",
    "source": "src/geosite/validate.py: CODES I-10; README.md, таблица воды, строка «Направление течения»",
    "claims": [
      {
        "id": "C1",
        "text": "flow_confidence=low без предупреждения даёт нарушение I-10.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I10-LOW"},
              "detail.has_I10": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Инвариант I-11 требует записанные версии алгоритмов, если в пакете есть соответствующие данные.",
    "source": "src/geosite/validate.py: CODES I-11; README.md, раздел «Защита от неверных расчётов»",
    "claims": [
      {
        "id": "C1",
        "text": "Пустой блок algo даёт нарушение I-11.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I11-NOALGO"},
              "detail.has_I11": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Инвариант I-12 не пропускает нулевые значения полей водных врат при наличии флага упора замера в предел.",
    "source": "src/geosite/validate.py: CODES I-12",
    "claims": [
      {
        "id": "C1",
        "text": "closure_index=0 при capped_sides=1 и width_capped=true даёт нарушение I-12.",
        "expect": [
          {
            "match": {
              "event": {"eq": "VALIDATE.DONE"},
              "detail.case": {"eq": "PROBE-I12-ZERO"},
              "detail.has_I12": {"eq": true}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "Сборка водного объекта сохраняет измеренные поля водных врат, включая width_capped, capped_sides, enclosure, closure_reason и closure_confidence.",
    "source": "README.md, таблица воды, строка «Водные врата»; docs/calc/water_mouth.md, пункты 4–7",
    "claims": [
      {
        "id": "C1",
        "text": "В собранном объекте воды сохраняются width_capped=true, capped_sides=2 и closure_reason=flat_valley.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER_PACK.OBJECT"},
              "detail.case_id": {"eq": "probe-mouth"},
              "detail.mouth_width_capped": {"eq": true},
              "detail.mouth_capped_sides": {"eq": 2},
              "detail.mouth_closure_reason": {"eq": "flat_valley"}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "В собранном объекте воды сохраняются enclosure=0.005 и closure_confidence=low.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER_PACK.OBJECT"},
              "detail.case_id": {"eq": "probe-mouth"},
              "detail.mouth_enclosure": {"eq": 0.005},
              "detail.mouth_closure_confidence": {"eq": "low"}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "Сборка водного объекта сохраняет выбранное правило и уверенность направления течения, а также SNR уклона DEM.",
    "source": "README.md, таблица воды, строка «Направление течения»; README.md, описание наклона по рельефу",
    "claims": [
      {
        "id": "C1",
        "text": "В собранном объекте сохраняются flow_chosen, flow_rule и flow_confidence.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER_PACK.OBJECT"},
              "detail.case_id": {"eq": "probe-flow"},
              "detail.flow_chosen": {"eq": "downstream_toward_end"},
              "detail.flow_rule": {"eq": 1},
              "detail.flow_confidence": {"eq": "high"}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "В собранном объекте сохраняется dem_slope_snr.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER_PACK.OBJECT"},
              "detail.case_id": {"eq": "probe-flow"},
              "detail.dem_slope_snr": {"eq": 0.39}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Растр воды содержит залитые водоёмы и водотоки, исправляет невалидные полигоны, а расширение на radius_px применяет к линиям, не раздувая границы залитых водоёмов.",
    "source": "src/geosite/water_pack.py: docstring water_mask; README.md, раздел «Вода», пояснение о завышенной площади маски",
    "claims": [
      {
        "id": "C1",
        "text": "Замкнутый валидный полигон даёт ненулевой растр воды.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER_MASK.DONE"},
              "detail.tag": {"eq": "poly"},
              "detail.radius_px": {"eq": 0},
              "detail.count": {"gt": 0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C2",
        "text": "Линейный водоток даёт ненулевой растр воды.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER_MASK.DONE"},
              "detail.tag": {"eq": "line"},
              "detail.count": {"gt": 0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C3",
        "text": "Невалидный самопересекающийся полигон после исправления даёт ненулевой растр воды.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER_MASK.DONE"},
              "detail.tag": {"eq": "invalid"},
              "detail.count": {"gt": 0}
            },
            "min": 1
          }
        ]
      },
      {
        "id": "C4",
        "text": "Для залитого полигона применение radius_px=1 не должно увеличивать площадь относительно radius_px=0.",
        "expect": [
          {
            "match": {
              "event": {"eq": "WATER_MASK.DONE"},
              "detail.tag": {"eq": "poly"},
              "detail.radius_px": {"eq": 1},
              "detail.poly_delta": {"eq": 0}
            },
            "min": 1
          }
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "Доля воды по секторам возвращается для всех 24 гор, использует только валидные пиксели выбранного кольца и правильно относит северный пиксель к горе 子.",
    "source": "src/geosite/water_pack.py: docstring sector_water_share; README.md, раздел «Что именно считается», 24 горы",
    "claims": [
      {
        "id": "C1",
        "text": "При одном водном и одном сухом валидном пикселе кольца в секторе 子 доля равна 0.5, в секторе 午 — 0.0, всего секторов 24.",
        "expect": [
          {
            "match": {
              "event": {"eq": "SECTOR_SHARE.DONE"},
              "detail.count": {"eq": 24},
              "detail.zi": {"eq": 0.5},
              "detail.wu": {"eq": 0.0}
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

from probe import emit

_POLY_BASE: dict[str, int] = {}


def _as_dict(obj):
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        try:
            return obj.model_dump()
        except Exception:
            pass
    if hasattr(obj, "dict"):
        try:
            return obj.dict()
        except Exception:
            pass
    try:
        return vars(obj)
    except Exception:
        return {}


def _pack_from_args(args):
    if isinstance(args, dict):
        pack = args.get("pack")
        if isinstance(pack, dict):
            return pack
        for value in args.values():
            if isinstance(value, dict) and "query" in value:
                return value
    return {}


def prove_validate(args, result):
    pack = _pack_from_args(args)
    query = pack.get("query") or {}
    case = query.get("input")
    violations = result if isinstance(result, list) else []
    codes = {
        v.get("code")
        for v in violations
        if isinstance(v, dict) and v.get("code") is not None
    }
    detail = {
        "case": case,
        "valid": len(violations) == 0,
        "n_violations": len(violations),
    }
    for number in range(1, 13):
        key = f"I-{number:02d}"
        detail[f"has_I{number:02d}"] = key in codes
    emit(
        "VALIDATE.DONE",
        req=[
            "REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005",
            "REQ-0006", "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0010",
            "REQ-0011", "REQ-0012", "REQ-0013",
        ],
        detail=detail,
    )


def prove_apply(args, result):
    pack = _pack_from_args(args)
    if not pack and isinstance(result, dict):
        pack = result
    query = pack.get("query") or {}
    quality = {}
    if isinstance(result, dict):
        quality = result.get("quality") or {}
    violations = quality.get("violations") or []
    emit(
        "APPLY.DONE",
        req=["REQ-0001"],
        detail={
            "case": query.get("input"),
            "valid": quality.get("valid"),
            "has_violations": bool(violations),
            "n_violations": len(violations),
        },
    )


def prove_to_objects(args, result):
    objects = result if isinstance(result, (list, tuple)) else []
    for obj in objects:
        data = _as_dict(obj)
        oid = data.get("id")
        mouth = data.get("water_mouth")
        mouth_data = _as_dict(mouth) if mouth is not None else {}
        emit(
            "WATER_PACK.OBJECT",
            req=["REQ-0014", "REQ-0015"],
            detail={
                "case_id": oid,
                "kind": data.get("kind"),
                "flow_chosen": data.get("flow_chosen"),
                "flow_rule": data.get("flow_rule"),
                "flow_confidence": data.get("flow_confidence"),
                "dem_slope_snr": data.get("dem_slope_snr"),
                "has_water_mouth": bool(mouth_data),
                "mouth_width_capped": mouth_data.get("width_capped"),
                "mouth_capped_sides": mouth_data.get("capped_sides"),
                "mouth_closure_reason": mouth_data.get("closure_reason"),
                "mouth_enclosure": mouth_data.get("enclosure"),
                "mouth_closure_confidence": mouth_data.get("closure_confidence"),
            },
        )


def prove_water_mask(args, result):
    features = args.get("features") if isinstance(args, dict) else None
    tag = None
    if features:
        first = features[0]
        if isinstance(first, dict):
            tag = first.get("tag")
        else:
            tag = getattr(first, "tag", None)
    radius = args.get("radius_px", 1) if isinstance(args, dict) else 1
    try:
        radius = int(radius)
    except Exception:
        radius = 1
    try:
        count = int(result.sum())
    except Exception:
        count = 0

    delta = None
    if tag == "poly" and radius == 0:
        _POLY_BASE["poly"] = count
    elif tag == "poly" and "poly" in _POLY_BASE:
        delta = count - _POLY_BASE["poly"]

    emit(
        "WATER_MASK.DONE",
        req=["REQ-0016"],
        detail={
            "tag": tag,
            "radius_px": radius,
            "count": count,
            "poly_delta": delta,
        },
    )


def prove_sector_share(args, result):
    data = result if isinstance(result, dict) else {}
    emit(
        "SECTOR_SHARE.DONE",
        req=["REQ-0017"],
        detail={
            "count": len(data),
            "zi": data.get("子"),
            "wu": data.get("午"),
            "sum_rounded": round(sum(data.values()), 3) if data else 0.0,
        },
    )


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.validate:apply_to_pack": prove_apply,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:water_mask": prove_water_mask,
    "geosite.water_pack:sector_water_share": prove_sector_share,
}
>>>

<<<FILE test_scenario.py
from __future__ import annotations

import copy
from types import SimpleNamespace

import numpy as np
from affine import Affine

from geosite import validate as V
from geosite import water_pack as WP


def _base_pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "PROBE-CLEAN", "kind": "point", "resolved_by": "probe"},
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
        "quality": {"dem": "probe", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _pack(case):
    pack = copy.deepcopy(_base_pack())
    pack["query"]["input"] = case
    return pack


def test_probe_validation_cases():
    V.validate(pack=_pack("PROBE-CLEAN"))

    p = _pack("PROBE-I01-MOUNTAIN")
    p["sectors"][0]["mountain"] = "XX"
    V.validate(pack=p)

    p = _pack("PROBE-I01-AZIMUTH")
    p["sectors"][0]["to_deg"] = 400.0
    V.validate(pack=p)

    p = _pack("PROBE-I02-NEG")
    p["water"][0]["nearest_m"] = -5.0
    V.validate(pack=p)

    p = _pack("PROBE-I02-FAR")
    p["water"][0]["nearest_m"] = 30_000.0
    V.validate(pack=p)

    p = _pack("PROBE-I03-SHARE")
    p["sectors"][0]["rings"][0]["hill_share"] = 1.4
    V.validate(pack=p)

    p = _pack("PROBE-I03-CLOSURE-ONE")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 1.0,
        "width_capped": False,
        "capped_sides": 0,
        "width_m": 1000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I04-CAPPED")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "width_capped": True,
        "capped_sides": 2,
        "width_m": 4000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I04-NOFLAG")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.4,
        "capped_sides": 2,
        "width_m": 6000.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I05-NORATIO")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 1500.0,
        "site_inside": False,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I05-SMALL")
    p["water"][0]["loop"] = {
        "gap_m": 1000.0,
        "along_m": 1500.0,
        "ratio": 1.5,
        "site_inside": False,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I05-OUTSIDE")
    p["water"][0]["loop"] = {
        "gap_m": 300.0,
        "along_m": 2000.0,
        "ratio": 6.7,
        "site_inside": False,
    }
    V.validate(pack=p)

    p = _pack("PROBE-I06-DUP")
    p["water"][0]["confluences"] = [
        {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
        {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"},
    ]
    V.validate(pack=p)

    p = _pack("PROBE-I07-SAME")
    p["water"][0]["out_mountain"] = p["water"][0]["in_mountain"]
    V.validate(pack=p)

    p = _pack("PROBE-I08-NORULE")
    p["water"][0]["flow_rule"] = None
    V.validate(pack=p)

    p = _pack("PROBE-I09-RANGE")
    p["site"]["elev_m"] = 12_000.0
    V.validate(pack=p)

    V.validate(pack=_pack("PROBE-I09-DEM"), dem_point=35.0)

    p = _pack("PROBE-I10-LOW")
    p["water"][0]["flow_confidence"] = "low"
    p["quality"]["warnings"] = []
    V.validate(pack=p)

    p = _pack("PROBE-I11-NOALGO")
    p["algo"] = {}
    V.validate(pack=p)

    p = _pack("PROBE-I12-ZERO")
    p["water"][0]["water_mouth"] = {
        "mountain": "乙",
        "closure_index": 0.0,
        "width_capped": True,
        "capped_sides": 1,
        "width_m": 4850.0,
        "left_hill_m": 10.0,
        "right_hill_m": 10.0,
    }
    V.validate(pack=p)

    p = _pack("PROBE-APPLY")
    p["water"][0]["nearest_m"] = -1.0
    violations = V.validate(pack=p)
    V.apply_to_pack(pack=p, violations=violations)


def _metric(case_id):
    return SimpleNamespace(
        id=case_id,
        name="Probe",
        kind="river",
        order=None,
        in_mountain="坤",
        out_mountain="辰",
        nearest_m=100.0,
        bend="bend",
        straight_at_site=False,
        tidal=False,
        confluences=[],
        water_mouth=None,
        outflow_visible=True,
        curvature_radius_m=1000.0,
        loop=None,
        between_branches=None,
        flow_ways_share=0.5,
        crossings_2km=2,
        crossing_angle_deg=90.0,
        flow_dem_dir=120.0,
        flow_osm_dir=120.0,
        flow_agree=True,
        source="probe",
        flow_chosen="downstream_toward_end",
        flow_rule=1,
        flow_confidence="high",
        dem_slope_snr=0.39,
    )


def test_probe_to_objects_flow():
    WP.to_objects(metrics=[_metric("probe-flow")])


def test_probe_to_objects_mouth():
    metric = _metric("probe-mouth")
    metric.tidal = True
    metric.water_mouth = {
        "mountain": "乙",
        "closure_index": None,
        "width_m": 6000.0,
        "left_hill_m": 5.0,
        "right_hill_m": 5.0,
        "enclosure": 0.005,
        "width_capped": True,
        "capped_sides": 2,
        "closure_reason": "flat_valley",
        "closure_confidence": "low",
    }
    WP.to_objects(metrics=[metric])


def test_probe_water_mask_cases():
    grid = SimpleNamespace(
        data=np.zeros((12, 12), dtype="float32"),
        transform=Affine(1.0, 0.0, 0.0, 0.0, -1.0, 12.0),
    )
    site_xy = np.array([6.0, 6.0])
    poly = [(3.0, 3.0), (8.0, 3.0), (8.0, 8.0), (3.0, 8.0), (3.0, 3.0)]
    line = [(1.0, 6.0), (11.0, 6.0)]
    invalid = [(2.0, 2.0), (10.0, 10.0), (2.0, 10.0), (10.0, 2.0), (2.0, 2.0)]

    WP.water_mask(
        features=[SimpleNamespace(coords=poly, tag="poly")],
        epsg=4326,
        site_xy=site_xy,
        grid=grid,
        radius_px=0,
    )
    WP.water_mask(
        features=[SimpleNamespace(coords=poly, tag="poly")],
        epsg=4326,
        site_xy=site_xy,
        grid=grid,
        radius_px=1,
    )
    WP.water_mask(
        features=[SimpleNamespace(coords=line, tag="line")],
        epsg=4326,
        site_xy=site_xy,
        grid=grid,
        radius_px=1,
    )
    WP.water_mask(
        features=[SimpleNamespace(coords=invalid, tag="invalid")],
        epsg=4326,
        site_xy=site_xy,
        grid=grid,
        radius_px=0,
    )


def test_probe_sector_water_share():
    angles = [i * 15.0 for i in range(24)]
    dist = [1500.0] * 24 + [500.0, 1500.0, 1500.0]
    bearing = angles + [0.0, 0.0, 0.0]
    valid = [True] * 24 + [True, False, True]

    mask = np.zeros(27, dtype=bool)
    mask[0] = True
    mask[24] = True
    mask[25] = True
    mask[26] = False

    frame = SimpleNamespace(
        dist=np.array(dist, dtype=float),
        bearing=np.array(bearing, dtype=float),
        valid=np.array(valid, dtype=bool),
    )
    WP.sector_water_share(mask=mask, frame=frame, ring_km=(1.0, 2.0))
>>>

<<<FILE bugs.json
{
  "REQ-0004#C2": "validate.py проверяет closure_index как 0 <= value <= 1.0, хотя обещано [0, 1); значение 1.0 ошибочно принимается.",
  "REQ-0005#C2": "I-04 срабатывает только при width_capped is True; при capped_sides=2 и не-null closure_index без дополнительного флага нарушение не обнаруживается.",
  "REQ-0006#C3": "I-05 проверяет только ratio и не требует site_inside=true для существования петли; петля с site_inside=false принимается.",
  "REQ-0014#C1": "water_pack.to_objects создаёт WaterMouth только с mountain, closure_index, width_m, left_hill_m и right_hill_m, теряя width_capped, capped_sides и closure_reason.",
  "REQ-0014#C2": "water_pack.to_objects теряет enclosure и closure_confidence из водных врат.",
  "REQ-0015#C1": "water_pack.to_objects не переносит flow_chosen, flow_rule и flow_confidence из метрик в WaterObject.",
  "REQ-0015#C2": "water_pack.to_objects не переносит dem_slope_snr.",
  "REQ-0016#C4": "water_mask растягивает на radius_px всю маску, включая залитые полигоны, хотя расширение обещано только для линий; площадь водоёма завышается."
}
>>>
