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
