# Butterfly folding squeegee

A squeegee that folds like a butterfly knife. Two handle halves are joined at the top by a link with two pins. Each half carries one PLA blade "wing" with a TPU wiper strip. When stowed, the wings flip 270° into the handle halves and are fully enclosed.

| | |
|---|---|
| Printer | Bambu Lab P2S (wing length 240 mm uses the 256 mm bed) |
| Material | PLA (handles, wings, pins, latch) + TPU (wiper strips) |
| Parts | 15: trays ×2, lids ×2, wings ×2, TPU strips ×2, top links ×2, latch, pins ×4 |
| Supports | None |
| Print status | Not recorded. Print the `fit_test_*` slices first. |
| Origin | Original design (from Vic's sketches) |

## Files

| Script | Output |
|---|---|
| `butterfly_squeegee.py [--preview]` | STL per part + `fit_test_*` slices (handle, wing, strip, pin) |
| `make_squeegee_plates.py [OUT_DIR]` | One Bambu Studio 3MF per P2S plate (PLA plates and a TPU plate). Run after the script above. |
| `butterfly_squeegee_cad.py` | Exact-geometry STEP export (CadQuery/OpenCascade): `butterfly_squeegee_assembly.step` + one STEP per part. Needs `butterfly_squeegee.py` next to it. |

## How it folds

Lift the latch → swing the halves apart (≥ ~36° each) → flip each wing the long way round (270°: down, across, up) into its own half → close the halves → drop the latch. Each wing enters through its half's inner side, so the closed halves cover each other's openings and the TPU edge faces a solid outer wall.

## History (chat, Dec 2026)

1. **Vic:** sketched the concept: orange handles that double as cases, a black blade in two pieces (left/right), green hinge points, "almost like a butterfly knife", maybe 4 pivots. Asked to brainstorm.
   **Claude:** named two problems: (a) a split blade leaves a seam that streaks; (b) wiping pressure pushes the tips the same way they fold. Proposed three concepts: A, a solid handle with 2 pivots and a sliding collar lock; B, Vic's 4-pivot butterfly, with the closed halves trapping the wing roots; C, a one-piece blade with handles swinging over it.
2. **Claude** then developed B with a tapered collar latch, a V tab-and-notch at the centre seam, stop shoulders that take the wiping load off the pins, and a stiffening rib on each wing.
3. **Vic:** how does the collar work when unfolding? And why is the TPU now L-shaped instead of a rectangle on a pivot? He'd pictured swing-down latches.
   **Claude:** agreed on both. Switched to a swing-down over-centre latch and went back to a plain rectangular wing on a pivot.
4. **Vic:** the blades must be hidden inside the handle when folded, so they need to rotate almost 270°.
   **Claude:** confirmed that 270° is what hides the TPU edge. Then over-corrected into a solid one-piece handle with the wings stacked in two layers.
5. **Vic:** "This is no longer butterfly style. Why is the blade body partly inside the handle?"
   **Claude:** acknowledged it had moved the motion into the wings. Re-read the sketches and restored the moving halves.
6. **Final:** butterfly halves + 270° wing flip + swing-down latch, modelled for the P2S, with fit-test slices. Then STEP export: Vic wanted to edit in a CAD tool ("Solid craft", assumed to be SolidWorks). The STEP parts match the STLs to within 0.05% by volume.

## Tuning knobs

`HOLE_FRIC`/`FRIC_SLOT` (friction hinge that holds each wing), `SLOT_CLR` (TPU fit in the wing slot), `TPU_PROUD` (how hard the two strips press together at the seam), `HOLE_ROT`/`HOLE_FIX` (pin fits).

## Source & license

Original design. No third-party geometry.
