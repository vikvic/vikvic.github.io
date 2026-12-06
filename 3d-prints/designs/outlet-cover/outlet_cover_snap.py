"""
Outlet cover v2 (snap-on half cylinder + minimal back plate) - Bambu Lab A1 mini, NO supports.

Two parts:
  back_plate.stl  - thin frame that sits on a US single-gang Decora/GFCI wall plate and is held by the
                    plate's own top + bottom screws (Leviton spec 96.8 mm c-c). Big centre window, so
                    plugs go straight into the outlet. Its long edges carry a snap ridge.
  cover.stl       - D-profile half cylinder, no screws. Two flex tabs (one per side, cut free by slits)
                    have barbs that click under the back plate's ridge. Pull off to reach the plugs.
Cords exit through openings in the back edge of the top and bottom end caps.

Install: remove the 2 plate screws -> lay back plate on the wall plate -> screw through it with 6-32
screws BP_T (3.6 mm) longer than the originals -> plug in -> push the cover on until it clicks.

Frame: X = left/right, Y = up/down the wall, Z = out from the wall-plate face (Z 0 = wall-plate face).
Print both parts as exported: back plate wall-side down, cover open side down.
Overhangs: groove under the ridge is a 45-deg slope; inner crown = circle to 45 deg, then a 45-deg line,
then a ~33 mm flat bridge; slit tops are 1.2 mm bridges.

Usage: python3 outlet_cover_snap.py [--preview]
  -> back_plate.stl, cover.stl, snap_test.stl (42 mm middle slice of the cover: test the click first)
"""
import math
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType

# ---------------- wall plate / outlet (mm) - measure yours and edit ----------------
PLATE_W      = 69.8    # wall plate width  (standard 2.75"; midway 79.4; oversize 88.9)
PLATE_L      = 114.3   # wall plate height (standard 4.50"; midway 123.8; oversize 133.4)
SCREW_SPACE  = 96.8    # top-to-bottom plate screw spacing c-c (Decora/GFCI 3.81")
SCREW_X      = 0.0     # screw offset from plate centre (left/right)

# ---------------- cover (mm) ----------------
WIDTH        = 66.0    # outer width  (< PLATE_W: rim lands on the wall plate face)
LENGTH       = 112.0   # outer length (< PLATE_L)
DEPTH        = 50.0    # outer depth from the wall plate (>= WIDTH/2; WIDTH/2 = pure half cylinder)
WALL         = 2.4     # shell / end-cap thickness
FILLET       = 4.0     # round on end-cap-to-shell edges
OVERHANG_DEG = 45.0    # inner crown max overhang before 45-deg line + flat bridge
T_MIN        = 1.6     # min wall where the inner 45-deg line meets the outer surface

# ---------------- cord openings ----------------
CORD_TOP, CORD_BOTTOM = True, True
CORD_W       = 40.0    # width
CORD_H       = 16.0    # height from wall plate face (cords pass over the 3.6 mm back plate bar)
CORD_X       = 0.0     # offset from centre
CORD_CHAMF   = 4.0     # 45-deg top corners
CORD_RND     = 1.5     # corner rounding

# ---------------- back plate ----------------
BP_T         = 3.6     # thickness (= extra screw length needed)
BP_CLR       = 0.2     # gap between back plate and cover inner wall (each side)
BP_RAIL      = 6.0     # side rail width
BP_PAD       = 5.0     # solid material from screw centre toward the window
BP_RND       = 3.0     # plan-view corner rounding
SCREW_CLR    = 3.8     # #6-32 clearance hole
CSK_D        = 7.4     # countersink top dia (6-32 flat/oval head ~6.7 mm), 82 deg

# ---------------- snap ----------------
RIDGE_G      = 1.6     # groove height under the ridge (barb sits here)
SNAP_D       = 1.0     # groove depth = barb depth (interference = SNAP_D - BP_CLR)
TAB_W        = 30.0    # flex tab width (along Y), one tab per side, centred
SLIT_W       = 1.2     # slit width either side of the tab
SLIT_H       = 16.0    # slit height = tab flex length (strain ~1.5*WALL*interf/SLIT_H^2)

SEG = 128

# ---------------- derived ----------------
R, r = WIDTH / 2, WIDTH / 2 - WALL
HS = DEPTH - R
B = r - BP_CLR                                   # back plate half width (ridge peak)
BP_L2 = LENGTH / 2 - WALL - 0.3                  # back plate half length
C_TOP = BP_T - RIDGE_G - SNAP_D                  # lead-in chamfer at the ridge top
interf = SNAP_D - BP_CLR
assert HS >= 0, "DEPTH must be >= WIDTH/2"
assert WIDTH < PLATE_W and LENGTH < PLATE_L, "cover footprint must sit inside the wall plate face"
assert C_TOP > 0.3, "BP_T too thin for RIDGE_G + SNAP_D"
assert SLIT_H <= HS + 2, "slits reach the curved part; raise DEPTH or lower SLIT_H"
assert SCREW_SPACE / 2 + CSK_D / 2 + 0.8 <= BP_L2, "countersink too close to back plate end"

a = math.radians(OVERHANG_DEG)
half_chord = math.sqrt(max((R - T_MIN) ** 2 - r ** 2, 0.0))
tx, tz = r * math.cos(a), r * math.sin(a)
fx, fz = tx - half_chord * math.sin(a), tz + half_chord * math.cos(a)
Z_CEIL = HS + fz

XZ = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)   # 2D (x, z) extruded along +Y
YZ = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)   # 2D (y, z) extruded along +X


def along_y(cs, y0, y1):
    return cs.extrude(y1 - y0).transform(XZ).translate((0, y0, 0))


def along_x(cs, x0, x1):
    return cs.extrude(x1 - x0).transform(YZ).translate((x0, 0, 0))


def outer_profile(extra_below=0.0):
    rect = CrossSection.square((WIDTH, HS + extra_below)).translate((-R, -extra_below))
    return CrossSection.batch_hull([rect, CrossSection.circle(R, SEG).translate((0, HS))])


def inner_profile():
    rect = CrossSection.square((2 * r, HS + 5)).translate((-r, -5))
    disc = CrossSection.circle(r, SEG).translate((0, HS))
    roof = CrossSection([[(-tx, HS + tz), (tx, HS + tz), (fx, HS + fz), (-fx, HS + fz)]])
    ceil = CrossSection.square((2 * R + 10, Z_CEIL + 10)).translate((-R - 5, -10))
    return CrossSection.batch_hull([rect, disc, roof]) ^ ceil


def rrect(w, h, rad):
    return CrossSection.square((w - 2 * rad, h - 2 * rad), True).offset(rad, JoinType.Round, 2.0, 48)


# ================= COVER =================
slices = []
for sgn in (-1, 1):
    for i in range(9):
        t = i / 8 * math.pi / 2
        ins = FILLET * (1 - math.cos(t))
        y = sgn * (LENGTH / 2 - FILLET + FILLET * math.sin(t))
        prof = outer_profile(FILLET + 1).offset(-ins, JoinType.Round, 2.0, SEG)
        slices.append(along_y(prof, y - 0.005, y + 0.005))
outer = Manifold.batch_hull(slices) ^ Manifold.cube((400, 400, 200)).translate((-200, -200, 0))
cover = outer - along_y(inner_profile(), -(LENGTH / 2 - WALL), LENGTH / 2 - WALL)

# cord openings
notch2d = CrossSection([[(-CORD_W / 2, -2), (CORD_W / 2, -2), (CORD_W / 2, CORD_H - CORD_CHAMF),
                         (CORD_W / 2 - CORD_CHAMF, CORD_H), (-CORD_W / 2 + CORD_CHAMF, CORD_H),
                         (-CORD_W / 2, CORD_H - CORD_CHAMF)]])
notch2d = notch2d.offset(-CORD_RND, JoinType.Round, 2.0, 24).offset(CORD_RND, JoinType.Round, 2.0, 24) \
    .translate((CORD_X, 0))
for on, sgn in ((CORD_TOP, 1), (CORD_BOTTOM, -1)):
    if on:
        y0, y1 = sgn * (LENGTH / 2 - WALL - 0.5), sgn * (LENGTH / 2 + 5)
        cover -= along_y(notch2d, min(y0, y1), max(y0, y1))

# flex tabs: two vertical slits per side free a tab; barb on the tab's inner rim
for sx in (-1, 1):
    for sy in (-1, 1):
        yc = sy * (TAB_W / 2 + SLIT_W / 2)
        cover -= Manifold.cube((WALL + 4, SLIT_W, SLIT_H + 1)).translate(
            ((r - 1.5) if sx > 0 else -(R + 2.5), yc - SLIT_W / 2, -1))
    # barb (x, z): full depth up to RIDGE_G - BP_CLR, then 45-deg back to the wall
    bz = RIDGE_G - BP_CLR
    barb2d = CrossSection([[(0, 0), (SNAP_D, 0), (SNAP_D, bz), (0, bz + SNAP_D)]])  # x = depth inward
    barb = along_y(barb2d, -TAB_W / 2, TAB_W / 2)
    if sx > 0:
        barb = barb.transform(np.array([[-1, 0, 0, r + 0.01], [0, 1, 0, 0], [0, 0, 1, 0]], float))
    else:
        barb = barb.translate((-r - 0.01, 0, 0))
    cover += barb

# ================= BACK PLATE =================
# ridge profile across X: groove (z 0..G), 45-deg up to the peak, 45-deg lead-in chamfer to the top
prof = CrossSection([[(-(B - SNAP_D), 0), (B - SNAP_D, 0), (B - SNAP_D, RIDGE_G), (B, RIDGE_G + SNAP_D),
                      (B - C_TOP, BP_T), (-(B - C_TOP), BP_T), (-B, RIDGE_G + SNAP_D),
                      (-(B - SNAP_D), RIDGE_G)]])
bp = along_y(prof, -BP_L2, BP_L2)
win_y = SCREW_SPACE / 2 - BP_PAD                               # window half-height
window = rrect(2 * (B - BP_RAIL), 2 * win_y, 4.0)
plan = rrect(2 * B + 2, 2 * BP_L2, BP_RND) - window
bp = bp ^ plan.extrude(BP_T + 1).translate((0, 0, -0.5))
for sgn in (-1, 1):
    c = (SCREW_X, sgn * SCREW_SPACE / 2)
    csk_h = (CSK_D - SCREW_CLR) / 2 / math.tan(math.radians(41))
    bp -= Manifold.cylinder(BP_T + 2, SCREW_CLR / 2, SCREW_CLR / 2, 48).translate((c[0], c[1], -1))
    bp -= Manifold.cylinder(csk_h + 0.01, SCREW_CLR / 2, CSK_D / 2, 64).translate((c[0], c[1], BP_T - csk_h))
    bp -= Manifold.cylinder(1, CSK_D / 2, CSK_D / 2, 64).translate((c[0], c[1], BP_T - 0.001))

# ================= checks =================
overlap = (cover ^ bp).volume()
strain = 1.5 * WALL * interf / SLIT_H ** 2
print(f"cover {WIDTH:.0f} x {LENGTH:.0f} x {DEPTH:.0f} mm; plug clearance over outlet face {Z_CEIL:.1f} mm")
print(f"back plate {2*B:.1f} x {2*BP_L2:.1f} x {BP_T:.1f} mm; window {2*(B-BP_RAIL):.1f} x {2*win_y:.1f} mm "
      f"(Decora opening 33.3 x 66.7)")
print(f"seated overlap cover vs back plate: {overlap:.4f} mm3 (must be 0)")
print(f"snap interference {interf:.2f} mm/side, tab strain ~{strain*100:.1f} % (PLA keep < ~1.5 %)")
print(f"cord opening {CORD_W:.0f} x {CORD_H:.0f} mm, {CORD_H - BP_T:.1f} mm clear above back plate")
print(f"screws: 6-32, original plate screw + {BP_T:.1f} mm (round up)")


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


test_l = TAB_W + 2 * SLIT_W + 10
parts = {"back_plate.stl": bp, "cover.stl": cover,
         "snap_test.stl": cover ^ Manifold.cube((200, test_l, 200)).translate((-100, -test_l / 2, -1))}
for name, m in parts.items():
    write_stl(m, name)
    b = m.bounding_box()
    print(f"{name:15s} {b[3]-b[0]:6.1f} x {b[4]-b[1]:6.1f} x {b[5]-b[2]:6.1f} mm  solid {m.volume()/1000:5.1f} cm3"
          f"  pieces {len(m.decompose())}  status {m.status()}")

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

        wp = Manifold.cube((PLATE_W, PLATE_L, 5.6)).translate((-PLATE_W / 2, -PLATE_L / 2, -5.6))
        exploded = cover.translate((0, 0, 35))
        fig = plt.figure(figsize=(18, 6))
        views = [("Exploded: cover / back plate / wall plate",
                  [(exploded, "#d08c3c"), (bp, "#4a7fb5"), (wp, "#e0e0e0")], (22, -55), (-10, 90)),
                 ("Cover underside: flex tabs + barbs, cord openings", [(cover, "#d08c3c")], (-55, -60), (-10, 55))]
        for i, (title, objs, (el, az), zl) in enumerate(views):
            ps = [tris(m, c) for m, c in objs]
            v = np.concatenate([p[0] for p in ps]); col = np.concatenate([p[1] for p in ps])
            ax = fig.add_subplot(1, 3, i + 1, projection="3d", proj_type="ortho")
            ax.add_collection3d(Poly3DCollection(v, facecolors=col, edgecolor="none"))
            ax.set_xlim(-65, 65); ax.set_ylim(-65, 65); ax.set_zlim(*zl)
            ax.set_box_aspect((130, 130, zl[1] - zl[0])); ax.view_init(el, az)
            ax.set_title(title); ax.set_axis_off()
        ax2 = fig.add_subplot(1, 3, 3)
        to_xz = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0.0]], float)   # section at y = 0 (tabs)
        for m, c in [(cover, "#d08c3c"), (bp, "#4a7fb5")]:
            for poly in m.transform(to_xz).slice(0.0).to_polygons():
                p = np.asarray(poly); ax2.fill(p[:, 0], p[:, 1], color=c)
        ax2.fill([-PLATE_W/2, PLATE_W/2, PLATE_W/2, -PLATE_W/2], [-5.6, -5.6, 0, 0], color="#cccccc")
        ax2.set_aspect("equal"); ax2.set_xlabel("left / right (mm)"); ax2.set_ylabel("out from wall plate (mm)")
        ax2.set_title("Section through the snap tabs (seated)")
        ins = ax2.inset_axes([0.36, 0.30, 0.3, 0.3])
        for m, c in [(cover, "#d08c3c"), (bp, "#4a7fb5")]:
            for poly in m.transform(to_xz).slice(0.0).to_polygons():
                p = np.asarray(poly); ins.fill(p[:, 0], p[:, 1], color=c)
        ins.fill([20, 40, 40, 20], [-5.6, -5.6, 0, 0], color="#cccccc")
        ins.set_xlim(27, 34.5); ins.set_ylim(-1.5, 6); ins.set_aspect("equal")
        ins.set_xticks([]); ins.set_yticks([]); ins.set_title("barb under ridge", fontsize=8)
        plt.tight_layout(); plt.savefig("outlet_cover_snap_preview.png", dpi=105); plt.close()
        print("preview written")
