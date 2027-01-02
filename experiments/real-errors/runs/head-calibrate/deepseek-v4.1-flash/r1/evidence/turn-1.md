<!-- model: deepseek-v4.1-flash finish: stop usage: {"prompt_tokens": 16535, "completion_tokens": 38855, "total_tokens": 55390, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 32707}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02579325, "allowance": 0.01547595, "tokens": {"input": 16535, "output": 38855, "reasoning": 32707, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
<<<FILE claims.json
{
  "REQ-0001": {
    "text": "Расхождение долей воды в клине в пределах 3 п.п. не требует причины; при расхождении больше 3 п.п. причина обязательна.",
    "source": "src/geosite/calibrate.py: reason_for, SECTOR_TOLERANCE; README, раздел «Калибровка» (допуски 1/3 п.п.)",
    "claims": [
      {
        "id": "C1",
        "text": "Если |osm − wc| ≤ 3 п.п., причина расхождения не возвращается.",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.within": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.REASON", "detail.bad_within": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "Если |osm − wc| > 3 п.п., причина расхождения всегда возвращается.",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.outside": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.REASON", "detail.bad_outside_no_reason": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0002": {
    "text": "Наличие моря в кольце объясняет расхождение вне допуска кодом sea_in_ring и имеет приоритет над другими причинами.",
    "source": "src/geosite/calibrate.py: reason_for, REASONS; tests/test_world_smoke.py: test_sea_reason_wins_over_stale_osm",
    "claims": [
      {
        "id": "C1",
        "text": "При sea=true и расхождении вне допуска возвращается sea_in_ring, даже если формально сработали бы другие причины.",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.sea": {"eq": true}, "detail.outside": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.REASON", "detail.bad_sea": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0003": {
    "text": "При почти невидимой в OSM воде (osm < 0.5 %, а по снимку ≥ 1 %) вне допуска причина — axis_line при достаточной длине линейной воды (≥ 0.3 км), иначе stale_osm.",
    "source": "src/geosite/calibrate.py: reason_for, BLIND_OSM, BLIND_WC, AXIS_LINEAR_KM, RULE",
    "claims": [
      {
        "id": "C1",
        "text": "Для слепого OSM причина различает осевую линию и устаревший/неполный OSM по длине линейной воды.",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.blind_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.REASON", "detail.bad_blind": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0004": {
    "text": "Если снимок WorldCover видит больше воды, чем OSM, то в плотной застройке и при разрыве не более 10 п.п. причина — shadow; в остальных случаях — stale_osm.",
    "source": "src/geosite/calibrate.py: reason_for, URBAN_SHADOW_BUILT, URBAN_SHADOW_MAX_GAP",
    "claims": [
      {
        "id": "C1",
        "text": "Тень назначается только при built ≥ 0.6 и разрыве ≤ 0.10; иначе возвращается stale_osm.",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.snapshot_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.REASON", "detail.bad_snapshot": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0005": {
    "text": "Если OSM видит больше воды, чем снимок, то на приливной воде причина — tidal_flat, а без приливности — stale_osm.",
    "source": "src/geosite/calibrate.py: reason_for, REASONS; tests/test_calibrate.py: test_tidal_flat_when_osm_wider",
    "claims": [
      {
        "id": "C1",
        "text": "Для OSM > WorldCover вне допуска tidal=true даёт tidal_flat, tidal=false — stale_osm.",
        "expect": [
          {"match": {"event": "CAL.REASON", "detail.osm_more_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.REASON", "detail.bad_osm_more": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0006": {
    "text": "Коды bridge и dock_lock зарезервированы и не должны выдумываться без соответствующих объектов в выгрузке.",
    "source": "src/geosite/calibrate.py: reason_for, REASONS",
    "claims": [
      {
        "id": "C1",
        "text": "reason_for не возвращает bridge или dock_lock.",
        "expect": [
          {"match": {"event": "CAL.REASON"}, "min": 1},
          {"none": {"event": "CAL.REASON", "detail.reserved": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0007": {
    "text": "Уверенность в выбранной доле воды: low при расхождении клина вне допуска или при заданной причине; medium, если вне допуска только кольцо; high, если всё в допуске.",
    "source": "src/geosite/calibrate.py: confidence_for, RING_TOLERANCE, SECTOR_TOLERANCE",
    "claims": [
      {
        "id": "C1",
        "text": "Вне допуска клина или при явной причине уверенность low.",
        "expect": [
          {"match": {"event": "CAL.CONFIDENCE", "detail.sector_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CONFIDENCE", "detail.bad_sector_low": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "Если клин в допуске, но кольцо вне допуска 1 п.п., уверенность medium.",
        "expect": [
          {"match": {"event": "CAL.CONFIDENCE", "detail.ring_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CONFIDENCE", "detail.bad_ring_medium": {"eq": true}}}
        ]
      },
      {
        "id": "C3",
        "text": "Если и клин, и кольцо в допуске, уверенность high.",
        "expect": [
          {"match": {"event": "CAL.CONFIDENCE", "detail.ok_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CONFIDENCE", "detail.bad_ok_high": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0008": {
    "text": "Море в кольце не понижает уверенность из-за расхождения долей в секторе: при кольце в допуске 1 п.п. уверенность high, при кольце вне допуска — medium, но не low.",
    "source": "src/geosite/calibrate.py: confidence_for, docstring про sea_in_ring; tests/test_world_smoke.py",
    "claims": [
      {
        "id": "C1",
        "text": "Для sea_in_ring при кольце в допуске возвращается high.",
        "expect": [
          {"match": {"event": "CAL.CONFIDENCE", "detail.sea_high_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CONFIDENCE", "detail.bad_sea_high": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "Для sea_in_ring при кольце вне допуска возвращается medium, а не low.",
        "expect": [
          {"match": {"event": "CAL.CONFIDENCE", "detail.sea_medium_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CONFIDENCE", "detail.bad_sea_medium": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0009": {
    "text": "Причина axis_line или stale_osm заменяет долю OSM на WorldCover только если OSM почти не видит воду (< 0.5 % или менее четверти показанного снимком) и снимок показывает не менее 1 %; иначе выбирается OSM.",
    "source": "src/geosite/calibrate.py: choose, RULE, BLIND_OSM, BLIND_WC, BLIND_RATIO",
    "claims": [
      {
        "id": "C1",
        "text": "Для axis_line/stale_osm при слепом OSM и wc ≥ 1 % выбирается wc.",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.axis_replace_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CHOOSE", "detail.bad_axis_replace": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "Для axis_line/stale_osm при не-слепом OSM или wc < 1 % выбирается OSM.",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.axis_keep_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CHOOSE", "detail.bad_axis_keep": {"eq": true}}}
        ]
      },
      {
        "id": "C3",
        "text": "При прочих объяснимых причинах (shadow, tidal_flat и т.п.) выбирается OSM.",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.other_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CHOOSE", "detail.bad_other": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0010": {
    "text": "Если расхождение объясняется морем в кольце, WorldCover не подменяет OSM в доле воды участка.",
    "source": "src/geosite/calibrate.py: choose, docstring про sea_in_ring",
    "claims": [
      {
        "id": "C1",
        "text": "При reason=sea_in_ring выбранное значение равно OSM независимо от доли моря на снимке.",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.sea_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CHOOSE", "detail.bad_sea": {"eq": true}}}
        ]
      }
    ]
  },
  "REQ-0011": {
    "text": "Правило замены по слепому OSM действует и тогда, когда расхождение не потребовало кода причины: если OSM воды почти не видит, а снимок показывает ≥ 1 %, выбирается WorldCover; без слепоты выбирается OSM.",
    "source": "src/geosite/calibrate.py: RULE («WorldCover заменяет её, когда OSM воды почти не видит…»), choose docstring",
    "claims": [
      {
        "id": "C1",
        "text": "При reason=None, слепом OSM и wc ≥ 1 % выбирается wc.",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.none_blind_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CHOOSE", "detail.bad_none_blind": {"eq": true}}}
        ]
      },
      {
        "id": "C2",
        "text": "При reason=None без слепого OSM или при wc < 1 % выбирается OSM.",
        "expect": [
          {"match": {"event": "CAL.CHOOSE", "detail.none_keep_case": {"eq": true}}, "min": 1},
          {"none": {"event": "CAL.CHOOSE", "detail.bad_none_keep": {"eq": true}}}
        ]
      }
    ]
  }
}
>>>
<<<FILE provers.py
from probe import emit

SECTOR_TOL = 0.03
RING_TOL = 0.01
SHADOW_BUILT = 0.60
SHADOW_GAP = 0.10
BLIND_OSM = 0.005
BLIND_WC = 0.01
BLIND_RATIO = 0.25
AXIS_KM = 0.3


def _arg(args, name, pos, default=None, list_fallback=False):
    if isinstance(args, dict):
        if name in args:
            return args[name]
        if pos in args:
            return args[pos]
        if str(pos) in args:
            return args[str(pos)]
        if list_fallback:
            vals = list(args.values())
            if len(vals) > pos:
                return vals[pos]
        return default
    if isinstance(args, (list, tuple)) and len(args) > pos:
        return args[pos]
    return default


def _same(a, b):
    try:
        return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError):
        return False


def prove_reason_for(args, result):
    osm = float(_arg(args, "osm", 0, 0.0, True))
    wc = float(_arg(args, "wc", 1, 0.0, True))
    linear = _arg(args, "linear_km", 2, None, False)
    tidal = bool(_arg(args, "tidal", 3, False, False))
    built = _arg(args, "built_share", 4, None, False)
    sea = bool(_arg(args, "sea", 5, False, False))

    diff = osm - wc
    within = abs(diff) <= SECTOR_TOL
    outside = not within
    linear_km = 0.0 if linear is None else float(linear)
    built_share = 0.0 if built is None else float(built)

    blind_case = outside and (not sea) and osm < BLIND_OSM and wc >= BLIND_WC
    snapshot_case = outside and (not sea) and (not blind_case) and diff < 0
    osm_more_case = outside and (not sea) and (not blind_case) and diff > 0

    expected_blind = "axis_line" if linear_km >= AXIS_KM else "stale_osm"
    expected_snapshot = (
        "shadow"
        if built_share >= SHADOW_BUILT and abs(diff) <= SHADOW_GAP
        else "stale_osm"
    )
    expected_osm_more = "tidal_flat" if tidal else "stale_osm"

    reserved = result in ("bridge", "dock_lock")
    bad_within = within and result is not None
    bad_outside_no_reason = outside and result is None
    bad_sea = outside and sea and result != "sea_in_ring"
    bad_blind = blind_case and result != expected_blind
    bad_snapshot = snapshot_case and result != expected_snapshot
    bad_osm_more = osm_more_case and result != expected_osm_more

    emit(
        "CAL.REASON",
        req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005", "REQ-0006"],
        detail={
            "osm": osm,
            "wc": wc,
            "diff": diff,
            "within": within,
            "outside": outside,
            "sea": sea,
            "tidal": tidal,
            "linear_km": linear_km,
            "built_share": built_share,
            "reason": result,
            "blind_case": blind_case,
            "snapshot_case": snapshot_case,
            "osm_more_case": osm_more_case,
            "bad_within": bad_within,
            "bad_outside_no_reason": bad_outside_no_reason,
            "bad_sea": bad_sea,
            "bad_blind": bad_blind,
            "bad_snapshot": bad_snapshot,
            "bad_osm_more": bad_osm_more,
            "reserved": reserved,
        },
    )


def prove_confidence_for(args, result):
    osm = float(_arg(args, "osm", 0, 0.0, True))
    wc = float(_arg(args, "wc", 1, 0.0, True))
    ring_diff = float(_arg(args, "ring_diff", 2, 0.0, True))
    reason = _arg(args, "reason", 3, None, False)

    diff = abs(osm - wc)
    sea_case = reason == "sea_in_ring"
    sector_case = (not sea_case) and (diff > SECTOR_TOL or reason is not None)
    ring_case = (not sea_case) and (not sector_case) and abs(ring_diff) > RING_TOL
    ok_case = (not sea_case) and (not sector_case) and (not ring_case)

    sea_high_case = sea_case and abs(ring_diff) <= RING_TOL
    sea_medium_case = sea_case and abs(ring_diff) > RING_TOL

    bad_sector_low = sector_case and result != "low"
    bad_ring_medium = ring_case and result != "medium"
    bad_ok_high = ok_case and result != "high"
    bad_sea_high = sea_high_case and result != "high"
    bad_sea_medium = sea_medium_case and result != "medium"

    emit(
        "CAL.CONFIDENCE",
        req=["REQ-0007", "REQ-0008"],
        detail={
            "osm": osm,
            "wc": wc,
            "ring_diff": ring_diff,
            "reason": reason,
            "confidence": result,
            "sea_case": sea_case,
            "sea_high_case": sea_high_case,
            "sea_medium_case": sea_medium_case,
            "sector_case": sector_case,
            "ring_case": ring_case,
            "ok_case": ok_case,
            "bad_sector_low": bad_sector_low,
            "bad_ring_medium": bad_ring_medium,
            "bad_ok_high": bad_ok_high,
            "bad_sea_high": bad_sea_high,
            "bad_sea_medium": bad_sea_medium,
        },
    )


def prove_choose(args, result):
    osm = float(_arg(args, "osm", 0, 0.0, True))
    wc = float(_arg(args, "wc", 1, 0.0, True))
    reason = _arg(args, "reason", 2, None, False)

    blind = osm < BLIND_OSM or osm < BLIND_RATIO * wc
    wc_enough = wc >= BLIND_WC
    rounded_osm = round(osm, 4)
    rounded_wc = round(wc, 4)

    sea_case = reason == "sea_in_ring"
    axis_case = reason in ("axis_line", "stale_osm")
    none_case = reason is None
    other_case = (not sea_case) and (not axis_case) and (not none_case)

    bad_sea = sea_case and not _same(result, rounded_osm)

    replace_expected = blind and wc_enough
    axis_replace_case = axis_case and replace_expected
    axis_keep_case = axis_case and (not replace_expected)
    expected_axis = rounded_wc if replace_expected else rounded_osm
    bad_axis = axis_case and not _same(result, expected_axis)
    bad_axis_replace = axis_replace_case and bad_axis
    bad_axis_keep = axis_keep_case and bad_axis

    expected_other = rounded_osm
    bad_other = other_case and not _same(result, expected_other)

    none_blind_case = none_case and blind and wc_enough
    none_keep_case = none_case and (not (blind and wc_enough))
    bad_none_blind = none_blind_case and not _same(result, rounded_wc)
    bad_none_keep = none_keep_case and not _same(result, rounded_osm)

    emit(
        "CAL.CHOOSE",
        req=["REQ-0009", "REQ-0010", "REQ-0011"],
        detail={
            "osm": osm,
            "wc": wc,
            "reason": reason,
            "selected": result,
            "blind": blind,
            "wc_enough": wc_enough,
            "sea_case": sea_case,
            "axis_replace_case": axis_replace_case,
            "axis_keep_case": axis_keep_case,
            "other_case": other_case,
            "none_blind_case": none_blind_case,
            "none_keep_case": none_keep_case,
            "bad_sea": bad_sea,
            "bad_axis_replace": bad_axis_replace,
            "bad_axis_keep": bad_axis_keep,
            "bad_other": bad_other,
            "bad_none_blind": bad_none_blind,
            "bad_none_keep": bad_none_keep,
        },
    )


PROVE = {
    "geosite.calibrate:reason_for": prove_reason_for,
    "geosite.calibrate:confidence_for": prove_confidence_for,
    "geosite.calibrate:choose": prove_choose,
}
>>>
<<<FILE test_scenario.py
from geosite import calibrate


def test_calibration_claim_scenarios():
    rf = calibrate.reason_for

    # Допуск и расхождения вне допуска.
    rf(0.20, 0.215)
    rf(0.20, 0.231)

    # Море внутри и вне допуска.
    rf(0.30, 0.29, sea=True)
    rf(0.001, 0.417, sea=True)
    rf(0.001, 0.417, sea=False)

    # Слепой OSM: осевая линия, короткая линия, точная граница длины.
    rf(0.0, 0.35, linear_km=1.2)
    rf(0.001, 0.2, linear_km=0.0)
    rf(0.0, 0.35, linear_km=0.3)
    rf(0.0, 0.35, linear_km=0.299)

    # Снимок видит больше: тень, отсутствие тени, слишком большой разрыв.
    rf(0.02, 0.09, built_share=0.8)
    rf(0.02, 0.09, built_share=0.1)
    rf(0.02, 0.09, built_share=0.6)
    rf(0.042, 0.194, built_share=0.8)

    # OSM видит больше: прилив и не прилив.
    rf(0.49, 0.39, tidal=True)
    rf(0.49, 0.39, tidal=False)

    cf = calibrate.confidence_for
    cf(0.20, 0.215, ring_diff=0.002, reason=None)
    cf(0.05, 0.06, ring_diff=0.02, reason=None)
    cf(0.0, 0.35, ring_diff=0.1, reason="axis_line")
    cf(0.001, 0.417, ring_diff=0.01, reason="sea_in_ring")
    cf(0.001, 0.417, ring_diff=0.02, reason="sea_in_ring")

    ch = calibrate.choose
    ch(0.49, 0.39, reason="tidal_flat")
    ch(0.02, 0.09, reason="shadow")
    ch(0.0, 0.35, reason="axis_line")
    ch(0.004, 0.12, reason="stale_osm")
    ch(0.042, 0.194, reason="stale_osm")
    ch(0.1, 0.2, reason="stale_osm")
    ch(0.04, 0.06, reason="stale_osm")
    ch(0.001, 0.417, reason="sea_in_ring")
    ch(0.004, 0.009, reason="stale_osm")
    ch(0.001, 0.02, reason="axis_line")
    ch(0.1, 0.2, reason="axis_line")
    ch(0.004, 0.02, reason="shadow")

    # Слепой OSM при отсутствии причины: должен выбираться снимок.
    ch(0.004, 0.02, reason=None)
    ch(0.007, 0.035, reason=None)
    # Не слепой OSM при отсутствии причины: остаётся OSM.
    ch(0.1, 0.2, reason=None)
>>>
<<<FILE bugs.json
{
  "REQ-0011#C1": "calibrate.choose не заменяет OSM на WorldCover, когда OSM слеп (osm < 0.5 % или osm < 0.25·wc, wc ≥ 1 %), но reason=None. Замена разрешена только для reason из {axis_line, stale_osm}, хотя правило и docstring choose требуют замены при слепом OSM; например choose(0.004, 0.02, reason=None) возвращает 0.004 вместо 0.02."
}
>>>
