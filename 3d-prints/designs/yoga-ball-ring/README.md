# Yoga ball stability ring

A low ring that stops an exercise ball rolling while you sit or bounce on it. The ball still rests on the floor, so the floor takes the bounce load and the ring only resists rolling. Four PETG segments joined by dovetails.

| | |
|---|---|
| Printer | Bambu Lab P2S (segments don't fit the A1 mini) |
| Material | PETG. 6 walls (Arachne), 15% gyroid, no supports |
| Ball | 55 cm (measured: 175 cm circumference → 55.7 cm) |
| Final (lean profile) | 4 segments, ~439 mm diameter, ~750 g total (~187 g per segment, sliced) |
| Extras | Pockets for 19 mm (3/4") anti-slip pads |
| Print status | Not recorded |
| Origin | Original design |

## Files

| Script | Profile | Status |
|---|---|---|
| `yoga_ball_ring_lean.py OUT_DIR` | Hollow, leaning triangle: vertical inner wall, outer leg (53.4°) along the ball's contact force, contact at 55 mm | **Final** |
| `yoga_ball_ring_hollow.py OUT_DIR` | Hollow symmetric A-frame (60° legs) with a floor tie | Superseded |
| `yoga_ball_ring.py OUT_DIR` | Solid profile with a 45° channel underneath, ~1.4 kg | Superseded |

## History (chat, Nov 2026)

1. **Vic:** a segmented PETG yoga-ball holder you can bounce on, for a 256 mm bed. (Also set the P2S as his default printer.)
   **Claude:** the ball should touch the floor so the ring carries only sideways load. Estimated the loads (~3 kN bounce peak, ring tension ~300 N, >10× margin in a 20 × 20 mm PETG section; low–moderate confidence). Named the real risks: the ball rolling out, puncture from edges, sliding on the floor, joints opening, creep.
2. **Vic** first measured 92 cm, which was wrong, giving a 5-segment ring too big for the ball. After Claude looked up standard sizes, he measured the circumference (175 cm), giving 55.7 cm. → 4-segment solid ring, 409 mm, ~1.4 kg.
3. **Vic:** minimise PETG.
   **Claude:** hollow triangular tube.
4. **Vic:** why a symmetric triangle?
   **Claude:** re-derived it. The outer leg should line up with the ball's contact force, so it leans outward with a vertical inner wall. → lean profile, ~750 g. Compared it with commercial bases (Merrithew, Retrospec, URBNFit) and explained ring vs dish.
5. **Claude** built a Bambu 3MF with settings (unverified in Bambu Studio). **Vic** asked where elephant-foot compensation lives: Process › Quality › Precision (Advanced mode).

## Source & license

Original design. No third-party geometry.
