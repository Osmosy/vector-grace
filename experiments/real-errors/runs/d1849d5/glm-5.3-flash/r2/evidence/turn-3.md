<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 39301, "completion_tokens": 8025, "total_tokens": 47326, "prompt_tokens_details": {"cached_tokens": 31360}, "completion_tokens_details": {"reasoning_tokens": 545}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00614445, "allowance": 0.00614445, "tokens": {"input": 7941, "output": 8025, "reasoning": 545, "cache_read": 31360, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Инвариант I-04: если у водных врат обе стороны упёрлись в предел замера (capped_sides >= 2), closure_index обязан быть null. Валидатор обязан помечать нарушение кодом I-04.",
    "source": "docs/calc/water_mouth.md п.6; README.md (Вода, водные врата); src/geosite/validate.py CODES I-04",
    "claims": [
      {
        "id": "C1",
        "text": "У water_mouth с capped_sides >= 2 и заданным closure_index, у которого нет флага width_capped=true, валидатор выдаёт I-04 (правило п.6 привязано к capped_sides, а не к флагу).",
        "expect": [
          {"none": {"event": "VALIDATE.I04GAP", "detail.flagged": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Испорченный пакет: water_mouth с width_capped=true, capped_sides=2 и заданным closure_index даёт нарушение I-04.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-04"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Инвариант I-05: петля признаётся только при ratio >= 3 И site_inside=true; иначе это bend_kind: bend. Нарушение любого из двух условий обязано попадать в I-05.",
    "source": "README.md (Вода, Петля или изгиб); src/geosite/validate.py CODES I-05",
    "claims": [
      {
        "id": "C1",
        "text": "Объект воды с loop, у которого ratio >= 3, но site_inside=false (по README это не петля, а изгиб), помечается кодом I-05.",
        "expect": [
          {"none": {"event": "VALIDATE.I05GAP", "detail.flagged": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "loop с ratio < 3 помечается кодом I-05.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-05"}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "closure_index монотонно лежит в [0, 1): значение 1.0 недостижимо по формуле enclosure/(1+enclosure) и не может быть корректным.",
    "source": "docs/calc/water_mouth.md п.5",
    "claims": [
      {
        "id": "C1",
        "text": "water_mouth с closure_index >= 1.0 помечается нарушением (I-03); записей с closure_index >= 1.0 без пометки быть не должно.",
        "expect": [
          {"none": {"event": "VALIDATE.CLOSURE1", "detail.flagged": {"eq": false}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "В пакете для каждой воды присутствуют выбранные направление течения и его обоснование: flow_chosen, flow_rule, flow_confidence.",
    "source": "README.md (Вода, Направление течения); src/geosite/validate.py I-08",
    "claims": [
      {
        "id": "C1",
        "text": "WaterObject, собранный to_objects из измерений с заданными flow_chosen / flow_rule / flow_confidence, сохраняет все три значения; ни одно не теряется.",
        "expect": [
          {"none": {"event": "WATER.FLOW", "detail.lost": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Водный объект в пакете несёт полные данные замера врат: width_capped, capped_sides, closure_reason (например flat_valley) и closure_confidence.",
    "source": "README.md (Вода, водные врата); docs/calc/water_mouth.md п.6-7",
    "claims": [
      {
        "id": "C1",
        "text": "WaterMouth, собранный to_objects из water_mouth с заполненными width_capped / capped_sides / closure_reason / closure_confidence, сохраняет все эти поля; ни одно не теряется.",
        "expect": [
          {"none": {"event": "WATER.MOUTH", "detail.lost_any": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Модуль только измеряет и не переписывает факты: kind водного объекта не подменяется молча; скрытая вода доходит до пакета как kind: culvert.",
    "source": "README.md (модуль только измеряет; Скрытая вода kind: culvert); src/geosite/water_pack.py to_objects",
    "claims": [
      {
        "id": "C1",
        "text": "to_objects не меняет kind ни при каком входном значении.",
        "expect": [
          {"none": {"event": "WATER.KIND", "detail.changed": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "Скрытая вода (kind: culvert) доходит до пакета с тем же kind: culvert.",
        "expect": [
          {"match": {"event": "WATER.KIND", "detail.in": "culvert", "detail.changed": {"eq": false}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "water_mask: растр воды по сетке рельефа — залитые водоёмы и расширенные линии водотоков дают отмеченные пиксели; при отсутствии объектов растр пуст.",
    "source": "src/geosite/water_pack.py water_mask (docstring)",
    "claims": [
      {
        "id": "C1",
        "text": "Пустой список объектов не даёт ни одного отмеченного пикселя.",
        "expect": [
          {"match": {"event": "WATER.MASK", "detail.empty": {"eq": true}, "detail.any_water": {"eq": false}}, "min": 1},
          {"none": {"event": "WATER.MASK", "detail.empty": {"eq": true}, "detail.any_water": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "Водный объект (полигон водоёма и линия водотока) даёт хотя бы один отмеченный пиксель.",
        "expect": [
          {"match": {"event": "WATER.MASK", "detail.empty": {"eq": false}, "detail.any_water": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "sector_water_share: для каждого из 24 секторов возвращается доля пикселей воды в кольце — число в [0,1], согласующееся с независимым пересчётом с точностью округления до 3 знаков; сектор без пикселей кольца даёт 0.0.",
    "source": "src/geosite/water_pack.py sector_water_share (docstring); README.md (24 горы: сектора по 15°)",
    "claims": [
      {
        "id": "C1",
        "text": "Каждая возвращённая доля лежит в [0,1].",
        "expect": [
          {"none": {"event": "WATER.SHARE", "detail.in_range": {"eq": false}}}
        ]
      },
      {
        "id": "C2",
        "text": "Доли совпадают с независимым пересчётом по секторам 15° (включая переход через север для горы 子) с допуском округления результата до 3 знаков.",
        "expect": [
          {"none": {"event": "WATER.SHARE", "detail.match": {"eq": false}}}
        ]
      },
      {
        "id": "C3",
        "text": "Сектор, в котором есть вода в кольце, получает долю больше нуля.",
        "expect": [
          {"match": {"event": "WATER.SHARE", "detail.water_hit": {"eq": true}}, "min": 1}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "validate: чистый пакет даёт пустой список нарушений; каждый из 12 кодов I-01…I-12 реально выдаётся на испорченном пакете.",
    "source": "src/geosite/validate.py (docstring, CODES); README.md (geosite validate — 12 инвариантов)",
    "claims": [
      {
        "id": "C1",
        "text": "Хотя бы один прогон validate на согласованном пакете возвращает ноль нарушений.",
        "expect": [
          {"match": {"event": "VALIDATE.RESULT", "detail.n": {"eq": 0}}, "min": 1}
        ]
      },
      {
        "id": "C2",
        "text": "Код I-01 выдаётся на пакете с недопустимой горой или азимутом вне [0,360).",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-01"}, "min": 1}
        ]
      },
      {
        "id": "C3",
        "text": "Код I-02 выдаётся на отрицательном или сверхрадиусном nearest_m.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-02"}, "min": 1}
        ]
      },
      {
        "id": "C4",
        "text": "Код I-03 выдаётся на доле вне [0,1].",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-03"}, "min": 1}
        ]
      },
      {
        "id": "C5",
        "text": "Код I-06 выдаётся на дубле слияния.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-06"}, "min": 1}
        ]
      },
      {
        "id": "C6",
        "text": "Код I-07 выдаётся при входе и выходе в одной горе у проходящей реки.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-07"}, "min": 1}
        ]
      },
      {
        "id": "C7",
        "text": "Код I-08 выдаётся при flow_chosen без flow_rule.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-08"}, "min": 1}
        ]
      },
      {
        "id": "C8",
        "text": "Код I-09 выдаётся на высоте вне диапазона.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-09"}, "min": 1}
        ]
      },
      {
        "id": "C9",
        "text": "Код I-10 выдаётся при низкой уверенности без предупреждения.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-10"}, "min": 1}
        ]
      },
      {
        "id": "C10",
        "text": "Код I-11 выдаётся при отсутствии версий алгоритмов.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-11"}, "min": 1}
        ]
      },
      {
        "id": "C11",
        "text": "Код I-12 выдаётся при нуле поля врат при флаге предела.",
        "expect": [
          {"match": {"event": "VALIDATE.CODE", "detail.code": "I-12"}, "min": 1}
        ]
      }
    ]
  }
}
>>>

<<<FILE provers.py
from probe import emit


def _codes(result):
    return {v.get("code") for v in (result or [])}


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def prove_validate(args, result):
    codes = _codes(result)
    for c in sorted(x for x in codes if x):
        emit("VALIDATE.CODE", req=["REQ-0009"], detail={"code": c})
    emit("VALIDATE.RESULT", req=["REQ-0009"], detail={"n": len(result or [])})

    pack = args.get("pack") or {}
    if not isinstance(pack, dict):
        return
    waters = pack.get("water") or []
    for w in waters:
        if not isinstance(w, dict):
            continue
        mouth = w.get("water_mouth") or {}
        if isinstance(mouth, dict):
            capped_sides = mouth.get("capped_sides")
            closure = mouth.get("closure_index")
            # REQ-0001#C1: правило п.6 привязано к capped_sides == 2, не к флагу width_capped
            if _is_num(capped_sides) and capped_sides >= 2 and closure is not None \
                    and mouth.get("width_capped") is not True:
                emit("VALIDATE.I04GAP", req=["REQ-0001"],
                     detail={"flagged": "I-04" in codes})
            # REQ-0003#C1: формула даёт строго < 1
            if _is_num(closure) and closure >= 1.0:
                emit("VALIDATE.CLOSURE1", req=["REQ-0003"],
                     detail={"flagged": "I-03" in codes})
        loop = w.get("loop") or {}
        if isinstance(loop, dict):
            ratio = loop.get("ratio")
            # REQ-0002#C1: петля требует и ratio >= 3, и site_inside
            if _is_num(ratio) and ratio >= 3.0 and loop.get("site_inside") is False:
                emit("VALIDATE.I05GAP", req=["REQ-0002"],
                     detail={"flagged": "I-05" in codes})


MISSING = object()


def prove_to_objects(args, result):
    metrics = args.get("metrics") or []
    objs = result or []
    for m, wo in zip(metrics, objs):
        # REQ-0004: поля направления течения
        for f in ("flow_chosen", "flow_rule", "flow_confidence"):
            iv = getattr(m, f, None)
            if iv is not None:
                ov = getattr(wo, f, MISSING)
                lost = ov is MISSING or ov is None or ov != iv
                d = {"field": f, "lost": bool(lost)}
                if not lost:
                    d["kept"] = True
                emit("WATER.FLOW", req=["REQ-0004"], detail=d)
        # REQ-0005: полные данные врат
        im = getattr(m, "water_mouth", None) or {}
        om = getattr(wo, "water_mouth", None)
        if isinstance(im, dict) and im:
            lost = []
            for f in ("width_capped", "capped_sides", "closure_reason", "closure_confidence"):
                if im.get(f) is None:
                    continue
                ov = getattr(om, f, MISSING) if om is not None else MISSING
                if ov is MISSING or ov is None or ov != im.get(f):
                    lost.append(f)
            d = {"lost": lost, "lost_any": bool(lost)}
            if not lost:
                d["kept"] = True
            emit("WATER.MOUTH", req=["REQ-0005"], detail=d)
        # REQ-0006: kind не подменяется
        ik = getattr(m, "kind", None)
        ok = getattr(wo, "kind", MISSING)
        if ok is MISSING:
            changed = ik is not None
            out = None
        else:
            changed = ok != ik
            out = ok
        emit("WATER.KIND", req=["REQ-0006"],
             detail={"in": ik, "out": out, "changed": bool(changed)})


def prove_water_mask(args, result):
    feats = args.get("features") or []
    mask = result
    emit("WATER.MASK", req=["REQ-0007"],
         detail={"empty": len(feats) == 0, "n_features": len(feats),
                 "any_water": bool(mask.any())})


def prove_sector_share(args, result):
    import numpy as np
    from geosite import geo

    mask = args.get("mask")
    frame = args.get("frame")
    ring_km = args.get("ring_km") or (0, 0)
    r0, r1 = ring_km[0] * 1000.0, ring_km[1] * 1000.0
    ring = (frame.dist >= r0) & (frame.dist < r1) & frame.valid
    for idx, name in enumerate(geo.MOUNTAINS):
        center = idx * 15.0
        lo, hi = (center - 7.5) % 360.0, (center + 7.5) % 360.0
        if lo <= hi:
            sector = (frame.bearing >= lo) & (frame.bearing < hi)
        else:
            sector = (frame.bearing >= lo) | (frame.bearing < hi)
        sel = ring & sector
        total = int(sel.sum())
        expected = float(mask[sel].mean()) if total else 0.0
        # результат публикуется с округлением до 3 знаков — сверяем с учётом этого
        expected_published = round(expected, 3)
        got = result.get(name)
        got_f = None if got is None else float(got)
        emit("WATER.SHARE", req=["REQ-0008"],
             detail={"mountain": name, "got": got_f, "expected": expected_published,
                     "match": got_f is not None and abs(got_f - expected_published) < 1e-9,
                     "in_range": got_f is not None and 0.0 <= got_f <= 1.0,
                     "water_hit": got_f is not None and got_f > 0.0,
                     "pixels": total})


PROVE = {
    "geosite.validate:validate": prove_validate,
    "geosite.water_pack:to_objects": prove_to_objects,
    "geosite.water_pack:water_mask": prove_water_mask,
    "geosite.water_pack:sector_water_share": prove_sector_share,
}
>>>

<<<FILE test_scenario.py
"""Сценарные вызовы для проверки требований (без assert — только вызовы)."""

from types import SimpleNamespace

import numpy as np

from geosite import validate as V
from geosite.water_pack import to_objects, water_mask, sector_water_share


def base_pack():
    return {
        "schema": "site_pack/1",
        "query": {"input": "тест", "kind": "point", "resolved_by": "test"},
        "site": {"lat": 0.0, "lon": 0.0, "elev_m": 30.0, "precision": "point", "utm_epsg": 32630},
        "orientation": {"facing_true_deg": 180.0, "facing_mountain": "午", "sitting_mountain": "子",
                        "source": "model", "confidence": "low", "near_boundary": False},
        "chart_year": {"value": 2026, "source": "current_year"},
        "sectors": [{"mountain": "子", "from_deg": 352.5, "to_deg": 7.5,
                     "rings": [{"r_km": [2.0, 8.0], "max_rel_elev_m": 10.0, "mean_rel_elev_m": 2.0,
                                "horizon_deg": 0.5, "hill_share": 0.2, "water_share": None, "peaks": []}]}],
        "four_spirits": {"tortoise": {"rel_elev_m": 5.0, "dist_km": 2.0, "continuity": 0.5},
                         "bird": {"rel_elev_m": 0.0, "dist_km": 1.0, "continuity": 0.2},
                         "dragon": {"rel_elev_m": 3.0, "dist_km": 1.5, "continuity": 0.4},
                         "tiger": {"rel_elev_m": 2.0, "dist_km": 1.2, "continuity": 0.3},
                         "dragon_vs_tiger": 1.0},
        "water": [{"id": "osm-A-river", "name": "A", "kind": "river", "nearest_m": 500.0,
                   "in_mountain": "坤", "out_mountain": "辰", "bend": "outer",
                   "crossings_2km": 2, "crossing_angle_deg": 90.0,
                   "loop": None, "confluences": [], "flow_chosen": "downstream_toward_end",
                   "flow_rule": 1, "flow_confidence": "high", "water_mouth": None}],
        "quality": {"dem": "test", "warnings": [], "notes": []},
        "algo": {"water": "3.1.0", "terrain": "2.0.0"},
        "attribution": [],
    }


def _water(pack, **over):
    w = dict(pack["water"][0])
    w.update(over)
    pack["water"] = [w]
    return pack


def test_clean_pack():
    V.validate(base_pack())


def test_each_code_fires():
    mutations = {
        "I-01": lambda p: p["sectors"][0].update(mountain="XX"),
        "I-02": lambda p: _water(p, nearest_m=-5.0),
        "I-03": lambda p: p["sectors"][0]["rings"][0].update(hill_share=1.4),
        "I-04": lambda p: _water(p, water_mouth={"mountain": "乙", "closure_index": 0.4,
                                                 "width_capped": True, "capped_sides": 2,
                                                 "width_m": 4000.0}),
        "I-05": lambda p: _water(p, loop={"gap_m": 1000.0, "along_m": 1500.0, "ratio": 1.5}),
        "I-06": lambda p: _water(p, confluences=[
            {"with": "osm-B-river", "dist_m": 500.0, "mountain": "卯"},
            {"with": "osm-B-river", "dist_m": 510.0, "mountain": "卯"}]),
        "I-07": lambda p: _water(p, out_mountain="坤"),
        "I-08": lambda p: _water(p, flow_rule=None),
        "I-09": lambda p: p["site"].update(elev_m=12000.0),
        "I-10": lambda p: _water(p, flow_confidence="low"),
        "I-11": lambda p: p.update(algo={}),
        "I-12": lambda p: _water(p, water_mouth={"mountain": "乙", "closure_index": 0.0,
                                                 "width_capped": True, "capped_sides": 1,
                                                 "width_m": 4850.0}),
    }
    for code, mut in mutations.items():
        pack = base_pack()
        mut(pack)
        V.validate(pack)


def test_i04_gap_capped_sides_without_flag():
    """REQ-0001#C1: capped_sides=2, closure задан, флага width_capped нет."""
    pack = _water(base_pack(), water_mouth={"mountain": "乙", "closure_index": 0.4,
                                            "capped_sides": 2, "width_m": 3000.0,
                                            "left_hill_m": 5.0, "right_hill_m": 2.0})
    V.validate(pack)


def test_i05_loop_ratio_ok_but_site_outside():
    """REQ-0002#C1: ratio >= 3, но участок вне контура — по README это не петля."""
    pack = _water(base_pack(), loop={"gap_m": 300.0, "along_m": 2000.0,
                                     "ratio": 6.7, "site_inside": False})
    V.validate(pack)


def test_closure_index_equal_one():
    """REQ-0003#C1: closure_index = 1.0 вне допустимого диапазона [0,1)."""
    pack = _water(base_pack(), water_mouth={"mountain": "乙", "closure_index": 1.0,
                                            "width_m": 3000.0})
    V.validate(pack)


def _metrics(kind, with_mouth):
    return SimpleNamespace(
        id=f"osm-{kind}", name=kind.title(), kind=kind, order=None,
        in_mountain="坤", out_mountain="辰", nearest_m=500.0, bend="outer",
        straight_at_site=False, tidal=True, confluences=[],
        water_mouth=with_mouth, outflow_visible=True, curvature_radius_m=None,
        loop=None, between_branches=None, flow_ways_share=None,
        crossings_2km=2, crossing_angle_deg=90.0,
        flow_dem_dir=None, flow_osm_dir=None, flow_agree=None,
        source="osm",
        flow_chosen="downstream_toward_end", flow_rule=2, flow_confidence="medium",
    )


def test_to_objects_rich():
    """REQ-0004/0005/0006: перенос полей решения течения, врат и kind."""
    mouth = {"mountain": "乙", "closure_index": 0.4, "width_m": 3000.0,
             "left_hill_m": 5.0, "right_hill_m": 2.0,
             "width_capped": True, "capped_sides": 2,
             "closure_reason": "flat_valley", "closure_confidence": "low"}
    metrics = [_metrics("river", mouth),
               _metrics("culvert", None),
               _metrics("swamp", None)]
    to_objects(metrics)


def test_to_objects_documented_kinds():
    metrics = [_metrics(k, None) for k in ("river", "stream", "canal", "lake", "sea", "dock")]
    to_objects(metrics)


def _grid_and_features():
    from affine import Affine
    from geosite.water import to_utm

    coords = [[-0.0984, 51.5138], [-0.0974, 51.5138]]
    pts = to_utm(coords, 32630)
    transform = Affine(90.0, 0.0, pts[0][0] - 900.0, 0.0, -90.0, pts[0][1] + 900.0)
    grid = SimpleNamespace(data=np.zeros((20, 20), dtype="uint8"), transform=transform)
    return grid, coords


def test_water_mask_polygon_and_line():
    """REQ-0007#C2: полигон водоёма и линия водотока дают отмеченные пиксели."""
    grid, _ = _grid_and_features()
    # длинная линия водотока (~1.4 км) через растр
    line = [[-0.0984, 51.5138], [-0.0804, 51.5138]]
    # замкнутый полигон водоёма ~600 м
    poly = [[-0.0984, 51.5138], [-0.0934, 51.5138], [-0.0934, 51.5168],
            [-0.0984, 51.5168], [-0.0984, 51.5138]]
    feats = [SimpleNamespace(coords=line), SimpleNamespace(coords=poly)]
    water_mask(feats, epsg=32630, site_xy=np.array([0.0, 0.0]), grid=grid)


def test_water_mask_empty():
    """REQ-0007#C1: без объектов растр пуст."""
    grid, _ = _grid_and_features()
    water_mask([], epsg=32630, site_xy=np.array([0.0, 0.0]), grid=grid)


def _frame(n=40, res=90.0):
    yy, xx = np.mgrid[0:n, 0:n]
    dx = (xx - n / 2) * res
    dy = (n / 2 - yy) * res
    dist = np.hypot(dx, dy)
    bearing = (np.degrees(np.arctan2(dx, dy))) % 360.0
    valid = (dist >= 400.0) & (dist < 1600.0)
    return SimpleNamespace(dist=dist, bearing=bearing, valid=valid), dx, dy


def test_sector_share_blob_east():
    """REQ-0008: вода на востоке (гора 卯) и её отсутствие в остальных секторах."""
    frame, dx, dy = _frame()
    mask = np.zeros(dx.shape, dtype=bool)
    mask[(dx > 300) & (dx < 800) & (np.abs(dy) < 150)] = True
    sector_water_share(mask, frame, ring_km=(0.4, 1.6))


def test_sector_share_blob_north_wrap():
    """REQ-0008: вода около севера — сектор 子 через границу 352.5…7.5."""
    frame, dx, dy = _frame()
    mask = np.zeros(dx.shape, dtype=bool)
    mask[(dy > 300) & (dy < 800) & (np.abs(dx) < 150)] = True
    sector_water_share(mask, frame, ring_km=(0.4, 1.6))


def test_sector_share_no_water():
    frame, _, _ = _frame()
    mask = np.zeros((40, 40), dtype=bool)
    sector_water_share(mask, frame, ring_km=(0.4, 1.6))
>>>

<<<FILE bugs.json
{
  "REQ-0001#C1": "validate.py, инвариант I-04: условие нарушения требует mouth.get(\"width_capped\") is True, а docs/calc/water_mouth.md п.6 привязывает обнуление closure_index к capped_sides == 2 независимо от флага. Пакет с water_mouth {closure_index: 0.4, capped_sides: 2} и без width_capped проходит проверку без I-04 — замер, упёршийся в предел обеими сторонами, остаётся с выдуманным индексом.",
  "REQ-0002#C1": "validate.py, инвариант I-05: проверяется только ratio >= 3. README определяет петлю конъюнкцией «ratio ≥ 3 И site_inside», поэтому loop с ratio 6.7 и site_inside=false (это изгиб, а не петля) не помечается — пакет утверждает петлю там, где её по определению нет.",
  "REQ-0003#C1": "validate.py: диапазон closure_index проверяется как 0.0 <= closure <= 1.0, а docs/calc/water_mouth.md п.5 задаёт полуинтервал [0, 1) — значение 1.0 по формуле enclosure/(1+enclosure) недостижимо и должно считаться нарушением, но проходит.",
  "REQ-0004#C1": "water_pack.to_objects: из WaterMetrics в WaterObject не переносятся flow_chosen, flow_rule и flow_confidence — функция читает flow_dem_dir/flow_osm_dir/flow_agree, но решение о направлении и его обоснование (обещанные README в пакете и нужные инварианту I-08) теряется при сборке объекта.",
  "REQ-0005#C1": "water_pack.to_objects: WaterMouth конструируется только из mountain, closure_index, width_m, left_hill_m, right_hill_m — поля width_capped, capped_sides, closure_reason и closure_confidence из замера отбрасываются. В пакет не попадают ни флаг упора в предел, ни причина flat_valley, из-за чего и проверки I-04/I-12 на реальном пакете не могут сработать.",
  "REQ-0006#C1": "water_pack.to_objects: неизвестный kind молча подменяется на \"lake\" (ветка else). Модуль заявлен как «только измеряет», а здесь факт о виде воды переписывается без предупреждения — скрытая/неопознанная вода втихую становится озером."
}
>>>
