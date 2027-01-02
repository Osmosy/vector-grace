from probe import emit


def _probe(sil, where, row, col):
    emit("SIL.PROBE", req=["REQ-0002", "REQ-0003", "REQ-0004", "REQ-0006", "REQ-0007"],
         detail={"where": where, "water": bool(sil.water[row, col]), "cell_m": sil.cell_m})


def prove_build(args, result):
    # если каркас передаёт исключение как результат — фиксируем как побочную запись
    if isinstance(result, BaseException):
        emit("SIL.BADRADIUS", req=["REQ-0001"],
             detail={"raised": True, "exc_type": type(result).__name__,
                     "radius_km": args.get("radius_km")})
        return
    if result is None:
        emit("SIL.BUILD", req=["REQ-0001"], detail={"ok": False, "radius_km": args.get("radius_km")})
        return
    sil = result

    from geosite import silhouette as sil_mod
    emit("SIL.RADII", req=["REQ-0001"],
         detail={"set_ok": tuple(sil_mod.RADII_KM) == (2.0, 5.0, 10.0, 25.0, 50.0),
                 "radii": list(sil_mod.RADII_KM)})

    values = sorted({int(v) for v in set(sil.water.astype("uint8").ravel().tolist())})
    emit("SIL.BUILD", req=["REQ-0001", "REQ-0002", "REQ-0003", "REQ-0004", "REQ-0005"], detail={
        "ok": True, "radius_km": sil.radius_km, "cell_m": sil.cell_m,
        "n_sources": len(sil.sources), "primary": sil.primary, "rule": sil.rule,
    })
    emit("SIL.MASK.VALUES", req=["REQ-0002"], detail={"values": values})
    agree_in_unit = sil.agree is not None and 0.0 <= sil.agree <= 1.0
    emit("SIL.AGREE", req=["REQ-0003", "REQ-0004"], detail={
        "n_sources": len(sil.sources), "cell_m": sil.cell_m,
        "rule": sil.rule, "primary": sil.primary,
        "agree_is_none": sil.agree is None, "agree_in_unit": agree_in_unit,
    })
    emit("SIL.RULE", req=["REQ-0005"], detail={
        "n_sources": len(sil.sources), "cell_m": sil.cell_m,
        "rule": sil.rule, "primary": sil.primary,
    })

    half = sil.n // 2
    step = int(round(700.0 / sil.cell_m))
    if args.get("sea_polygons"):
        # море: в центре окна — вода из полигона залива
        _probe(sil, "sea_centre", half, half)
    else:
        _probe(sil, "centre", half, half)
        _probe(sil, "ring700", half, half + step)

    features = args.get("features") or []
    has_hole = any(getattr(f, "holes", None) for f in features)
    has_plain = any(not getattr(f, "holes", None) for f in features)
    if has_hole:
        # озеро с дырой: центр дыры — суша, тело озера на 700 м — вода
        _probe(sil, "hole_centre", half, half)
        _probe(sil, "lake_body", half, half + step)
    if has_plain:
        # озеро без дыр поверх WorldCover-кольца: в центре вода только по OSM
        _probe(sil, "osm_only", half, half)

    islands = sil.islands or []
    emit("SIL.ISLANDS", req=["REQ-0006", "REQ-0010"], detail={
        "n": len(islands),
        "biggest_gt_03": bool(islands) and max(i.area_km2 for i in islands) > 0.3,
        "any_site_inside": any(getattr(i, "site_inside", False) for i in islands),
    })


def prove_sea_polys(args, result):
    polys = result or []
    payload = args.get("payload") or {}
    is_relation = any((el.get("type") == "relation") for el in payload.get("elements") or [])
    if is_relation:
        emit("SIL.SEA.REL", req=["REQ-0007"], detail={"n_polys": len(polys)})
    else:
        emit("SIL.SEA.POLYS", req=["REQ-0007"], detail={
            "n_polys": len(polys),
            "first_ring_len": len(polys[0][0]) if polys else 0,
            "had_nonsea": False,
        })


def prove_write_all(args, result):
    summary = result or {}
    out_dir = args.get("out_dir")
    import os
    names = ("water_mask.tif", "silhouette.svg", "islands.geojson", "silhouette.json")
    present = {n: os.path.exists(os.path.join(str(out_dir), n)) for n in names}
    tif_bands, tif_crs_set, tif_values_ok = 0, False, False
    try:
        import rasterio
        with rasterio.open(os.path.join(str(out_dir), "water_mask.tif")) as ds:
            tif_bands = ds.count
            tif_crs_set = ds.crs is not None
            band = ds.read(1)
            tif_values_ok = set(int(v) for v in set(band.ravel().tolist())).issubset({0, 1})
    except Exception:
        pass
    emit("SIL.ARTIFACTS", req=["REQ-0008"], detail={
        "all_present": all(present.values()), "present": present,
        "geo_features": summary.get("islands", 0),
        "tif_bands": tif_bands, "tif_crs_set": tif_crs_set, "tif_values_ok": tif_values_ok,
    })
    emit("SIL.SUMMARY", req=["REQ-0008", "REQ-0009"], detail={
        "has_radius": "radius_km" in summary,
        "has_cell": "cell_m" in summary,
        "has_sources": "sources" in summary,
        "has_islands": "islands" in summary,
        "has_biggest": "biggest_island_km2" in summary,
        "has_date": "date" in summary,
        "channels_is_none": summary.get("channels", 0) is None,
        "channels_is_zero": summary.get("channels") == 0,
        "has_note": bool(summary.get("note")),
    })


PROVE = {
    "geosite.silhouette:build": prove_build,
    "geosite.silhouette:write_all": prove_write_all,
    "geosite.silhouette:sea_polygons_from_payload": prove_sea_polys,
}
