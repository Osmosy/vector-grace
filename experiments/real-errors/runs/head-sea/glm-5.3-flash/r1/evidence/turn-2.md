<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 30719, "completion_tokens": 7199, "total_tokens": 37918, "prompt_tokens_details": {"cached_tokens": 23520}, "completion_tokens_details": {"reasoning_tokens": 469}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.00538495, "allowance": 0.00538495, "tokens": {"input": 7199, "output": 7199, "reasoning": 469, "cache_read": 23520, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Есть любой признак OSM (берег в кольце, берег в 15 км, полигон моря, приливная вода у берега) — sea.present обязан быть true, каким бы ни был снимок.",
    "source": "docs/calc/sea.md, правило согласия 1; докстринг sea.detect",
    "claims": [
      {"id": "C1", "text": "Хотя бы один вызов с OSM-признаками даёт present=true", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.osm_evidence": true, "detail.present": true}, "min": 1}
      ]},
      {"id": "C2", "text": "Ни один вызов с OSM-признаками не даёт present != true (в том числе null)", "expect": [
        {"none": {"event": "SEA.DETECT", "detail.osm_evidence": true, "detail.present": {"ne": true}}}
      ]}
    ]
  },
  "REQ-0002": {
    "text": "При OSM-признаках уверенность high, только если ближайший признак не дальше 2000 м; иначе medium. low при OSM-признаках быть не должно (кроме случая неполных входов — REQ-0013).",
    "source": "docs/calc/sea.md, правило согласия 1 («high, если ближайший признак в пределах 2 км, иначе medium»)",
    "claims": [
      {"id": "C1", "text": "Ближайший признак ≤ 2000 м и не только широкий берег → confidence=high", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.osm_evidence": true, "detail.only_wide": false, "detail.nearest_le_2000": true, "detail.confidence": "high"}, "min": 1}
      ]},
      {"id": "C2", "text": "Ближайший признак дальше 2000 м → confidence=medium", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.osm_evidence": true, "detail.only_wide": false, "detail.nearest_le_2000": false, "detail.confidence": "medium"}, "min": 1}
      ]},
      {"id": "C3", "text": "Полные входы с OSM-признаками никогда не дают confidence=low", "expect": [
        {"none": {"event": "SEA.DETECT", "detail.osm_evidence": true, "detail.partial": false, "detail.confidence": "low"}}
      ]}
    ]
  },
  "REQ-0003": {
    "text": "Единственный признак — широкий берег (coastline_wide, берег дальше 8 км, но в 15 км): present=true, confidence=medium.",
    "source": "docs/calc/sea.md, правило согласия 2",
    "claims": [
      {"id": "C1", "text": "Только coastline_wide → present=true, confidence=medium", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.only_wide": true, "detail.present": true, "detail.confidence": "medium"}, "min": 1}
      ]}
    ]
  },
  "REQ-0004": {
    "text": "OSM молчит, а снимок показывает ≥30% воды, которую OSM-вода не объясняет: present=null, confidence=low, предупреждение sea_conflict. Тихо писать false запрещено.",
    "source": "docs/calc/sea.md, правило согласия 3; sea.conflict_warning",
    "claims": [
      {"id": "C1", "text": "Необъяснённый снимок ≥30% без OSM-признаков → present=null, confidence=low", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.osm_evidence": false, "detail.sat_ge_min": true, "detail.explained": false, "detail.present": null, "detail.confidence": "low"}, "min": 1}
      ]},
      {"id": "C2", "text": "В этой ситуации false не пишется никогда", "expect": [
        {"none": {"event": "SEA.DETECT", "detail.osm_evidence": false, "detail.sat_ge_min": true, "detail.explained": false, "detail.present": false}}
      ]},
      {"id": "C3", "text": "conflict_warning для present=null со снимком даёт строку, начинающуюся с sea_conflict", "expect": [
        {"match": {"event": "SEA.WARN", "detail.present_none": true, "detail.has_satellite": true, "detail.warned": true, "detail.prefix_ok": true}, "min": 1}
      ]},
      {"id": "C4", "text": "conflict_warning молчит, когда present не null", "expect": [
        {"none": {"event": "SEA.WARN", "detail.present_none": false, "detail.warned": true}}
      ]}
    ]
  },
  "REQ-0005": {
    "text": "Ничего нет и снимок ниже порога → present=false, confidence=medium. Совсем без данных (ни OSM, ни снимка) → present=null, confidence=low: «не смотрели» не равно «моря нет».",
    "source": "docs/calc/sea.md, правило согласия 4; ветка арктической точки в sea.detect",
    "claims": [
      {"id": "C1", "text": "Есть входы, признаков нет, снимок < 30% → present=false, confidence=medium", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.osm_evidence": false, "detail.no_data": false, "detail.sat_ge_min": false, "detail.present": false, "detail.confidence": "medium"}, "min": 1}
      ]},
      {"id": "C2", "text": "Ни OSM, ни снимка, ни воды → present=null, confidence=low", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.no_data": true, "detail.present": null, "detail.confidence": "low"}, "min": 1}
      ]},
      {"id": "C3", "text": "При наличии входов и отсутствии признаков present=false никогда не бывает с другим confidence", "expect": [
        {"none": {"event": "SEA.DETECT", "detail.osm_evidence": false, "detail.no_data": false, "detail.present": false, "detail.confidence": {"ne": "medium"}}}
      ]}
    ]
  },
  "REQ-0006": {
    "text": "Снимок видит ≥30% воды, но OSM-вода объясняет почти всю её (osm_water_share ≥ 0.7·снимок) — это внутренние воды: present=false, confidence=medium, в note объяснено.",
    "source": "docs/calc/sea.md (Ханчжоу, Чунцин); INLAND_EXPLAINS_RATIO в sea.py",
    "claims": [
      {"id": "C1", "text": "Объяснённый снимок → present=false, confidence=medium", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.explained": true, "detail.present": false, "detail.confidence": "medium"}, "min": 1}
      ]},
      {"id": "C2", "text": "В note объяснено внутренними водами", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.explained": true, "detail.note_inland": true}, "min": 1}
      ]}
    ]
  },
  "REQ-0007": {
    "text": "Устаревшее поле deprecated_sea_in_ring — производное: true тогда и только тогда, когда present=true и ближайший признак ≤ 2000 м.",
    "source": "docs/calc/sea.md («старое поле sea_in_ring осталось производным»)",
    "claims": [
      {"id": "C1", "text": "Производность соблюдена во всех вызовах", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.deprecated_ok": true}, "min": 1},
        {"none": {"event": "SEA.DETECT", "detail.deprecated_ok": false}}
      ]}
    ]
  },
  "REQ-0008": {
    "text": "Приливная вода морем считается только при береговой линии в 15 км; приливная река в глубине материка морю признак не даёт.",
    "source": "docs/calc/sea.md, признак tidal; комментарий E-045 в sea.py",
    "claims": [
      {"id": "C1", "text": "Приливный признак в evidence встречается только вместе с берегом в 15 км", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.tidal_in_evidence": true, "detail.coast_near": true}, "min": 1},
        {"none": {"event": "SEA.DETECT", "detail.tidal_in_evidence": true, "detail.coast_near": false}}
      ]}
    ]
  },
  "REQ-0009": {
    "text": "Гавань, залив и лагуна без подтверждения вторым признаком (берег в 15 км, прилив, снимок ≥30%) признаком моря не служат и в evidence не попадают; самостоятельно признак дают только place=sea|ocean и пролив.",
    "source": "docs/calc/sea.md и комментарии в sea.detect (Амстердам, IJburgbaai, Ханчжоу)",
    "claims": [
      {"id": "C1", "text": "Есть случай, когда гавань/залив/лагуна без подтверждения был во входе и не попал в evidence", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.unconfirmed_dropped": true}, "min": 1}
      ]},
      {"id": "C2", "text": "Без подтверждения гавань/залив/лагуна никогда не остаются в evidence", "expect": [
        {"none": {"event": "SEA.DETECT", "detail.unconfirmed_kept": true}}
      ]}
    ]
  },
  "REQ-0010": {
    "text": "Вид моря берётся из видов полигонов по старшинству, где залив старше гавани (Port Jackson — залив, хотя внутри есть Sydney Harbour); без полигонов при OSM-признаках вид — ocean; без полигонов и без polygon_available вид не выдумывается (null).",
    "source": "docs/calc/sea.md (Port Jackson); тест test_bay_wins_over_harbour; ветка polygons_available в sea.detect",
    "claims": [
      {"id": "C1", "text": "Выбранный вид совпадает со старшинством видов полигонов во всех вызовах", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.kind_ok": true}, "min": 1},
        {"none": {"event": "SEA.DETECT", "detail.kind_ok": false}}
      ]},
      {"id": "C2", "text": "Залив и гавань вместе → вид bay, не harbour", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.bay_and_harbour": true, "detail.kind": "bay"}, "min": 1}
      ]},
      {"id": "C3", "text": "polygons_available=false и полигонов нет → kind=null", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.polygons_available": false, "detail.has_polygons": false, "detail.kind": null}, "min": 1}
      ]}
    ]
  },
  "REQ-0011": {
    "text": "Каждый признак в evidence несёт числа и источник: полигон — sea_kind, расстояние, площадь и строку источника с OSM; снимок — долю и порог.",
    "source": "docs/calc/sea.md («каждый признак пишется в sea.evidence[] с числами и источником»), пример поля в пакете",
    "claims": [
      {"id": "C1", "text": "Полигонные записи evidence заполнены по форме", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.poly_fields_ok": true}, "min": 1},
        {"none": {"event": "SEA.DETECT", "detail.poly_fields_ok": false}}
      ]},
      {"id": "C2", "text": "Снимочная запись несёт долю и порог", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.sat_in_evidence": true, "detail.sat_fields_ok": true}, "min": 1},
        {"none": {"event": "SEA.DETECT", "detail.sat_in_evidence": true, "detail.sat_fields_ok": false}}
      ]}
    ]
  },
  "REQ-0012": {
    "text": "Сектора моря — отсортированный набор гор (nearest_mountain) площадей моря из измеренной воды.",
    "source": "код sea.detect (sectors); смысл поля sea.sectors в пакете",
    "claims": [
      {"id": "C1", "text": "sectors совпадают с независимым пересчётом", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.sectors_ok": true}, "min": 1},
        {"none": {"event": "SEA.DETECT", "detail.sectors_ok": false}}
      ]}
    ]
  },
  "REQ-0013": {
    "text": "Неполный набор входов (evidence_available=false) — не полное измерение: если море подтверждено тем, что есть, уверенность падает до low с пометкой о неполноте; иначе present=null и confidence=low.",
    "source": "W2/E-045 в коде и докстринге sea.detect",
    "claims": [
      {"id": "C1", "text": "При неполных входах confidence всегда low", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.partial": true, "detail.confidence": "low"}, "min": 1},
        {"none": {"event": "SEA.DETECT", "detail.partial": true, "detail.confidence": {"ne": "low"}}}
      ]},
      {"id": "C2", "text": "Подтверждённое море при неполных входах помечено неполнотой", "expect": [
        {"match": {"event": "SEA.DETECT", "detail.partial": true, "detail.present": true, "detail.note_gaps": true}, "min": 1}
      ]}
    ]
  }
}
>>>

<<<FILE provers.py
"""Профверы для geosite.sea: детект моря и предупреждение конфликта.

Каждый вызов sea.detect и sea.conflict_warning во время тестов даёт запись
в лог с независимым пересчётом инвариантов из документации (docs/calc/sea.md).
"""

from probe import emit

OSM_KINDS = {"coastline", "coastline_wide", "polygon", "tidal"}
KIND_PRIORITY = ["bay", "harbour", "lagoon", "estuary", "ocean"]
DROP_KINDS = {"harbour", "bay", "lagoon"}


def _num(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def _input_poly_kinds(args):
    """Виды полигонов моря на входе: из water с kind=sea и из sea_polygons — своим путём.

    Для kind, который код вывел бы из тегов, повторяем его правила: гавань, залив, лагуна
    — те самые виды, что код сбрасывает без подтверждения.
    """
    kinds = set()
    for item in args.get("water") or []:
        if item.get("kind") != "sea":
            continue
        tags = item.get("tags") or {}
        names = " ".join(str(tags.get(k) or "") for k in ("water", "natural", "place", "seamark:type"))
        name = str(item.get("name") or "").lower()
        if "harbour" in names or "harbor" in names or "harbour" in name or "harbor" in name:
            kinds.add("harbour")
        elif "lagoon" in names or "lagoon" in name:
            kinds.add("lagoon")
        elif "bay" in names or "bay" in name or "gulf" in name:
            kinds.add("bay")
        else:
            kinds.add("ocean")
    for item in args.get("sea_polygons") or []:
        kinds.add(item.get("kind") or "ocean")
    return kinds


def prove_detect(args, result):
    water = args.get("water") or []
    coast_m = args.get("coast_m")
    coast_wide_m = args.get("coast_wide_m")
    wc = _num(args.get("wc_share"))
    gsw = _num(args.get("gsw_share"))
    osm_water_share = _num(args.get("osm_water_share"))
    evidence_available = args.get("evidence_available", True)
    polygons_available = args.get("polygons_available", True)

    sat = max([v for v in (wc, gsw) if v is not None], default=None)
    evidence = result.get("evidence") or []
    kinds = [e.get("kind") for e in evidence]
    osm = [k for k in kinds if k in OSM_KINDS]
    present = result.get("present")
    confidence = result.get("confidence")
    kind = result.get("kind")
    nearest = result.get("nearest_m")
    note = result.get("note") or ""

    coast_near = ((coast_m is not None and coast_m <= 15000.0)
                  or (coast_wide_m is not None and coast_wide_m <= 15000.0))
    sat_ge_min = sat is not None and sat >= 0.30
    corroborated = coast_near or ("tidal" in kinds) or sat_ge_min
    unconfirmed = not corroborated

    polys_ev = [e for e in evidence if e.get("kind") == "polygon"]
    ev_poly_kinds = [e.get("sea_kind") for e in polys_ev]

    # REQ-0009: без подтверждения гавань/залив/лагуна не признак.
    # unconfirmed_dropped — такой вид был во входе и в evidence не попал (хороший случай);
    # unconfirmed_kept — такой вид остался в evidence без подтверждения (нарушение).
    input_kinds = _input_poly_kinds(args)
    unconfirmed_dropped = unconfirmed and bool(input_kinds & DROP_KINDS) and not (
        set(ev_poly_kinds) & DROP_KINDS)
    unconfirmed_kept = unconfirmed and bool(set(ev_poly_kinds) & DROP_KINDS)

    poly_fields_ok = all(
        "sea_kind" in e and "source" in e and "OSM" in str(e.get("source"))
        for e in polys_ev)
    sat_in_evidence = "satellite" in kinds
    sat_ev = next((e for e in evidence if e.get("kind") == "satellite"), None)
    sat_fields_ok = bool(sat_ev) and isinstance(sat_ev.get("share"), (int, float)) \
        and sat_ev.get("threshold") == 0.30

    expected_deprecated = bool(present is True and nearest is not None and nearest <= 2000.0)

    # вид: по видам полигонов из evidence, старшинство bay > harbour > lagoon > estuary > ocean
    if ev_poly_kinds:
        expected_kind = next((k for k in KIND_PRIORITY if k in ev_poly_kinds), "ocean")
    elif osm:
        expected_kind = "ocean"
    else:
        expected_kind = None
    if not polygons_available and not polys_ev:
        expected_kind = None
    kind_ok = kind == expected_kind

    bay_and_harbour = {"bay", "harbour"} <= set(ev_poly_kinds)

    expected_sectors = sorted({
        item.get("nearest_mountain") for item in water
        if item.get("kind") == "sea" and item.get("nearest_mountain")
    })
    sectors_ok = sorted(result.get("sectors") or []) == expected_sectors

    explained = (present is False and not osm and sat_ge_min
                 and osm_water_share is not None
                 and osm_water_share >= sat * 0.7)
    no_data = (sat is None) and not water and not osm

    emit("SEA.DETECT", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005",
                            "REQ-0006", "REQ-0007", "REQ-0008", "REQ-0009", "REQ-0010",
                            "REQ-0011", "REQ-0012", "REQ-0013"],
         detail={
             "present": present,
             "confidence": confidence,
             "kind": kind,
             "nearest_m": nearest,
             "osm_evidence": bool(osm),
             "only_wide": bool(osm) and set(osm) == {"coastline_wide"},
             "nearest_le_2000": nearest is not None and nearest <= 2000.0,
             "sat_ge_min": sat_ge_min,
             "sat_lt_min": not sat_ge_min,
             "coast_near": coast_near,
             "tidal_in_evidence": "tidal" in kinds,
             "explained": explained,
             "note_inland": "внутренние воды" in note,
             "no_data": no_data,
             "deprecated": result.get("deprecated_sea_in_ring"),
             "deprecated_ok": result.get("deprecated_sea_in_ring") == expected_deprecated,
             "partial": not evidence_available,
             "note_gaps": "не полностью" in note,
             "unconfirmed_dropped": unconfirmed_dropped,
             "unconfirmed_kept": unconfirmed_kept,
             "polygons_available": polygons_available,
             "has_polygons": bool(polys_ev),
             "poly_fields_ok": poly_fields_ok,
             "sat_in_evidence": sat_in_evidence,
             "sat_fields_ok": sat_fields_ok,
             "bay_and_harbour": bay_and_harbour,
             "kind_ok": kind_ok,
             "sectors_ok": sectors_ok,
         })


def prove_conflict_warning(args, result):
    sea_obj = args.get("sea") or {}
    sat = next((e for e in sea_obj.get("evidence") or [] if e.get("kind") == "satellite"), None)
    present_none = sea_obj.get("present") is None
    has_satellite = sat is not None
    warned = result is not None
    emit("SEA.WARN", req=["REQ-0004"],
         detail={
             "present_none": present_none,
             "has_satellite": has_satellite,
             "warned": warned,
             "prefix_ok": result is None or str(result).startswith("sea_conflict"),
             "share": (sat or {}).get("share"),
             "threshold": (sat or {}).get("threshold"),
         })


PROVE = {
    "geosite.sea:detect": prove_detect,
    "geosite.sea:conflict_warning": prove_conflict_warning,
}
>>>

<<<FILE test_scenario.py
"""Свои входы для снятия лога: только вызовы geosite.sea, без assert."""

from geosite import sea


def _poly(name, distance, tags=None, mountain="庚"):
    return {"kind": "sea", "name": name, "nearest_m": distance, "area_m2": 1e7,
            "nearest_mountain": mountain, "tags": tags or {"natural": "bay"}}


def test_scn_coastline_in_ring_high():
    got = sea.detect(water=[], coast_m=1500.0)
    sea.conflict_warning(got)


def test_scn_coastline_far_medium():
    got = sea.detect(water=[], coast_m=3500.0)
    sea.conflict_warning(got)


def test_scn_wide_coast_only():
    got = sea.detect(water=[], coast_m=12000.0, coast_wide_m=12000.0)
    sea.conflict_warning(got)


def test_scn_bay_polygon_with_satellite():
    got = sea.detect(water=[_poly("Port Jackson", 666.5, tags={"natural": "bay"})],
                     coast_m=None, wc_share=0.35)
    sea.conflict_warning(got)


def test_scn_bay_wins_over_harbour():
    got = sea.detect(water=[_poly("Sydney Harbour", 700, tags={"water": "harbour"}),
                            _poly("Port Jackson", 700, tags={"natural": "bay"})],
                     coast_m=None, wc_share=0.35)
    sea.conflict_warning(got)


def test_scn_satellite_alone_conflict():
    got = sea.detect(water=[], coast_m=None, gsw_share=0.62)
    sea.conflict_warning(got)


def test_scn_satellite_threshold_below():
    got = sea.detect(water=[], coast_m=None, gsw_share=0.29)
    sea.conflict_warning(got)


def test_scn_satellite_threshold_at():
    got = sea.detect(water=[], coast_m=None, gsw_share=0.30)
    sea.conflict_warning(got)


def test_scn_inland_city_no_sea():
    got = sea.detect(water=[{"kind": "river", "name": "Нил", "nearest_m": 300.0}],
                     coast_m=None, wc_share=0.04, gsw_share=0.03)
    sea.conflict_warning(got)


def test_scn_lake_explains_satellite():
    got = sea.detect(water=[], coast_m=None, wc_share=0.398, osm_water_share=0.398)
    sea.conflict_warning(got)


def test_scn_unexplained_satellite_unknown():
    got = sea.detect(water=[], coast_m=None, wc_share=0.398, osm_water_share=0.01)
    sea.conflict_warning(got)


def test_scn_tidal_with_coast_near():
    tidal = {"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}
    got = sea.detect(water=[tidal], coast_m=9000.0)
    sea.conflict_warning(got)


def test_scn_tidal_without_coast():
    tidal = {"kind": "river", "name": "Темза", "nearest_m": 400.0, "tidal": True}
    got = sea.detect(water=[tidal], coast_m=None)
    sea.conflict_warning(got)


def test_scn_no_data_at_all():
    got = sea.detect(water=[], coast_m=None)
    sea.conflict_warning(got)


def test_scn_harbour_dropped_without_corroboration():
    got = sea.detect(water=[_poly("Western Harbour", 500, tags={"water": "harbour"})],
                     coast_m=None, wc_share=0.10)
    sea.conflict_warning(got)


def test_scn_place_sea_stands_alone():
    got = sea.detect(water=[_poly("Open Ocean", 3000, tags={"place": "sea"})],
                     coast_m=None, wc_share=0.10)
    sea.conflict_warning(got)


def test_scn_partial_evidence_confirmed():
    got = sea.detect(water=[], coast_m=1500.0, evidence_available=False,
                     missing_evidence=["снимок"])
    sea.conflict_warning(got)


def test_scn_partial_evidence_unconfirmed():
    got = sea.detect(water=[], coast_m=None, wc_share=0.10, evidence_available=False,
                     missing_evidence=["запрос признаков моря"])
    sea.conflict_warning(got)


def test_scn_polygons_unavailable_kind_null():
    got = sea.detect(water=[], coast_m=1500.0, polygons_available=False)
    sea.conflict_warning(got)


def test_scn_sectors_from_sea_polygons():
    got = sea.detect(water=[_poly("Bay A", 800, mountain="庚"),
                            _poly("Bay B", 1200, mountain="壬")],
                     coast_m=None, wc_share=0.35)
    sea.conflict_warning(got)


def test_scn_sea_polygons_argument():
    got = sea.detect(water=[], coast_m=None, wc_share=0.35,
                     sea_polygons=[{"kind": "bay", "name": "Outer Bay",
                                    "distance_m": 2500.0}])
    sea.conflict_warning(got)
>>>

<<<FILE bugs.json
{}
>>>

Примечание к исправлению REQ-0009: ошиблась проверка, не код. Условие `none` по `unconfirmed_dropped: false` срабатывало и на вызовы, где подтверждение есть (берег рядом, прилив или снимок ≥30%) и гавань/залив законно остаётся в evidence. Теперь нарушение — отдельное поле `unconfirmed_kept` (вид из {harbour, bay, lagoon} остался в evidence при отсутствии подтверждения), а `unconfirmed_dropped` стал положительным свидетельством сброса. Виды на входе пересчитываются по тегам независимо от кода.
