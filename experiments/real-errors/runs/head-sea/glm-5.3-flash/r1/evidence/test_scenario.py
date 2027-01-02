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
