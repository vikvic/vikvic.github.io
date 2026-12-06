"""
Sofa arm table - Bambu Lab A1 mini. Two parts + a 1.75 mm filament pin, NO supports.

  clip  : inverted-U catch that straddles the sofa arm. Channel is 46 mm wide and its
          ceiling slopes 10 deg (arm drops toward the front), so the top is LEVEL.
  tray  : 160 x 160 mm, hinged on the catch's OUTER top edge. Deployed it rests on the
          clip and reaches ~10 cm past the inner leg toward the seat. To stow: lift the
          seat-side edge, flip it over the top (270 deg); it hangs flat down the outside.
          v2: clip riser raised 27.6 mm (50% of v1 front height) to clear the sitter's legs.
  pin   : 160 mm of 1.75 mm filament pushed through the knuckles, ends melted/glued.

Modelling frame: X = across the arm (+X = outside), Y = along the arm (+Y = toward the
backrest), Z = up, clip top = Z 0. With +X outside this frame is the LEFT arm (seen by the
sitter); the right-arm clip is its mirror. The tray is symmetric and fits either side.

Print orientation (all support-free):
  clip : standing on its FRONT end face. Channel ceiling / leg bottoms are ~80 deg walls,
         hinge bores are vertical, knuckle undersides are 45 deg tapers.
  tray : flat, bottom down. Top edges rounded, hinge bore is a teardrop (point up).
Usage: python3 sofa_arm_table.py [--preview] -> clip_right.stl, clip_left.stl, tray.stl,
       test_slice_back_right.stl (+ sofa_arm_table_preview.png). Prints a 0-270 deg fold collision check.
"""
import math
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType

# ---------------- parameters (mm) ----------------
ARM_W      = 46.0     # channel width = arm width (snug on fabric)
SLOPE_DEG  = 10.0     # arm drops this much toward the front
WALL       = 4.0      # leg thickness
TOP_MIN    = 4.0      # solid above channel at the back (thin) end, before RAISE
LEG        = 30.0     # leg depth below the channel ceiling
CLIP_L     = 120.0    # clip length along the arm
RAISE_PCT  = 50.0     # lift the tray by this % of the clip's original front height (keeps legs clear)

TRAY_W     = 160.0    # across the arm, incl. hinge knuckle (reaches ~10 cm past the inner leg)
TRAY_L     = 160.0    # along the arm
TRAY_T     = 5.0      # tray thickness
R_TOP      = 2.0      # tray top-edge round
R_PLAN     = 10.0     # tray seat-side corner radius

K_R        = 4.0      # knuckle radius
AXIS_OUT   = 2.5      # hinge axis outboard of the clip's outer face (stow clearance)
GAP        = 0.4      # axial gap between knuckles
NOTCH      = 12.0     # tray pocket around each clip knuckle; the knuckle gusset fills a disc of NOTCH-0.8
CLIP_KN    = [(0.0, 20.0), (50.0, 70.0), (100.0, 120.0)]   # clip knuckles (Y)
PIN_D      = 1.75
BORE_CLIP  = 2.0      # vertical bore in the clip (round)
BORE_TRAY  = 2.2      # horizontal teardrop bore in the tray (pin turns here)
SLICE_T    = 12.0     # thickness of the fit-test slice

SEG = 64
TAN = math.tan(math.radians(SLOPE_DEG))
RAISE = RAISE_PCT / 100 * (TOP_MIN + CLIP_L * TAN + LEG)   # 27.6 mm
TOP = TOP_MIN + RAISE                        # solid above channel at the back end
HALF = ARM_W / 2 + WALL                      # 27
AX_X = HALF + AXIS_OUT                       # 29.5  hinge axis X
AX_Z = K_R                                   # 4.0   hinge axis Z (tray bottom = clip top = 0)
TRAY_Y0 = (CLIP_L - TRAY_L) / 2              # -20
TRAY_X0 = AX_X + K_R - TRAY_W                # -126.5 seat-side edge

XZ = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)   # 2D(x,z) extruded -> +Y


def xz_extrude(cs, y0, y1):
    return cs.extrude(y1 - y0).transform(XZ).translate((0, y0, 0))


def rrect(x0, y0, x1, y1, r):
    return (CrossSection.square((x1 - x0 - 2 * r, y1 - y0 - 2 * r)).translate((x0 + r, y0 + r))
            .offset(r, JoinType.Round, 2.0, SEG))


# ================= CLIP =================
# U section (XZ) referenced to the BACK end: ceiling at -TOP, legs to -(TOP+LEG).
z_ceil, z_leg = -TOP, -(TOP + LEG)
u = CrossSection.square((2 * HALF, 80 - z_leg)).translate((-HALF, z_leg)) \
    - CrossSection.square((ARM_W, 200)).translate((-ARM_W / 2, z_ceil - 200))
u = u.offset(1.9, JoinType.Round, 2.0, SEG).offset(-1.9, JoinType.Round, 2.0, SEG)    # channel fillets
u = u.offset(-1.9, JoinType.Round, 2.0, SEG).offset(1.9, JoinType.Round, 2.0, SEG)    # round leg tips
shear = np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, TAN, 1, -CLIP_L * TAN]], float)
u3 = xz_extrude(u, 0, CLIP_L).transform(shear)        # front end drops 21.2 mm

# level top, rounded top corners (inner r3, hinge side r2)
blk = CrossSection.square((2 * HALF, 300)).translate((-HALF, -300))
blk = (blk - CrossSection.square((3, 3)).translate((-HALF, -3))
           + CrossSection.circle(3, SEG).translate((-HALF + 3, -3))
           - CrossSection.square((2, 2)).translate((HALF - 2, -2))
           + CrossSection.circle(2, SEG).translate((HALF - 2, -2)))
blk = blk ^ CrossSection.square((2 * HALF, 300)).translate((-HALF, -300))
clip = u3 ^ xz_extrude(blk, 0, CLIP_L)

# hinge knuckles: circle on the axis + a wide gusset into the clip's outer top corner.
# Everything within NOTCH-0.8 of the axis is never swept by the tray (its pockets are NOTCH deep),
# so the gusset fills that whole disc instead of a thin neck.
r_web = NOTCH - 0.8
kn2d = (CrossSection.batch_hull([CrossSection.circle(K_R, SEG).translate((AX_X, AX_Z)),
                                 CrossSection.square((10.0, 10.0)).translate((HALF - 10.0, -10.0))])
        ^ CrossSection.circle(r_web, SEG).translate((AX_X, AX_Z))) \
       + CrossSection.circle(K_R, SEG).translate((AX_X, AX_Z))
s2 = math.sqrt(2.0)
for y0, y1 in CLIP_KN:
    k = xz_extrude(kn2d, y0, y1)
    if y0 > 0:                       # 45 deg undersides (print is Y-up): grow from the clip body
        k = k.trim_by_plane([0, 1 / s2, -1 / s2], y0 / s2)                  # y >= y0 + z
        k = k.trim_by_plane([-1 / s2, 1 / s2, 0], (y0 - HALF) / s2)         # y >= y0 + (x - HALF)
    clip += k
clip -= xz_extrude(CrossSection.circle(BORE_CLIP / 2, 32).translate((AX_X, AX_Z)), -1, CLIP_L + 1)

# ================= TRAY =================
fp = CrossSection.square((AX_X - TRAY_X0 - R_PLAN, TRAY_L)).translate((TRAY_X0 + R_PLAN, TRAY_Y0)) \
     + rrect(TRAY_X0, TRAY_Y0, TRAY_X0 + 2 * R_PLAN + 1, TRAY_Y0 + TRAY_L, R_PLAN)
layers = [fp.offset(-0.5, JoinType.Round, 2.0, SEG).extrude(0.01),          # 0.5 bottom chamfer
          fp.extrude(0.01).translate((0, 0, 0.5)),
          fp.extrude(0.01).translate((0, 0, TRAY_T - R_TOP))]
for i in range(1, 9):
    a = i / 8 * math.pi / 2
    ins = R_TOP * (1 - math.cos(a))
    z = TRAY_T - R_TOP + R_TOP * math.sin(a) - (0.01 if i == 8 else 0)
    layers.append(fp.offset(-ins, JoinType.Round, 2.0, SEG).extrude(0.01).translate((0, 0, z)))
slab = Manifold.batch_hull(layers)

tray_kn = [(TRAY_Y0, CLIP_KN[0][0] - GAP)]
for (a0, a1), (b0, b1) in zip(CLIP_KN[:-1], CLIP_KN[1:]):
    tray_kn.append((a1 + GAP, b0 - GAP))
tray_kn.append((CLIP_KN[-1][1] + GAP, TRAY_Y0 + TRAY_L))
tray = slab
for y0, y1 in tray_kn:
    tray += xz_extrude(CrossSection.circle(K_R, SEG).translate((AX_X, AX_Z)), y0, y1)
for y0, y1 in CLIP_KN:                                   # clearance pockets for clip knuckles
    cut = rrect(AX_X - NOTCH, y0 - GAP, AX_X + 20, y1 + GAP, 1.0)
    tray -= cut.extrude(20).translate((0, 0, -5))
r = BORE_TRAY / 2
tear = CrossSection.circle(r, 32) + CrossSection([[(0, 0), (r * .7071, r * .7071), (0, r * 1.4142), (-r * .7071, r * .7071)]])
tray -= xz_extrude(tear.translate((AX_X, AX_Z)), TRAY_Y0 - 1, TRAY_Y0 + TRAY_L + 1)


# ================= checks =================
def rot_tray(deg):
    """Fold: + angle lifts the seat-side edge, 270 = hanging down the outside."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0]], float)
    return tray.translate((-AX_X, 0, -AX_Z)).transform(m).translate((AX_X, 0, AX_Z))


worst = max(((rot_tray(d) ^ clip).volume(), d) for d in range(0, 271, 5))
print(f"max clip/tray overlap over 0-270 deg: {worst[0]:.4f} mm3 at {worst[1]} deg")
print(f"stop check: overlap at -3 deg (should be >0, tray rests on clip): {(rot_tray(-3) ^ clip).volume():.1f} mm3")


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


stand_up = np.array([[1, 0, 0, 0], [0, 0, -1, 0], [0, 1, 0, 0]], float)   # front face (Y=0) -> bed
mirror_x = np.array([[-1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0]], float)
parts = {
    "clip_right.stl": to_bed(clip.transform(mirror_x).transform(stand_up)),
    "clip_left.stl": to_bed(clip.transform(stand_up)),
    "tray.stl": to_bed(tray),
    # fit test: real 12 mm slice of the right clip at its short (back) end, printed back face down
    "test_slice_back_right.stl": to_bed((clip ^ Manifold.cube((200, SLICE_T, 400)).translate((-100, CLIP_L - SLICE_T, -300)))
                                        .transform(mirror_x)
                                        .transform(np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0]], float))),
}
for name, m in parts.items():
    write_stl(m, name)
    b = m.bounding_box()
    vol = m.volume() / 1000
    print(f"{name:18s} {b[3]-b[0]:6.1f} x {b[4]-b[1]:6.1f} x {b[5]-b[2]:6.1f} mm  "
          f"solid {vol:6.1f} cm3  status {m.status()}")

if __name__ == "__main__":
    import sys
    if "--preview" in sys.argv:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        def tris(m, color):
            mesh = m.transform(mirror_x).to_mesh()           # show as RIGHT arm
            v = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]
            nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
            nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
            shade = 0.4 + 0.6 * np.abs(nrm @ np.array([-0.35, -0.55, 0.76]))
            return v, np.array(matplotlib.colors.to_rgb(color))[None, :] * shade[:, None]

        views = [(0, (0, -90), "Deployed - front (facing sofa)"),
                 (270, (0, -90), "Folded - front (facing sofa)"),
                 (0, (0, 180), "Deployed - side (from outside)")]
        fig = plt.figure(figsize=(15, 5.5))
        for i, (ang, (el, az), title) in enumerate(views):
            parts3 = [tris(clip, "#8a8f98"), tris(rot_tray(ang), "#d08c3c")]
            v = np.concatenate([p[0] for p in parts3]); col = np.concatenate([p[1] for p in parts3])
            ax = fig.add_subplot(1, 3, i + 1, projection="3d", proj_type="ortho")
            ax.add_collection3d(Poly3DCollection(v, facecolors=col, edgecolor="none"))
            ax.set_xlim(-70, 130); ax.set_ylim(-30, 170); ax.set_zlim(-170, 30)
            ax.set_box_aspect((200, 200, 200)); ax.view_init(el, az)
            ax.set_title(title); ax.set_axis_off()
        plt.tight_layout(); plt.savefig("sofa_arm_table_preview.png", dpi=110); plt.close()
        print("previews written")
