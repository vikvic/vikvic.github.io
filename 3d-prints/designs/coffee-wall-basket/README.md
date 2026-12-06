# Coffee bag wall basket

An open-back wall basket for a 12 oz supermarket ground-coffee bag: the wall is the back. Lattice panels, prints upright, no supports.

| | |
|---|---|
| Printer | Bambu Lab A1 mini |
| Material | PLA or PETG |
| Size | 176 wide × 82 deep × 100 tall (70 at the front) |
| Mounting | Two full-height 12 mm flanges, one #8/M4 teardrop hole each, 88 mm up |
| Supports | None |
| Print status | Not recorded |
| Origin | Original design |

## Files (all four are working variants)

| Script | Variant | PLA (est.) |
|---|---|---|
| `coffee_basket.py` | v1, diamond lattice on every panel | ~70 g |
| `coffee_basket_truss.py` | triangular side frames, low front strip, bar floor | ~46 g |
| `coffee_basket_sparse.py` | v1 lattice, 50% sparser (pitch 18.2 → 27.4 mm) | ~62 g |
| `coffee_basket_rounded.py` | sparse + rounded edges (**latest**) | ~61 g |

## History (chat, Nov 2026)

1. **Vic:** minimal material, no back, no supports, printed diagonally on the A1 mini, deep enough for a supermarket coffee bag.
   **Claude:** looked up bag sizes (12 oz bags are 67–76 mm deep) and designed for 76 mm + 4 mm slack. Turned down the diagonal layout: at 82 mm depth, a 45° placement gives 167 mm of width vs 176 mm straight; diagonal only wins below ~73 mm depth (kept as `DIAGONAL = True`). Diamond holes with 45° sides; holes cut by the top rim were shrunk so they keep a pointed top.
2. **Vic:** are the side and front walls needed if they add little strength?
   **Claude:** yes, mainly for printing: a bare top rail has nothing under it until its posts reach it. Strength is secondary. Offered a lighter truss version.
3. **Vic:** wanted the truss. → `coffee_basket_truss.py` (~46 g).
4. **Vic:** back to the lattice, but 50% sparser. → `coffee_basket_sparse.py`.
5. **Vic:** round the corners and edges, still no supports.
   **Claude:** rounded only where it adds no overhang: front vertical corners, half-round rim caps, flange tops, and the side/bottom vertices of each hole. Hole tops stay pointed, and the bottom outer edge is a 45° chamfer, since a round there would overhang. Saved ~1 g.
6. **Vic:** made "rounded edges, no supports" a standing default for all future models.

## Source & license

Original design. No third-party geometry.
