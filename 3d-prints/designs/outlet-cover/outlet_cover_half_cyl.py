"""
Outlet cover (half cylinder) - Bambu Lab A1 mini, NO supports.

Mounts on a US single-gang Decora/GFCI wall plate using its top + bottom plate screws
(Leviton spec: 96.8 mm c-c, plate 69.8 x 114.3 mm, plastic plate 5.6 mm deep).
Install: plug cords in -> remove the 2 plate screws -> set cover on the plate -> drive LONGER
6-32 screws through the cover's 2 screw tubes, through the plate, into the device.
Screw length = original plate-screw length + SEAT_H (round up to the next stock size).

Cords exit through notches in the back edge of the top and bottom end caps.

Shape: "D" profile = straight side walls (height DEPTH - WIDTH/2) + half cylinder of radius WIDTH/2.
Set DEPTH = WIDTH/2 for a pure half cylinder (shallow: only fits flat / right-angle plugs).

Why it sits ON the plate (footprint inside the plate) and not on the wall: the screw tubes must bear on
the plate face. Printed back-face-down, the plate face = the bed, so the rim and both tubes start on
the bed -> no supports. A cover wider than the plate would leave the tube ends hanging in mid-air.

Frame: X = left/right, Y = up/down the wall, Z = out from the plate face (Z 0 = plate face = print bed).

Print: back (open side) on the bed as exported. Inner crown: circle to OVERHANG_DEG, then a straight
45-deg line, then a short flat bridge (~30 mm) -> no support needed.

Usage: python3 outlet_cover_half_cyl.py [--preview]
  -> outlet_cover.stl, fit_test_base.stl (bottom slice: checks footprint + screw spacing, ~10 min print)
"""
import math
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType

# ---------------- wall plate / outlet (mm) - measure yours and edit ----------------
PLATE_W      = 69.8    # plate width  (standard 2.75"; midway 79.4; oversize 88.9)
PLATE_L      = 114.3   # plate height (standard 4.50"; midway 123.8; oversize 133.4)
SCREW_SPACE  = 96.8    # top-to-bottom plate screw spacing c-c (Decora/GFCI 3.81")
SCREW_X      = 0.0     # screw offset from plate centre line (left/right)

# ---------------- cover (mm) ----------------
WIDTH        = 66.0    # outer width (keep < PLATE_W so the rim lands on the plate face)
LENGTH       = 112.0   # outer length top-to-bottom (keep < PLATE_L)
DEPTH        = 50.0    # outer depth from plate face (>= WIDTH/2). WIDTH/2 = pure half cylinder
WALL         = 2.4     # shell / end-cap thickness
FILLET       = 4.0     # round on the end-cap-to-shell edges
OVERHANG_DEG = 45.0    # max inner-crown overhang before switching to a straight line + bridge
T_MIN        = 1.6     # min wall where the inner 45-deg line meets the outer surface

# ---------------- cord openings (top + bottom back) ----------------
CORD_TOP     = True
CORD_BOTTOM  = True
CORD_W       = 40.0    # opening width (left/right)
CORD_H       = 14.0    # opening height from the plate face
CORD_X       = 0.0     # opening offset from centre
CORD_CHAMF   = 4.0     # 45-deg top corners (keeps the top edge a short bridge)
CORD_RND     = 1.5     # corner rounding

# ---------------- screw tubes ----------------
TUBE_R       = 5.75    # tube outer radius
SCREW_CLR    = 3.8     # clearance hole for #6-32 (3.5 mm major dia)
HEAD_CLR     = 8.0     # counterbore for screw head + screwdriver (6-32 pan head ~6.9 mm)
SEAT_H       = 8.0     # plastic under the screw head (adds this much to screw length)

PLUG_DEPTH   = 40.0    # how far your plugs + cord bend stick out of the outlet (check only)
SEG = 128

# ---------------- derived ----------------
R   = WIDTH / 2
HS  = DEPTH - R                      # straight side-wall height
r   = R - WALL
assert HS >= 0, "DEPTH must be >= WIDTH/2"
assert WIDTH < PLATE_W and LENGTH < PLATE_L, "cover footprint must sit inside the plate face"
assert SCREW_SPACE / 2 + TUBE_R <= LENGTH / 2 - WALL + 0.6, "screw tubes outside the cover"

# inner crown: tangent line at OVERHANG_DEG meets circle (R - T_MIN) -> flat bridge height
a = math.radians(OVERHANG_DEG)
half_chord = math.sqrt(max((R - T_MIN) ** 2 - r ** 2, 0.0))
tx, tz = r * math.cos(a), r * math.sin(a)                 # tangent point (from circle centre)
fx, fz = tx - half_chord * math.sin(a), tz + half_chord * math.cos(a)
Z_CEIL = HS + fz                                         # inner ceiling height above plate face


def outer_profile(extra_below=0.0):
    """D profile in (x, z): rectangle + half disc, extended below z=0 by extra_below."""
    rect = CrossSection.square((WIDTH, HS + extra_below)).translate((-R, -extra_below))
    disc = CrossSection.circle(R, SEG).translate((0, HS))
    return CrossSection.batch_hull([rect, disc])


def inner_profile():
    rect = CrossSection.square((2 * r, HS + 5)).translate((-r, -5))
    disc = CrossSection.circle(r, SEG).translate((0, HS))
    # 45-deg roof (tangent lines) up to the flat ceiling
    roof = CrossSection([[(-tx, HS + tz), (tx, HS + tz), (fx, HS + fz), (-fx, HS + fz)]])
    shape = CrossSection.batch_hull([rect, disc, roof])     # roof lines are tangent to the disc
    ceil = CrossSection.square((2 * R + 10, Z_CEIL + 10)).translate((-R - 5, -10))
    return shape ^ ceil


XZ = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)   # 2D (x, z) extruded along +Y


def along_y(cs, y0, y1):
    return cs.extrude(y1 - y0).transform(XZ).translate((0, y0, 0))


# ================= shell =================
# outer: hull of profile slices; near each end the profile is inset along a quarter circle (FILLET)
slices = []
for sgn in (-1, 1):
    for i in range(9):
        t = i / 8 * math.pi / 2
        ins = FILLET * (1 - math.cos(t))
        y = sgn * (LENGTH / 2 - FILLET + FILLET * math.sin(t))
        prof = outer_profile(extra_below=FILLET + 1).offset(-ins, JoinType.Round, 2.0, SEG)
        slices.append(along_y(prof, y - 0.005, y + 0.005))
outer = Manifold.batch_hull(slices)
outer = outer ^ Manifold.cube((400, 400, 200)).translate((-200, -200, 0))     # flat back on z = 0

cavity = along_y(inner_profile(), -(LENGTH / 2 - WALL), LENGTH / 2 - WALL)
cover = outer - cavity

# ---- cord openings in the back edge of the end caps
notch2d = CrossSection([[(-CORD_W / 2, -2), (CORD_W / 2, -2), (CORD_W / 2, CORD_H - CORD_CHAMF),
                         (CORD_W / 2 - CORD_CHAMF, CORD_H), (-CORD_W / 2 + CORD_CHAMF, CORD_H),
                         (-CORD_W / 2, CORD_H - CORD_CHAMF)]])
notch2d = notch2d.offset(-CORD_RND, JoinType.Round, 2.0, 24).offset(CORD_RND, JoinType.Round, 2.0, 24) \
    .translate((CORD_X, 0))
for on, sgn in ((CORD_TOP, 1), (CORD_BOTTOM, -1)):
    if on:
        y_in = sgn * (LENGTH / 2 - WALL - 0.5)
        cover -= along_y(notch2d, min(y_in, sgn * (LENGTH / 2 + 5)), max(y_in, sgn * (LENGTH / 2 + 5)))

# ---- screw tubes (vertical in print -> no overhang), clipped to the outer skin
for sgn in (-1, 1):
    c = (SCREW_X, sgn * SCREW_SPACE / 2)
    tube = Manifold.cylinder(DEPTH + 2, TUBE_R, TUBE_R, 64).translate((c[0], c[1], 0)) ^ outer
    cover += tube
for sgn in (-1, 1):
    c = (SCREW_X, sgn * SCREW_SPACE / 2)
    cover -= Manifold.cylinder(SEAT_H + 1, SCREW_CLR / 2, SCREW_CLR / 2, 48).translate((c[0], c[1], -1))
    cover -= Manifold.cylinder(DEPTH + 5, HEAD_CLR / 2, HEAD_CLR / 2, 64).translate((c[0], c[1], SEAT_H))

# ================= checks =================
inner_clear = Z_CEIL                                 # clearance above outlet face at centre line
print(f"outer {WIDTH:.1f} W x {LENGTH:.1f} L x {DEPTH:.1f} D mm; straight wall {HS:.1f} mm")
print(f"inner clearance over outlet face (centre): {inner_clear:.1f} mm  (PLUG_DEPTH {PLUG_DEPTH:.0f})")
print(f"inner crown bridge width: {2 * fx:.1f} mm at {Z_CEIL:.1f} mm")
print(f"cord opening: {CORD_W:.0f} x {CORD_H:.0f} mm; tube blocks the centre {2*TUBE_R:.1f} mm "
      f"-> clear each side {(CORD_W - 2*TUBE_R)/2 - CORD_RND:.1f} mm")
print(f"screw: #6-32, length = original plate screw + {SEAT_H:.0f} mm")
if inner_clear < PLUG_DEPTH:
    print("WARNING: plugs deeper than inner clearance -> increase DEPTH")


# ================= export =================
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


parts = {
    "outlet_cover.stl": cover,
    # bottom slice + a 2 mm spine tying both tube stubs together, so the screw spacing can be checked
    "fit_test_base.stl": (cover ^ Manifold.cube((400, 400, SEAT_H + 2)).translate((-200, -200, 0)))
    + ((Manifold.cube((6, LENGTH - WALL, 2)).translate((SCREW_X - 3, -(LENGTH - WALL) / 2, 0))
        + Manifold.cube((WIDTH - WALL, 6, 2)).translate((-(WIDTH - WALL) / 2, -3, 0)))
       - Manifold.cylinder(5, SCREW_CLR / 2, SCREW_CLR / 2, 48).translate((SCREW_X, SCREW_SPACE / 2, -1))
       - Manifold.cylinder(5, SCREW_CLR / 2, SCREW_CLR / 2, 48).translate((SCREW_X, -SCREW_SPACE / 2, -1))),
}
print("fit test pieces:", len(parts["fit_test_base.stl"].decompose()))
for name, m in parts.items():
    write_stl(m, name)
    b = m.bounding_box()
    print(f"{name:18s} {b[3]-b[0]:6.1f} x {b[4]-b[1]:6.1f} x {b[5]-b[2]:6.1f} mm  "
          f"solid {m.volume()/1000:5.1f} cm3  status {m.status()}  genus {m.genus()}")

if __name__ == "__main__":
    import sys
    if "--preview" in sys.argv:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        def tris(m, color):
            mesh = m.to_mesh()
            v = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]
            nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
            shade = 0.35 + 0.65 * np.abs(nrm @ np.array([-0.35, -0.55, 0.76]))
            return v, np.array(matplotlib.colors.to_rgb(color))[None, :] * shade[:, None]

        plate = Manifold.cube((PLATE_W, PLATE_L, 5.6)).translate((-PLATE_W / 2, -PLATE_L / 2, -5.6))
        fig = plt.figure(figsize=(16, 5.5))
        views = [("Front (on wall)", [(cover, "#d08c3c"), (plate, "#e8e8e8")], (25, -55)),
                 ("Back: cord openings + screw tubes", [(cover, "#d08c3c")], (-55, -60))]
        for i, (title, objs, (el, az)) in enumerate(views):
            ps = [tris(m, c) for m, c in objs]
            v = np.concatenate([p[0] for p in ps]); col = np.concatenate([p[1] for p in ps])
            ax = fig.add_subplot(1, 3, i + 1, projection="3d", proj_type="ortho")
            ax.add_collection3d(Poly3DCollection(v, facecolors=col, edgecolor="none"))
            ax.set_xlim(-65, 65); ax.set_ylim(-65, 65); ax.set_zlim(-10, 60)
            ax.set_box_aspect((130, 130, 70)); ax.view_init(el, az)
            ax.set_title(title); ax.set_axis_off()
        ax2 = fig.add_subplot(1, 3, 3)
        to_xz = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, -20.0]], float)  # section at y = 20 (outlet)
        for poly in cover.transform(to_xz).slice(0.0).to_polygons():
            p = np.asarray(poly); ax2.fill(p[:, 0], p[:, 1], color="#d08c3c")
        ax2.fill([-PLATE_W/2, PLATE_W/2, PLATE_W/2, -PLATE_W/2], [-5.6, -5.6, 0, 0], color="#bbbbbb")
        ax2.axhline(Z_CEIL, color="k", lw=0.6, ls="--")
        ax2.set_aspect("equal"); ax2.set_xlabel("left / right (mm)"); ax2.set_ylabel("out from plate (mm)")
        ax2.set_title(f"Section through upper outlet\n(dashed = {Z_CEIL:.0f} mm plug clearance; grey = wall plate)")
        plt.tight_layout(); plt.savefig("outlet_cover_preview.png", dpi=110); plt.close()
        print("preview written")
