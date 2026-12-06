# Under-table basket (modular, tape-mounted)

An open-top U-shaped basket that mounts under a table with mounting tape. Its flat underside is the tape surface for the next basket, so they stack. Triangle cut-outs in the walls and floor.

| | |
|---|---|
| Printer | Bambu Lab P2S (Textured PEI) |
| Material | PLA |
| Size | 240 × 160 × 80 mm |
| Mounting | Tape only: 2.4 mm inward flanges on top; flat floor strips underneath for the next module |
| Print orientation | Standing on its front open end. Every wall vertical, no supports, bridges < 10 mm. |
| Print status | **Two failed prints** (spaghetti, early and near the bottom). Fixes below are untested. |
| Origin | Original design |

## Files

- `under_table_basket.py`: outputs `under_table_basket.stl` (use orientation), `under_table_basket_print.stl`, and `under_table_basket_print_painted.npz` (fuzzy-skin paint mask for the tape faces). Env: `TRI_SIDE`, `TEXTURE=0/1`.
- 3MF: `BRIM_WIDTH=10 SLOW_BOTTOM=30 python3 ../../common/make_bambu_3mf.py under_table_basket_print_painted.npz basket.3mf "Under-table basket"`.

## History (chat, Nov–Dec 2026)

1. **Vic:** a modular under-table basket, parametric, with the triangle pattern from `common/hole_pattern_reference.md`.
2. Shape corrections from Vic:
   - The front view must be a U (no top plate).
   - Inward flanges 25% thinner (2.4 mm) for tape.
   - The floor flows straight up into 45° lips, with no ledge underneath.
   - No screw holes at all: tape only, so baskets stack.
   - Flanges as wide as the hole-free floor strip below.
   - Two solid side-to-side floor strips for stiffness.
3. **Vic:** wanted the tape faces rough.
   **Claude:** abrasion can't be modelled. Wrote Bambu's per-triangle fuzzy-skin paint into the 3MF for the four tape faces instead (fuzzy skin "None (allow paint)", thickness 0.12, point distance 0.3).
4. **The print spaghettied twice.**
   **Claude:** diagnosed poor bed contact. Flattened the front lip tip (+59% first-layer area) and added a 10 mm brim.
5. **Vic:** can the start be slowed automatically?
   **Claude:** added a 0–30 mm height-range speed modifier.
   **Vic:** Bambu Studio's Layers range panel shows no Speed tab, so the modifier is unverified. Fallback: slow the whole object (outer wall 100, inner 150, infill 150 mm/s).

## Open issues

- Not yet printed successfully. Next attempt: flattened lip + 10 mm brim + slower whole-object speeds.
- The height-range speed modifier probably doesn't work in Bambu Studio.

## Source & license

Original design. No third-party geometry.
