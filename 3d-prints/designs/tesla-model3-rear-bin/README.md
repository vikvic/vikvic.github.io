# Tesla Model 3 rear-console bin (remix)

A rebuild of a downloaded Tesla Model 3 rear-console bin. The final versions replace the original's 5 mm infilled walls with a 1.8 mm solid shell, round every edge, and (hex version) cut hex holes in every face. The console-side face keeps the original's exact contour.

| | |
|---|---|
| Printer | **P2S** (240 × 204 × 200 mm; needs a 256 mm bed). Split version for the A1 mini. |
| Material | **PETG** (car interior heat) |
| Plastic (est.) | original ~455 g → rounded ~380 g → hex ~230 g |
| Supports | None. Prints upright, floor on the bed. |
| Print status | Not recorded |
| Origin | Remix of "Tesla Model 3 Trash bin" by arneltec (MakerWorld), CC BY 4.0 |

## Files

| Script | What it does | Status |
|---|---|---|
| `tesla_bin_hex.py OUT.stl [T_WALL] [H] [hex] [strut]` | Rounded thin-wall rebuild with ~460 flat-top hex holes (10 mm across flats, 3 mm struts, 5 mm solid borders) on all faces | **Final** |
| `tesla_bin_rounded.py OUT.stl [T_WALL] [H]` | Rounded thin-wall rebuild, solid walls | Final (solid variant) |
| `tesla_bin_split.py bin.stl OUT_DIR` | Splits the **original** into 4 glue-tab pieces for the A1 mini | Earlier, superseded by P2S |

The rounded and hex scripts are built from signed-distance fields and marching cubes and run on their own; the back-face outline is a table measured from the original mesh. The split script needs the original mesh.

## History

**Split for the A1 mini (Nov 2026)**
1. **Vic:** split the bin into 2 parts with glue tabs.
   **Claude:** showed that 2 parts can't work: no single cut brings 240 × 204 × 200 under 180 mm on every axis. Made 4 pieces instead (centre cut + diagonal cut), with 8 overlap tabs at the centre seam, back-wall tabs and finger joints on the diagonal seam, all printing side-wall-down. Recommended PETG over the file's ABS/ASA, since the A1 mini is open-frame.

**Rebuild for the P2S (Nov 2026)**
2. **Vic:** round all edges, use as little material as feasible, PETG.
   **Claude:** SDF rebuild with 1.8 mm walls, R12 front corners, R10 bottom edges as 45° teardrops (no supports), and half-round wall tops.
3. **Vic:** don't change the back face. It's moulded around the console.
   **Claude:** kept that face exactly: same plane, R10 corners, sharp bottom edge, scooped and eared top outline, checked numerically against the original.
4. **Claude** had left the back wall and base solid to hold crumbs.
   **Vic:** hex holes can go all around; it either won't hold loose trash or will have a bag liner.
   **Claude:** holes on all five faces. Shifted the marching-cubes grid by irrational-ish offsets to fix non-watertight hole edges.

## Source & license

- **Original:** [Tesla Model 3 Trash bin](https://makerworld.com/en/models/37197-tesla-model-3-trash-bin) by **arneltec** on MakerWorld (model 37197). Described as a rear bin, used in a 2023 Model 3. The downloaded 3MF came from print profile 338702 (ABS, 0.24 mm layers, 366 g), not by arneltec; the mesh is arneltec's.
- **License:** Creative Commons Attribution 4.0 (CC BY 4.0), as shown on the model page (checked 2026-12-06). Remixes, redistribution and commercial use are allowed if you:
  - credit arneltec and link the original;
  - link the license: https://creativecommons.org/licenses/by/4.0/;
  - say what you changed. Here: rebuilt as a 1.8 mm rounded shell, back face kept, hex cut-outs, 4-piece split variant.
- **On MakerWorld:** upload it as a remix of model 37197 so the link back is automatic.
- **Your license for this folder:** CC BY doesn't require share-alike, so you can pick any license for your version, as long as the attribution above stays.
- "Tesla" is used only to say what it fits. Don't use Tesla logos.
