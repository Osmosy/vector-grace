<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 55814, "completion_tokens": 83393, "total_tokens": 139207, "prompt_tokens_details": {"audio_tokens": 0, "cached_tokens": 55808, "cache_creation_input_tokens": 0, "cache_write_tokens": 0}, "completion_tokens_details": {"accepted_prediction_tokens": 0, "audio_tokens": 0, "reasoning_tokens": 67673, "rejected_prediction_tokens": 0}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.05020412, "allowance": 0.03012247, "tokens": {"input": 6, "output": 83393, "reasoning": 67673, "cache_read": 55808, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Водные врата считаются по профилю поперёк течения: ширина до подъёма борта на 20 м, высота борта — максимум по профилю; enclosure = mean(hills)/(width/2), closure_index = enclosure/(1+enclosure); при двух упёршихся сторонах closure_index = null и closure_reason = flat_valley; при любом упоре width_capped = true и уверенность low; уверенность также low при enclosure < 0.05, high при enclosure ≥ 0.2, иначе medium.",
    "source": "docs/calc/water_mouth.md; README.md (Водные врата)",
    "claims": [
      {
        "id": "C1",
        "text": "В каждом измерении водных врат согласованы формула closure_index, правило flat_valley, флаг width_capped и уверенность; ни одно измерение не нарушает эти правила.",
        "expect": [
          {"match": {"event": "WATER.MOUTH.CHECK"}, "min": 1},
          {"none": {"event": "WATER.MOUTH.CHECK", "detail.formula_violation": true}},
          {"none": {"event": "WATER.MOUTH.CHECK", "detail.flat_violation": true}},
          {"none": {"event": "WATER.MOUTH.CHECK", "detail.confidence_violation": true}},
          {"none": {"event": "WATER.MOUTH.CHECK", "detail.cap_flag_violation": true}}
        ]
      },
      {
        "id": "C2",
        "text": "Для V-образной долины со склонами 30° замкнутость высокая (не ниже 0.7).",
        "expect": [
          {"match": {"event": "WATER.MOUTH.CHECK", "detail.closure_index": {"gte": 0.7}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Доля воды по секторам считается аналитически по замкнутым полигонам воды в UTM: площадь пересечения полигона с сектором-клином делится на площадь клина; полигоны меньше 2000 м² отбрасываются; линии русла площади не имеют и должны идти отдельно как линейная вода.",
    "source": "docs/calc/water_share.md; README.md (Доля воды)",
    "claims": [
      {
        "id": "C1",
        "text": "Крупный полигон внутри одного сектора учитывается как один полигон, его площадь и доля в секторе согласуются с площадью полигона и площадью клина.",
        "expect": [
          {"match": {"event": "WATER.SHARE.POLY", "detail.case": "big", "detail.polygons": 1, "detail.share_ok": true, "detail.area_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Полигон меньше 2000 м² отбрасывается и не даёт вклада в долю воды.",
        "expect": [
          {"match": {"event": "WATER.SHARE.POLY", "detail.case": "small", "detail.small_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Длина прямой линии русла в кольце 0.5–2 км публикуется отдельно как линейная вода и соответствует длине линии.",
        "expect": [
          {"match": {"event": "WATER.SHARE.LINE", "detail.case": "straight", "detail.length_ok": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Замкнутая линия русла с area=no не должна приниматься за полигон воды и давать долю площади.",
        "expect": [
          {"match": {"event": "WATER.SHARE.POLY", "detail.case": "closed_line", "detail.treated_as_polygon": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "Функция отбора полигональных вод должна оставлять только замкнутые поверхности воды; линия русла площадью не является, даже если её координаты замкнуты.",
    "source": "src/geosite/water_pack.py: polygon_features; docs/calc/water_share.md",
    "claims": [
      {
        "id": "C1",
        "text": "При одновременной подаче замкнутого полигона воды, замкнутой линии русла area=no и незамкнутой линии в выборку попадает полигон, но не линии.",
        "expect": [
          {"match": {"event": "WATER.POLYF.CHECK", "detail.closed_line_checked": true, "detail.big_included": true, "detail.closed_line_included": false, "detail.open_included": false}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Слияния ищутся только между линиями русел, без контуров водоёмов; точки одной пары ближе merge_m схлопываются; у реки не больше max_per_line ближайших слияний, отсортированных по расстоянию; куски одной реки не считаются слиянием реки с собой; слияние ищется по всем кускам линии, включая короткий рукав.",
    "source": "README.md (Слияния); src/geosite/water.py: find_confluences; E-014, E-015, E-017",
    "claims": [
      {
        "id": "C1",
        "text": "Когда во входе есть площадные контуры воды, они не создают записей слияний.",
        "expect": [
          {"match": {"event": "WATER.CONF.AREA", "detail.hits": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "В результате слияний каждой линии не больше max_per_line записей, и они отсортированы по расстоянию.",
        "expect": [
          {"match": {"event": "WATER.CONF.CHECK"}, "min": 1},
          {"none": {"event": "WATER.CONF.CHECK", "detail.cap_violation": true}},
          {"none": {"event": "WATER.CONF.CHECK", "detail.sort_violation": true}}
        ]
      },
      {
        "id": "C3",
        "text": "Два куска одной реки, сходящиеся геометрически, не дают слияния реки с собой.",
        "expect": [
          {"match": {"event": "WATER.CONF.SAME", "detail.hits": 0}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "В подкове слияние притока находится по короткому рукаву, если он ближе, а не теряется из-за выбора самого длинного куска.",
        "expect": [
          {"match": {"event": "WATER.CONF.HORSESHOE", "detail.hits": {"gte": 1}}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Две близкие точки пересечения одной пары рек схлопываются в одну запись слияния.",
        "expect": [
          {"match": {"event": "WATER.CONF.DUP", "detail.max_len": 1}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Вход линии русла в водоём пишется отдельной записью kind=enters_waterbody и не превращается в слияние двух русел.",
    "source": "README.md (waterbody_links); src/geosite/water.py: find_waterbody_links; E-017",
    "claims": [
      {
        "id": "C1",
        "text": "При входе ручья в контур водоёма найдена хотя бы одна связь, и все такие связи имеют kind=enters_waterbody.",
        "expect": [
          {"match": {"event": "WATER.LINK.CHECK", "detail.total_links": {"gte": 1}, "detail.all_enters": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Труба — свойство всей линии по hidden_share ≥ 0.8, а не ближайшего куска: такая линия получает kind=culvert, visible=false и правило течения 0; частично скрытая линия с hidden_share < 0.8 остаётся видимой рекой.",
    "source": "README.md (Скрытая вода); src/geosite/water.py: merge_by_name, measure_feature; E-012, E-013",
    "claims": [
      {
        "id": "C1",
        "text": "Линия с hidden_share ≥ 0.8 измеряется как culvert, невидима и получает flow_rule=0.",
        "expect": [
          {"match": {"event": "WATER.METRIC.CHECK", "detail.hidden_share": {"gte": 0.8}, "detail.kind": "culvert", "detail.visible": false, "detail.flow_rule": 0}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Линия с hidden_share < 0.8 остаётся river и visible=true.",
        "expect": [
          {"match": {"event": "WATER.METRIC.CHECK", "detail.hidden_share": {"lt": 0.8}, "detail.kind": "river", "detail.visible": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Склейка вычисляет долю скрытой длины линии и публикует hidden_share ≥ 0.8, когда большая часть линии под землёй.",
        "expect": [
          {"match": {"event": "WATER.MERGE.CHECK", "detail.hidden_share": {"gte": 0.8}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Склейка рек объединяет варианты имени одного водотока, не склеивает далёкие куски, присваивает кускам уникальные uid, берёт старший тип river над stream и теги для приливности у куска, ближайшего к участку.",
    "source": "README.md (Вода); src/geosite/water.py: merge_by_name; E-014",
    "claims": [
      {
        "id": "C1",
        "text": "«River Loddon» и «The Loddon» склеиваются в одну линию.",
        "expect": [
          {"match": {"event": "WATER.MERGE.ALIAS", "detail.n_out": 1}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Далёкие куски одной реки остаются разными линиями, и их uid различаются.",
        "expect": [
          {"match": {"event": "WATER.MERGE.SPLIT", "detail.n_out": {"gte": 2}, "detail.uids_unique": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Если у реки есть кусок stream и кусок river, склеенная линия получает тип river.",
        "expect": [
          {"match": {"event": "WATER.MERGE.KIND", "detail.n_out": 1, "detail.kind": "river"}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Тег tidal для склеенной линии берётся у куска, ближайшего к участку.",
        "expect": [
          {"match": {"event": "WATER.MERGE.TAG", "detail.tag_ok": true, "detail.tidal": "yes"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Петля русла фиксируется только при ratio ≥ 3, накопленном повороте ≥ 180° и площади кольца ≥ 0.05·gap²; положение участка относительно петли публикуется отдельно как inside / outside_convex / outside_concave.",
    "source": "README.md (Петля или изгиб, Излучина); src/geosite/water.py: _detect_loop; R4",
    "claims": [
      {
        "id": "C1",
        "text": "Найденная петля удовлетворяет всем трём порогам, и ни одна запись is_loop=true не нарушает их.",
        "expect": [
          {"match": {"event": "WATER.LOOP.CHECK", "detail.is_loop": true}, "min": 1},
          {"none": {"event": "WATER.LOOP.CHECK", "detail.is_loop": true, "detail.ratio": {"lt": 3}}},
          {"none": {"event": "WATER.LOOP.CHECK", "detail.is_loop": true, "detail.turn_deg": {"lt": 180}}},
          {"none": {"event": "WATER.LOOP.CHECK", "detail.is_loop": true, "detail.area_k": {"lt": 0.05}}}
        ]
      },
      {
        "id": "C2",
        "text": "Одна и та же петля при разных положениях участка даёт site_position inside и одно из outside-значений.",
        "expect": [
          {"match": {"event": "WATER.LOOP.CHECK", "detail.is_loop": true, "detail.site_position": "inside"}, "min": 1},
          {"match": {"event": "WATER.LOOP.CHECK", "detail.is_loop": true, "detail.site_position": {"in": ["outside_convex", "outside_concave"]}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Направление течения выбирается по пяти правилам: тег/oneway — правило 1 high; приливная река — правило 2 medium; рельеф с SNR ≥ 3 и совпадением — правило 3 high; рельеф с SNR ≥ 3 и расхождением — правило 4 low с flow_agree=false; без данных — правило 5.",
    "source": "README.md (Направление течения); src/geosite/water.py: measure_feature; W4",
    "claims": [
      {
        "id": "C1",
        "text": "Приливная река получает правило 2 и уверенность medium.",
        "expect": [
          {"match": {"event": "WATER.METRIC.CHECK", "detail.tidal": true, "detail.flow_rule": 2, "detail.flow_confidence": "medium"}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Явный oneway в OSM даёт правило 1 и уверенность high.",
        "expect": [
          {"match": {"event": "WATER.METRIC.CHECK", "detail.flow_rule": 1, "detail.flow_confidence": "high", "detail.flow_chosen": "downstream_toward_end"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "При сильном уклоне рельефа по течению в сторону конца линии выбирается правило 3 high и flow_agree=true.",
        "expect": [
          {"match": {"event": "WATER.METRIC.CHECK", "detail.flow_rule": 3, "detail.flow_confidence": "high", "detail.flow_agree": true, "detail.flow_dem_dir": "downstream_toward_end"}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "При сильном уклоне рельефа против OSM выбирается правило 4 low и flow_agree=false.",
        "expect": [
          {"match": {"event": "WATER.METRIC.CHECK", "detail.flow_rule": 4, "detail.flow_confidence": "low", "detail.flow_agree": false, "detail.flow_dem_dir": "downstream_toward_start"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Вход и выход воды считаются по пересечениям русла с кругом 2 км; пересечение круга длинным отрезком, у которого обе вершины вне круга, тоже должно давать две точки пересечения.",
    "source": "README.md (來水 / 去水, crossing_2km); docs/calc/invariants.md (I-07); src/geosite/water.py: _crossings_with_circle",
    "claims": [
      {
        "id": "C1",
        "text": "Русло из одного отрезка, проходящего сквозь круг 2 км с вершинами за его пределами, имеет crossings_2km ≥ 2.",
        "expect": [
          {"match": {"event": "WATER.CROSS.CHECK", "detail.crossings_2km": {"gte": 2}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Видимость ухода воды — прямая видимость по рельефу из точки участка с глазом 2 м; на ровной местности без препятствий между участком и точкой выхода вода видна.",
    "source": "README.md (Видимость ухода воды); src/geosite/water.py: _line_of_sight, measure_feature",
    "claims": [
      {
        "id": "C1",
        "text": "На плоской местности при отсутствии препятствий на линии от участка до точки выхода outflow_visible=true.",
        "expect": [
          {"match": {"event": "WATER.VIS.CHECK", "detail.outflow_visible": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0012": {
    "text": "Пакетный WaterObject сохраняет пользовательские поля измерения: тип слияния, bend_kind, dem_reason и dem_slope_snr/уклон, а также параметры водных врат и правила течения.",
    "source": "README.md (таблица воды, пример Лондона: bend_kind: loop, dem_reason: no_dem_values; Водные врата); src/geosite/water_pack.py: to_objects",
    "claims": [
      {
        "id": "C1",
        "text": "Тип слияния kind из WaterMetrics.confluences сохраняется в WaterObject.confluences.",
        "expect": [
          {"match": {"event": "WATER.OBJECT.CONF", "detail.preserved": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Поле bend_kind (например loop/bend) сохраняется в WaterObject.",
        "expect": [
          {"match": {"event": "WATER.OBJECT.FIELDS", "detail.bend_checked": true, "detail.bend_kind_preserved": true}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Поля dem_reason, dem_slope_m_per_km и dem_slope_snr сохраняются в WaterObject.",
        "expect": [
          {"match": {"event": "WATER.OBJECT.FIELDS", "detail.dem_checked": true, "detail.dem_preserved": true}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Уверенность/enclosure/width_capped/capped_sides водных врат и flow_rule/flow_confidence доходят до WaterObject.",
        "expect": [
          {"match": {"event": "WATER.OBJECT.MOUTH", "detail.mouth_confidence": "low", "detail.mouth_enclosure": 0.01, "detail.width_capped": true, "detail.capped_sides": 1, "detail.flow_rule": 2, "detail.flow_confidence": "medium"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0013": {
    "text": "Сборка пакета пишет site_pack.json и схемы, сохраняет предупреждения и атрибуцию; полный набор воды пишется в water.geojson как FeatureCollection с лицензией ODbL и геометрией.",
    "source": "README.md (Что делает, Атрибуция); src/geosite/pack.py: build_pack, write_water_geojson",
    "claims": [
      {
        "id": "C1",
        "text": "После build_pack существуют site_pack.json, роза и профиль горизонта; в пакете schema site_pack/1, атрибуция OSM и предупреждения.",
        "expect": [
          {"match": {"event": "PACK.BUILT", "detail.site_pack_exists": true, "detail.rose_exists": true, "detail.horizon_exists": true, "detail.schema_ok": true, "detail.attribution_present": true, "detail.warnings_present": true}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "water.geojson содержит объект с LineString-геометрией и лицензию ODbL © OpenStreetMap contributors.",
        "expect": [
          {"match": {"event": "PACK.GEOJSON", "detail.license_ok": true, "detail.feature_count": 1, "detail.geometry_ok": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0014": {
    "text": "В пакет попадают реки и ручьи до 3 км, прочие водоёмы и скрытая вода до 1 км, а также любая вода с найденными слияниями.",
    "source": "src/geosite/pack.py: trim_water, RIVER_KEEP_M, OTHER_KEEP_M; README.md (W7)",
    "claims": [
      {
        "id": "C1",
        "text": "Пороговые случаи trim_water обрабатываются по правилам: река 2.5 км остаётся, река 3.5 км без слияний удаляется, водоём 0.8 км остаётся, 1.5 км удаляется, culvert 2 км удаляется, река 5 км со слиянием остаётся.",
        "expect": [
          {"match": {"event": "PACK.TRIM", "detail.r_near_kept": true, "detail.r_far_dropped": true, "detail.lake_near_kept": true, "detail.lake_far_dropped": true, "detail.culvert_far_dropped": true, "detail.river_far_conf_kept": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0015": {
    "text": "При чистке пакета явные null, которые являются ответом (tidal, dem_reason, closure_index и др.), сохраняются, а произвольные пустые/None-поля удаляются.",
    "source": "src/geosite/pack.py: _prune, KEEP_NULL; README.md (П1)",
    "claims": [
      {
        "id": "C1",
        "text": "tidal=null, dem_reason=null и closure_index=null остаются, а foo=null и пустой список удаляются.",
        "expect": [
          {"match": {"event": "PACK.PRUNE", "detail.tidal_kept": true, "detail.dem_reason_kept": true, "detail.closure_kept": true, "detail.foo_dropped": true, "detail.empty_list_dropped": true}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0016": {
    "text": "Одна река в пакете — одна запись: при нескольких кусках выбирается кусок с максимальным покрытием русла в радиусе участка, а не просто ближайший обрывок; число кусков пишется в pieces.",
    "source": "src/geosite/water.py: _one_entry_per_name; README.md (Вода); E-014",
    "claims": [
      {
        "id": "C1",
        "text": "Для двух кусков одной реки, где ближе к участку стаб, но главное русло покрывает больше, остаётся одна запись главного русла с pieces=2.",
        "expect": [
          {"match": {"event": "WATER.ONE_NAME", "detail.n_out": 1, "detail.pieces": 2}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0017": {
    "text": "Приливность реки из таблицы без тега tidal определяется по широкой выгрузке и положению вдоль русла; без широкой выгрузки tidal остаётся null с причиной no_wide_payload, а при наличии — tidal=true/source=known_limit.",
    "source": "README.md (Приливность); src/geosite/water.py: _resolve_tidal_by_reach; E-016",
    "claims": [
      {
        "id": "C1",
        "text": "В логе есть и случай отсутствия широкой выгрузки с причиной no_wide_payload, и случай определения приливности по таблице с source=known_limit.",
        "expect": [
          {"match": {"event": "WATER.TIDAL.REACH", "detail.no_wide_case": true}, "min": 1},
          {"match": {"event": "WATER.TIDAL.REACH", "detail.known_limit_case": true}, "min": 1}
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
from pathlib import Path

from probe import emit


def _arg(args, name, idx=None):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if idx is not None:
            if idx in args:
                return args[idx]
            if str(idx) in args:
                return args[str(idx)]
    return None


def _get(obj, key, default=None):
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _hav(lat1, lon1, lat2, lon2):
    r = 6371000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def _num(v):
    if v is None or isinstance(v, (int, float, str, bool)):
        return v
    try:
        return float(v)
    except Exception:
        return None


def _feature_area_km2(feature, epsg, site_xy):
    from pyproj import Transformer

    coords = _get(feature, "coords", []) or []
    if len(coords) < 3:
        return 0.0
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    sx, sy = float(site_xy[0]), float(site_xy[1])
    pts = [(x - sx, y - sy) for x, y in zip(xs, ys)]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    s = 0.0
    for i in range(len(pts) - 1):
        s += pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1]
    return abs(s) / 2.0 / 1_000_000.0


def _polyline_len_km(feature, epsg):
    from pyproj import Transformer

    coords = _get(feature, "coords", []) or []
    if len(coords) < 2:
        return 0.0
    tr = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
    xs, ys = tr.transform([c[0] for c in coords], [c[1] for c in coords])
    total = 0.0
    for i in range(len(xs) - 1):
        total += math.hypot(xs[i + 1] - xs[i], ys[i + 1] - ys[i])
    return total / 1000.0


def prove_water_mouth(args, result):
    if not isinstance(result, dict):
        emit("WATER.MOUTH.NULL", req=["REQ-0001"], detail={"null": True})
        return

    capped = int(result.get("capped_sides") or 0)
    ci = result.get("closure_index")
    enc = result.get("enclosure")
    reason = result.get("closure_reason")
    conf = result.get("closure_confidence")

    if ci is not None and enc is not None:
        try:
            expected = round(float(enc) / (1.0 + float(enc)), 3)
            formula_violation = abs(float(ci) - expected) > 0.02
        except Exception:
            formula_violation = True
    elif ci is not None:
        formula_violation = True
    else:
        formula_violation = capped < 2

    if capped >= 2:
        flat_violation = not (ci is None and reason == "flat_valley")
    else:
        flat_violation = reason == "flat_valley"

    if capped > 0 or (enc is not None and float(enc) < 0.05):
        expected_conf = "low"
    elif enc is not None and float(enc) >= 0.2:
        expected_conf = "high"
    else:
        expected_conf = "medium"
    confidence_violation = (conf != expected_conf)

    cap_flag_violation = bool(result.get("width_capped")) != (capped > 0)

    emit(
        "WATER.MOUTH.CHECK",
        req=["REQ-0001"],
        detail={
            "capped_sides": capped,
            "closure_index": _num(ci),
            "enclosure": _num(enc),
            "formula_violation": bool(formula_violation),
            "flat_violation": bool(flat_violation),
            "confidence_violation": bool(confidence_violation),
            "cap_flag_violation": bool(cap_flag_violation),
        },
    )


def prove_merge_by_name(args, result):
    features = _arg(args, "features", 0) or []
    res = result or []
    near = args.get("near") if isinstance(args, dict) else None

    for line in res:
        emit(
            "WATER.MERGE.CHECK",
            req=["REQ-0006"],
            detail={
                "hidden_share": _num(_get(line, "hidden_share")),
                "kind": _get(line, "kind"),
                "ways": _get(line, "ways"),
            },
        )

    names = [(_get(f, "name") or "") for f in features]

    if any("loddon" in str(n).lower() for n in names):
        emit("WATER.MERGE.ALIAS", req=["REQ-0007"], detail={"n_out": len(res)})

    if len(res) > 1:
        out_names = [_get(x, "name") for x in res]
        if len(set(out_names)) == 1:
            uids = [_get(x, "uid") for x in res]
            emit(
                "WATER.MERGE.SPLIT",
                req=["REQ-0007"],
                detail={"n_out": len(res), "uids_unique": len(set(uids)) == len(uids)},
            )

    if any("волга" in str(n).lower() for n in names):
        emit(
            "WATER.MERGE.KIND",
            req=["REQ-0007"],
            detail={"n_out": len(res), "kind": _get(res[0], "kind") if res else None},
        )

    if near is not None and len(res) == 1 and features:
        lat0, lon0 = near

        def min_dist(f):
            coords = _get(f, "coords", []) or []
            if not coords:
                return 1e30
            return min(_hav(float(lat0), float(lon0), float(c[1]), float(c[0])) for c in coords)

        nearest = min(features, key=min_dist)
        exp_tidal = _get(_get(nearest, "tags", {}) or {}, "tidal")
        act_tidal = _get(_get(res[0], "tags", {}) or {}, "tidal")
        emit(
            "WATER.MERGE.TAG",
            req=["REQ-0007"],
            detail={"tag_ok": exp_tidal == act_tidal, "tidal": act_tidal},
        )


def prove_measure_feature(args, result):
    feature = _arg(args, "feature", 0)
    fname = _get(feature, "name")

    if result is None:
        if fname == "SC_LONG_CHORD":
            emit("WATER.CROSS.CHECK", req=["REQ-0010"], detail={"crossings_2km": None})
        if fname == "SC_VIS_RIVER":
            emit(
                "WATER.VIS.CHECK",
                req=["REQ-0011"],
                detail={"outflow_visible": None, "mouth_exists": False},
            )
        return

    emit(
        "WATER.METRIC.CHECK",
        req=["REQ-0006", "REQ-0009"],
        detail={
            "feature_name": fname,
            "hidden_share": _num(_get(result, "hidden_share")),
            "kind": _get(result, "kind"),
            "visible": _get(result, "visible"),
            "flow_rule": _get(result, "flow_rule"),
            "flow_confidence": _get(result, "flow_confidence"),
            "flow_chosen": _get(result, "flow_chosen"),
            "flow_agree": _get(result, "flow_agree"),
            "flow_dem_dir": _get(result, "flow_dem_dir"),
            "tidal": _get(result, "tidal"),
            "outflow_visible": _get(result, "outflow_visible"),
            "crossings_2km": _get(result, "crossings_2km"),
        },
    )

    if fname == "SC_LONG_CHORD":
        emit(
            "WATER.CROSS.CHECK",
            req=["REQ-0010"],
            detail={"crossings_2km": _get(result, "crossings_2km")},
        )
    if fname == "SC_VIS_RIVER":
        emit(
            "WATER.VIS.CHECK",
            req=["REQ-0011"],
            detail={
                "outflow_visible": _get(result, "outflow_visible"),
                "mouth_exists": _get(result, "water_mouth") is not None,
            },
        )


def prove_find_confluences(args, result):
    features = _arg(args, "features", 0) or []
    res = result if isinstance(result, dict) else {}

    max_per_line = 5
    if isinstance(args, dict):
        max_per_line = int(args.get("max_per_line", 5) or 5)

    total = sum(len(v or []) for v in res.values())
    cap_violation = False
    sort_violation = False
    max_len = 0

    for items in res.values():
        items = items or []
        max_len = max(max_len, len(items))
        if len(items) > max_per_line:
            cap_violation = True
        dists = [float(it.get("dist_m", 0.0)) for it in items]
        if any(dists[i] > dists[i + 1] for i in range(len(dists) - 1)):
            sort_violation = True

    emit(
        "WATER.CONF.CHECK",
        req=["REQ-0004"],
        detail={"cap_violation": cap_violation, "sort_violation": sort_violation},
    )

    if any(_get(f, "geom") == "area" for f in features):
        emit("WATER.CONF.AREA", req=["REQ-0004"], detail={"hits": total})

    if len(features) == 2 and all(_get(f, "name") == "R" for f in features):
        k0, k1 = _get(features[0], "key"), _get(features[1], "key")
        if k0 is not None and k0 == k1:
            emit("WATER.CONF.SAME", req=["REQ-0004"], detail={"hits": total})

    names = {_get(f, "name") for f in features}
    if "Horseshoe" in names and "Tributary" in names:
        emit("WATER.CONF.HORSESHOE", req=["REQ-0004"], detail={"hits": total})

    if len(features) == 2 and names == {"A", "B"}:
        if all(len(_get(f, "coords", []) or []) == 2 for f in features):
            emit("WATER.CONF.DUP", req=["REQ-0004"], detail={"max_len": max_len})


def prove_find_waterbody_links(args, result):
    res = result if isinstance(result, dict) else {}
    items = []
    for value in res.values():
        items.extend(value or [])
    all_enters = all(it.get("kind") == "enters_waterbody" for it in items)
    emit(
        "WATER.LINK.CHECK",
        req=["REQ-0005"],
        detail={"total_links": len(items), "all_enters": bool(all_enters)},
    )


def prove_detect_loop(args, result):
    if result is None:
        emit("WATER.LOOP.NULL", req=["REQ-0008"], detail={"null": True})
        return
    emit(
        "WATER.LOOP.CHECK",
        req=["REQ-0008"],
        detail={
            "is_loop": bool(result.get("is_loop")),
            "ratio": _num(result.get("ratio")),
            "turn_deg": _num(result.get("turn_deg")),
            "area_k": _num(result.get("area_k")),
            "site_position": result.get("site_position"),
        },
    )


def prove_one_entry_per_name(args, result):
    res = result or []
    emit(
        "WATER.ONE_NAME",
        req=["REQ-0016"],
        detail={
            "n_out": len(res),
            "pieces": _get(res[0], "pieces") if res else None,
        },
    )


def prove_tidal_reach(args, result):
    metrics = _arg(args, "metrics", 0) or []
    for m in metrics:
        tidal = _get(m, "tidal")
        source = _get(m, "tidal_source")
        reason = _get(m, "tidal_reason")
        emit(
            "WATER.TIDAL.REACH",
            req=["REQ-0017"],
            detail={
                "name": _get(m, "name"),
                "no_wide_case": tidal is None and reason == "no_wide_payload",
                "known_limit_case": tidal is True and source == "known_limit",
            },
        )


def prove_to_objects(args, result):
    metrics = _arg(args, "metrics", 0) or []
    objs = result or []

    for m, obj in zip(metrics, objs):
        confs_in = _get(m, "confluences", []) or []
        in_kinds = [_get(c, "kind") for c in confs_in]
        if any(k is not None for k in in_kinds):
            confs_out = _get(obj, "confluences", []) or []
            out_kinds = [_get(c, "kind") for c in confs_out]
            emit(
                "WATER.OBJECT.CONF",
                req=["REQ-0012"],
                detail={
                    "preserved": in_kinds == out_kinds,
                    "in_count": len(in_kinds),
                    "out_count": len(out_kinds),
                },
            )

        bend_in = _get(m, "bend_kind")
        if bend_in is not None:
            bend_out = _get(obj, "bend_kind", None)
            emit(
                "WATER.OBJECT.FIELDS",
                req=["REQ-0012"],
                detail={
                    "bend_checked": True,
                    "bend_kind_preserved": bend_out == bend_in,
                },
            )

        dem_reason_in = _get(m, "dem_reason")
        dem_slope_in = _get(m, "dem_slope_m_per_km")
        dem_snr_in = _get(m, "dem_slope_snr")
        if dem_reason_in is not None or dem_slope_in is not None or dem_snr_in is not None:
            dem_reason_out = _get(obj, "dem_reason", None)
            dem_slope_out = _get(obj, "dem_slope_m_per_km", None)
            dem_snr_out = _get(obj, "dem_slope_snr", None)

            def same(a, b):
                if a is None and b is None:
                    return True
                if a is None or b is None:
                    return False
                if isinstance(a, (int, float)) and isinstance(b, (int, float)):
                    return abs(float(a) - float(b)) < 1e-9
                return a == b

            preserved = (
                same(dem_reason_in, dem_reason_out)
                and same(dem_slope_in, dem_slope_out)
                and same(dem_snr_in, dem_snr_out)
            )
            emit(
                "WATER.OBJECT.FIELDS",
                req=["REQ-0012"],
                detail={"dem_checked": True, "dem_preserved": bool(preserved)},
            )

        wm = _get(obj, "water_mouth", None)
        if wm is not None:
            emit(
                "WATER.OBJECT.MOUTH",
                req=["REQ-0012"],
                detail={
                    "mouth_confidence": _get(wm, "closure_confidence"),
                    "mouth_enclosure": _num(_get(wm, "enclosure")),
                    "width_capped": _get(wm, "width_capped"),
                    "capped_sides": _get(wm, "capped_sides"),
                    "flow_rule": _get(obj, "flow_rule"),
                    "flow_confidence": _get(obj, "flow_confidence"),
                },
            )


def prove_polygon_features(args, result):
    features = _arg(args, "features", 0) or []
    in_names = {_get(f, "name") for f in features}
    if "SC_CLOSED_RIVER_LINE" in in_names and "SC_BIG_WATER" in in_names:
        out = result or []
        out_names = {_get(f, "name") for f in out}
        emit(
            "WATER.POLYF.CHECK",
            req=["REQ-0003"],
            detail={
                "closed_line_checked": True,
                "big_included": "SC_BIG_WATER" in out_names,
                "closed_line_included": "SC_CLOSED_RIVER_LINE" in out_names,
                "open_included": "SC_OPEN_STREAM" in out_names,
            },
        )


def prove_sector_water_share(args, result):
    if not isinstance(result, dict):
        return
    features = _arg(args, "features", 0) or []
    names = {_get(f, "name") for f in features}
    epsg = _arg(args, "epsg")
    site_xy = _arg(args, "site_xy")
    by_m = result.get("by_mountain") or {}
    max_share = float(max(by_m.values())) if by_m else 0.0
    polygons = int(result.get("polygons") or 0)
    ring_km2 = float(result.get("ring_km2") or 0.0)

    if "SC_BIG_WATER" in names and epsg is not None and site_xy is not None:
        big = next((f for f in features if _get(f, "name") == "SC_BIG_WATER"), None)
        area_ind = _feature_area_km2(big, epsg, site_xy)
        expected_share = area_ind / (ring_km2 / 24.0) if ring_km2 > 0 else 0.0
        area_ok = abs(float(result.get("area_km2") or 0.0) - area_ind) <= 0.003
        share_ok = abs(max_share - expected_share) <= 0.005
        emit(
            "WATER.SHARE.POLY",
            req=["REQ-0002"],
            detail={
                "case": "big",
                "polygons": polygons,
                "area_ok": bool(area_ok),
                "share_ok": bool(share_ok),
            },
        )

    if "SC_SMALL_POND" in names:
        emit(
            "WATER.SHARE.POLY",
            req=["REQ-0002"],
            detail={
                "case": "small",
                "polygons": polygons,
                "small_ok": bool(polygons == 0 and abs(max_share) < 1e-12),
            },
        )

    if "SC_CLOSED_RIVER_LINE" in names:
        treated = bool(polygons > 0 or max_share > 0.0)
        emit(
            "WATER.SHARE.POLY",
            req=["REQ-0002"],
            detail={
                "case": "closed_line",
                "polygons": polygons,
                "treated_as_polygon": treated,
            },
        )


def prove_linear_water_by_sector(args, result):
    if not isinstance(result, dict):
        return
    features = _arg(args, "features", 0) or []
    names = {_get(f, "name") for f in features}
    if "SC_STRAIGHT_LINE" not in names:
        return
    epsg = _arg(args, "epsg")
    line = next((f for f in features if _get(f, "name") == "SC_STRAIGHT_LINE"), None)
    expected = _polyline_len_km(line, epsg) if epsg is not None else 0.0
    got = float(max(result.values())) if result else 0.0
    emit(
        "WATER.SHARE.LINE",
        req=["REQ-0002"],
        detail={
            "case": "straight",
            "length_ok": abs(got - expected) <= 0.02,
            "got": got,
            "expected": expected,
        },
    )


def prove_trim_water(args, result):
    objects = _arg(args, "objects", 0) or []
    ids_in = {_get(o, "id") for o in objects}
    if "r_near" not in ids_in:
        return
    kept_ids = {_get(o, "id") for o in (result or [])}
    emit(
        "PACK.TRIM",
        req=["REQ-0014"],
        detail={
            "r_near_kept": "r_near" in kept_ids,
            "r_far_dropped": "r_far" not in kept_ids,
            "lake_near_kept": "lake_near" in kept_ids,
            "lake_far_dropped": "lake_far" not in kept_ids,
            "culvert_far_dropped": "culvert_far" not in kept_ids,
            "river_far_conf_kept": "river_far_conf" in kept_ids,
        },
    )


def prove_prune(args, result):
    value = _arg(args, "value", 0)
    if not isinstance(value, dict):
        return
    required = {"tidal", "dem_reason", "closure_index", "foo", "empty_list"}
    if not required.issubset(set(value.keys())):
        return
    res = result if isinstance(result, dict) else {}
    emit(
        "PACK.PRUNE",
        req=["REQ-0015"],
        detail={
            "tidal_kept": ("tidal" in res and res.get("tidal") is None),
            "dem_reason_kept": ("dem_reason" in res and res.get("dem_reason") is None),
            "closure_kept": ("closure_index" in res and res.get("closure_index") is None),
            "foo_dropped": "foo" not in res,
            "empty_list_dropped": "empty_list" not in res,
        },
    )


def prove_write_water_geojson(args, result):
    path = _arg(args, "path", 0)
    if path is None:
        return
    p = Path(path)
    license_ok = False
    feature_count = 0
    geometry_ok = False
    try:
        payload = json.loads(p.read_text(encoding="utf-8"))
        license_ok = "ODbL" in str(payload.get("license", ""))
        features = payload.get("features") or []
        feature_count = len(features)
        if features:
            geom = features[0].get("geometry") or {}
            coords = geom.get("coordinates") or []
            geometry_ok = geom.get("type") == "LineString" and len(coords) >= 2
    except Exception:
        pass
    emit(
        "PACK.GEOJSON",
        req=["REQ-0013"],
        detail={
            "license_ok": bool(license_ok),
            "feature_count": feature_count,
            "geometry_ok": bool(geometry_ok),
        },
    )


def prove_build_pack(args, result):
    out_dir = args.get("out_dir") if isinstance(args, dict) else None
    if out_dir is None:
        return
    out = Path(out_dir)
    site_pack = out / "site_pack.json"
    rose = out / "figures" / "rose24.svg"
    horizon = out / "figures" / "horizon.svg"

    site_pack_exists = site_pack.exists()
    rose_exists = rose.exists()
    horizon_exists = horizon.exists()
    schema_ok = False
    attribution_present = False
    warnings_present = False

    if site_pack_exists:
        try:
            data = json.loads(site_pack.read_text(encoding="utf-8"))
            schema = data.get("schema", data.get("schema_id"))
            schema_ok = schema == "site_pack/1"
            attr = data.get("attribution") or []
            attribution_present = any("OpenStreetMap" in str(x) for x in attr)
            quality = data.get("quality") or {}
            warnings = quality.get("warnings") or []
            warnings_present = any("тест" in str(w) for w in warnings)
        except Exception:
            pass

    emit(
        "PACK.BUILT",
        req=["REQ-0013"],
        detail={
            "site_pack_exists": bool(site_pack_exists),
            "rose_exists": bool(rose_exists),
            "horizon_exists": bool(horizon_exists),
            "schema_ok": bool(schema_ok),
            "attribution_present": bool(attribution_present),
            "warnings_present": bool(warnings_present),
        },
    )


PROVE = {
    "geosite.water:_water_mouth": prove_water_mouth,
    "geosite.water:merge_by_name": prove_merge_by_name,
    "geosite.water:measure_feature": prove_measure_feature,
    "geosite.water:find_confluences": prove_find_confluences,
    "geosite.water:find_waterbody_links": prove_find_waterbody_links,
    "geosite.water:_detect_loop": prove_detect_loop,
    "geosite.water:_one_entry_per_name": prove_one_entry_per_name,
    "geosite.water:_resolve_tidal_by_reach": prove_tidal_reach,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:polygon_features": prove_polygon_features,
    "geosite.water_pack:sector_water_share": prove_sector_water_share,
    "geosite.water_pack:linear_water_by_sector": prove_linear_water_by_sector,
    "geosite.pack:trim_water": prove_trim_water,
    "geosite.pack:_prune": prove_prune,
    "geosite.pack:write_water_geojson": prove_write_water_geojson,
    "geosite.pack:build_pack": prove_build_pack,
}
>>>

<<<FILE test_scenario.py
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
from affine import Affine
from pyproj import Transformer

from geosite import pack, water, water_pack
from geosite.dem import DemGrid
from geosite.water import Feature, WaterMetrics

SITE_LAT = 51.5138
SITE_LON = -0.0984
EPSG = 32630

_FWD = Transformer.from_crs("EPSG:4326", f"EPSG:{EPSG}", always_xy=True)
_INV = Transformer.from_crs(f"EPSG:{EPSG}", "EPSG:4326", always_xy=True)


def _site_xy():
    return np.array(_FWD.transform(SITE_LON, SITE_LAT))


def _rel_to_wgs(site_xy, rel_points):
    return [
        _INV.transform(float(site_xy[0] + dx), float(site_xy[1] + dy))
        for dx, dy in rel_points
    ]


def _feature(name, coords, *, kind="river", tags=None, geom="line", closed=False, osm_id=1):
    return Feature(
        osm_id=osm_id,
        osm_type="way",
        name=name,
        kind=kind,
        tags=tags or {},
        coords=coords,
        closed=closed,
        geom=geom,
    )


def _rect_rel(cx, cy, hx, hy):
    return [
        (cx - hx, cy - hy),
        (cx + hx, cy - hy),
        (cx + hx, cy + hy),
        (cx - hx, cy + hy),
        (cx - hx, cy - hy),
    ]


def _linear_grid(site_xy, slope_m_per_m):
    res = 100.0
    n = 101
    half = 5050.0
    x0 = float(site_xy[0]) - half
    y_top = float(site_xy[1]) + half
    xs = x0 + (np.arange(n) + 0.5) * res
    z = 100.0 + slope_m_per_m * (xs - float(site_xy[0]))
    data = np.tile(z.astype("float32"), (n, 1))
    return DemGrid(data, Affine(res, 0, x0, 0, -res, y_top), f"EPSG:{EPSG}", res)


def _visibility_grid():
    res = 100.0
    n = 160
    x0 = -500.0
    y_top = 15800.0
    xs = x0 + (np.arange(n) + 0.5) * res
    ys = y_top - (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    data = np.full((n, n), 100.0, dtype="float32")
    data[(np.abs(xx - 6500.0) < 500.0) & (np.abs(yy - 2500.0) < 500.0)] = 300.0
    return DemGrid(data, Affine(res, 0, x0, 0, -res, y_top), f"EPSG:{EPSG}", res)


def test_scenario_water_shares_and_polygons():
    site_xy = _site_xy()

    big = _feature(
        "SC_BIG_WATER",
        _rel_to_wgs(site_xy, _rect_rel(0.0, 1000.0, 100.0, 100.0)),
        kind="lake",
        tags={"natural": "water"},
        geom="area",
        closed=True,
        osm_id=101,
    )
    small = _feature(
        "SC_SMALL_POND",
        _rel_to_wgs(site_xy, _rect_rel(0.0, 1200.0, 10.0, 10.0)),
        kind="lake",
        tags={"natural": "water"},
        geom="area",
        closed=True,
        osm_id=102,
    )
    closed_line = _feature(
        "SC_CLOSED_RIVER_LINE",
        _rel_to_wgs(site_xy, _rect_rel(0.0, 1000.0, 150.0, 150.0)),
        kind="river",
        tags={"waterway": "river", "area": "no"},
        geom="line",
        closed=True,
        osm_id=103,
    )
    open_stream = _feature(
        "SC_OPEN_STREAM",
        _rel_to_wgs(site_xy, [(-200.0, 800.0), (0.0, 900.0), (200.0, 1000.0)]),
        kind="stream",
        tags={"waterway": "stream"},
        geom="line",
        closed=False,
        osm_id=104,
    )
    straight = _feature(
        "SC_STRAIGHT_LINE",
        _rel_to_wgs(site_xy, [(0.0, 800.0), (0.0, 1200.0)]),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=105,
    )

    water_pack.polygon_features([big, closed_line, open_stream, small])
    water_pack.sector_water_share(
        [big], epsg=EPSG, site_xy=site_xy, ring_m=(500.0, 2000.0)
    )
    water_pack.sector_water_share(
        [small], epsg=EPSG, site_xy=site_xy, ring_m=(500.0, 2000.0)
    )
    water_pack.sector_water_share(
        [closed_line], epsg=EPSG, site_xy=site_xy, ring_m=(500.0, 2000.0)
    )
    water_pack.linear_water_by_sector(
        [straight], epsg=EPSG, site_xy=site_xy, ring_m=(500.0, 2000.0)
    )


def test_scenario_measure_feature_edges():
    site_xy = _site_xy()

    long_chord = _feature(
        "SC_LONG_CHORD",
        _rel_to_wgs(site_xy, [(-10000.0, 0.0), (10000.0, 0.0)]),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=201,
    )
    water.measure_feature(
        long_chord,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )

    oneway = _feature(
        "SC_FLOW_ONEWAY",
        _rel_to_wgs(site_xy, [(-1000.0, 0.0), (0.0, 0.0), (1000.0, 0.0)]),
        kind="river",
        tags={"waterway": "river", "oneway": "yes"},
        geom="line",
        closed=False,
        osm_id=202,
    )
    water.measure_feature(
        oneway,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=None,
    )

    river_rel = [(float(x), 0.0) for x in range(-2000, 2001, 100)]
    agree = _feature(
        "SC_FLOW_AGREE",
        _rel_to_wgs(site_xy, river_rel),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=203,
    )
    disagree = _feature(
        "SC_FLOW_DISAGREE",
        _rel_to_wgs(site_xy, river_rel),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=204,
    )

    water.measure_feature(
        agree,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=_linear_grid(site_xy, -0.008),
    )
    water.measure_feature(
        disagree,
        site_xy=site_xy,
        lat=SITE_LAT,
        lon=SITE_LON,
        epsg=EPSG,
        grid=_linear_grid(site_xy, 0.008),
    )

    vis_site = np.array([5000.0, 5000.0])
    dense_rel = [(float(x), 0.0) for x in range(-10000, 10001, 500)]
    visible_river = _feature(
        "SC_VIS_RIVER",
        _rel_to_wgs(vis_site, dense_rel),
        kind="river",
        tags={"waterway": "river"},
        geom="line",
        closed=False,
        osm_id=205,
    )
    water.measure_feature(
        visible_river,
        site_xy=vis_site,
        lat=0.0,
        lon=0.0,
        epsg=EPSG,
        grid=_visibility_grid(),
    )


def test_scenario_to_objects_fields():
    metric = WaterMetrics(
        id="osm-SC-object-river",
        name="SC Object River",
        kind="river",
        order=None,
        nearest_m=100.0,
        in_mountain=None,
        out_mountain=None,
        bend="outer",
        bend_kind="loop",
        curvature_radius_m=1000.0,
        straight_at_site=False,
        confluences=[
            {
                "with": "SC Partner",
                "dist_m": 50.0,
                "mountain": "子",
                "kind": "confluence",
            }
        ],
        water_mouth=None,
        outflow_visible=None,
        flow_dem_dir="downstream_toward_end",
        flow_osm_dir="downstream_toward_end",
        flow_agree=True,
        flow_chosen="downstream_toward_end",
        flow_rule=3,
        flow_confidence="high",
        dem_slope_m_per_km=-0.083,
        dem_slope_snr=0.39,
        dem_reason="no_dem_values",
        tidal=None,
        tidal_source=None,
        source="openstreetmap",
        coords=[(-0.1, 51.5), (-0.09, 51.5)],
    )
    water_pack.to_objects([metric])


def test_scenario_pack_helpers(tmp_path):
    objects = [
        SimpleNamespace(id="r_near", kind="river", nearest_m=2500.0, confluences=[]),
        SimpleNamespace(id="r_far", kind="river", nearest_m=3500.0, confluences=[]),
        SimpleNamespace(id="lake_near", kind="lake", nearest_m=800.0, confluences=[]),
        SimpleNamespace(id="lake_far", kind="lake", nearest_m=1500.0, confluences=[]),
        SimpleNamespace(id="culvert_far", kind="culvert", nearest_m=2000.0, confluences=[]),
        SimpleNamespace(
            id="river_far_conf",
            kind="river",
            nearest_m=5000.0,
            confluences=[{"with": "X", "dist_m": 10.0, "mountain": "子"}],
        ),
    ]
    pack.trim_water(objects)

    pack._prune(
        {
            "tidal": None,
            "dem_reason": None,
            "closure_index": None,
            "foo": None,
            "empty_list": [],
            "x": 1,
        }
    )

    class _DummyObject:
        def __init__(self, ident):
            self.id = ident

        def model_dump(self, mode="json"):
            return {"id": self.id}

    dummy = _DummyObject("sc-water")
    geometry = {"sc-water": [[100.0, 200.0], [300.0, 400.0]]}
    pack.write_water_geojson(tmp_path / "water.geojson", [dummy], geometry)
>>>

<<<FILE bugs.json
{
  "REQ-0002#C4": "polygon_features проверяет только замкнутость координат и не смотрит на geom/теги: замкнутая линия русла с area=no принимается за полигон, поэтому sector_water_share даёт ей площадь и долю воды.",
  "REQ-0003#C1": "polygon_features оставляет замкнутую линию русла area=no, потому что для неё достаточно совпадения первой и последней точек; тип геометрии и отсутствие площади не проверяются.",
  "REQ-0010#C1": "_crossings_with_circle проверяет только смену знака (da-radius)*(db-radius) на концах отрезка и пропускает отрезок, у которого обе вершины вне круга, но сам отрезок проходит через круг; crossings_2km получается 0 вместо 2.",
  "REQ-0011#C1": "measure_feature вызывает _line_of_sight с начальной точкой np.zeros(2) вместо site_xy, поэтому видимость считается из начала координат UTM, а не из точки участка.",
  "REQ-0012#C1": "water_pack.to_objects при сборке confluences копирует только with, dist_m, mountain и выбрасывает kind слияния.",
  "REQ-0012#C2": "water_pack.to_objects не передаёт bend_kind из WaterMetrics в WaterObject, поэтому поле bend_kind теряется в пакете.",
  "REQ-0012#C3": "water_pack.to_objects не передаёт dem_reason, dem_slope_m_per_km и dem_slope_snr из WaterMetrics в WaterObject, поэтому причина и уклон по рельефу теряются в пакете."
}
>>>
