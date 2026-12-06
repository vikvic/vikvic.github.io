# Faucet deck shelf

Two identical hollow "wings" that straddle the curved deck plate (escutcheon) of a single-handle kitchen faucet. They create a flat, level shelf on top and meet at the faucet body.

| | |
|---|---|
| Printer | Bambu Lab A1 mini (print 2×) |
| Material | **PETG** (wet area) |
| Size per wing | ~140 × 66 × 10 mm, ~18 cm³ (~23 g PETG) |
| Clearances | 2.5 mm side, 1.5 mm top, 3.5 mm around the faucet body |
| Supports | None. Prints top face down. |
| Print status | Not recorded. Print `test_fit_end.stl` first. |
| Origin | Original design |

## Files

- `faucet_deck_shelf.py [--preview]`: key parameters at the top: `PLATE_L`, `PLATE_W`, `PLATE_H`, `BODY_D`, `CLR`, `SLOT_*`, `HEX_*`.

## How it works

The skirt walls stand on the flat sink deck around the plate, not on the plate, so the top is level whatever the dome profile is. The cavity only has to clear the plate. A semicircular notch at the inner end hugs the faucet body. The wing is symmetric, so one STL serves both sides.

## History (chat, Nov 2026)

1. **Vic:** wanted a flat shelf over the faucet's curved deck plate.
   **Claude:** identified the faucet as a Moen Chateau 7425.
2. **Vic:** corrected the brand to Delta.
   **Claude:** re-researched it and settled on a likely Delta Classic 100-DST (51 mm body, 267 mm escutcheon), moderate confidence. v1: solid hollow covers.
3. **Vic:** less material; suggested a hex or vertical-stripe pattern.
   **Claude:** v2: vertical wall slots open at the deck (these also drain water) plus a hex-hole top. ~43% less material.
4. **Vic:** gave his own measurements: 135 mm per half-plate, 55 mm deep, ≥ 5 mm tall. When asked, confirmed these are the plate's dimensions, not the shelf's.
   **Claude:** v3 sized to those numbers. Recommended PETG over PLA and a test print of the end first.

## Source & license

Original design. No third-party geometry.
