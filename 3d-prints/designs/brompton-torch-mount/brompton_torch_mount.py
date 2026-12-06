"""
Brompton-clone fork-crown torch mount v2 - Bambu Lab A1 mini, ONE part, NO supports.

v2: replaces the v1 V-cradle with a short ribbed "handlebar" stub. The torch's own
rubber-strap holder wraps around it and rotates on it to set the beam angle, exactly
as on the handlebar. Ribs along the bar stop the strap creeping round on bumps.

Mounts on the front-brake centre bolt at the fork crown (where the stainless mudguard
tab is). Hole fits M5 / M6.
  A) Sandwich: plate on the bolt in front of the tab, steel washer, original nut.
     Plastic is then in the brake-bolt clamp: re-tighten after the first rides.
  B) Recommended: replace the nut with an M6 coupling nut (~20 mm, 10 mm hex), torque
     it onto the tab, bolt the plate to its front with M6x10 + washer.

Frame: X = across the bike (+X = rider's right), Y = forward along the bolt axis
(plate back face = Y 0 = tab face), Z = up the crown face. Bolt centre = origin.
Shape: back plate -> two side arms running forward -> bar between the arm tips. The
nut sits in the open space between the arms: tighten it with a 10 mm ring/open spanner
(handle down), not a ratchet - the bar blocks the axis. For B use a hex-head M6 screw.
Torch tail must stay in front of the crown face: holder no more than ~BAR_Y-5 mm from
the tail.

Print: lying on one arm (bar vertical = round + ribs crisp). The upper arm bridges
~20 mm from plate to bar - fine on a Bambu, no supports. PETG, 4 walls, 40 % infill.
Usage: python3 brompton_torch_mount.py [--preview]
"""
import math
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType

# ---------------- parameters (mm) - MEASURE + EDIT ----------------
BAR_D     = 22.2   # bar core diameter = where the strap sat on the handlebar (22.2 grips / 25.4 centre)
BAR_L     = 32.0   # clear length between the arms (must be wider than the strap holder)
BAR_Y     = 40.0   # bar axis forward of the tab face
BAR_Z     = 0.0    # bar axis height above the bolt centre
RIB_N     = 24     # grip ribs along the bar
RIB_H     = 0.4    # rib height
ARM_T     = 6.0    # arm thickness (X)
ARM_H     = 18.0   # arm height at the plate (Z)
BOSS_R    = 2.5    # material around the bar end inside each arm
BOLT_HOLE = 6.5
PLATE_T   = 5.0
TAB_W     = 22.0   # central contact pad width (stainless tab is ~18)
PAD_BOT   = -12.0  # pad bottom / top relative to bolt centre
PAD_TOP   = 9.0
RELIEF    = 1.5    # everything except the pad stands this far off the crown face
R_EDGE    = 2.0
SEG = 72

bar_r = BAR_D / 2
xa = BAR_L / 2                 # arm inner face
xb = BAR_L / 2 + ARM_T         # arm outer face

XZ = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)   # 2D (x,z) -> extrude +Y
YZ = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)   # 2D (y,z) -> extrude +X


def rnd(cs, rr):
    cs = cs.offset(rr, JoinType.Round, 2.0, SEG).offset(-rr, JoinType.Round, 2.0, SEG)
    return cs.offset(-rr, JoinType.Round, 2.0, SEG).offset(rr, JoinType.Round, 2.0, SEG)


def rect(x0, y0, x1, y1, rr=0.0):
    c = CrossSection.square((x1 - x0, y1 - y0)).translate((x0, y0))
    return rnd(c, rr) if rr else c


def ext(cs, a0, a1, rr0=0.0, rr1=0.0, m=XZ, steps=6):
    """Extrude cs from a0 to a1 along the matrix's extrusion axis, rounding either end."""
    def seg(c, s0, s1):
        return c.extrude(s1 - s0).translate((0, 0, s0)).transform(m)
    out = seg(cs, a0 + rr0, a1 - rr1)
    for i in range(1, steps + 1):
        a = i / steps * math.pi / 2
        if rr1:
            out += seg(cs.offset(-rr1 * (1 - math.cos(a)), JoinType.Round, 2.0, SEG), a0 + rr0, a1 - rr1 + rr1 * math.sin(a))
        if rr0:
            out += seg(cs.offset(-rr0 * (1 - math.cos(a)), JoinType.Round, 2.0, SEG), a0 + rr0 - rr0 * math.sin(a), a1 - rr1)
    return out


# ---------------- plate: central contact pad + full-width back beam ----------------
pad = ext(rect(-TAB_W / 2, PAD_BOT, TAB_W / 2, PAD_TOP, 3.0), 0, PLATE_T, rr1=1.2)
beam = ext(rect(-xb, BAR_Z - ARM_H / 2, xb, BAR_Z + ARM_H / 2, 3.0), RELIEF, PLATE_T, rr1=1.2)
plate = pad + beam

# ---------------- arms: hull(plate end, disc around the bar end) ----------------
arm2d = CrossSection.batch_hull([rect(RELIEF, BAR_Z - ARM_H / 2, RELIEF + 6, BAR_Z + ARM_H / 2),
                                 CrossSection.circle(bar_r + BOSS_R, SEG).translate((BAR_Y, BAR_Z))])
arm2d = rnd(arm2d, R_EDGE)
arms = ext(arm2d, xa, xb, rr0=1.0, rr1=1.5, m=YZ) + ext(arm2d, -xb, -xa, rr0=1.5, rr1=1.0, m=YZ)

# ---------------- ribbed bar ----------------
bar2d = CrossSection.circle(bar_r, SEG)
for i in range(RIB_N):
    t = 2 * math.pi * i / RIB_N
    bar2d += CrossSection.circle(RIB_H * 1.6, 16).translate(((bar_r + RIB_H - RIB_H * 1.6) * math.cos(t),
                                                            (bar_r + RIB_H - RIB_H * 1.6) * math.sin(t)))
bar = ext(bar2d.translate((BAR_Y, BAR_Z)), -xa - 1, xa + 1, m=YZ)

part = plate + arms + bar
r = BOLT_HOLE / 2       # teardrop pointing +X (= up when printed)
tear = CrossSection.circle(r, 48) + \
    CrossSection([[(r * .7071, -r * .7071), (r * 1.4142, 0), (r * .7071, r * .7071), (0, 0)]])
part -= ext(tear, -1, PLATE_T + 1)

# ---------------- checks ----------------
b = part.bounding_box()
print(f"size {b[3]-b[0]:.1f} x {b[4]-b[1]:.1f} x {b[5]-b[2]:.1f} mm, {part.volume()/1000:.1f} cm3, "
      f"status {part.status()}, genus {part.genus()}")
gap = (BAR_Y - bar_r - RIB_H) - PLATE_T
print(f"gap plate-front -> bar back: {gap:.1f} mm (nut ~5 + thread ~6 + strap must fit)")
print(f"lowest point {b[2]:.1f} / highest {b[5]:.1f} mm vs bolt centre")
nutzone = Manifold.cylinder(15, 8.5, 8.5, 48).rotate((-90, 0, 0)).translate((0, PLATE_T, 0))
print(f"nut / spanner zone overlap: {(nutzone ^ part).volume():.2f} mm3 (want 0)")


# ---------------- export ----------------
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


lay = np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0]], float)   # X -> up (lies on the -X arm)
pm = part.transform(lay)
pb = pm.bounding_box()
pm = pm.translate((-(pb[0] + pb[3]) / 2, -(pb[1] + pb[4]) / 2, -pb[2]))
write_stl(pm, "brompton_torch_mount_v2.stl")
pb = pm.bounding_box()
print(f"wrote brompton_torch_mount_v2.stl, print bbox {pb[3]-pb[0]:.1f} x {pb[4]-pb[1]:.1f} x {pb[5]-pb[2]:.1f}")

if __name__ == "__main__":
    import sys
    if "--preview" in sys.argv:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection

        def tris(m, color, alpha=1.0):
            mesh = m.to_mesh()
            v = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]
            n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
            sh = 0.35 + 0.65 * np.abs(n @ (np.array([-0.4, 0.5, 0.75]) / 1.06))
            cc = np.array(matplotlib.colors.to_rgb(color))[None, :] * sh[:, None]
            return v, np.c_[cc, np.full(len(cc), alpha)]

        nut = Manifold.cylinder(5, 5.77, 5.77, 6).rotate((-90, 0, 0)).translate((0, PLATE_T, 0))
        bolt = Manifold.cylinder(17, 3, 3, 24).rotate((-90, 0, 0)).translate((0, -6, 0))
        tab = Manifold.cube((18, 1.8, 40)).translate((-9, -1.8, -28))
        # example strap holder + torch, rotated on the bar to aim 5 deg down
        holder = (Manifold.cylinder(24, bar_r + 3.5, bar_r + 3.5, 48) - Manifold.cylinder(26, bar_r + 0.5, bar_r + 0.5, 48).translate((0, 0, -1))) \
            .rotate((0, 90, 0)).translate((-12, BAR_Y, BAR_Z))
        torch = Manifold.cylinder(120, 12.5, 12.5, 48).rotate((-90, 0, 0)).translate((0, 8, BAR_Z + bar_r + 3.5 + 12.5))
        crown = Manifold.cube((60, 40, 75)).translate((-30, -41.8, -15))   # crown + head tube zone (keep out)
        ctx = [(nut, "#999999"), (bolt, "#777777"), (tab, "#cccccc")]
        scenes = [([(part, "#3b82c4")] + ctx, (22, -55), "Mount (iso)", 1.0),
                  ([(crown, "#e8e8e8"), (part, "#3b82c4"), (holder, "#333333")] + ctx + [(torch, "#e0a030")], (0, 0), "Side: torch tail clear of crown (grey)", 0.3),
                  ([(part, "#3b82c4")] + ctx, (90, -90), "Top (crown face at bottom)", 1.0)]
        fig = plt.figure(figsize=(15, 5.5))
        for i, (objs, (el, az), title, ta) in enumerate(scenes):
            ax = fig.add_subplot(1, 3, i + 1, projection="3d", proj_type="ortho")
            for m, col in objs:
                v, cc = tris(m, col, ta if col == "#e0a030" else 1.0)
                ax.add_collection3d(Poly3DCollection(v, facecolors=cc, edgecolor="none"))
            if i == 1:
                ax.set_xlim(-50, 50); ax.set_ylim(-45, 135); ax.set_zlim(-40, 60); ax.set_box_aspect((100, 180, 100))
            else:
                ax.set_xlim(-30, 30); ax.set_ylim(-5, 60); ax.set_zlim(-30, 30); ax.set_box_aspect((60, 65, 60))
            ax.view_init(el, az); ax.set_title(title); ax.set_axis_off()
        plt.tight_layout(); plt.savefig("brompton_torch_mount_v2_preview.png", dpi=110); plt.close()
        print("preview written")
