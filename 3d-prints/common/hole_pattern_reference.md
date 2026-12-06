# Modeled hole patterns (macro patterns) — reference

Test basis: 120 × 80 × 1.6 mm wall printed upright, 60% open in the hole zone, min strut 2.0 mm, 6 mm solid frame, 1 mm corner radius. Times are PrusaSlicer estimates with A1 mini–like PLA settings (Z-hop on / off). Order is reliable; absolute minutes are approximate.

| Pattern | Hole size @60% open | Holes | Stiffness behavior (in-plane) | Stress at hole edge | Vertical wall, no supports | Time vs solid | Time vs circle | Plastic vs solid | Best use |
|---|---|---|---|---|---|---|---|---|---|
| Solid (no holes) | — | 0 | Full | None | Perfect | baseline (16.3 min) | −51% | baseline (18.5 g) | Fastest print |
| Triangle (alt up/down) | 13.2 mm side | 48 | Stretch-dominated — stiffest (~ρ/3) | Corners (round them) | Down-triangles need flat bridges (~9.7 mm here) | +99% / +70% | −3% | −36% | Load-bearing walls; keep bridges ≤10 mm |
| Circle (hex-packed) | 9.2 mm dia | 54 | Like hex, but thick nodes/thin necks put material where bending peaks | Lowest (Kt ≈ 3, no corners) | Top sags above ~6 mm | +106% / +76% | 0 | −38% | Floors/flat faces; small wall holes; durability |
| Teardrop | 9.1 mm dia | 54 | Like circle | Low | Good (45° tip) | +128% / +94% | +11% | −39% | Circle look on walls, no sag |
| Hex (flat-top) | 6.9 mm across flats | 91 | Bending-dominated — weakest at low density (~1.5ρ³) | Moderate | Short bridge at top; never pointy-top | +137% / +100% | +15% | −39% | Looks; not stiffness |
| Diamond (45°) | 10.1 mm diagonal | 80 | Weak for vertical/horizontal loads (bending), stiff in shear/racking | High at corners unless rounded | Best: every edge 45° | +162% / +120% | +28% | −42% | Easiest no-support printing |
| Voronoi | — | — | Set by the weakest random strut | Varies | Unpredictable overhangs, gap-fill | not tested (slow: many short moves) | — | — | Decorative only |

## Rib width (triangles, 60% open, upright 1.6 mm wall)
| Rib | Triangle side | Flat bridge | Holes | Time | Plastic |
|---|---|---|---|---|---|
| 2.0 mm | 13.2 mm | 9.7 mm | 48 | 32.5 min | 11.8 g |
| 2.4 mm | 15.4 mm | 12.0 mm | 35 | 31.2 min (−4%) | 11.7 g |
| 3.2 mm | 18.6 mm | 15.2 mm | 24 | 28.4 min (−12%) | 11.7 g |
Wider ribs at the same open area = fewer, bigger holes = faster, same plastic, but longer bridges on vertical walls.

## Wall thickness: when holes stop saving plastic (triangles, 2.4 mm ribs, solid version = 2 walls + 15% gyroid)
| Wall thickness | Plastic, holes vs solid | Time, holes vs solid |
|---|---|---|
| 1.6 mm | −36% | +99% |
| 3.0 mm | −15% | +66% |
| 4.0 mm | −6% | +51% |
| 6.0 mm | +11% (holes use MORE) | +62% |
Crossover ≈ 5 mm. Above that, a solid wall with low infill beats holes on both plastic and time.

## Rules
- Holes in a vertical wall roughly double print time; they save plastic only on thin walls (< ~5 mm).
- Solid border 4–6 mm around the part edge and around mounting holes/bosses.
- Fillet hole corners 0.5–1 mm (stress); default 1 mm.
- Vertical walls: make the wall THICKNESS a multiple of line width (each layer's island is rib-width × thickness, thickness is usually the smaller side). Rib width ≥ 2 mm; wider = faster but longer bridges.
- Flat plates/floors: rib width ≈ whole number of lines (2.4–3.2 mm = 6–8 lines) matters more there; with Arachne walls gap fill is mostly avoided anyway.
- At fixed open area and strut width, fewer/larger holes print faster.
- Triangle vs hex stiffness gap grows as walls get more open: ~1.3× at 40% solid, ~5× at 20% solid.

## Why nature uses hexagons but walls shouldn't
| | Bee comb / sandwich-panel core | Holes in a printed wall |
|---|---|---|
| Goal | Least wall material per cell area (honeycomb theorem, Hales 1999) | Stiffness per gram + print time |
| Load direction | Along the cell axis (out-of-plane): walls stretch/compress, stiffness ∝ density | Across the holes (in-plane): struts bend, stiffness ∝ density³ |
| Cost of complexity | Built in parallel; no per-cell overhead | One nozzle; every island costs travel, retraction, accel |
| Slicer equivalent | Honeycomb *infill* (hex prisms along Z) — strong in Z | Modeled hex cutouts — weak in-plane |

Sources: Gibson & Ashby, Cellular Solids (MIT 3.054 notes); Hales, The Honeycomb Conjecture (arXiv math/9906042); OrcaSlicer infill pattern wiki.
