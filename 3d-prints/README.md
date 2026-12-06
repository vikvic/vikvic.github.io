# 3D Prints

Parametric, support-free 3D-printable designs for Bambu Lab printers (P2S, 256 mm bed; earlier designs target the A1 mini, 180 mm bed).
Every design is a Python script (manifold3d / trimesh): change the numbers at the top and re-run it to get a new STL.

Designed iteratively with Claude (Anthropic). Each folder's README records how the design evolved: what was asked, what was built, what was rejected and why.

## Designs

| Design | What it is | Printer | Origin | Print status |
|---|---|---|---|---|
| [brompton-torch-mount](designs/brompton-torch-mount) | Torch mount for a Brompton-style fork crown | A1 mini | Original | not recorded |
| [butterfly-squeegee](designs/butterfly-squeegee) | Folding squeegee, butterfly-knife style, PLA + TPU | P2S | Original | not recorded |
| [coffee-wall-basket](designs/coffee-wall-basket) | Open-back wall basket for 12 oz coffee bags | A1 mini | Original | not recorded |
| [faucet-deck-shelf](designs/faucet-deck-shelf) | Two-piece shelf that sits over a kitchen faucet deck plate | A1 mini | Original | not recorded |
| [outlet-cover](designs/outlet-cover) | Snap-on half-cylinder cover for a Decora/GFCI outlet | A1 mini | Original | not recorded |
| [sofa-arm-table](designs/sofa-arm-table) | Clip-on fold-down tray for a sofa arm | A1 mini | Original | not recorded |
| [tesla-model3-rear-bin](designs/tesla-model3-rear-bin) | Tesla Model 3 rear-console bin: rounded thin-wall rebuild + hex version | P2S | Remix of arneltec's bin, CC BY 4.0 (remix OK with credit) | not recorded |
| [two-piece-click-basket](designs/two-piece-click-basket) | Two-piece basket that clicks together, no glue | A1 mini | Original | not recorded |
| [under-table-basket](designs/under-table-basket) | Tape-mounted, stackable under-table basket | P2S | Original | **2 failed prints (spaghetti), fixes untested** |
| [yoga-ball-ring](designs/yoga-ball-ring) | 4-segment PETG stability ring for a 55 cm exercise ball | P2S | Original | not recorded |

"Print status" only reflects what was reported in the design chats. Update it as you add photos.

## Shared tools ([common/](common))

- `make_bambu_3mf.py`: wraps an STL as a Bambu Studio project 3MF with per-object print settings (optional fuzzy-skin paint).
- `make_bambu_3mf_multi.py`: several STLs as separate objects on one plate.
- `hole_pattern_reference.md`: test data behind the default triangle cut-out pattern.

## Running a script

```bash
pip install -r requirements.txt
cd designs/<design>
python3 <script>.py            # most scripts; some take --preview or input files (see each README)
```

## Design defaults

- No supports. Overhangs stay at or under 45°; holes in vertical walls are teardrops or point-up shapes.
- Edges and corners rounded wherever that doesn't create an overhang.
- Wall cut-outs default to alternating triangles (see `common/hole_pattern_reference.md`).

## Before publishing (TODO)

- [ ] **Licenses.** Pick a license for the scripts (e.g. MIT) and one for the models/photos (e.g. CC BY 4.0 or CC BY-NC-SA 4.0). Not added yet.
- [x] **Remixes.** The Tesla bin is CC BY 4.0, credited to arneltec in its README. Two more remixes (an Air75 case and a bed-rail cup holder) are kept out of this repo: their originals use MakerWorld's Standard Digital File License.
- [ ] **Photos.** Add real print photos to each `photos/` folder. Strip EXIF/GPS metadata first.
- [ ] **Exports.** STL/3MF outputs aren't committed yet. Generate them with the scripts.
