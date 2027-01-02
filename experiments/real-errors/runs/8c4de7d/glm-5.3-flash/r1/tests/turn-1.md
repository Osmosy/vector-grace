<!-- model: glm-5.3-flash finish: stop usage: {"prompt_tokens": 29465, "completion_tokens": 33093, "total_tokens": 62558, "prompt_tokens_details": {"cached_tokens": 0}, "completion_tokens_details": {"reasoning_tokens": 4096}, "cost": 0, "opencode": {"billing_source": "go", "list_cost": 0.02096625, "allowance": 0.02096625, "tokens": {"input": 29465, "output": 33093, "reasoning": 4096, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0}}} -->
flow_dem = "downstream_toward_end" if dem_slope < 0. Correct.

But: rule 3 requires dem_snr>=3 AND flow_dem==flow_osm. Rule 5 fallback sets flow_chosen=flow_osm with medium. README says "пять правил" — code has rules 0-5. Whatever.

Bug candidate: rule 1 `tags.get("oneway")` — oneway=yes on a waterway means...? In OSM, oneway for waterways means navigable direction, not flow. Eh.

27. `flow_convention_share` — computes share over ALL features and overwrites metric.flow_agree. README doesn't promise this. Skip.

28. `_one_entry_per_name`: keeps nearest piece, hidden_share = max. README: "в OSM река разрезана... склеиваются по имени, и только потом измеряются — иначе «ближайшая река» оказывается случайным куском". But merge_by_name with max_gap 150 leaves distant pieces separate, then _one_entry_per_name groups by name keeping only nearest piece — so a river with a gap >150m: nearest_m computed only from nearest piece — fine actually. But in/out mountains computed from that piece only, not the whole river. Hmm, README promises склейка then measurement. The two-stage (merge by gap, then regroup by name keeping nearest) means in/out for a river whose nearest piece doesn't cross the 2km circle... acceptable.

Actually bug: `_one_entry_per_name` groups by `hydronym.normalize_name(metric.name) or metric.id` — but merge already grouped; different groups can share display name? merge key uses normalized name; metric.name is display (longest piece's raw name). Two different normalized names could map... e.g. "River Fleet" and "Fleet" normalize differently in merge but... hydronym unknown. Skip.

29. README: "Видимость ухода воды — прямая видимость по рельефу из точки с глазом 2 м". Code `_line_of_sight(grid, zeros, mouth_xy)`: start at site (origin relative coords) but grid.point_value(start[0], start[1]) = point_value(0,0) — BUG! start is relative coords (0,0) but point_value expects absolute coordinates. Everywhere else code does `pts + site_xy`. Here start=np.zeros(2) relative, end = mouth absolute coords popped from dict (_x,_y are absolute). Mixing! z0 = point_value(0,0) — wrong location (or nan). So outflow_visible is computed from wrong start point → likely None (nan) or wrong. That's a real bug: mixing coordinate frames. Test: construct grid, feature crossing 8km circle, check outflow_visible... hard to assert specific value but we can assert consistency: e.g., flat grid where mouth is visible → should be True; code: z0=point_value(0,0) which on a flat grid = same value → visible True anyway. Need terrain blocking. Construct grid with a ridge between site and mouth but not at (0,0) absolute... site_xy offset. Let's design: DemGrid covering region, site at absolute (5000,5000). Mouth at absolute (9000,5000) roughly. Put a wall (high ridge) at absolute x=7000 across y. Line of sight from site to mouth should be False. Code computes z0 at (0,0) — outside grid? If grid spans 0..10000, (0,0) is corner. Hmm make grid big enough that (0,0) inside but low. Then interpolation from wrong z0... The wall at x=7000 would still be sampled along the line from (0,0) to (9000,5000)? That line passes x=7000 at t where... path from (0,0) to (9000,5000): at x=7000, y=3889. If wall spans all y at x=7000, still blocked → False. Not distinguishing.

Better: make the wall only near the true sight line (y≈5000, x 6900-7100), and ensure the wrong path from (0,0) avoids it. Path (0,0)→(9000,5000) passes (7000, 3889). Wall at y in [4800,5200], x in [6900,7100], height +100. True line site(5000,5000)→mouth(9000,5000) passes (7000,5000) → blocked → expected False. Code path passes (7000,3889) → not blocked → True. Also z0 at (0,0): make that area flat 100. And ensure h0/h1: z at site 100, mouth 100, eye 2 vs 0.5. Interp: z > h0 + (h1-h0)t + 1 → 100 > 100+... false elsewhere. Wall 200 → blocked. So expected outflow_visible False; code returns True. 

But to reach _line_of_sight we need measure_feature with grid, feature crossing meso circle at 8km, mouth computed. Mouth needs grid.point_value at exit point (not nan). Also `_water_mouth` runs profiles perpendicular — need those not nan within grid: grid must cover exit ± 3km in perp direction. Exit at (9000,5000), perp = ±y direction (flow along x). Profiles go to y=5000±3000 → y 2000..8000, x=9000. Grid must cover x up to 9000+ and y 2000..8000. Make grid 0..12000 in both, res 50 → 240x240. Values: base 100, wall block. But mouth profile: z - z0 > 20 triggers slope; wall at x=7000 doesn't affect profile at x=9000. But wall must not be within profile columns. Wall x range 6900-7100 only. Fine. Also need flow direction: pts relative to site; feature from x=4000 to 12000 at y=5000 (absolute) → relative -1000..7000. nearest point (0-ish). flow toward end. crossings with 8km circle: enters at x≈-1000? distance from origin: point (-1000,0) → 1000 <8000 inside. Line along y=0 relative, crossing circle at x=±8000 → relative x from -1000 to 7000: crossing at x=+7000? hypot(7000,0)=7000<8000. Hmm line ends at 7000 <8000, never exits circle → no outer crossing → mouth None! Need line extending beyond 8000: absolute x to 14000 → relative to 9000 → crosses at 8000. Exit at (8000,0) rel = absolute (13000,5000). Then grid must cover x to 13000+3000... perp profiles at x=13000, y 2000..8000. Grid 0..17000, res 50 → 340x340 = 115k points, fine.

Wall at x=10900-11100 (between site 5000 and mouth 13000), y 4800-5200, height 100 (z=200). Wrong path (0,0)→(13000,5000): at x=11000, y=4230 — outside wall y-range. Good.

Also mouth perpendicular profiles at exit (13000,5000): perp direction ±y; z0 = 100; profile z stays 100 except... wall not there. capped both sides → flat_valley, closure None. Fine, mouth still returned (not None) → visible computed. Good.

Also need `_crossings_with_circle` for in_radius 2000: line along y=0 crosses at x=±2000 → 2 crossings, fine.

Also flow: dem regression — grid values along river y=5000 absolute, x 4000..14000: all 100 except wall at x 10900-11100 → slope ~0, snr small → rule 5. Fine.

Also `_detect_loop`: straight line → None. site_between_branches fine.

Wait: measure_feature requires len(feature.coords) etc. Build Feature directly with coords in lon/lat! measure_feature takes feature.coords as lon/lat and transforms via to_utm(epsg). Need to convert my absolute UTM plan into lon/lat. Use Transformer inverse: define absolute UTM points, inverse-transform to lon/lat for the Feature coords. site_xy = (5000,5000) absolute UTM. Doable.

Grid: DemGrid with affine. DemGrid(data, Affine(res,0,0,0,-res, n*res), epsg, res) — origin at (0, n*res) top-left, y decreasing. point_value(x,y) presumably maps. In tests they use Affine(res,0,0,0,-res,n*res) with data index [row, col]; row 0 = top y = n*res. And site at (n*res/2, n*res/2) center. I'll follow the same pattern: n=340, res=50 → extent 17000. site_xy absolute = (8500, 8500)? Then recompute geometry: site at center (8500,8500). River along y=8500 from x=3500 to x=17500? Relative: -5000..9000, crosses 8000 at rel 8000 → abs 16500 < 17000 ok. Mouth at abs (16500,8500). Wall between site and mouth: x 11500-11700, y 8300-8700, z=200. Wrong path from (0,0) to (16500,8500): at x=11600, y = 8500*11600/16500 ≈ 5966 — outside wall y range. Good.

But wait: (0,0) must be inside grid for point_value — grid covers 0..17000, (0,0) is corner; point_value(0,0) → row/col computation might give nan at exact edge. Make it not matter: even if nan, z0 nan → return None → outflow_visible None ≠ False → test fails (red) which is the bug anyway. But to be safe make grid from -1000? Affine origin... simpler: keep 0..17000; point_value(0,0) with their DemGrid — unknown implementation; tests call point_value at center. Risky. Alternative: shift so that (0,0) is comfortably inside: site at (8500,8500), grid covering -2000..19000? Affine(res,0, xoff=-2000, 0, -res, yoff=19000). DemGrid signature (data, transform, crs, res) per tests. I'll do affine = Affine(50, 0, -2000, 0, -50, 19000), n = 420 → covers x -2000..19000, y -2000..19000. point_value(0,0) inside. Good.

Mouth profiles: exit (16500,8500), perp ±y → up to y 5500..11500 at x=16500 < 19000. OK.

River z along its path: 100 everywhere except wall. But wall at y 8300-8700, x 11500-11700 intersects river y=8500! River crosses the wall → dem regression sees bump, fine; but also the river itself... doesn't matter for LOS. Actually the LOS line IS along the river. Fine.

Hmm but also `_water_mouth` z0 at exit (16500,8500)=100.

In `_line_of_sight`, end = mouth (_x,_y) absolute = (16500,8500); start=(0,0) — code bug. Expected result False (wall blocks true line). Code will compute path (0,0)→(16500,8500), sampling z: passes (11600,5966) z=100, no block → True. Also z0=point_value(0,0)=100. So code returns True, requirement says False. 

Test: assert metric.outflow_visible is False. Will be red → bug.

Hmm wait — also check `_water_mouth` returns mouth only if grid not None and outer crossings exist. outer crossing: rel line y=0, from -5000 to 9000; crossings of circle 8000: at rel x=±8000 → x=-8000 outside range [-5000,...], x=+8000 inside → 1 crossing. outer=[pt at 8000]. exit_pt = outer[-1] (flow toward end) = (8000,0) rel → abs (16500,8500). Good.

Also `_water_mouth` needs flow_pt = pts[i] where i = nearest seg index clamped — nearest point rel (−5000? no—nearest to origin: rel x ranges -5000..9000 at y=0, nearest is (0,0) rel i.e. abs site on the river). nearest_m = 0. Fine.

Also the Feature coords: inverse transform abs UTM points to lonlat. Use pyproj Transformer epsg 32630 (or 32633?). Use 32630 like tests (but lat 51 → 32630; our UTM coords arbitrary, fine since we control both sides — but to_utm uses EPSG:32630 forward; I inverse with same). Consistent.

30. Another coordinate-frame bug: `_water_mouth` perp profile: `grid.point_value(*(site_xy + exit_pt + perp*sign*d))` — site_xy+exit_pt = abs. OK. And z0 uses x_abs,y_abs = exit_pt + site_xy. Consistent. Good.

31. `measure_feature` tidal: nearest_abs = pts[nearest_seg] + site_xy — pts[nearest_seg] is a vertex, not the projection point; minor.

32. `find_confluences` shared-node check: only endpoints of whole lines. OK.

33. README: "Слияния — пересечения разных водотоков". Code also counts shared endpoints and even self? Different keys only (i<j). Same name merged... two merged lines same name? _one_entry... whatever.

34. README: water mouth "при упоре замера в предел — width_capped и null с причиной flat_valley" — only when BOTH sides capped (capped_sides==2). README says "при упоре замера в предел — width_capped и null с причиной flat_valley". Hmm: water_mouth.md clarifies: capped_sides 2 → null; capped 1 → width_capped true, low. README phrasing ambiguous; md is precise. Skip.

35. Test tidal null (requirement 20). measure_feature with grid=None, tags {}, name "Zz Unknown Brook 12345". tides.status unknown → expect tidal None. Include.

36. Test merge: anonymous pieces not merged (docstring promise): two features name=None, adjacent → len(merged)==2. Code: key "#id" distinct → 2 groups. Passes. But wait: they'd be separate MergedLines each with key f"osm-None-{kind}"... name=None → display = longest.name or name = None; MergedLine key f"osm-{name}-{kind}" = "osm-None-river" for both — duplicate keys! Then in measure_water, confluences dict keyed by same key → collisions; and metrics.id same for both. Then _one_entry_per_name groups by normalize_name(None) or metric.id → metric.id = getattr(feature,"key") — MergedLine.key identical for both! So two distinct anonymous rivers collapse into one entry. Requirement? README doesn't explicitly. Docstring of merge says anonymous not merged — they aren't merged in merge, but downstream dedup merges them. Testable: measure_water with two anonymous rivers → expect 2 entries? README: "799 объектов" count... eh. The promise "одна река — одна запись" and distinct rivers distinct. I could test via measure_water: two anonymous distant rivers, both near site → expect 2 metrics. Code: both id "osm-None-river" → _one_entry_per_name groups them → 1. Bug. Test it: build payload dict with elements. measure_water(lat,lon,epsg,grid=None,site_xy,payload=...). parse_features requires el type way with geometry. Build two ways, no name, waterway river, coords near site (within 8km). Then measure_water → expect len==2. Code gives 1. Also confluences dict... fine.

Actually check: metrics.id for MergedLine: getattr(feature,"key",None) — MergedLine has key field = "osm-None-river" both. Yes collapse.

But hmm, is that a "requirement"? "Анонимные куски не склеиваются вовсе" (docstring = описание функции = requirement source per task: "из описаний функций"). And result: two separate anonymous waterways reported as one. I'd say requirement: distinct waterways → distinct records. Include test.

37. Test README loop/site_inside (item 24). Construct via measure_feature? bend_kind set in measure_feature from loop_raw. Simpler: call water._detect_loop on ring shifted so site outside, check... but _detect_loop returns site_position, and measure_feature decides bend_kind. README promise is about bend_kind in output. Use measure_feature with a MergedLine built manually? measure_feature takes feature with .coords, .name, .kind, .tags, .hidden_share. I can construct MergedLine directly. coords lonlat from UTM circle radius 1200 around... site outside the ring.

Plan: ring in UTM centered at (0? ) Let's reuse _circle_with_neck style: ring points absolute UTM around center C=(10000,10000), radius 1200, plus neck. Site at C + (0, -2400) → outside ring (distance 2400 > 1200+). rel coords = ring - site_xy. _detect_loop(pts) → site_position "outside_..." and is_loop True (geometry same as passing test). measure_feature: bend_kind = "loop" per code (is_loop True), README says bend_kind should be "bend" since site not inside. Assert metric.bend_kind == "bend" → red → bug.

Need grid None: fine (mouth None, etc.). Also nearest_m: ring points nearest = 2400-1200=1200 < 8000 ok.

Also note in measure_feature: `loop_raw.get("site_inside")`? No, uses site_position. Test uses metric.bend_kind.

Hmm — but also test in golden: "site_inside" key reads (metric.loop or {}).get("site_inside") — loop dict from code excludes... loop dict = loop_raw minus is_loop; includes site_position but not "site_inside"! Golden test checks loop.site_inside — never present → inside always False. But golden tests skip without fixtures. That's another discrepancy: README says field `site_inside`; code's loop dict has site_position, no site_inside. Test: if loop present, "site_inside" in loop? README table: "участок внутри контура (site_inside)". I can fold into the loop test: assert "site_inside" in (metric.loop or {}) — red. Combine into one test? Separate tests better. I'll add assertion in same test or separate test test_loop_has_site_inside_field. Keep separate.

38. Water mouth confidence: test enclosure>=0.2 → high. V-valley 30° gives closure 0.97, enclosure large → high. Already covered by existing test? test_mouth_v_valley checks closure only. Add: confidence high. Quick.

39. README: "Приливность — тег OSM tidal, иначе таблица; нет данных — null". Test tag: feature tags {"tidal":"yes"} → metric.tidal True, tidal_source "osm_tag". measure_feature calls tides.status(tags,...) — presumably returns osm_tag. Safe? tides.status not shown... risk. Skip tag test; keep null test? Both depend on tides module. The null one: tides.status(tags={}, name=unknown, ...) → likely {"tidal": None, "tidal_source": None}. I'll include null test.

40. cli `_model_facing`: facing = behind+180 — "спина к главной возвышенности" → back to the mountain, facing opposite. Correct.

41. `_chart_year` default 2026 "current_year" — hardcoded 2026; requirement? Not explicit. Skip.

42. `fetch_raw` empty-response handling: README "ответы кешируются". Code doesn't cache empty response and retries mirrors — but bug: if payload has "elements" and it's empty and mirror is last → caches empty. Fine. But note: when elements non-empty → cache & return. When empty non-last mirror: sets last_error twice (the RuntimeError after if) — fine. Skip.

43. `measure_water` `near` filter for confluences <3000 but radius passed 8000 — confluences beyond 3km from site among merged lines excluded; README doesn't promise. Skip.

44. `_resolve_tidal_by_reach`: uses metric.flow_chosen to orient... fine.

45. `_water_mouth` width when one side capped: width = 3000 + found. Matches London 4850 example. OK.

46. `crossing_angle_deg` — not promised. Skip.

47. `straight_at_site` — README: "Прямой участок у участка — радиус кривизны больше 5 км". Code: radius>5000 AND nearest<2000. Test: straight river (radius None) at nearest 3000 → README says straight (radius>5km) → straight_at_site True; code False (nearest≥2000). Hmm "у участка" implies near. Ambiguous — skip.

48. Bend inner/outer: test with circular arc: site inside curve → inner. Construct arc of circle centered at site: pts on circle around origin radius 1000 → center of curvature = origin → to_center = -pts[i], to_site = -pts[i], cos=1 → inner. Good quick test via measure_feature (grid None). And outer: arc centered at (2000 away)... site outside: circle center at (3000, 0) radius 1000, nearest point (2000,0) rel... site at origin, center at (3000,0): to_center=(3000-2000,0)=(1000,0)? pts[i]=(2000,0) rel; center abs (3000,0) → rel center (3000,0); to_center = (1000,0); to_site = (-2000,0); cos<0 → outer. Good. Test both. This verifies README "inner — участок внутри изгиба, outer — снаружи".

Also curvature_radius_m = 1000 both.

49. `in_mountain`/`out_mountain` from circle-2km crossings: test: straight river along x-axis crossing 2km circle, flow toward end (dem none, rule 5, flow_osm toward end), upstream = first crossing (x=-2000) → in_bearing = atan2(-2000, 0) = -90 → 270 → mountain? geo.mountain_name unknown mapping; just assert in != out and in corresponds to west-ish. Without knowing MOUNTAINS order... geo.mountain_name(270) — 子 is north centered. Assume standard: 0=子,N; 90=卯; 180=午; 270=酉. So in=酉, out=卯. Assert in_mountain=="酉" and out=="卯". Reasonable given README example (вход 坤 = SW 225, выход 辰 = ESE ~112.5 — consistent with 15° sectors named by 地支+... 辰 is one of 24). OK include; risk moderate. Actually README example: Темза вход 坤 выход 辰 — plausible with this mapping. Include test with straight E-W river: in 酉 out 卯.

Hmm wait: crossings order: _crossings_with_circle iterates segments in order; river from west to east (rel x -5000..5000): crossings at x=-2000 (first) and +2000. flow toward end → upstream=cross[0]=west → in=酉. Good.

50. Bug 17 (water_geometry zip misalignment) — test via _measure_water? Needs measured dict with grid_macro, x0,y0 and terrain stuff. _measure_water uses measured["grid_macro"] for measure_water grid and water_pack.to_objects. Could pass grid=None measured dict: {"grid_macro": None, "x0":..,"y0":..}. Then result["water_geometry"] = dict(zip(metrics ids, merged coords lists)). With two anonymous rivers (bug 36) ids collide... Use named rivers: metrics after _one_entry_per_name may be fewer than merged lines list → zip truncates/misaligns. Construct: payload with river "Alpha" near site and river "Beta" far (>8km, excluded from metrics) → merged lines: [Alpha, Beta] (both in merge list, filter `if m.coords` keeps both) → zip pairs Alpha.id with Alpha coords? metrics=[Alpha], merged=[Alpha,Beta] → zip gives Alpha→Alpha. OK aligned. Need misalignment: metrics order after sort by nearest_m vs merged order (groups insertion order). E.g., two rivers "Alpha" (nearest 500) and "Beta" (nearest 100): metrics sorted → [Beta, Alpha]; merged list order = group insertion order = order of first appearance in features = [Alpha, Beta] → zip: Beta.id→Alpha.coords, Alpha.id→Beta.coords. Misaligned! Requirement (cli comment W7): "геометрия для water.geojson: тот же id, что в пакете". Test: call cli._measure_water with fake measured dict, check result["water_geometry"][beta_id] coords correspond to Beta (e.g., check the coords' nearest distance to site matches beta's nearest_m). Compute distance of coords to site_xy and compare to metric.nearest_m. 

_measure_water(r, measured, epsg) needs r with lat/lon. And water.fetch_raw — network! _measure_water calls water.fetch_raw(r.lat, r.lon, 8000) — no payload injection. GEOSITE_OFFLINE raises → water_error. Hmm. Can't inject payload. Set env GEOSITE_CACHE to tmp and pre-populate cache file? fetch_raw cache path = sha of f"{lat:.4f},{lon:.4f},{radius_m}". We can compute path via water._cache_path and write payload json. Then fetch_raw returns it offline? fetch_raw checks path.exists() first — yes, returns cache without network. 

So: monkeypatch env GEOSITE_CACHE? CACHE_DIR computed at import. Use water._cache_path(lat,lon,8000) to get path, mkdir parents, write payload. But CACHE_DIR based on env at import — path under real ~/.cache; writing test fixture into user cache — acceptable? Slightly dirty but works and offline. Alternatively monkeypatch water.CACHE_DIR to tmp_path before calling _cache_path (function reads module global at call time). Yes: monkeypatch.setattr(water, "CACHE_DIR", tmp). Then _cache_path uses it. 

Then cli._measure_water(r, {"grid_macro": None, "x0": xy[0], "y0": xy[1]}, epsg). water_pack.to_objects(metrics) — unknown module but presumably fine with grid None metrics.

Payload: two named rivers in UTM... but payload is lonlat OSM elements. Site lat/lon: pick real-ish coords, epsg 32630. Compute site_xy via transformer. Rivers: "Alpha" line passing 500m from site; "Beta" passing 100m. Both within 8km. Features order: Alpha first. merged order: groups by name in feature order → Alpha, Beta. metrics sorted by nearest → Beta first. zip misaligns. Check: for each metric object in result["water"], result["water_geometry"][o.id] distance ≈ o.nearest_m. Beta's geometry will be Alpha's coords → distance 500 ≠ 100 → red.

Wait — result["water"] is water_pack.to_objects output; does it preserve order? Probably. And o.id matches metric.id. OK.

Also `_measure_water` uses `measured["grid_macro"]` → None fine; also reads measured["x0"], ["y0"].

Also note `metrics` variable from measure_water; result["water_geometry"] zip(metrics, merged-with-coords). Also `water_count`.

Careful: measure_water also calls flow_convention_share(features, None, epsg) → None. _resolve_tidal_* : names "Alpha"/"Beta" not in tidal table presumably → skipped. OK.

51. Also test 36 (anonymous collapse) via measure_water with payload directly — easy.

Let me also double-check bug 36 path: parse_features: ways without name, kind river. merge_by_name: kind filter includes river. key = ("#11","") and ("#22","") → two groups. MergedLine key for both = f"osm-{name}-{kind}" where name = normalized or "#id"? In merge loop: `for (name, kind), items in groups.items()` — name = "#11". MergedLine key = f"osm-#11-river"? Wait code: `MergedLine(f"osm-{name}-{kind}", ...)` → "osm-#11-river" and "osm-#22-river". Different! Hmm! name here is group key name = "#11". So keys differ. Then metrics.id = "osm-#11-river" vs "osm-#22-river" — distinct. _one_entry_per_name: key = normalize_name(None) or metric.id → metric.id distinct → 2 entries. So no bug! Good thing I traced. Scratch 36.

But wait — display name: `display = longest.name or name` = "#11"?? name shown as "#11". Eh, not tested.

52. Recheck bug 24 more carefully: measure_feature loop handling:
```
loop_raw = _detect_loop(pts) if len(pts) > 20 else None
...
if loop_raw:
    site_position = loop_raw.get("site_position")
    if loop_raw.get("is_loop"):
        loop = {...}
        bend_kind = "loop"
```
README: "петля — только при ratio ≥ 3 и участок внутри контура (site_inside), иначе bend_kind: bend". So with site outside and is_loop geometry → README wants "bend". Code gives "loop". Test red → bugs.json.

Hmm, but is README's "участок внутри контура (site_inside)" maybe describing that bend_kind loop also requires... yes it says exactly that. OK.

Also golden test reads loop["site_inside"] which code never provides — README field name. Add assertion: loop dict contains "site_inside" key. Red too. Combine both into one test? They're two facets of same promise; I'll do two tests.

Actually wait — maybe code's `loop` dict should include site_inside per README; the golden test expects it. Definitely a discrepancy. Two tests.

53. Also check `_detect_loop` README: "Излучина — минимальный разрыв между двумя частями русла, разнесёнными по длине ≥1.5 км". Code picks max ratio not min gap. Skip (hard).

54. Check `_water_mouth` requirement: "Высота борта — максимум превышения над водой по всему профилю до конца замера, а не значение в последней точке." Code: top accumulates max each step; when slope found early, extra loop to max_steps continues max. But if capped (no slope), loop runs to max_steps accumulating top — fine. OK.

But subtle: when slope found at step s, half_width = d... but before that, half_width was set to d each iteration; final = d at break. Good.

55. closure_confidence "high при enclosure ≥ 0.2" — V-valley 30°: enclosure = mean_hill/half. Slopes 30°, 20m rise at horizontal 20/tan30≈34.6 → but step 50: first step d=50, z-z0 = 50*tan30 = 28.9 > 20 → half=50. top continues to 3000: 3000*tan30=1732. enclosure = 1732/50 = 34.6 → high. Test: m["closure_confidence"]=="high". Existing test doesn't check. Add.

56. `test_mouth_one_side_capped_is_low_confidence` exists conditionally. Fine.

57. I-07 — validate.py absent; skip.

58. README: "geosite validate — 12 инвариантов" — can't check count without validate.py. Skip.

59. `flow_conflict` warning in cli: rule 4 → conflicts. README: "при расхождении пишется предупреждение flow_conflict". Test via _measure_water? Requires cache trick + dem grid to compute dem slope disagreeing with osm. Heavy. Skip? Could do with grid: river along descending-toward-start terrain... Let me consider: need dem_snr>=3 and flow_dem != flow_osm → rule 4. Build grid with linear slope along x: z = 100 - 0.01*x (m per m → 10 m/km descending toward +x i.e. toward end). River along x → dem_slope = -10 m/km <0 → flow_dem = downstream_toward_end = flow_osm → agree → rule 3. For disagreement need river drawn against flow: OSM flow toward end but terrain rises toward end: z = 100 + 0.01*x → dem_slope +10 → flow_dem = downstream_toward_start ≠ flow_osm(end) → rule 4, confidence low, cli warning "flow_conflict". snr: slope 10 m/km, span 4km, noise ~0 → snr huge. 

But this needs _measure_water path with cache + measured dict grid. Doable with same cache trick. measured = {"grid_macro": g, "x0","y0"}. Then result["flow_conflict"] contains river name. Requirement README: "в пакете flow_chosen, flow_rule, flow_confidence (приливная река — решает OSM, при расхождении пишется предупреждение flow_conflict)". Test asserts "flow_conflict" in result and river name listed, and metric flow_rule==4 via result["water"] objects.

Hmm, water_pack.to_objects unknown; risk. Alternatively test rule 4 at measure_feature level (grid given) — simpler and still requirement-level (flow selection rules). Then cli warning is separate. I'll test measure_feature: rising terrain, river drawn start→end, expect flow_rule==4, flow_confidence "low", flow_chosen == flow_osm ("downstream_toward_end")? Rule 4 code: flow_chosen = flow_osm. README doesn't say which wins on conflict; just that both written and confidence low. Assert flow_dem_dir=="downstream_toward_start", flow_osm_dir=="downstream_toward_end", flow_rule==4, flow_confidence=="low". 

Grid: z = 100 + 0.01*x_abs. River along y=const at site latitude. Need ≥6 points within ±2km window with valid z. Feature coords: lonlat from UTM. Site at (8500,8500) in a grid covering enough. Use grid n=340 res 50 covering 0..17000, site center. River abs from (4500,8500) to (12500,8500) → rel -4000..4000. nearest at 0. window cum ±2000 around nearest seg: rel x -2000..2000 → 80 points at 50m spacing → fine. zs = 100+0.01*x_abs: from 145 to 165... wait x_abs 6500..10500 → z 165→205, slope +0.01 m/m = +10 m/km toward end. dem_slope=+10 → flow_dem = "downstream_toward_start". snr: noise ~0 (linear) → nanstd(resid)≈0 → `noise = float(np.nanstd(resid)) or 0.5` → 0.0 is falsy → 0.5. snr = 10*4/0.5=80 ≥3. rule 4. 

But careful: `_detect_loop` len(pts)>20: straight line → returns None (candidates need gap<near and ... straight: gap between i,j large but ratio ~1 → candidates exist? along/gap: for straight line, along≈gap → ratio≈1 <1.5 → None). Good.

mouth: outer crossing at rel 8000? line ends at 4000 → no outer → mouth None → visible None. Fine.

tidal: name unknown → None (assumption). Use name "Testbrook Alpha".

Also flow regression uses grid.point_value(*(pts[k] + site_xy)) — abs. Good.

60. Also test rule 2 tidal? tides.status with tags tidal=yes → rule 2. Depends on tides.status reading tag "tidal". README: "приливная река — решает OSM". measure_feature with tags {"tidal":"yes"}: tide["tidal"] True → rule 2, medium, flow_chosen=flow_osm. Reasonably safe. Include? If tides.status signature differs... it's called in code as tides.status(tags, feature.name, n_lon, n_lat) returning dict with "tidal","tidal_source". Test asserts flow_rule==2 and tidal is True and tidal_source=="osm_tag". Moderate risk but fine.

61. Test in/out mountains (item 49). Include.

62. Test inner/outer bend (item 48). Include.

63. Test outflow_visible LOS bug (item 29). Include — strongest bug.

64. Test loop bend_kind (item 24) + site_inside field. Include.

65. Test water_geometry misalignment (item 50). Include.

66. Test tidal null (item 39). Include.

67. closure_confidence high on V-valley. Include.

68. Maybe test width_capped single side: grid where one side rises, other flat within 3km but grid continues... V asymmetric: z = 100 + max(0, x)*tan(10°) (rise only x>0). Exit point... reuse _water_mouth directly like existing tests. exit (0,0) rel? Existing tests call _water_mouth(g, exit, flow_pt, site_xy) with site at grid center and exit near center. For asymmetric: z depends on xx only; profile along perp. If flow along -y (flow_pt (0,-100), exit (0,0)): perp = ±x. Side +x rises (10°: at 50m → 8.8 <20; at 100 → 17.6; 150 → 26.8 >20 → half=150). Side -x flat → capped, half=3000. width=3150, capped_sides=1, width_capped True, enclosure = top/half: top +x side = 3000*tan10=529 → enclosure=529/1575=0.336 ≥0.2 → high? But capped → low per rule (capped_sides>0 → low). Doc: "low при любом упоре". Assert width_capped True, capped_sides 1, confidence low, closure_index not None. Grid must cover center ±3000 in x and exit ±... exit at grid center; profile x from center-3000 to +3000 — grid n=141 res 50 → 7050 wide, half 3525 ≥ 3000. OK y direction: flow along y, exit at center, profiles vary x only at y=center... also y stays center. Fine. z0 at exit = 100 + max(0, x0)*... exit x = center x = 0 in grid-relative? Existing tests: site_xy = (n*res/2, n*res/2), exit rel (0,0) → abs = site = center → xx at center = 0 → z=100. Good.

Hmm wait grid xx from -(n*res/2) to +(n*res/2) = -3525..3525. max(0,xx)*tan10. Good.

Include this test (doc promises width_capped true & low for one-side capped; London example).

Now bugs.json entries: outflow_visible LOS, bend_kind loop vs site_inside, loop site_inside field, water_geometry misalignment. Let me double check each is genuinely code bug not test error.

LOS: start np.zeros(2) relative but point_value expects absolute — everywhere else grid calls use abs. Definite frame bug. Even if point_value(0,0) returns valid value, the sampled line is from wrong origin. Bug.

bend_kind: README explicit. Bug (or doc/code mismatch — report as bug per instructions).

site_inside field: README names field site_inside; golden test reads it; code provides site_position inside loop dict but not site_inside. Bug.

water_geometry: zip misalignment real. Also even count mismatch. Bug.

Also maybe the tidal-by-tags name mismatch (display name vs raw names) — skip.

One more: `_measure_water` result["water"] uses to_objects(metrics) where metrics includes hidden etc. fine.

Also check `merge_by_name` hidden_share uses `hydronym.is_hidden(f.tags)` vs earlier `is_hidden` — same function re-exported presumably. fine.

Also check `_one_entry_per_name` keeps nearest piece's in/out mountains — README: 來水/去水 of the river... nearest piece may not cross 2km circle while another piece does. Eh skip.

Now write test file. Common helpers: build lonlat coords from UTM via pyproj inverse; DemGrid construction.

For tests calling measure_feature, need a feature-like with attrs: coords (lonlat), name, kind, tags, hidden_share, key? measure_feature uses getattr(feature,"tags"), feature.name, feature.kind, feature.hidden_share (MergedLine attr), getattr(feature,"key",None). Use water.MergedLine directly: MergedLine(key, name, kind, coords, ways, hidden, hidden_share). Good.

Site/coords helper:

```python
EP = 32630
def to_ll(xy): Transformer 32630->4326 inverse
def to_xy(lonlat): forward
```

Test 1: test_outflow_visibility_blocked_by_ridge (red)
Grid: n=420, res=50, affine Affine(50,0,-2000,0,-50,19000). data z: base 100; wall: x in [11400,11700], y in [8200,8800] → z 200. Wait recompute: site (8500,8500); river y=8500 from x=3500 to 17500; mouth at x=16500. Wall between: x 11400-11700, y 8300-8700 (avoid river? river at y=8500 passes through wall — that's fine, but dem regression along river will see bump → slope still? window ±2km around nearest (x 6500..10500) — wall at 11400 outside window. Good.)

Hmm but wall intersecting the river line means at the crossing segment z jumps — irrelevant.

Wait also: `_water_mouth` profiles at exit (16500,8500), perp ±y: points (16500, 8500±d). z=100 (no wall there). capped both → flat_valley, closure None, mouth returned with width 6000. mouth not None → visible computed. Good.

But also LOS from site (8500,8500) to mouth (16500,8500): passes wall at x 11400-11700, y=8500 inside wall y-range 8300-8700 → blocked → False expected.

Code path: start (0,0) → end (16500,8500). Points sampled: k/n... does it pass through wall? Line param: (x,y) = t*(16500,8500). At x=11500 → t=0.697 → y=5924 — outside 8300-8700. Not blocked. z0=point_value(0,0)=100 (inside grid since affine covers -2000..). h0=102, h1=100.5. z along = 100 < interp+1 → True. So code returns True; expect False. Red. 

Grid data indexing: data[row, col], row 0 ↔ y max (19000). y index = (19000 - y)/50. x index = (x +2000)/50. Build with meshgrid like existing test:
xs = -2000 + (arange(ncol)+0.5)*50; ys = 19000 - (arange(nrow)+0.5)*50. Then z = 100 + wall mask. Use xx,yy meshgrid.

Check point_value consistency with existing tests' affine pattern (Affine(res,0,0,0,-res,n*res) with ys from n*res decreasing) — mine matches pattern with offsets. DemGrid presumably uses transform to map. Should be fine.

Also need feature coords lonlat: pts abs UTM [(3500,8500)...(17500,8500)] step 250 → 57 points. Convert each. len(pts)>20 → _detect_loop runs → straight → None. good.

Also `_crossings_with_circle` for in_radius: crossings at rel ±2000 → fine.

Also nearest_m=0 → straight_at_site True whatever.

Also flow: dem regression window x_abs 6500..10500 → z linear 165..205 rising toward end → rule 4 path requires snr≥3: yes → flow_rule 4, low. Fine, doesn't matter.

Also tidal: name None? MergedLine name "Ridgeriver". tides.status(tags={}, name, ...) — unknown → hopefully None. It doesn't affect assertions.

Wait: rule 2 check `elif tide["tidal"] is True` — if tides.status somehow returns True for unknown name... unlikely.

Test 2: test_bend_kind_loop_requires_site_inside (red)
Ring: circle radius 1200 centered (10000,10000) with neck like helper; site at (10000, 12400)?? distance 2400 from center, outside ring (ring max radius 1200). rel pts = ring - site. _detect_loop: geometry identical to passing test (translation invariant) → is_loop True, site_position outside. measure_feature grid=None → bend_kind "loop" per code; README wants "bend". Assert == "bend". Red.

Hmm wait: with grid None, mouth None; bend_kind logic independent of grid. Good. Also need nearest_m ≤ 8000: 1200. ok.

Ring coords: reuse `_circle_with_neck` from their tests (returns UTM meters) then translate + translate to lonlat. _circle_with_neck returns pts starting at (0,0)... shape: circle of radius 1200 centered (0,1200)? pts = (r sin a, r(1-cos a)) → circle centered (0, r). Plus neck point (neck/2, -neck/2). In their test, site inside = ring - (0,1200) → center at origin. So ring center (0,1200) radius 1200. For my test: place ring center at (10000, 11200)? Let's just: ring_abs = ring + (10000, 11200) → center (10000, 12400). Site at (10000, 10000) → distance to center 2400, ring nearest point = 2400-1200=1200 away, site outside ring. rel = ring_abs - site = ring + (0,1200) — same as their "inside" case shifted?? Their inside case: ring - (0,1200) → center at origin, site inside. Mine: rel center at (0,2400), site at origin outside (distance 2400 > 1200). Good, geometry of pts same shape (translation), _detect_loop translation-invariant → is_loop True. site_position: point_in_poly(0,0, ring_rel): ring_rel is circle centered (0,2400) r=1200 → origin outside → outside_convex/concave. Good.

Assert metric.bend_kind == "bend" (README) → code "loop" → red. Also assert metric.site_position startswith "outside" (passes).

Test 3: test_loop_report_includes_site_inside (red): same setup, loop = metric.loop; assert loop is not None and "site_inside" in loop. Code: loop dict has gap_m, along_m, ratio, turn_deg, area_m2, area_k, mountain, site_position — no site_inside → red.

Combine 2&3? Keep separate tests, both red; bugs.json entries for each.

Test 4: test_water_geometry_matches_ids (red). Setup with cache trick.

lat,lon: pick (51.50, -0.10)? Then epsg 32630, site_xy = transform(lon,lat). Rivers in UTM relative to site: Alpha passes 500m east: abs points from site_xy+( -3000, 500) to (+3000,500) step 500. Beta passes 100m: site_xy+(-3000,100)...(+3000,100). Wait nearest distance to site: |500| and |100|? Distance from origin to line y=500 → 500. Yes.

Payload elements: {"type":"FeatureCollection"?} No — Overpass JSON: {"elements":[{"type":"way","id":1,"tags":{"waterway":"river","name":"Alpha"},"geometry":[{"lat":..,"lon":..}...]}, ...]}. Convert UTM→lonlat for geometry.

Call cli._measure_water with fake `r` (needs .lat,.lon attrs — use SimpleNamespace) and measured={"grid_macro": None, "x0": site_xy[0], "y0": site_xy[1]}, epsg.

monkeypatch water.CACHE_DIR to tmp_path; write cache file at water._cache_path(lat,lon,8000) with payload. fetch_raw reads it (path.exists()). Good, offline.

Then: objs = result["water"]; for o in objs: geom = result["water_geometry"][o.id]; compute min distance from geom coords (lonlat!) to site — convert geom to UTM. Compare to o.nearest_m within tolerance. Beta's will mismatch (gets Alpha's coords). Assert all match → red.

Careful: to_objects output attr names: o.id, o.nearest_m — presumably mirror WaterMetrics. Their test_pack uses obj.water_mouth.closure_confidence etc. So attributes exist.

Also result["water_count"]==2.

Also note _measure_water computes metrics via water.measure_water(... radius 8000) with grid=None. measure_water also calls _resolve_tidal_by_reach: pending = names with tides.limit_entry — "Alpha"/"Beta" presumably not → returns early without network. Good. wide_payload None, allow_network default True but pending empty → no fetch. Good.

But measure_water → fetch_raw? No: payload param... _measure_water calls water.measure_water(r.lat, r.lon, epsg=..., grid=..., site_xy=..., radius_m=8000) without payload → fetch_raw inside → cache hit. Good.

Test 5: test_flow_rule4_conflict_low_confidence: measure_feature with rising grid. Grid n=340 res 50, affine (50,0,0,0,-50,17000). z = 100 + 0.01*xx (xx abs coords 0..17000 → z 100..270). Site (8500,8500). River abs (4500,8500)→(12500,8500) step 250. MergedLine name "Conflictbk", kind river, hidden_share None.

Assertions: flow_dem_dir == "downstream_toward_start"; flow_osm_dir == "downstream_toward_end"; flow_rule == 4; flow_confidence == "low"; flow_chosen == "downstream_toward_end"; dem_slope_m_per_km > 0.

Check snr: resid of linear fit ~0 → noise = 0.0 or 0.5 → `float(np.nanstd(resid)) or 0.5` → 0.0 → 0.5. span 4 km. slope 10 → snr 80. Good.

But wait: window selection: cum along river from start; nearest_seg at rel x=0 → cum=4000m. window cum in [2000,6000] → rel x -2000..2000, 80 pts. ok ≥6.

Also `_detect_loop` len pts = 33 > 20 → runs → straight → None. ok.

Also tidal status call — needs n_lon,n_lat fine.

Also bend: circumcenter of collinear pts → None → wider window still collinear → center None → bend None, radius None, straight True. bend_kind "straight". fine.

Test 6: test_tidal_null_without_data: measure_feature grid None, tags {}, name "Zqx Unknown Brook". assert metric.tidal is None and metric.tidal_source is None. Risk: tides.status may return something. Accept.

Hmm also `_resolve_tidal_by_*` not invoked (measure_feature direct). Good.

Test 7: test_in_out_mountains_opposite_for_straight_river: straight E-W river through site, grid None → rule 5, flow_chosen toward end. crossings 2. in = 酉? assert in_mountain == "酉" and out_mountain == "卯". Also assert in != out. Risk on mountain naming; but README example uses 坤/辰 so mapping is the standard 24. I'll assert in_mountain != out_mountain and {in,out} == {"酉","卯"}? If mapping differs (e.g., starts elsewhere) test red wrongly. Safer: assert crossing_angle... hmm. Let me just assert in_mountain != out_mountain and that in corresponds to the upstream (west) side: compute expected = geo.mountain_name(270.0) and compare — that's circular (tests geo not water). Value: verifies water uses crossing points not endpoints. Use river NOT through site: river along y=+3000 (rel), spanning x -5000..5000: crossings with 2km circle: circle radius 2000; line y=3000 doesn't intersect! Then cross empty → a,b = endpoints → in/out from endpoints (west/east ends) → mountains 酉/卯 anyway. Not distinguishing.

Distinguishing test: river entering circle but ending inside: rel pts from (-5000,0) to (1000,0): crossings: only at x=-2000 → 1 crossing → code uses endpoints pts[0] (rel -5000,0 → bearing west 酉) and pts[-1] (1000,0 → east-ish 卯/within 辰?). Hmm atan2(1000,0)=90 → 卯. So in=酉 out=卯 even though water ends inside the circle. README: "азимуты входа и выхода из круга 2 км" — with one crossing, there's no exit; I-07 exception says crossings<2 → "сравнивать нечего". So what should in/out be? Undefined-ish. Skip.

Instead test that crossings determine in/out rather than endpoints: river from (-3000, 1000) to (3000, -1000)? passes near site... crossing points at circle; upstream = first crossing. in bearing = atan2 of first crossing ≈ direction to (-2000·cos... ). Expected in_mountain = geo.mountain_name(bearing of cross[0]). That's again computing expected via same formula. Weak test. I'll do simple: straight through site, assert in=="酉", out=="卯" — it does verify crossing-based azimuths (endpoints would give same here though). Meh value but harmless; keeps coverage of 來水/去水 promise. Include with both assertions plus in!=out.

Actually more meaningful: verify 來水/去水 flip with flow direction. River drawn east→west (start east): flow_osm toward end = west. crossings: first along line = east point (x=+2000) → upstream = east → in = 卯, out = 酉. So reversing drawing flips in/out. Test both orientations. Good, tests flow_chosen usage. Include as one test with two features.

Test 8: test_bend_inner_outer_sides: two arcs. 
Arc A: circle centered at site (origin) radius 1000, points over 60° arc: pts rel directly (no transform needed? measure_feature expects lonlat coords!). Must convert: build abs UTM = rel + site_xy, then to lonlat. Fine.
Arc A: center abs = site → rel center (0,0). pts on circle radius 1000 around site: nearest point at distance 1000. circumcenter of three consecutive pts = origin → to_center = -pts[i], to_site = -pts[i] → inner. Assert bend=="inner", curvature_radius_m≈1000.
Arc B: circle centered abs site+(3000,0), radius 1000: pts around that center; nearest rel point (2000,0). center rel (3000,0). to_center=(1000,0), to_site=(-2000,0) → cos<0 → outer. Assert bend=="outer".
Arc points: angles around, e.g. 30 points over 120°, ensure i±1 valid. nearest_seg: argmin over segments; for arc A nearest ≈1000. fine. Also _detect_loop: len(pts) maybe >20 → arc ratio: gap between ends vs along... arc 120° radius 1000: along=2094, chord gap between endpoints = 1732 → ratio 1.2 <1.5 → None. good. Make pts 25 over 120°.

Careful: circumcenter uses pts[i-1], pts[i], pts[i+1] where i = clamp(nearest_seg,1,len-2). For arc, fine (not collinear).

Test 9: test_mouth_one_side_capped_width_capped_low: as designed. assert width_capped True, capped_sides==1, closure_confidence=="low", closure_index is not None, width_m == 150+3000=3150.

Wait check: side +x: steps d=50: z-z0 = 50*tan10 = 8.8; d=100 →17.6; d=150 → 26.8>20 → half=150, then extra loop max top to 3000 → top=529. side -x: flat, loop to 3000, half=3000, top=0, capped. width=3150. enclosure=529/1575=0.336; but confidence: capped>0 → low. closure=0.336/1.336=0.251. Assert closure_index is not None and >0. capped_sides==1. Good.

But hold on: grid _valley-like: build custom: z = 100 + np.maximum(xx,0)*tan(10°). n=141,res=50, site center. exit (0,0) rel, flow_pt (0,-100) rel, site (n*res/2, n*res/2) — same pattern as existing tests. z0 at abs center: xx=0 → 100. Good.

Test 10: test_mouth_v_valley_confidence_high: reuse _valley_grid(30) pattern; assert closure_confidence=="high" and closure_index>=0.7.

Also maybe test README "видимость... глаз 2 м"? covered by LOS test.

Also test README "Приливность — тег OSM tidal" rule 2 (item 60): include? I'll include: measure_feature tags {"tidal":"yes"} grid None → flow_rule==2, tidal True, tidal_source=="osm_tag", flow_confidence=="medium". Moderate risk on tides.status implementation but it's the documented promise. Include.

Hmm, also flow_chosen for tidal = flow_osm = "downstream_toward_end". assert.

Also test README "Скрытая вода ... → kind: culvert": feature fully hidden (tags tunnel culvert) → kind=="culvert". Quick: MergedLine hidden=True. measure_feature → kind "culvert". Include (README table: "Скрытая вода → kind: culvert"). Code: hidden = feature.hidden or is_hidden(tags) → True → kind culvert. Passes.

Also test "приливность нет данных null" — included.

Now bugs.json:
- test_outflow_visibility_blocked_by_ridge: "_line_of_sight получает начало в относительных координатах (0,0), а конец в абсолютных — точка старта не совпадает с участком; видимость считается от чужой точки"
- test_bend_kind_loop_requires_site_inside
- test_loop_report_includes_site_inside
- test_water_geometry_matches_ids

Also check test 4 potential pitfalls: cli._measure_water signature `_measure_water(r, measured, epsg)`. It uses r.lat, r.lon. Also `water_pack.to_objects(metrics)` — metrics are WaterMetrics; fine.

One more check for test 4: measure_water → near filter: merged lines within 3000 of site: Alpha min dist 500 ✓, Beta 100 ✓. confluences between Alpha and Beta: parallel lines 400m apart, no intersection, endpoints far → no confluence. fine.

One more check for test 4: measure_water → find_confluences: keys from MergedLine.key "osm-Alpha-river" etc.; metrics.id same → confluences mapping fine (empty).

Also `_one_entry_per_name`: names distinct → 2 entries. sort by nearest → Beta first. flow_share None. 

water_geometry: zip(metrics_sorted[Beta,Alpha], merged_list[Alpha,Beta]) → Beta→Alpha coords. Distance check fails for Beta. Red ✓.

Also compute distance: convert geom lonlat → UTM rel, min hypot. Alpha geom → 500; Beta metric nearest 100 → mismatch → assertion error. Good.

Edge: `parse_features` requires el["geometry"] list with dicts lon/lat. Provide.

Also in test 4, `_measure_water` accesses measured["grid_macro"] → None passed as grid to measure_water → flow None. Also `measured["x0"]`,`["y0"]`.

Also cli imports fine.

Now the UTM↔lonlat roundtrip: use fixed epsg 32630 everywhere; lat/lon for site: choose (51.5074, -0.1278) → epsg 32630 correct zone (lon -0.1 → zone 30). site_xy = forward(lon,lat).

For ring/river tests I construct abs UTM then inverse to lonlat — points may be far from real London but that's fine, projection consistent.

Helper:

```python
TR_F = Transformer.from_crs("EPSG:4326","EPSG:32630",always_xy=True)
TR_I = Transformer.from_crs("EPSG:32630","EPSG:4326",always_xy=True)
def ll_from_xy(pts): return [(lon,lat) for lon,lat in zip(*TR_I.transform([p[0] for p in pts],[p[1] for p in pts]))]
```

MergedLine helper:

```python
def line(name, xy, kind="river", tags=None, hidden_share=None, hidden=False):
    return water.MergedLine(f"osm-{name}-{kind}", name, kind, ll_from_xy(xy), len(xy), hidden, hidden_share)
```

measure_feature(feature, site_xy=..., lat, lon, epsg, grid=None).

site lat/lon constant SITE_LL = (51.50, -0.10); SITE_XY = TR_F.transform(-0.10, 51.50).

For tests where rel geometry specified, abs = SITE_XY + rel.

Test 2 ring: rel pts = ring_from_helper + (0,1200)? Earlier: ring helper gives circle centered (0,1200) r 1200 + neck. rel = helper_pts + (0,1200) → center (0,2400). site origin. abs = SITE_XY + rel. len pts: helper steps 6° → 61 pts + neck = 62 > 20 ✓.

Check _detect_loop on this: same shape as their passing test (translation) → is_loop True ✓.

nearest_m: min dist from origin to ring = 1200 ✓ < 8000.

measure_feature grid=None: tide call fine; dem skip; crossings with 2000 circle: ring rel center (0,2400) r1200 → distance from origin ranges 1200..3600 → crosses 2000 circle twice ✓. flow rule 5. mouth None (no outer crossing? ring max dist 3600 <8000 → outer empty → mouth None ✓). loop_raw computed → is_loop True → bend_kind "loop". Assert "bend" → red ✓. site_position outside ✓.

Test LOS grid build: n rows/cols 420, res 50, x from -2000 to 19000... wait n*res = 21000, x: -2000 + (i+0.5)*50 for i in 0..419 → -1975..20925? -2000+420*50 = 19000. xs top -1975 .. 18725? i=419: -2000+20975=18975. covers to 18975 <19000 ok. y: ys = 19000 - (j+0.5)*50 → 18725 down to -1975. affine Affine(50,0,-2000,0,-50,19000). Good.

wall mask: (xx>=11400)&(xx<=11700)&(yy>=8300)&(yy<=8700). With cell centers at ...50 offsets: 11425..11675 in range ✓ (need some cells). y centers 8325..8675 ✓.

River abs y=8500 from x=3500 to 17500 step 250 → 57 pts. rel x -5000..9000.

Check mouth: outer crossing: rel y=0 line, circle 8000: crossing at rel x=8000 → abs 16500 ✓ (line extends to 9000 rel). Also crossing at rel -8000? line starts -5000 → no. 1 crossing → exit_pt = outer[-1] (flow toward end) ✓.

_water_mouth: exit abs (16500,8500); flow_pt = pts[i]: i = clamp(nearest_seg,1,len-2): nearest seg near rel x=0 → i ~20; pts[i] ≈ (0,0) rel → abs (8500,8500). flow_dir = exit-flow = (8000,0) → perp (0,8000)/norm → (0,1). profiles along y at x=16500: y 8500±50..3000 → z: base 100 (wall x range excludes 16500) ✓ → capped 2 → flat_valley, closure None, width 6000. mouth dict returned (not None) ✓. Then visible = _line_of_sight(grid, zeros, mouth["_x"],"_y" popped) → bug path.

Wait: mouth.pop("_x") — mouth dict mutated; fine.

Expected False; code True → red ✓.

Also make sure z0 = point_value(0,0): x=0,y=0 inside grid ✓ z=100.

Also check h0/h1: z0=100 → h0=102; z1 at mouth=100 → h1=100.5. Interp line threshold ~102→100.5; terrain 100 → not blocked except wall. Code path misses wall → True.

Also confirm the true path IS sampled and blocked: n = length/50 = 8000/50=160 samples; point (11500? ) samples at x = 8500+8000*k/160 = 8500+50k → x=11500 at k=60 → y=8500 → wall → z=200 > ~101 → False. ✓ (if code were correct).

Dem regression for this river: window rel x -2000..2000 → abs 6500..10500, z = 100 (wall at 11400+ outside) → slope 0 → dem_snr = 0*4/max(0,0.5)=0 → rule 5. fine.

Test 5 grid: n=340 res 50 → 0..17000, site (8500,8500) center. z = 100 + 0.01*xx. affine Affine(50,0,0,0,-50,17000). xx meshgrid like existing: xs = (arange(n)+0.5)*res → 25..16975; ys = (arange(n)+0.5)*res with y decreasing from 17000: existing _valley_grid: ys = (arange(n)+0.5)*res; yy meshgrid... they do `ys = (np.arange(n)+0.5)*res; xx,yy = np.meshgrid(xs,ys)` then Affine(res,0,0,0,-res,n*res) — row j ↔ y = n*res - (j+0.5)*res. meshgrid gives yy[j,i]=ys[j] increasing with j — mismatch? In their valley test z depends only on xx so orientation irrelevant. For my z=100+0.01*xx also only xx → orientation irrelevant. But point_value must map correctly — DemGrid handles via transform presumably; since z depends on x only and x mapping is straightforward, safe.

River abs (4500,8500)→(12500,8500): rel -4000..4000. nearest 0. zs sampled abs x 6500..10500 → z 165..205 → slope 10 m/km >0 → flow_dem "downstream_toward_start" ✓ rule 4 ✓.

Wait — flow_dem direction semantics: slope>0 means elevation increases toward end → water flows toward start. Code: `flow_dem = "downstream_toward_end" if dem_slope < 0 else "downstream_toward_start"` ✓.

Rule ordering: explicit_dir none; tide["tidal"] — unknown name → hopefully not True; then dem_snr≥3 and flow_dem != flow_osm → rule 4 ✓.

But risk: tides.status for unknown name returns tidal None → fine.

Test 7: two features:
f_east_to_west: rel pts from (5000,0) to (-5000,0) step 500 (drawn east→west). flow_osm toward end = west. crossings along line: first at rel x=+2000 (east) → upstream=east → in_mountain = mountain_name(atan2(2000,0)=90°) = 卯; out = 酉.
f_west_to_east: reversed → in 酉 out 卯.
Assert pairs. grid None.

Also crossing_angle etc fine. _detect_loop: straight → None (len 21 >20 → runs, ratio~1 → None ✓).

Hmm len(pts)=21 → loop check runs, fine.

Test 8 arcs: arc A: abs circle center SITE_XY, radius 1000, angles 60..? Choose angles from -30° to 90°? nearest point direction arbitrary. Just full-ish arc: angles 0..120° step 5° → 25 pts. rel pts = 1000*(cos a, sin a). abs = SITE_XY + rel. nearest rel point: (1000·cos? ) min |pt| over arc: angle nearest to pointing at origin... all pts at distance 1000 exactly (circle centered at origin!). Wait arc A centered at site → all points distance 1000 → nearest_m=1000 ✓. circumcenter of consecutive triple = origin ✓ → inner ✓.

But careful: nearest_seg is a segment; i = that index clamped; triple spans 5° → circumcenter = origin ✓.

Arc B: center abs = SITE_XY + (3000,0), radius 1000, angles 150..210°? Points nearest to site: angle 180° → point abs = SITE_XY+(2000,0) → rel (2000,0) distance 2000 ✓ <8000. Use angles 160..200 step 2° → 21 pts. i = nearest seg near angle 180. circumcenter = (3000,0) rel → to_center = (1000,0), to_site = (-2000,0) → cos = -1 → outer ✓.

Also for arc B, `straight` False; bend_kind "bend" (radius 1000). fine.

Also _detect_loop arc A: len 25 >20 → candidates: pairs i,j with along≥1500, gap≤2000: endpoints chord = 2*1000*sin(60°)=1732 ≤2000, along = 2094 → ratio 1.21 <1.5 → None ✓. Arc B: along = 1000*40°*π/180=698 <1500 → no candidates → None ✓.

Test hidden culvert kind: MergedLine tags? MergedLine has no tags field! measure_feature: tags = getattr(feature,"tags",{}) — MergedLine lacks tags → {} ; hidden = getattr(feature,"hidden",False) → set hidden=True in constructor. kind = "culvert" ✓. Build MergedLine(key,name,"river",coords,1,True,None) → kind "culvert". assert metric.kind=="culvert" and metric.visible is True? visible = (hidden_share or 0.0) < 0.8 → hidden_share None → 0.0<0.8 → True. Hmm "visible" True with kind culvert — eh, README invariant: hidden if hidden_share≥0.8 OR visible false. Fine, just assert kind.

Also straight small line coords: rel (-500..500, 0) → abs. len 2 → measure ok (needs ≥2). _segment_distances with 2 pts fine. i = clamp(nearest_seg,1,len-2)=clamp(0,1,0)... min(max(0,1),0)=0 → pts[i-1] = pts[-1], pts[i+1]=pts[1]... weird but center likely None (collinear) fine.

Actually len(pts)=2: pts[i+1] index 1 ok; pts[i-1] = pts[-1] = pts[1]. circumcenter of (pts[1],pts[0],pts[1]) → d=0 → None → wider window lo=max(1, -5)=1, hi=min(0,6)=0 → pts[1],pts[0],pts[0]? _circumcenter(pts[1],pts[0],pts[0]) → collinear/degenerate → None. fine.

Use 3+ coords to be safe: rel (-600,-400,0... ) straight: [(-600,0),(-300,0),(0,0),(300,0),(600,0)].

Now also tidal rule-2 test: feature tags {"tidal":"yes"}, grid None, name "Tidalriver". measure_feature → tide = tides.status(tags,...) → presumably tidal True, source "osm_tag" → rule 2. assert flow_rule==2, flow_confidence=="medium", tidal is True, tidal_source=="osm_tag", flow_chosen=="downstream_toward_end".

Risk: acceptable.

Test tidal null: tags {}, name "Qz Unknown Brook 99". assert tidal is None, tidal_source is None. If tides table fuzzy-matches... "Qz Unknown Brook 99" safe.

Now bugs.json — include the four red tests.

Also double-check test 3's assertion "site_inside" in loop: code loop dict keys: gap_m, along_m, ratio, turn_deg, area_m2, area_k, mountain, site_position. No site_inside → red ✓.

And test 2: bend_kind — code "loop". README says bend unless site_inside. Red ✓.

Hmm, one concern on test 2/3: is README's parenthetical "(site_inside)" maybe referring to the loop record's field rather than a condition? "петля — только при ratio ≥ 3 и участок внутри контура (site_inside), иначе bend_kind: bend" — clearly a condition on bend_kind. Keep.

Write the file now. Keep tests independent, no network. Avoid pytest skips.

For test 4 (cache trick), need monkeypatch tmp_path fixture.

Also careful: `water._cache_path` uses CACHE_DIR global — monkeypatch water.CACHE_DIR then call _cache_path → uses patched ✓.

Write payload:

```python
def overpass_way(fid, name, xy):
    ll = ll_from_xy(xy)
    return {"type":"way","id":fid,"tags":{"waterway":"river","name":name},
            "geometry":[{"lat":a,"lon":b} for a,b in ll]}
```

geometry entries need "lat","lon" keys ✓ (parse reads g["lon"],g["lat"]).

Test 4 details: lat,lon = 51.50,-0.10; epsg 32630; site_xy = np.array(TR_F.transform(-0.10,51.50)).

Alpha xy: site_xy + [(x,500) for x in range(-3000,3001,500)] → 13 pts. Beta: y=100 → but 100m from site... nearest distance 100. Both < 8000 ✓. Also Beta within 3000 filter ✓.

Wait: Beta at y=100 passes almost through site; fine.

metrics sorted: Beta (100) first. merged list order: features order Alpha then Beta → groups insertion Alpha first → merged [Alpha, Beta]. zip → Beta←Alpha. ✓ red.

Assertions:

```python
for o in result["water"]:
    geom = result["water_geometry"][o.id]
    pts = water.to_utm(geom, epsg) - site_xy
    d = float(np.hypot(pts[:,0],pts[:,1]).min())
    assert abs(d - o.nearest_m) < 5.0, f"{o.id}: geometry {d} vs metric {o.nearest_m}"
```

Alpha will pass (500~500), Beta fail (500 vs 100) → red ✓.

Also assert set of ids has 2 entries (sanity, passes).

Also `result["water_count"] == 2`.

Hmm: does to_objects keep id? test_pack uses obj.water_mouth... assume .id exists (cli cmd_water uses o.id ✓).

Also `_measure_water` needs `measured["grid_macro"]` key ✓ and uses `measured["x0"], measured["y0"]` for site_xy ✓.

r = SimpleNamespace(lat=..., lon=...). ✓

One more: measure_water signature: (lat, lon, *, epsg, grid=None, site_xy, radius_m...) — _measure_water calls water.measure_water(r.lat, r.lon, epsg=epsg, grid=grid, site_xy=site_xy, radius_m=8000) ✓.

Also fetch_raw inside measure_water: cache hit via patched CACHE_DIR ✓ (module-global read at call time inside _cache_path ✓).

Also note: `fetch_raw` checks `path.exists()` first ✓ offline.

Also GEOSITE_OFFLINE not set; fine.

Now DemGrid import: from geosite.dem import DemGrid; affine import.

Let me also double check test 9 asymmetric valley geometry vs existing helper style: they pass site_xy = np.array([g.data.shape[1]*25.0, g.data.shape[0]*25.0]) = center (3525,3525) for n=141,res=50 → n*res/2 = 3525. ✓ I'll mirror.

exit (0,0) rel → abs (3525,3525); xx at that point: xs centers from 25..7025; abs x 3525 → col index (3525-?)... their grid xs = (arange(n)+0.5)*res - n*res/2 → -3525..3475? (140.5*50=7025-3525=3500). Hmm xs = centers - 3525 → -3500..3500. So abs x = 3525 corresponds to xx=0 ✓ (cell center 3525 → xs value 0? xs[i] = (i+0.5)*50 - 3525; xx=0 at i=70.5 — not a center; nearest center 3525→ xs= -25 or +25... z=max(0,±25)*tan10 small. Fine, z0≈4.4 or so. Then side +x: z at d: xx = d (approx) → z-z0 ≈ d*tan10 - 4.4; at d=150: 26.4-4.4=22 >20 ✓ half=150. d=100: 17.6-4.4=13.2 <20 ✓. Good still slope at 150. top up to d=3000: 529-4.4. enclosure ≈ 524.6/1575 = 0.333. fine.

Side -x: xx negative → z=100 → z-z0 = -4.4 <20 → capped, half=3000, top stays max(..., -4.4)=0? top starts 0.0, max(0, -4.4)=0 ✓.

width = 3150 ✓ capped_sides 1 ✓ confidence low ✓ closure not None ✓.

Hmm z0: point_value at exact center — depends on DemGrid.point_value interpolation; either neighbor cell gives ±25 → fine.

Test 10 V-valley: reuse their _valley_grid(30.0) — copy helper. assert closure_confidence=="high", closure_index>=0.7, width_capped False.

Also enclosure>=0.2 → high ✓ (enclosure ~34).

Now assemble file. Imports: numpy, pytest, SimpleNamespace, json, math, Transformer, Affine, DemGrid, geo?, water, cli.

For mountain names test I need geo.mountain_name? I assert literal "卯"/"酉". Keep literals.

Also test 7 check: in_bearing computed as atan2(upstream[0], upstream[1]) — atan2(x,y) → bearing from north ✓. upstream east (2000,0) → atan2(2000,0)=90° → 卯 ✓ (assuming standard mapping; README example consistent).

Write bugs.json with the 4 red tests.

Also double-check test 1 red-ness: is there any chance code returns False? Path from (0,0): samples k/160... does any sample land in wall? Wall x 11400-11700, y 8300-8700. Line y = 8500*x/16500 → at x in [11400,11700], y in [5854,6006] — no. ✓ True. Red.

But also — wait, `_line_of_sight` end = mouth coords; mouth["_x"] = x_abs = exit_pt + site_xy where exit_pt rel (8000, 0) → abs (16500, 8500) ✓ (site_xy = (8500,8500)).

Hmm site_xy for test 1: SITE_XY from lat/lon — arbitrary real UTM, not (8500,8500)! I define geometry relative: abs = SITE_XY + rel. But grid must cover those abs coords. So build grid around SITE_XY: offset grid so that SITE_XY is at its "center-ish". Simpler: choose grid affine with xoff = SITE_XY[0]-8500... Let me define local frame: let u = abs - SITE_XY (rel). I want grid covering rel [-2000, 19000]×[-2000,19000]? Earlier design had site at (8500,8500) within 0..17000 grid. Just shift: grid covers rel x from -8500 to 8500+? Let's redo cleanly in rel coordinates:

Site at rel (0,0). River rel y=0, x from -5000 to 9000. Mouth rel (8000,0). Wall rel x [3000,3300], y [-200,200] (between site and mouth). Grid must cover: river x -5000..9000; mouth profiles at rel (8000,0) perp ±y to ±3000 → y -3000..3000 at x=8000; LOS true path x 0..8000; wrong path (0,0)→(8000,0)?? wait wrong path start (0,0) — that's rel origin = site! Hmm: code start = np.zeros(2) interpreted as abs coords. If grid is built in abs frame, (0,0) abs is somewhere far. For the bug to manifest as I described, (0,0) abs must be inside grid. So grid must include abs (0,0) AND the site region. Fine: build grid covering abs from min(...) to max(...): rel range x -5000..9000 → abs SITE_XY[0]-5000 .. +9000; also need abs (0,0) inside → SITE_XY ≈ (620000, 5710000) huge — grid covering from 0 to 620000 at 50m res = impossible!

Oops. So point_value(0,0) abs → way outside grid → nan → z0 nan → return None → outflow_visible None. Expected False → still red (None ≠ False), and bug stands (start point wrong). But maybe better test design: make the bug show as None vs False — assertion `metric.outflow_visible is False` fails with None. Fine, still red. But is it possible point_value(0,0) doesn't nan but wraps? Unknown DemGrid impl. Either way ≠ False presumably... unless point_value clamps to nearest valid cell → z0 = corner value 100, and path from (0,0) to (16500... wait now mouth abs = SITE_XY+(8000,0) ≈ (628000,...). Path from (0,0) to (628000, 5710000) — samples mostly outside grid → nan → skipped (`continue`) → only near-end samples valid... near end, terrain 100, threshold interp → not blocked → True. Or if all intermediate nan → returns True. Either way True ≠ False → red ✓.

Alternatively design so that (0,0) is inside grid: place site near origin in UTM? UTM coords can't be near 0 for lat 51. But I could skip lat/lon realism: use epsg 32630 with arbitrary site_xy small, e.g., site_xy = (8500,8500) — but site_xy must equal transform of (lon,lat) passed... measure_feature uses lat/lon only for tides.status(n_lon,n_lat) — I can pass lat/lon inconsistent with site_xy! measure_feature(lat, lon, ...) — lat/lon used only for tide lookup. site_xy independent. So set site_xy = (8500,8500) directly, lat/lon = 51.5/-0.1 (for tidal only). 

So test 1: site_xy=(8500,8500); grid 0..17000 (n=340,res=50) affine Affine(50,0,0,0,-50,17000); river abs y=8500 x 3500..17500; wall abs x [11400,11700] y [8300,8700] z 200; base 100. (0,0) inside grid ✓ z=100. mouth abs (16500,8500) ✓. All good as originally designed. And other tests similarly can use site_xy=(8500,8500) with grid 0..17000 — consistent. For grid-None tests site_xy arbitrary e.g. (8500,8500) too; coords built as abs UTM then converted to lonlat via TR_I (roundtrip fine even if location unrealistic).

Simplify: XY0 = np.array([8500.0,8500.0]) everywhere; helper ll(pts) = inverse transform.

Test 5 grid same 0..17000, z=100+0.01*xx, river abs (4500,8500)→(12500,8500) ✓ (as designed).

Test 4: needs lat/lon for cache key & fetch; site_xy = TR_F.transform(lon,lat) real. Keep real coords there. ✓

Test 2/3 ring: site_xy = XY0; ring abs = XY0 + helper + (0,1200). ✓

Test 7/8/hidden/tidal: site_xy = XY0, coords abs = XY0 + rel → lonlat.

Good. Also in test 1, feature coords lonlat from abs UTM — to_utm forward recovers abs ✓.

Double-check test 1 `_crossings_with_circle` for in_radius 2000: rel line y=0 x -5000..9000: crossings at ±2000 ✓ both within range.

Also `_water_mouth` grid.point_value at profile points: x=16500, y 5500..11500 — within 0..17000 ✓. And z0 at (16500,8500) ✓.

Wall effect on mouth profiles? x=16500 not in [11400,11700] ✓.

Also check dem regression in test 1: window abs x 6500..10500 y 8500 → z=100 constant → slope 0, resid 0 → noise 0→0.5, snr 0 → rule 5 ✓ (doesn't matter).

Also `_detect_loop` test1: straight → None ✓.

Now potential issue: `measure_feature` early return if nearest_m > meso_radius (8000): test1 nearest 0 ✓; test2 1200 ✓; test8 arcB 2000 ✓.

Test 8 arc A nearest 1000 ✓.

Write code.

Also `MergedLine` constructor positional: (key, name, kind, coords, ways, hidden, hidden_share=None). ✓

measure_feature signature: (feature, *, site_xy, lat, lon, epsg, grid, in_radius_m=2000, meso_radius_m=8000). ✓

Let me now also double check rule-2 test: kind "river" (not canal etc.) ✓; explicit_dir none; tide True → rule 2 ✓.

Edge: `tide = tides.status(tags, feature.name, n_lon, n_lat)` — feature.name for MergedLine ✓.

Final check test 7 reversal: f1 coords rel [(5000,0),(4500,0),...,(-5000,0)] — 21 pts. crossings iteration order: segments from x=5000 down; first crossing encountered at x=+2000 ✓ upstream (flow toward end=west) = cross[0] = east point → in=卯, out=酉 ✓. f2 reversed coords → in=酉, out=卯 ✓.

But wait flow_chosen for grid None: dem None → rule 5, flow_chosen = flow_osm = "downstream_toward_end" ✓ (direction along drawing).

Assertion: for f1: in_mountain=="卯" and out_mountain=="酉"; f2 opposite. If mountain naming differs, red wrongly — accept risk (standard 24-mountain ring, README uses 子 north-centered).

Now write everything.

bugs.json keys must match test names.

Also make sure no test name collisions with existing ones.

File:

```python
"""..."""
import json, math
from types import SimpleNamespace
import numpy as np
import pytest
from pyproj import Transformer
from affine import Affine

from geosite import cli, water
from geosite.dem import DemGrid
from geosite.water import MergedLine

EP = 32630
TR_F = Transformer.from_crs("EPSG:4326", f"EPSG:{EP}", always_xy=True)
TR_I = Transformer.from_crs(f"EPSG:{EP}", "EPSG:4326", always_xy=True)
XY0 = np.array([8500.0, 8500.0])
LAT, LON = 51.50, -0.10

def ll(xy):
    xs = [p[0] for p in xy]; ys = [p[1] for p in xy]
    lons, lats = TR_I.transform(xs, ys)
    return [(lo, la) for lo, la in zip(lons, lats)]

def line(name, rel_pts, kind="river", tags=None, hidden=False, hidden_share=None, key=None):
    xy = XY0 + np.asarray(rel_pts, dtype=float)
    return MergedLine(key or f"osm-{name}-{kind}", name, kind, ll(xy), len(xy), hidden, hidden_share)

def measure(f, grid=None, site_xy=XY0):
    return water.measure_feature(f, site_xy=np.asarray(site_xy, dtype=float), lat=LAT, lon=LON, epsg=EP, grid=grid)
```

Wait: measure_feature positional feature then keyword-only. ✓

Grid helper:

```python
def grid_from_fn(fn, n=340, res=50.0, x0=0.0, y0=17000.0):
    xs = x0 + (np.arange(n)+0.5)*res          # not used directly
    ...
```

Simpler per test build:

```python
def make_grid(fn, n=340, res=50.0, origin=(0.0, 17000.0)):
    xs = origin[0] + (np.arange(n) + 0.5) * res
    ys = origin[1] - (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx, yy).astype("float32")
    tr = Affine(res, 0, origin[0], 0, -res, origin[1])
    return DemGrid(z, tr, f"EPSG:{EP}", res)
```

Check DemGrid signature from tests: DemGrid(data, Affine(...), "EPSG:32630", res) ✓.

Test LOS:

```python
def test_outflow_visibility_blocked_by_ridge():
    # Требование (README): «Видимость ухода воды — прямая видимость по рельефу
    # из точки [участка] с глазом 2 м». Хребет между участком и точкой выхода
    # должен дать outflow_visible = False.
    def z(xx, yy):
        base = np.full_like(xx, 100.0)
        wall = (xx >= 11400) & (xx <= 11700) & (yy >= 8300) & (yy <= 8700)
        return np.where(wall, 200.0, base)
    g = make_grid(z)
    river = [(x, 0.0) for x in range(-5000, 9001, 250)]
    f = line("Ridgebrook", river)
    m = measure(f, grid=g)
    assert m.water_mouth is not None
    assert m.outflow_visible is False
```

Hmm: mouth flat_valley → closure None; mouth dict present ✓.

Wait — but mouth is computed before visible; visible uses mouth.pop("_x") — fine.

One concern: `_water_mouth` returns None if norm<1e-6 — flow_pt = pts[i] where i clamp(nearest_seg,1,len-2); nearest_seg for river y=0: nearest point (0,0) rel, segment index ~20. pts[i]=(0,0)rel? rel pts at x=-5000+250k; x=0 at k=20 ✓ pts[20]=(0,0). flow_dir=(8000,0) ✓.

Test bend_kind:

```python
def _ring_pts():
    pts=[]; a=0.0
    while a<=360: rad=math.radians(a); pts.append((1200*math.sin(rad), 1200*(1-math.cos(rad)))); a+=6
    pts.append((125.0,-125.0)); return np.array(pts)

def test_bend_kind_loop_requires_site_inside():
    # Требование (README, таблица воды): петля — только при ratio ≥ 3 И участок
    # внутри контура (site_inside); иначе bend_kind: bend. Участок снаружи кольца.
    ring = _ring_pts() + np.array([0.0, 1200.0])   # центр кольца в (0, 2400) от участка
    f = line("Ringbrook", ring)
    m = measure(f)
    assert m.loop is not None          # геометрически петля есть
    assert (m.site_position or "").startswith("outside")
    assert m.bend_kind == "bend"       # участок не внутри контура
```

Check: ring helper centered (0,1200); +1200 → center (0,2400) ✓ site outside.

site_position: _site_position(ring_rel, mid, far): point_in_poly(0,0) → false → outside based on dot(-mid, bulge). Whatever, startswith outside — their passing test asserts outside too for a similar config ✓.

test_loop_report_includes_site_inside:

```python
    m = measure(f)
    assert m.loop is not None
    assert "site_inside" in m.loop
```

README names field site_inside; golden test reads loop.site_inside.

Test water_geometry:

```python
def test_water_geometry_matches_ids(tmp_path, monkeypatch):
    # Требование (cli._measure_water, W7): геометрия в water.geojson keyed тем же id,
    # что в пакете — координаты должны соответствовать своему водотоку.
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path)
    payload = {"elements": [
        overpass_way(1, "Alpha", [(XY0r...)])}
```

Hmm here site real: site_xy = np.array(TR_F.transform(LON, LAT)). Rivers rel to that: Alpha y=+500, Beta y=+100, x -3000..3000 step 500. abs = site_xy + rel. ll() helper uses XY0 — generalize ll to take abs pts. I'll make ll take abs pts and a rel helper.

```python
def overpass_way(fid, name, abs_xy):
    return {"type":"way","id":fid,"tags":{"waterway":"river","name":name},
            "geometry":[{"lat":la,"lon":lo} for lo,la in ll(abs_xy)]}
```

cache write:

```python
    path = water._cache_path(LAT, LON, 8000)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))
    r = SimpleNamespace(lat=LAT, lon=LON)
    measured = {"grid_macro": None, "x0": float(site_xy[0]), "y0": float(site_xy[1])}
    result = cli._measure_water(r, measured, EP)
    assert result.get("water_count") == 2
    for o in result["water"]:
        geom = result["water_geometry"][o.id]
        pts = water.to_utm(geom, EP) - site_xy
        d = float(np.hypot(pts[:,0], pts[:,1]).min())
        assert abs(d - o.nearest_m) <= 5.0, f"{o.id}: геометрия на {d:.0f} м, метрика {o.nearest_m} м"
```

Note _measure_water also computes water_geometry via zip — also uses `water.merge_by_name(features)` again. fine.

Wait: `_measure_water` catches exceptions from fetch_raw only. measure_water inside could raise? _resolve_tidal_by_reach: pending empty → return. ok.

Also `result["water"]` order = metrics order (Beta first). ids: "osm-Alpha-river"/"osm-Beta-river" (MergedLine key). to_objects presumably keeps id ✓.

Potential wrinkle: Beta at 100m — nearest_m exactly ~100 ✓; Alpha 500 ✓.

Test flow rule 4:

```python
def test_flow_conflict_dem_vs_osm_is_rule4_low():
    # Требование (README): направление течения — уклон рельефа регрессией (±2 км);
    # при расхождении OSM и рельефа — правило 4, уверенность low, оба направления записаны.
    g = make_grid(lambda xx, yy: 100.0 + 0.01 * xx)
    f = line("Conflictbrook", [(x, 0.0) for x in range(-4000, 4001, 250)])
    m = measure(f, grid=g)
    assert m.dem_slope_m_per_km is not None and m.dem_slope_m_per_km > 0
    assert m.flow_dem_dir == "downstream_toward_start"
    assert m.flow_osm_dir == "downstream_toward_end"
    assert m.flow_rule == 4 and m.flow_confidence == "low"
```

Hmm: rising toward +x abs; rel = abs - XY0; slope in rel same +. dem_slope>0 → downstream_toward_start ✓.

Wait — the river abs y = XY0[1] = 8500 ✓ within grid.

Also check make_grid default n=340 covers 0..17000, river x 4500..12500 ✓.

Test tidal null & rule2 & culvert & in/out & bends — grid None.

```python
def test_tidal_null_when_no_data():
    # Требование (README): нет ни тега tidal, ни записи в таблице — tidal: null, без догадок.
    f = line("Qz Unknown Brook 99", [(-500,0),(0,0),(500,0)])
    m = measure(f)
    assert m.tidal is None and m.tidal_source is None

def test_tidal_tag_osm_decides_rule2():
    # Требование (README): приливная река — решает OSM (правило 2, уверенность medium).
    f = line("Tidalbrook", [(-500,0),(0,0),(500,0)], tags={"tidal":"yes"})
    m = measure(f)
    assert m.tidal is True and m.tidal_source == "osm_tag"
    assert m.flow_rule == 2 and m.flow_confidence == "medium"
    assert m.flow_chosen == "downstream_toward_end"
```

Hmm wait: tags param in my `line` helper — MergedLine has no tags field! measure_feature reads getattr(feature,"tags",{}) → {} always. So tags can't be passed via MergedLine! For tidal tag test I need tags. Options: create a simple object with attrs:

```python
class FakeLine:
    def __init__(self, key, name, kind, coords, tags=None, hidden=False, hidden_share=None):
        ...
```

measure_feature uses: feature.coords, feature.name, feature.kind, getattr(feature,"tags",{}), getattr(feature,"hidden",False), feature.hidden_share, getattr(feature,"key",None). Make FakeLine with all. Use FakeLine everywhere instead of MergedLine. Simpler.

Also is_hidden(tags) check in measure_feature: hidden = feature.hidden or is_hidden(tags) ✓.

Culvert test: FakeLine tags {"tunnel":"culvert"} → kind "culvert" ✓.

Rewrite helper:

```python
class FakeLine:
    def __init__(self, name, rel_pts, kind="river", tags=None, hidden=False, hidden_share=None):
        self.key = f"osm-{name}-{kind}"
        self.name = name; self.kind = kind
        self.coords = ll(XY0 + np.asarray(rel_pts, float))
        self.tags = tags or {}; self.hidden = hidden; self.hidden_share = hidden_share
```

In/Out test:

```python
def test_in_out_mountains_follow_flow_direction():
    # Требование (README): 來水/去水 — азимуты входа и выхода из круга 2 км по течению.
    east_first = FakeLine("Flipbrook", [(x,0.0) for x in range(5000,-5001,-500)])
    west_first = FakeLine("Flipbrook", [(x,0.0) for x in range(-5000,5001,500)])
    m1 = measure(east_first); m2 = measure(west_first)
    assert m1.in_mountain == "卯" and m1.out_mountain == "酉"
    assert m2.in_mountain == "酉" and m2.out_mountain == "卯"
```

Wait: east_first drawn from east: flow toward end = westward. crossings along line: first at x=+2000 (east side). upstream = cross[0] = east → in_bearing = 90° → 卯 ✓ out=酉 ✓.

Hmm but check `_crossings_with_circle` returns crossing points; upstream,downstream = (a,b) if flow_chosen != "downstream_toward_start" else (b,a). flow_chosen = "downstream_toward_end" → upstream=a=cross[0]=east ✓.

inner/outer test:

```python
def test_bend_inner_outer_relative_to_site():
    # Требование (README): inner — участок внутри изгиба (центр кривизны со стороны
    # участка), outer — снаружи.
    a = np.degrees(np.arange(0, 25) * 5.0)  # 0..120 шаг 5
    arc_in = [(1000*math.cos(math.radians(t)), 1000*math.sin(math.radians(t))) for t in a]
    m_in = measure(FakeLine("Inbend", arc_in))
    assert m_in.bend == "inner" and m_in.curvature_radius_m == pytest.approx(1000, abs=1)
    arc_out = [(3000 + 1000*math.cos(math.radians(t)), 1000*math.sin(math.radians(t)))
               for t in np.arange(160, 201, 2.0)]
    m_out = measure(FakeLine("Outbend", arc_out))
    assert m_out.bend == "outer" and m_out.curvature_radius_m == pytest.approx(1000, abs=1)
```

arc_out rel: circle centered (3000,0) r 1000, angles 160..200 → points near (2000,0) ✓ nearest ~2000.

Check circumcenter for arc_in at i: nearest_seg — all segments equal distance 1000ish; argmin picks some; triple not collinear ✓ center = origin ✓ to_center=-pts[i], to_site=-pts[i] cos=1 inner ✓.

arc_out: nearest seg near angle 180: point (2000,0). i clamp; triple around → center (3000,0) ✓ to_center=(1000,0), to_site = (-2000,0) → cos=-1 → outer ✓.

Also _detect_loop arc_in len 25>20: ratio ~1.2 <1.5 → None ✓; arc_out len 21: along = 1000*40°rad=698<1500 → no candidates → None ✓.

Culvert:

```python
def test_hidden_water_kind_culvert():
    # Требование (README): culvert/covered/underground → kind: culvert (скрытая вода).
    f = FakeLine("Fleetbrook", [(-600,0),(-300,0),(0,0),(300,0),(600,0)], tags={"tunnel":"culvert"})
    m = measure(f)
    assert m.kind == "culvert"
```

Mouth tests:

```python
def _asym_grid():
    n, res = 141, 50.0
    xs = (np.arange(n)+0.5)*res - n*res/2
    ys = (np.arange(n)+0.5)*res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.maximum(xx, 0.0)*math.tan(math.radians(10.0))
    return DemGrid(z.astype("float32"), Affine(res,0,0,0,-res,n*res), "EPSG:32630", res)

def test_mouth_one_side_capped_flags_and_low_confidence():
    # Требование (docs/calc/water_mouth.md): одна сторона упёрлась в предел 3 км →
    # width_capped: true, уверенность low; closure_index при этом остаётся числом.
    g = _asym_grid()
    m = water._water_mouth(g, np.array([0.0,0.0]), np.array([0.0,-100.0]),
                           np.array([g.data.shape[1]*25.0, g.data.shape[0]*25.0]))
    assert m["capped_sides"] == 1 and m["width_capped"] is True
    assert m["closure_index"] is not None
    assert m["closure_confidence"] == "low"
    assert m["width_m"] == pytest.approx(3150, abs=1)
```

V-valley high confidence:

```python
def test_mouth_v_valley_confidence_high():
    # Требование (docs/calc/water_mouth.md): enclosure ≥ 0.2 → уверенность high.
    g = _valley(30.0)
    m = water._water_mouth(...)
    assert m["closure_index"] >= 0.7
    assert m["closure_confidence"] == "high"
```

Copy _valley_grid from their tests.

Now — one worry on test 4: does `_measure_water` reference `measured["grid_macro"]` before measure_water? `grid = measured["grid_macro"]` ✓. Also uses `np` — cli imports numpy ✓.

Also `water_pack.to_objects` — metrics with grid None fields fine.

Also note `_measure_water` computes `result["water_geometry"]` via zip over `metrics` and list comprehension over merge_by_name(features) — features from parse_features(payload) — I must ensure merge order: groups dict insertion order = feature order: Alpha id1 first ✓.

Also both rivers within `near` (<3000) ✓ confluences none.

Also `flow_convention_share(features, None, epsg)` → grid None → None ✓.

OK. Also potential: `parse_features` for relation etc. — none.

One more possible failure in test 4: `water.to_utm(geom, EP)` geom is list of (lon,lat) ✓.

Also tolerance: nearest_m rounded 0.1; d computed from coords — same geometry → equal within rounding ✓ (Alpha passes; Beta gets Alpha's geom → 500 vs 100 → fail) ✓ red.

Now double-check test 2's `measure(f)` — grid None → mouth None; also `_detect_loop` needs len(pts)>20: ring 62 ✓.

Also in test 2/3, ring rel coords: nearest_m = min distance = 1200 ✓.

Also for ring: `straight_at_site` etc irrelevant.

One more check on `_detect_loop` for ring rel (center (0,2400)): candidates: pairs across ring: along up to ~7540 (circumference 2π·1200=7540), gap: e.g., points diametrically opposite: gap 2400 > near_m 2000 → excluded; near-diameter gap ≤2000: along large → ratio high. Their passing test with center at origin had same geometry → is_loop True ✓ translation invariant ✓.

site_position for outside: point_in_poly(0,0, ring) false ✓.

Now the `mountain` key in loop uses mid bearing — fine.

Now bugs.json:

{
 "test_outflow_visibility_blocked_by_ridge": "...",
 "test_bend_kind_loop_requires_site_inside": "...",
 "test_loop_report_includes_site_inside": "...",
 "test_water_geometry_matches_ids": "..."
}

Also reconsider whether test_mouth asym: z0 = point_value(3525,3525): xx at that cell = ±25 → z = 100+25*0.176=104.4 or 100-? xx could be -25 → z=100. Then side +x: at d, xx = 3525±... profile abs x = 3525 + d... wait perp is x-direction? flow_dir = exit - flow_pt = (0,0)-(0,-100) = (0,100) → perp = (-100,0)/norm = (-1,0). sign 1 → x decreasing! Hmm: perp = [-flow_dir[1], flow_dir[0]] = [-100, 0] → normalized (-1,0). sign=1 → x = 3525 - d (flat side), sign=-1 → x = 3525 + d (rising side). So side order swapped: half_widths[0]=flat capped 3000, hills[0]=0; side 2 rising half=150 top 529. width still 3150 ✓ capped_sides 1 ✓. left_hill 0, right 529. enclosure = 264.5/1575=0.168 → confidence: capped>0 → low ✓ closure = 0.168/1.168 = 0.144 not None ✓.

Wait z0: rising side z at d: xx = 3525+d → cell xx value ≈ d → z-z0 = d*tan10 - z0offset. z0 = 100 + max(0,xx0)*tan10 where xx0 ≈ ±25 → up to 4.4. At d=150: 26.4 - 4.4 = 22 > 20 ✓; at d=100: 17.6-4.4=13.2 ✓. But if z0 cell picked xx=+25 (z=104.4): d=150: 26.4-4.4=22 ✓ still. OK.

Actually interpolation: point_value likely bilinear; xx at exactly 3525 → between centers 3500 and 3550 → xx values -25 and +25 → z interp = 102.2. Then d=150: z at xx=175? abs x = 3525+150=3675 → xx=150 → z=126.4 → diff 24.2>20 ✓; d=100: xx=100 → 117.6-102.2=15.4<20 ✓. Good.

V-valley test: z = 100+|xx|*tan30; z0 at center: xx=0 → 100 (interp between ±25: 114.4? |±25|*0.577=14.4 → z=114.4 both sides → z0=114.4). d=50: z-z0 = (75-25)*0.577? xx at 3525±50 → 50 → z=100+50*0.577=128.9 → diff 14.4 <20; d=100: xx=100 → 157.7-114.4=43.3>20 → half=100. Their existing test passes with closure ≥0.7 ✓. top to 3000: (3500-25)*0.577≈2008; enclosure ≈ 2008/100=20 → high ✓.

Now write final code carefully.

Also import math in test file ✓.

One more consideration: tests must not depend on network — all offline ✓ (cache trick writes file; measure_feature never fetches).

Also cli import pulls geocode? cli imports .geocode inside functions ✓ top-level imports geo, terrain, water, water_pack, models — terrain imports rasterio? Probably; environment has deps ✓.

Write final answer.<<<FILE test_model.py
"""Проверка обещаний документации модулям water/cli (рельеф не трогаем — он покрыт).

Тесты офлайн: сеть не используется, OSM подаётся через кеш/прямые объекты.
Красные тесты соответствуют записям в bugs.json.
"""

import json
import math
from types import SimpleNamespace

import numpy as np
import pytest
from affine import Affine
from pyproj import Transformer

from geosite import cli, water
from geosite.dem import DemGrid

EP = 32630
TR_F = Transformer.from_crs("EPSG:4326", f"EPSG:{EP}", always_xy=True)
TR_I = Transformer.from_crs(f"EPSG:{EP}", "EPSG:4326", always_xy=True)
XY0 = np.array([8500.0, 8500.0])   # условный «абсолютный» UTM для синтетики
LAT, LON = 51.50, -0.10


def ll(abs_xy):
    xs = [float(p[0]) for p in abs_xy]
    ys = [float(p[1]) for p in abs_xy]
    lons, lats = TR_I.transform(xs, ys)
    return [(lo, la) for lo, la in zip(lons, lats)]


class FakeLine:
    """Минимальный объект с атрибутами, которые читает water.measure_feature."""

    def __init__(self, name, rel_pts, kind="river", tags=None, hidden=False, hidden_share=None):
        self.key = f"osm-{name}-{kind}"
        self.name = name
        self.kind = kind
        self.coords = ll(XY0 + np.asarray(rel_pts, dtype=float))
        self.tags = tags or {}
        self.hidden = hidden
        self.hidden_share = hidden_share


def measure(f, grid=None, site_xy=XY0):
    return water.measure_feature(f, site_xy=np.asarray(site_xy, dtype=float),
                                 lat=LAT, lon=LON, epsg=EP, grid=grid)


def make_grid(fn, n=340, res=50.0, x_origin=0.0, y_top=17000.0):
    xs = x_origin + (np.arange(n) + 0.5) * res
    ys = y_top - (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = fn(xx, yy).astype("float32")
    return DemGrid(z, Affine(res, 0, x_origin, 0, -res, y_top), f"EPSG:{EP}", res)


# --- видимость ухода воды ---

def test_outflow_visibility_blocked_by_ridge():
    # Требование (README, «Видимость ухода воды»): прямая видимость по рельефу
    # ИЗ ТОЧКИ УЧАСТКА с глазом 2 м. Хребет между участком и точкой выхода,
    # но не на других линиях, должен дать outflow_visible = False.
    def z(xx, yy):
        wall = (xx >= 11400) & (xx <= 11700) & (yy >= 8300) & (yy <= 8700)
        return np.where(wall, 200.0, 100.0)

    g = make_grid(z)
    f = FakeLine("Ridgebrook", [(x, 0.0) for x in range(-5000, 9001, 250)])
    m = measure(f, grid=g)
    assert m.water_mouth is not None
    assert m.outflow_visible is False, (
        f"outflow_visible={m.outflow_visible!r}: хребет на прямой «участок→врата» не заслонил выход")


# --- петля и bend_kind ---

def _ring_pts():
    pts, a = [], 0.0
    while a <= 360.0:
        rad = math.radians(a)
        pts.append((1200.0 * math.sin(rad), 1200.0 * (1.0 - math.cos(rad))))
        a += 6.0
    pts.append((125.0, -125.0))
    return np.array(pts)


def test_bend_kind_loop_requires_site_inside():
    # Требование (README, таблица воды): «петля — только при ratio ≥ 3 И участок
    # внутри контура (site_inside), иначе bend_kind: bend». Участок стоит СНАРУЖИ кольца.
    ring = _ring_pts() + np.array([0.0, 1200.0])   # центр кольца в 2400 м от участка
    m = measure(FakeLine("Ringbrook", ring))
    assert m.loop is not None, "петля как свойство русла должна быть найдена"
    assert (m.site_position or "").startswith("outside")
    assert m.bend_kind == "bend", (
        f"bend_kind={m.bend_kind!r}: участок вне контура, петлёй это считать нельзя")


def test_loop_report_includes_site_inside():
    # Требование (README): у петли сообщается, лежит ли участок внутри контура —
    # поле называется site_inside (его же читает tests/test_golden.py).
    ring = _ring_pts() + np.array([0.0, 1200.0])
    m = measure(FakeLine("Ringbrook", ring))
    assert m.loop is not None
    assert "site_inside" in m.loop, f"в loop нет site_inside: {sorted(m.loop)}"


# --- направление течения ---

def test_flow_conflict_dem_vs_osm_is_rule4_low():
    # Требование (README): направление течения — регрессия уклона рельефа по длине;
    # при расхождении OSM и рельефа — уверенность low, оба направления записаны.
    g = make_grid(lambda xx, yy: 100.0 + 0.01 * xx)   # рельеф поднимается к концу русла
    f = FakeLine("Conflictbrook", [(x, 0.0) for x in range(-4000, 4001, 250)])
    m = measure(f, grid=g)
    assert m.dem_slope_m_per_km is not None and m.dem_slope_m_per_km > 0
    assert m.flow_dem_dir == "downstream_toward_start"
    assert m.flow_osm_dir == "downstream_toward_end"
    assert m.flow_rule == 4
    assert m.flow_confidence == "low"


def test_tidal_tag_osm_decides_rule2():
    # Требование (README): приливная река — решает OSM (правило 2, уверенность medium).
    f = FakeLine("Tidalbrook", [(-500, 0), (0, 0), (500, 0)], tags={"tidal": "yes"})
    m = measure(f)
    assert m.tidal is True and m.tidal_source == "osm_tag"
    assert m.flow_rule == 2 and m.flow_confidence == "medium"
    assert m.flow_chosen == "downstream_toward_end"


def test_tidal_null_when_no_data():
    # Требование (README): где нет ни тега, ни записи в таблице — tidal: null, без догадок.
    f = FakeLine("Qz Unknown Brook 99", [(-500, 0), (0, 0), (500, 0)])
    m = measure(f)
    assert m.tidal is None
    assert m.tidal_source is None


# --- 來水 / 去水 ---

def test_in_out_mountains_follow_flow_direction():
    # Требование (README): 來水/去水 — азимуты входа и выхода из круга 2 км
    # по выбранному направлению течения; смена направления отрисовки меняет их местами.
    east_first = FakeLine("Flipbrook", [(x, 0.0) for x in range(5000, -5001, -500)])
    west_first = FakeLine("Flipbrook", [(x, 0.0) for x in range(-5000, 5001, 500)])
    m1, m2 = measure(east_first), measure(west_first)
    assert m1.in_mountain == "卯" and m1.out_mountain == "酉"
    assert m2.in_mountain == "酉" and m2.out_mountain == "卯"
    assert m1.in_mountain != m1.out_mountain


# --- обнимает / отворачивается ---

def test_bend_inner_outer_relative_to_site():
    # Требование (README): inner — участок внутри изгиба (центр кривизны на стороне
    # участка), outer — снаружи; радиус кривизны в метрах.
    arc_in = [(1000.0 * math.cos(math.radians(t)), 1000.0 * math.sin(math.radians(t)))
              for t in np.arange(0, 121, 5.0)]                     # окружность вокруг участка
    m_in = measure(FakeLine("Inbend", arc_in))
    assert m_in.bend == "inner"
    assert m_in.curvature_radius_m == pytest.approx(1000.0, abs=1.0)

    arc_out = [(3000.0 + 1000.0 * math.cos(math.radians(t)), 1000.0 * math.sin(math.radians(t)))
               for t in np.arange(160.0, 201.0, 2.0)]              # центр в 3 км в стороне
    m_out = measure(FakeLine("Outbend", arc_out))
    assert m_out.bend == "outer"
    assert m_out.curvature_radius_m == pytest.approx(1000.0, abs=1.0)


# --- скрытая вода ---

def test_hidden_water_kind_culvert():
    # Требование (README): culvert/covered/underground → kind: culvert.
    f = FakeLine("Fleetbrook", [(-600, 0), (-300, 0), (0, 0), (300, 0), (600, 0)],
                 tags={"tunnel": "culvert"})
    assert measure(f).kind == "culvert"


# --- водные врата: уверенность и предел замера ---

def _valley_grid(slope_deg):
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.abs(xx) * math.tan(math.radians(slope_deg))
    return DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EP}", res)


def test_mouth_v_valley_confidence_high():
    # Требование (docs/calc/water_mouth.md): enclosure ≥ 0.2 → уверенность high.
    g = _valley_grid(30.0)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([g.data.shape[1] * 25.0, g.data.shape[0] * 25.0]))
    assert m["closure_index"] is not None and m["closure_index"] >= 0.7
    assert m["closure_confidence"] == "high"


def test_mouth_one_side_capped_flags_and_low_confidence():
    # Требование (docs/calc/water_mouth.md): одна сторона упёрлась в предел 3 км →
    # width_capped: true, уверенность low; closure_index при этом остаётся числом,
    # а ширина = найденная сторона + 3000 м.
    n, res = 141, 50.0
    xs = (np.arange(n) + 0.5) * res - n * res / 2
    ys = (np.arange(n) + 0.5) * res
    xx, yy = np.meshgrid(xs, ys)
    z = 100.0 + np.maximum(xx, 0.0) * math.tan(math.radians(10.0))   # борт только с одной стороны
    g = DemGrid(z.astype("float32"), Affine(res, 0, 0, 0, -res, n * res), f"EPSG:{EP}", res)
    m = water._water_mouth(g, np.array([0.0, 0.0]), np.array([0.0, -100.0]),
                           np.array([n * res / 2, n * res / 2]))
    assert m["capped_sides"] == 1 and m["width_capped"] is True
    assert m["closure_index"] is not None
    assert m["closure_confidence"] == "low"
    assert m["width_m"] == pytest.approx(3150.0, abs=1.0)


# --- геометрия water.geojson (W7) ---

def _overpass_way(fid, name, abs_xy):
    return {"type": "way", "id": fid,
            "tags": {"waterway": "river", "name": name},
            "geometry": [{"lat": la, "lon": lo} for lo, la in ll(abs_xy)]}


def test_water_geometry_matches_ids(tmp_path, monkeypatch):
    # Требование (cli._measure_water, W7): геометрия для water.geojson keyed тем же id,
    # что в пакете — координаты каждого id соответствуют своему водотоку.
    monkeypatch.setattr(water, "CACHE_DIR", tmp_path)
    site_xy = np.array(TR_F.transform(LON, LAT), dtype=float)

    alpha = site_xy + np.array([(x, 500.0) for x in range(-3000, 3001, 500)])
    beta = site_xy + np.array([(x, 100.0) for x in range(-3000, 3001, 500)])
    payload = {"elements": [_overpass_way(1, "Alpha", alpha), _overpass_way(2, "Beta", beta)]}
    path = water._cache_path(LAT, LON, 8000)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload))

    r = SimpleNamespace(lat=LAT, lon=LON)
    measured = {"grid_macro": None, "x0": float(site_xy[0]), "y0": float(site_xy[1])}
    result = cli._measure_water(r, measured, EP)

    assert result.get("water_count") == 2
    assert len(result["water_geometry"]) == 2
    for o in result["water"]:
        geom = result["water_geometry"][o.id]
        pts = water.to_utm(geom, EP) - site_xy
        d = float(np.hypot(pts[:, 0], pts[:, 1]).min())
        assert abs(d - o.nearest_m) <= 5.0, (
            f"{o.id}: геометрия проходит в {d:.0f} м, а метрика говорит {o.nearest_m} м — "
            f"координаты склеены с чужим id")
>>>

<<<FILE bugs.json
{
  "test_outflow_visibility_blocked_by_ridge": "_line_of_sight вызывается со стартом np.zeros(2) в относительных координатах, а конец берётся из mouth['_x'/'_y'] в абсолютных — точка «глаза» не совпадает с участком, видимость считается по другой линии/из чужой точки сетки",
  "test_bend_kind_loop_requires_site_inside": "measure_feature ставит bend_kind='loop' по одному is_loop русла, не проверяя положение участка; по README петля — только при участке внутри контура (site_inside), иначе bend_kind: bend",
  "test_loop_report_includes_site_inside": "в dict петли поле site_inside не пишется (есть только site_position), хотя README и tests/test_golden.py читают loop.site_inside",
  "test_water_geometry_matches_ids": "в cli._measure_water геометрия склеивается через zip(metrics, merge_by_name(features)): metrics отсортированы по nearest_m и отфильтрованы, а список линий — в порядке группировки, поэтому id попадают на чужие координаты"
}
>>>
```
