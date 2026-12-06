# Brompton-style torch mount

Moves a bike torch from the handlebar to the fork crown of a Brompton-style folding bike. A short ribbed bar stands in for the handlebar, so the torch's own rubber strap wraps around it and rotates on it to set the beam angle.

| | |
|---|---|
| Printer | Bambu Lab A1 mini (one part) |
| Material | PETG |
| Mounting | Front-brake centre bolt at the fork crown (mudguard tab). Hole fits M5/M6. |
| Supports | None. Teardrop bolt hole, printed on its side. |
| Print status | Not recorded |
| Origin | Original design |

## Files

- `brompton_torch_mount.py [--preview]`: v2 (current). Parameters at the top: bar diameter 22.2 mm, clear length 32 mm, 40 mm forward of the tab face.

## Mounting options (from the script)

- **A, sandwich:** plate on the bolt in front of the tab, steel washer, original nut. The plastic is then part of the brake-bolt clamp, so re-tighten after the first rides.
- **B, recommended:** replace the nut with an M6 coupling nut (~20 mm long, 10 mm hex), torque it onto the tab, then bolt the plate to it with M6×10 + washer.

## History (chat, Nov 2026)

1. **Vic:** sent photos of the front-brake centre bolt; wanted the torch moved off the handlebar.
   **Claude:** v1, a V-cradle that holds the torch with straps.
2. **Vic:** corrected the premise. His torch has its own rubber strap that wraps a round bar, and that strap is how he aims the beam.
   **Claude:** v2. Replaced the cradle with a ribbed 22.2 mm bar between two side arms; the ribs stop the strap creeping round on bumps. The bolt hole became a teardrop so it prints sideways without supports.
3. **Vic:** switch to PETG.
   **Claude:** explained that material is chosen in the slicer, not the STL. Then helped with a Bambu Studio "filament type mismatch" error: change the project filament to PETG, not the AMS slot to PLA.

## Open issues

Values Claude asked for and didn't get: the torch strap/bar diameter, holder width, torch length, and clearance to the mudguard. The current numbers are standard handlebar sizes.

## Source & license

Original design. No third-party geometry.
