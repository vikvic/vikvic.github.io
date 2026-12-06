# Outlet cover (snap-on half cylinder)

Covers a US single-gang Decora/GFCI outlet with plugs in it. A thin back plate is held by the wall plate's own two screws, and a screwless D-profile cover clicks onto it. Cords exit through openings at the top and bottom back edges.

| | |
|---|---|
| Printer | Bambu Lab A1 mini |
| Fits | Decora/GFCI plate, screws 96.8 mm apart (Leviton spec). Not plain duplex plates (single centre screw). |
| Parts | `back_plate.stl` (3.6 mm frame, big centre window) + `cover.stl` (two flex tabs with barbs) |
| Cord openings | 40 × 16 mm |
| Supports | None |
| Print status | Not printed (as of the chat). Print `snap_test.stl` (42 mm slice) first. |
| Origin | Original design |

## Files

| Script | Status |
|---|---|
| `outlet_cover_snap.py [--preview]` | **v2, current.** Back plate + snap cover + snap test slice. |
| `outlet_cover_half_cyl.py [--preview]` | v1, **rejected.** One-piece cover with screw tubes through the plate. |

## Install (v2)

Remove the 2 plate screws → lay the back plate on the wall plate → screw through it with 6-32 screws 3.6 mm longer than the originals → plug in → push the cover on until it clicks. Pull it off to reach the plugs.

## History (chat, Nov 2026)

1. **Vic:** half-cylinder outlet cover, parametric, cord openings at the top and bottom back; he'd measure later.
   **Claude:** v1, 66 × 112 × 50 mm. A D profile (17 mm straight walls under a half cylinder), because a pure half cylinder is only 33 mm deep and won't fit most plugs; `DEPTH = WIDTH/2` gives the pure shape. Screw tubes go through to the plate. Claude flagged that the footprint must stay inside the plate face, or the tubes would start in mid-air.
2. **Vic:** "doesn't work, too long screw tubes." Asked for a minimal back plate that screws onto the wall plate, with the cover catching onto it.
   **Claude:** v2, the snap design.

## Open issues

Measurements Claude asked for and didn't get: wall plate size and screw spacing, plug depth (`PLUG_DEPTH`), cord opening size and position, and confirmation that the plate is Decora style. Snap tuning: `SNAP_D`, `SLIT_H`.

## Source & license

Original design. No third-party geometry.
