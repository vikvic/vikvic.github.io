# Sofa arm table

A clip that straddles a sofa arm, with a 160 × 160 mm tray hinged on its outer top edge. Deployed, the tray sits level on the clip and reaches ~10 cm toward the seat. Stowed, it flips 270° over the top and hangs flat down the outside of the arm.

| | |
|---|---|
| Printer | Bambu Lab A1 mini |
| Material | PLA (15% gyroid, 3–4 walls) |
| Fits | Arm 46 mm wide with a 10° slope (ceiling of the clip is sloped so the top is level) |
| Parts | `clip_right.stl` or `clip_left.stl`, `tray.stl`, 160 mm of 1.75 mm filament as the hinge pin |
| Supports | None. Clip prints standing on its front end, tray flat. |
| Print status | Not recorded. Print `test_slice_back_right.stl` (12 mm) first. |
| Origin | Original design |

## Files

- `sofa_arm_table.py [--preview]`: writes both clips, the tray and the test slice; runs a fold-collision sweep (0–270°). Parameters: `ARM_W`, `LEG`, `RAISE_PCT`, `TRAY_W`, `SLICE_T`.
- A 3-plate 3MF with print settings (test slice, right clip, tray) was made in the chat; it isn't in this repo. Regenerate with `../../common/make_bambu_3mf.py` if needed.

## History (chat, Nov 2026)

1. **Vic:** fold-down table for his right sofa arm (maybe the left too); U catch for a 4.6 cm, 10°-sloped arm; tray centred over the catch; folds flat against the outside.
   **Claude:** clip + tray + filament-pin hinge. A full-fold collision check found no contact. Flagged two things to check: whether 46 mm is the arm or the clip's outside (assumed the arm), and that a heavy mug at the seat edge will tip the clip inward a few degrees.
2. **Vic:** raise the supports 50% (it touched the sitter's legs) and move the hinge to the middle of the table.
   **Claude:** raised the clip 27.6 mm. Flagged that a middle hinge leaves the outer half of the tray unsupported.
   **Vic:** reverted the hinge move; kept the height.
3. **Vic:** a vertical test slice of the U clip, from its shortest end. → `test_slice_back_right.stl`.
4. **Vic:** the hinge felt weak ("pinch").
   **Claude:** found a thin knuckle-to-clip connection and widened it; re-ran the fold sweep at 0.5° steps.
5. **Vic:** asked about infill and the 45° rule.
   **Claude:** 45° is the printer's overhang limit (unrelated to the arm's 10° slope); infill is a slicer setting, not part of the STL.
6. **Vic:** wanted a 3MF with settings already set.
   **Claude:** built it from Bambu's published A1 mini profiles: the first 3MF-with-settings in this repo's history.

## Source & license

Original design. No third-party geometry.
