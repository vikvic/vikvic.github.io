"""
Faucet deck shelf - Bambu Lab A1 mini. Two identical wings (print 2x), NO supports.

Target faucet: Delta single-handle kitchen faucet (likely Classic 100-DST: 2" / 51 mm body,
10-1/2" / 267 mm escutcheon) on a 3-hole sink. v3 uses the user's own plate measurements:
half-plate 135 mm long, 55 mm deep, ~5 mm tall.

Concept: each wing is a hollow cover that straddles one half of the curved deck plate. Its skirt
walls stand on the FLAT sink deck around the plate, so the top is level no matter what the exact
dome profile of the plate is - the cavity only has to CLEAR the plate. A semicircular notch at the
inner end hugs the faucet body; the two wings meet at the faucet centreline.

Modelling frame: X along the plate (+X = away from faucet centre), Y front/back, Z up,
sink deck = Z 0. Wing is symmetric in Y, so the same STL serves left and right.

v2 (lightweight, ~43% less material): skirt walls cut into posts by vertical slots open at the
deck (slots also drain water); top is a hex lattice (whole 10 mm cells inside a solid frame).
Not watertight by design. Both features are vertical through-cuts, so still support-free.

Print orientation: shelf TOP face down on the bed (best flat finish), skirt walls up.
Top edge = 45-deg-limited round (printable on the bed side); skirt foot edge = full round.

Usage: python3 faucet_deck_shelf.py [--preview]
  -> wing.stl (print 2), test_fit_end.stl (inner 38 mm of a wing: checks notch + plate clearance)
"""
import math
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType, OpType

# ---------------- measured / spec parameters (mm) ----------------
PLATE_L   = 270.0   # plate length (user measured 13.5 cm per half)
PLATE_W   = 55.0    # plate depth front-to-back (user measured)
PLATE_H   = 5.0     # plate height above deck (user: clearance needed >= 5 mm)
BODY_D    = 51.0    # faucet body diameter (Delta Classic spec 2"); verify with test print

# ---------------- design parameters (mm) ----------------
CLR       = 2.5     # side clearance around the plate (absorbs tape-measure error)
CLR_TOP   = 1.5     # clearance above the plate's highest point
BODY_CLR  = 3.5     # radial clearance around the faucet body
WALL      = 3.0     # skirt wall thickness
TOP_T     = 3.5     # shelf top thickness (spans ~60 mm unsupported)
JOIN_GAP  = 0.5     # gap between the two wings at the faucet centreline
R_TOP     = 2.5     # top edge round (limited to 45 deg so the bed side prints clean)
R_FOOT    = 1.0     # skirt foot round
R_NOTCH_C = 1.0     # chamfer on the notch top edge
# --- material reduction (v2) ---
SLOT_W    = 8.0     # vertical slots in the skirt, open at the deck -> skirt becomes a row of posts
POST_W    = 6.0     # post width between slots (slot pitch = SLOT_W + POST_W)
SLOT_TOP  = PLATE_H + CLR_TOP - 1.5   # slot height above deck (solid band under the top)
SLOT_X0   = 16.0    # first slot centre (keeps the prongs around the faucet solid)
HEX_D     = 10.0    # hex hole size across flats in the top
HEX_RIB   = 2.0     # rib width between hex holes
HEX_RND   = 0.8     # hex corner rounding
HEX_EDGE  = 1.0     # min. distance of holes inside the cavity outline (frame = WALL + this)
HEX_NOTCH = 3.0     # min. solid ring around the faucet notch
TEST_L    = 38.0    # length of the fit-test piece

SEG = 96
CAV_R  = PLATE_W / 2 + CLR                 # cavity half-width
CAV_X  = PLATE_L / 2 + CLR                 # cavity end
CAV_H  = PLATE_H + CLR_TOP                 # cavity height
OUT_R  = CAV_R + WALL
OUT_X  = CAV_X + WALL
H      = CAV_H + TOP_T                     # shelf height above the deck
NOTCH_R = BODY_D / 2 + BODY_CLR
assert NOTCH_R < CAV_R, "notch would cut the skirt; reduce BODY_CLR"


def half_stadium(r, x_end, x_start=-5.0):
    """Convex plan shape: rectangle from x_start, rounded end of radius r finishing at x_end."""
    return CrossSection.batch_hull([CrossSection.square((1.0, 2 * r)).translate((x_start, -r)),
                                    CrossSection.circle(r, SEG).translate((x_end - r, 0))])


# ================= WING =================
fp = half_stadium(OUT_R, OUT_X)
layers = []
for i in range(0, 7):                                   # foot round R_FOOT (z 0..R_FOOT)
    a = i / 6 * math.pi / 2
    ins = R_FOOT * (1 - math.sin(a))
    z = R_FOOT * (1 - math.cos(a))
    layers.append((z, ins))
a45 = math.pi / 4
for i in range(0, 7):                                   # top round from vertical to 45 deg
    a = i / 6 * a45
    layers.append((H - R_TOP + R_TOP * math.sin(a), R_TOP * (1 - math.cos(a))))
z45, i45 = layers[-1]
layers.append((H, i45 + (H - z45)))                    # then a 45-deg chamfer to the top face
outer = Manifold.batch_hull([fp.offset(-ins, JoinType.Round, 2.0, SEG).extrude(0.01)
                             .translate((0, 0, min(z, H - 0.01))) for z, ins in layers])

cavity = half_stadium(CAV_R, CAV_X, -10).extrude(CAV_H + 1).translate((0, 0, -1))
notch = (Manifold.cylinder(H + 2, NOTCH_R, NOTCH_R, SEG).translate((0, 0, -1))
         + Manifold.cylinder(R_NOTCH_C + 0.01, NOTCH_R, NOTCH_R + R_NOTCH_C + 0.01, SEG)
           .translate((0, 0, H - R_NOTCH_C)))
wing = outer - cavity - notch

# ---- vertical slots: skirt -> posts. Slot is open at the deck, round-ended at the top.
# (Printed top-down, the round end sits at the slot's bottom, so no overhang.) Also drains water.
arch = (CrossSection.square((SLOT_W, SLOT_TOP + 1 - SLOT_W / 2)).translate((-SLOT_W / 2, -1))
        + CrossSection.circle(SLOT_W / 2, 32).translate((0, SLOT_TOP - SLOT_W / 2)))      # (t, z)
XZ = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)                       # 2D(x,z) -> extrude +Y
pitch = SLOT_W + POST_W
x_straight_end = CAV_X - CAV_R                                    # centre of the rounded end
slots = []
x = SLOT_X0
while x + SLOT_W / 2 <= x_straight_end:                           # front + back straight walls
    slots.append(arch.extrude(2 * OUT_R + 10).transform(XZ).translate((x, -OUT_R - 5, 0)))
    x += pitch
r_mid = CAV_R + WALL / 2                                          # rounded end: radial slots
arc_start = x - x_straight_end                                    # continue the same pitch around the bend
n_arc = int((math.pi * r_mid - 2 * arc_start + POST_W) // pitch) + 1
gap = (math.pi * r_mid - (n_arc - 1) * pitch) / 2                 # centre the slots on the arc
for k in range(n_arc):
    a = -math.pi / 2 + (gap + k * pitch) / r_mid
    radial = arch.extrude(WALL + 6).transform(XZ).translate((0, CAV_R - 3, 0))         # along +Y
    c, s = math.cos(a - math.pi / 2), math.sin(a - math.pi / 2)
    rot = np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0]], float)
    slots.append(radial.transform(rot).translate((x_straight_end, 0, 0)))
wing -= Manifold.batch_boolean(slots, OpType.Add) if len(slots) > 1 else slots[0]

# ---- hex holes through the top (whole cells only, inside a solid frame)
region = half_stadium(CAV_R - HEX_EDGE, CAV_X - HEX_EDGE, JOIN_GAP / 2 + WALL) \
         - CrossSection.circle(NOTCH_R + HEX_NOTCH, SEG)
region = region ^ CrossSection.square((400, 400)).translate((JOIN_GAP / 2 + WALL, -200))
p = HEX_D + HEX_RIB
hex0 = CrossSection.circle(HEX_D / math.sqrt(3), 6) \
    .offset(-HEX_RND, JoinType.Round, 2.0, 16).offset(HEX_RND, JoinType.Round, 2.0, 16)
cells = []
for i in range(-2, int(OUT_X / (0.866 * p)) + 3):                # columns in x, rows in y
    cx = i * 0.866 * p
    for j in range(-6, 7):
        cy = j * p + (p / 2 if i % 2 else 0)
        h = hex0.translate((cx, cy))
        if abs((h ^ region).area() - h.area()) < 1e-3:
            cells.append(h)
holes = CrossSection.batch_boolean(cells, OpType.Add)
wing -= holes.extrude(TOP_T + 2).translate((0, 0, CAV_H - 1))
print(f"slots: {len(slots)} per wing, hex cells: {len(cells)} per wing")

wing = wing ^ Manifold.cube((400, 400, 400)).translate((JOIN_GAP / 2, -200, -100))   # flat inner end


# ================= checks against a dummy plate + body =================
def dummy_plate(crown):
    """Plate envelope: stadium plan, elliptical dome section of height `crown`."""
    pts = [(PLATE_W / 2 * math.cos(t), crown * math.sin(t)) for t in np.linspace(0, math.pi, 40)]
    sec = CrossSection([pts])                                    # (y, z)
    body = sec.extrude(PLATE_L - PLATE_W).transform(
        np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)).translate((-(PLATE_L - PLATE_W) / 2, 0, 0))
    end = Manifold.revolve(CrossSection([[(0, 0)] + [(p[0], p[1]) for p in pts[:21]] + [(0, crown)]]), SEG)
    return body + end.translate((-(PLATE_L - PLATE_W) / 2, 0, 0)) + end.translate(((PLATE_L - PLATE_W) / 2, 0, 0))


plate = dummy_plate(PLATE_H)
faucet = Manifold.cylinder(90, BODY_D / 2, BODY_D / 2 * 0.8, SEG)
print(f"wing vs plate overlap : {(wing ^ plate).volume():.4f} mm3 (must be 0)")
print(f"wing vs body  overlap : {(wing ^ faucet).volume():.4f} mm3 (must be 0)")
print(f"shelf top height above deck: {H:.1f} mm; usable top {OUT_X:.0f} mm long per wing x {2*OUT_R:.0f} mm deep")


# ================= export =================
def to_bed(m):
    b = m.bounding_box()
    return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))


def write_stl(m, path):
    mesh = m.to_mesh()
    v = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]
    nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    rec = np.zeros(len(v), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = nrm, v
    with open(path, "wb") as f:
        f.write(path.encode().ljust(80, b"\0"))
        f.write(np.uint32(len(v)).tobytes())
        f.write(rec.tobytes())


flip = np.array([[1, 0, 0, 0], [0, -1, 0, 0], [0, 0, -1, 0]], float)   # top face -> bed
parts = {
    "wing.stl": to_bed(wing.transform(flip)),
    "test_fit_end.stl": to_bed((wing ^ Manifold.cube((TEST_L, 200, 200)).translate((0, -100, -50))).transform(flip)),
}
for name, m in parts.items():
    write_stl(m, name)
    b = m.bounding_box()
    print(f"{name:18s} {b[3]-b[0]:6.1f} x {b[4]-b[1]:6.1f} x {b[5]-b[2]:6.1f} mm  "
          f"solid {m.volume()/1000:5.1f} cm3  status {m.status()}")

if __name__ == "__main__":
    import sys
    if "--preview" in sys.argv:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        mirror = np.array([[-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]], float)

        def tris(m, color):
            mesh = m.to_mesh()
            v = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]
            nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
            shade = 0.35 + 0.65 * np.abs(nrm @ np.array([-0.35, -0.55, 0.76]))
            return v, np.array(matplotlib.colors.to_rgb(color))[None, :] * shade[:, None]

        both = wing + wing.transform(mirror)
        cut = Manifold.cube((400, 200, 200)).translate((-200, -100, -50)) ^ \
            Manifold.cube((400, 400, 400)).translate((-200, 0, -100))      # keep y >= 0 for section
        scenes = [("Installed (wings orange, plate/faucet grey)", [(both, "#d08c3c"), (faucet, "#9aa0a8")], (28, -60)),
                  ("Underside of one wing", [(wing, "#d08c3c")], (-50, -60))]
        fig = plt.figure(figsize=(16, 5.5))
        # 2D cross-section across the plate at x = 80 mm (looking along the plate)
        ax2 = fig.add_subplot(1, 3, 3)
        to_yz = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, -80.0]], float)   # (x,y,z)->(y,z,x-80)
        for m, c in [(wing, "#d08c3c"), (plate, "#9aa0a8")]:
            for poly in m.transform(to_yz).slice(0.0).to_polygons():
                p = np.asarray(poly); ax2.fill(p[:, 0], p[:, 1], color=c)
        ax2.axhline(0, color="k", lw=0.8); ax2.set_aspect("equal")
        ax2.set_title(f"Cross-section at 80 mm from faucet centre\n(plate dome = {PLATE_H:.0f} mm, measured)")
        ax2.set_xlabel("front / back (mm)"); ax2.set_ylabel("height above sink deck (mm)")
        for i, (title, objs, (el, az)) in enumerate(scenes):
            ps = [tris(m, c) for m, c in objs]
            v = np.concatenate([p[0] for p in ps]); col = np.concatenate([p[1] for p in ps])
            ax = fig.add_subplot(1, 3, i + 1, projection="3d", proj_type="ortho")
            ax.add_collection3d(Poly3DCollection(v, facecolors=col, edgecolor="none"))
            ax.set_xlim(-140, 140); ax.set_ylim(-140, 140); ax.set_zlim(-40, 100)
            ax.set_box_aspect((280, 280, 140)); ax.view_init(el, az)
            ax.set_title(title); ax.set_axis_off()
        plt.tight_layout(); plt.savefig("faucet_deck_shelf_preview.png", dpi=110); plt.close()
        print("preview written")
