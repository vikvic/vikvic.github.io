# Two-piece click-together basket

A rectangular draining basket/bowl printed as two halves that click together with no glue. Each half fits the A1 mini bed.

| | |
|---|---|
| Printer | Bambu Lab A1 mini (each half ≤ 176 × 176 × 88 mm) |
| Assembled | ~344 × 176 × 88 mm |
| Walls / floor | Vertical 9 mm slots with 45° pointed tops on the walls; 2.4 mm floor with cross slots |
| Supports | None |
| Print status | Not recorded. Print the latch coupon first (`--coupon`). |
| Origin | Original design |

## Files

- `organic_basket.py`: both halves. `python3 organic_basket.py --coupon` writes the latch test pieces. (The name is from v1's Voronoi pattern, which was replaced.)

## Joint

- **Walls:** a vertical dovetail key on half B drops into a dovetail slot in a post on half A. It locks sideways and against pulling apart.
- **Floor:** 3 jigsaw knobs keep the floor seam closed.
- **Lift-off:** a horizontal cantilever latch arm on each wall (18 mm long, 1.6 → 1.0 mm taper, 1.0 mm hook, ~0.7–0.9% strain) clicks into a pocket. It is printed flat so it flexes along the layer lines. To release, pull the arm tip inward.

## History (chat, Nov 2026)

1. **Vic:** a printable two-piece basket for draining things.
   **Claude:** Voronoi walls with tabs and knobs.
2. **Vic:** halve the height (88 mm); thinner walls (2.4 → 1.2 mm), 20% wider pattern, 20% thinner bands; add an inward rolled rim.
3. Several rounds on the joint:
   - **Vic** rejected snap catches on the wall tabs (the latch sat on only one face).
   - **Vic** rejected a 3-piece centre coupler as wasteful ("still 2 prints at most").
   - **Claude** proposed a dovetail + filament pin.
   - **Vic** asked for a click latch and web research on PLA snap-fits. → dovetail + cantilever latch arm.
4. **Vic:** which pattern is most volume-efficient vs strong?
   **Claude:** compared patterns and recommended vertical slots with pointed tops for the walls and cross slots for the floor. Built that, plus the latch coupon.
5. **Vic:** why not hooks on both sides instead of a dovetail?
   **Claude:** keep the dovetail. Hooks are springs with small contact areas, PLA creeps, and outer hooks would exceed the bed width. Offered a second inside latch arm for redundancy (not built).

## Source & license

Original design. No third-party geometry.
