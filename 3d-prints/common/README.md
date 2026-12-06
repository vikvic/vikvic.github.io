# Common tools

| File | Purpose |
|---|---|
| `make_bambu_3mf.py` | `python3 make_bambu_3mf.py IN.stl\|IN.npz OUT.3mf NAME` — wraps one mesh as a Bambu Studio project 3MF with per-object print settings. An `.npz` input (vertices, faces, paint mask) adds fuzzy-skin paint on flagged triangles. Env vars: `BRIM_WIDTH`, `SLOW_BOTTOM` (height-range speed modifier; unverified in Bambu Studio). No printer/filament preset embedded: Bambu Studio keeps whatever you have selected. |
| `make_bambu_3mf_multi.py` | `python3 make_bambu_3mf_multi.py OUT.3mf PLATE_NAME a.stl:NameA b.stl:NameB ...` — several STLs as separate objects on one P2S plate. Current settings are tuned for soft TPU pads (built for a pair of DJI Goggles 3 strap pads). |
| `hole_pattern_reference.md` | PrusaSlicer test results comparing triangle, circle, teardrop, hex, diamond and Voronoi wall cut-outs on time, plastic and stiffness. Basis for the triangle default. |

## History

- The first 3MF with print settings came from the sofa-arm-table chat (Nov 2026), when Vic asked for a project file with settings already set instead of setting them by hand in Bambu Studio.
- `make_bambu_3mf.py` was saved during the yoga-ball ring chat, then extended for the under-table basket (fuzzy-skin paint for tape adhesion, brim, slow first layers).
- The multi-object version came from a request to combine two STLs onto one plate (Dec 2026).
- The hole-pattern reference came from an infill discussion. Claude first recommended diamonds; Vic asked why not triangles. Claude then ran slicer tests, which showed triangles printing fastest and stiffest, and Vic changed the default to triangles.

## Caveat

The 3MFs are hand-built to Bambu's format, and Claude could not open them in Bambu Studio to check them. Vic opened the under-table basket 3MF: the height-range speed modifier (`SLOW_BOTTOM`) did not show a Speed tab there, so treat that feature as not working.
