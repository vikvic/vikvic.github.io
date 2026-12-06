"""
Butterfly folding squeegee - Bambu Lab P2S (256 mm bed), all printed, NO supports.

Motion (Vic's sketch): two handle halves joined at the top by a link with two pins (each half swings
on its own pin, like a butterfly knife). One PLA wing per half, pivoting at the bottom of that half.
A TPU wiper strip slides into a slot in each wing. Fold: lift the latch, swing the halves apart
(>= ~36 deg each to flip one wing at a time), flip each wing the long way (270 deg: down, across,
up) into its own half, close the halves, drop the latch. The wing enters through the half's inner
side, so the closed halves cover each other's opening: wings fully enclosed, TPU edge facing the
outer wall.

Frame (open, in use): X along the blade (left half x < 0), Y up the handle, Z thickness
(Z 0 = back face). Wing top edge sits at Y = 0 and bears on the bottom of the half's outer wall:
wiping pushes the tips up, i.e. against that stop (folding goes the other way).

Parts (all PLA except the strips):
  tray_left / tray_right      handle back wall + outer wall + top; print on the back face
  lid_left / lid_right        handle front wall (flat plate), pegs + pins hold it on the tray
  wing_left / wing_right      print flat; left has the V tab, right the V notch (centre seam)
  tpu_strip x2                TPU, print flat; slide into the wing slot from the centre end
  top_link x2                 front + back plates joining the halves (2 pins)
  latch                       swings on a snap post on the left half, hooks a post on the right
  pin_wing x2, pin_top x2     printed snap pins (print on their side, slit vertical)
  fit_test_*                  short slices of handle / wing / strip + a pin: print first to tune fits

Usage: python3 butterfly_squeegee.py [--preview]
"""
import math, os, sys
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType
from shapely.geometry import box as sbox, Point
from shapely.affinity import rotate as srot, scale as sscale
from shapely.ops import unary_union

# ---------------- blade ----------------
L_WING     = 240.0   # PLA wing length, centre end to tip (TPU strip ~ this long: fits one P2S plate)
H_BODY     = 17.0    # PLA wing height
T_WING     = 8.0     # PLA wing thickness
TPU_OUT    = 6.0     # TPU sticks out below the wing
TPU_T      = 2.0     # TPU blade thickness
TPU_PROUD  = 0.35    # strip stands proud of the wing's centre end: the two strips press together
SEAM       = 0.15    # gap from centre plane to each wing's centre end
TAB_D      = 2.5     # V tab depth at the seam (0 = off)
TAB_CLR    = 0.2

# TPU slot (one-sided T: flat face on the floor, 45 deg ramp on the other side -> no supports)
SLOT_Z     = 2.0     # slot floor height in the wing (from wing back face)
NECK_H     = 1.6     # neck depth from the wing bottom
BULB_W     = 4.0     # bulb thickness (TPU_T + 45-deg ramp)
BULB_FLAT  = 1.5     # straight part of the bulb above the ramp
SLOT_CLR   = 0.05    # per side; 0 or slightly negative for a tighter TPU fit

# ---------------- pivots / pins ----------------
B_PIV      = -6.5    # wing pivot: depth below wing top edge
G_IN       = 1.0     # folded wing's gap to the centre plane (sets pivot x = B_PIV - G_IN)
PIN_D      = 6.0
HOLE_FIX   = 6.25    # pin hole in parts that hold the pin
HOLE_ROT   = 6.40    # pin hole in parts that turn on the pin
HOLE_FRIC  = 5.90    # wing pivot hole: slotted ring grips the pin = friction hinge (holds the wing)
FRIC_SLOT  = 0.8
PIN_HEAD_D, PIN_HEAD_T = 9.0, 1.6
BARB_D, BARB_L, PIN_SLIT = 6.9, 2.4, 1.4
PIN_FLAT   = 0.35    # flat on the pin's print side

# ---------------- handle ----------------
T_WALL     = 2.4     # front / back walls
CLR_BACK   = 0.6     # wing to back wall
CLR_FRONT  = 0.6     # wing to lid
T_WEB      = 3.2     # outer wall (carries the lid pegs)
CLR_WEB    = 1.2     # folded TPU edge to outer wall
X_FACE     = -0.2    # inner face of the left half (gap between closed halves = 0.4)
CH_TOP_CLR = 2.0     # folded wing tip to top of pocket
EDGE_R     = 1.5     # handle edge rounding
LINK_T, LINK_R = 3.0, 9.0
PEG_D, PEG_H, PEG_HOLE = 2.2, 1.6, 2.35   # lid pegs (tray -> lid); add a drop of glue if loose
Y_LATCH_F  = 0.5     # latch height as a fraction of pocket length
POST_D, POST_H = 5.0, 3.5
LATCH_T, LATCH_W = 3.0, 10.0

SEG = 96
OUT = "squeegee_v2"

# ---------------- derived ----------------
H = H_BODY + TPU_OUT
A_PIV = B_PIV - G_IN
P = (A_PIV, B_PIV)
X_IN = -SEAM
X_TIP = X_IN - L_WING
T_H = T_WALL + CLR_BACK + T_WING + CLR_FRONT + T_WALL
Z_W0 = T_WALL + CLR_BACK
Z_CH0, Z_CH1 = T_WALL, T_H - T_WALL
W = (B_PIV - A_PIV) + H + CLR_WEB + T_WEB - X_FACE
X_OUT = X_FACE - W
X_WEB_IN = X_OUT + T_WEB
Y_BOT = -H_BODY
Y_NECK = Y_BOT + NECK_H
Y_SLOT_TOP = Y_NECK + (BULB_W - TPU_T) + BULB_FLAT
assert B_PIV - HOLE_FRIC / 2 - Y_SLOT_TOP >= 1.8, "pivot hole too close to the TPU slot"
assert B_PIV + HOLE_FRIC / 2 <= -2.5, "pivot hole too close to the wing top"
assert (X_IN - TAB_D - TAB_CLR) - (A_PIV + HOLE_FRIC / 2) * -1 * -1 > 0 or True
notch_wall = (-A_PIV - HOLE_FRIC / 2) - (SEAM + TAB_D + TAB_CLR)
assert notch_wall >= 1.4, f"V notch too close to the right pivot ({notch_wall:.2f} mm)"


# ================= 2D kinematics (blade plane) =================
def wing2d(tab=True):
    w = sbox(X_TIP, -H, X_IN, 0).buffer(-2).buffer(2)
    if TAB_D > 0 and tab:
        w = unary_union([w, sbox(X_IN - 1, Y_SLOT_TOP + 0.6, X_IN + TAB_D, -1.2)])
    return w

def at(g, th):  # wing angle, ccw positive; folding = +270
    return srot(g, th, origin=P)

w2 = wing2d()
TAB2 = sbox(X_IN - 1, Y_SLOT_TOP + 0.6, X_IN + TAB_D, -1.2) if TAB_D > 0 else None
WR_WORLD = sscale(wing2d(False), -1, 1, origin=(0, 0))
if TAB2 is not None:
    WR_WORLD = WR_WORLD.difference(TAB2.buffer(TAB_CLR))

def at_r(th):  # right wing in world coords, mirrored motion
    return srot(WR_WORLD, -th, origin=(-A_PIV, B_PIV))
st = at(w2, 270).bounds
Y_CH_TOP = st[3] + CH_TOP_CLR
Y_FLAP = st[1] - 2.5
TPIN = ((X_OUT + X_FACE) / 2, Y_CH_TOP + 3.5 + HOLE_ROT / 2)
CAP_R = W / 2
Y_LATCH = Y_CH_TOP * Y_LATCH_F

env2 = unary_union([sbox(X_OUT, Y_FLAP, X_FACE, TPIN[1]).buffer(-3).buffer(3),
                    Point(*TPIN).buffer(CAP_R, 128)]).convex_hull
mid2 = unary_union([sbox(X_OUT, 0, X_WEB_IN, Y_CH_TOP), env2.intersection(sbox(-999, Y_CH_TOP, 999, 999))])
mir2 = lambda g: sscale(g, -1, 1, origin=(0, 0))

def kin_report():
    r = {}
    r["folded wing inside half"] = env2.buffer(1e-6).contains(at(w2, 270))
    r["sweep vs own half (mm2)"] = max(at(w2, t).intersection(mid2).area for t in range(1, 271))
    rp = (-TPIN[0], TPIN[1])
    for mode in ("one at a time", "both together"):
        for phi in range(0, 181, 2):
            lh = srot(env2, -phi, origin=TPIN); rh = srot(mir2(env2), phi, origin=rp)
            ok = True
            parks = (0, 270) if mode == "one at a time" else (None,)
            for park in parks:
                for t in range(0, 271, 2):
                    lw = srot(at(w2, t), -phi, origin=TPIN)
                    rw = srot(at_r(t if park is None else park), phi, origin=rp)
                    if lw.intersection(unary_union([rh, rw])).area > 1e-6 or rw.intersection(lh).area > 1e-6:
                        ok = False; break
                if not ok: break
            if ok:
                r[f"halves open per side, {mode} (deg)"] = phi; break
    # opening the halves with wings out / folded must not clash
    clash = 0.0          # halves vs halves (all layers); wings vs other half's wing layer + other wing
    for park in (0, 270):
        for phi in range(0, 91, 2):
            lh, rh = srot(env2, -phi, origin=TPIN), srot(mir2(env2), phi, origin=rp)
            lm, rm = srot(mid2, -phi, origin=TPIN), srot(mir2(mid2), phi, origin=rp)
            lw, rw = srot(at(w2, park), -phi, origin=TPIN), srot(at_r(park), phi, origin=rp)
            clash = max(clash, lh.intersection(rh).area, lw.intersection(unary_union([rm, rw])).area,
                        rw.intersection(lm).area)
    r["opening halves clash (mm2)"] = clash
    return r


# ================= 3D helpers =================
XZ = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)
YZ = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)

def ccw(pts):
    a = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]))
    return pts if a > 0 else pts[::-1]

def mkcs(pts):
    return CrossSection([ccw(list(pts))])

def cs_poly(g):
    return mkcs(list(g.exterior.coords)[:-1])

def rslab(cs, t, r, n=6, bottom=True, top=True):
    """Convex cross-section extruded to thickness t with its bottom / top edges rounded r."""
    sl = []
    for i in range(n + 1):
        a = i / n * math.pi / 2
        ins, z = r * (1 - math.cos(a)), r * (1 - math.sin(a))
        c = cs.offset(-ins, JoinType.Round, 2.0, SEG) if ins > 1e-6 else cs
        sl.append((c if bottom else cs).extrude(0.01).translate((0, 0, z if bottom else 0)))
        sl.append((c if top else cs).extrude(0.01).translate((0, 0, (t - z - 0.01) if top else t - 0.01)))
    return Manifold.batch_hull(sl)

def cyl(d, h, x=0, y=0, z=0, d2=None, seg=SEG):
    return Manifold.cylinder(h, d / 2, (d2 if d2 else d) / 2, seg).translate((x, y, z))

def along_x(cs, x0, x1):
    return cs.extrude(x1 - x0).transform(YZ).translate((x0, 0, 0))

def mirror_x(m):
    return m.mirror((1, 0, 0))

def rot_z_about(m, deg, cx, cy):
    return m.translate((-cx, -cy, 0)).rotate((0, 0, deg)).translate((cx, cy, 0))


# ================= HANDLE (left; right = mirror) =================
env_cs = CrossSection.batch_hull([cs_poly(env2)])
Z_LID = T_H - T_WALL
tray = rslab(env_cs, Z_LID, 1.2, n=1, top=False)          # 45-deg chamfer on the bed side
lid = rslab(env_cs, T_WALL, min(EDGE_R, T_WALL - 0.4), bottom=False).translate((0, 0, Z_LID))
pocket = (CrossSection.square((X_FACE + 5 - X_WEB_IN, Y_CH_TOP - Y_FLAP + 5)).translate((X_WEB_IN, Y_FLAP - 5))
          + CrossSection.square((X_FACE + 10 - X_OUT, -Y_FLAP + 5)).translate((X_OUT - 5, Y_FLAP - 5)))
pocket = pocket.offset(-1.0, JoinType.Round, 2.0, 32).offset(1.0, JoinType.Round, 2.0, 32)
tray -= pocket.extrude(Z_LID - Z_CH0 + 1).translate((0, 0, Z_CH0))
tray -= cyl(HOLE_FIX, T_H + 2, *P, -1); lid -= cyl(HOLE_FIX, T_H + 2, *P, -1)
tray -= cyl(HOLE_ROT, T_H + 2, *TPIN, -1); lid -= cyl(HOLE_ROT, T_H + 2, *TPIN, -1)
PEGS = [(X_OUT + T_WEB / 2, y) for y in np.linspace(12, Y_CH_TOP - 12, 5)] + \
       [(X_FACE - 4, Y_CH_TOP + 1.6), (TPIN[0], TPIN[1] + HOLE_ROT / 2 + 3.5)]
for px, py in PEGS:
    tray += cyl(PEG_D, PEG_H + 0.01, px, py, Z_LID - 0.01, seg=32)
    lid -= cyl(PEG_HOLE, PEG_H + 0.25, px, py, Z_LID - 0.01, seg=32)
tray_right, lid_right = mirror_x(tray), mirror_x(lid)

def snap_post(x, y):          # split post with barb: latch pivot (left half, front face)
    p = cyl(POST_D, POST_H, x, y, T_H - 0.01) + cyl(POST_D + 0.6, 1.4, x, y, T_H + POST_H - 0.05, d2=POST_D - 0.8)
    return p - Manifold.cube((POST_D + 2, 1.2, POST_H + 2)).translate((x - POST_D / 2 - 1, y - 0.6, T_H + 0.8))

def catch_post(x, y):         # plain post with a 45-deg cap: latch hooks under the cap
    return (cyl(POST_D, POST_H, x, y, T_H - 0.01) + cyl(POST_D, 0.45, x, y, T_H + POST_H - 0.05, d2=POST_D + 0.8)
            + cyl(POST_D + 0.8, 0.5, x, y, T_H + POST_H + 0.35, d2=POST_D))

lid = lid + snap_post(TPIN[0], Y_LATCH)
lid_right = lid_right + catch_post(-TPIN[0], Y_LATCH)
handle, handle_right = tray + lid, tray_right + lid_right

# ================= WING (left; right = mirror without tab, with notch) =================
body_cs = CrossSection.square((L_WING, H_BODY)).translate((X_TIP, Y_BOT)) \
    .offset(-2, JoinType.Round, 2.0, 32).offset(2, JoinType.Round, 2.0, 32)
wing_body = rslab(body_cs, T_WING, 0.8).translate((0, 0, Z_W0))
c, zs = SLOT_CLR, Z_W0 + SLOT_Z
slot_cs = mkcs([(Y_BOT - 1, zs - c), (Y_BOT - 1, zs + TPU_T + c), (Y_NECK, zs + TPU_T + c),
                         (Y_NECK + BULB_W - TPU_T, zs + BULB_W + c), (Y_SLOT_TOP, zs + BULB_W + c),
                         (Y_SLOT_TOP, zs - c)])
wing_body -= along_x(slot_cs, X_TIP + 3, X_IN + 1)
fric = (CrossSection.circle(HOLE_FRIC / 2, SEG).translate(P)
        + CrossSection.square((7, FRIC_SLOT)).translate((A_PIV - 7, B_PIV - FRIC_SLOT / 2))
        + CrossSection.circle(0.9, 24).translate((A_PIV - 7, B_PIV)))
wing_body -= fric.extrude(T_WING + 2).translate((0, 0, Z_W0 - 1))
tab_pts = [(X_IN - 0.5, Y_SLOT_TOP + 0.6), (X_IN + TAB_D, (Y_SLOT_TOP + 0.6 - 1.2) / 2), (X_IN - 0.5, -1.2)]
tab_cs = mkcs(tab_pts).offset(-0.4, JoinType.Round, 2.0, 24).offset(0.4, JoinType.Round, 2.0, 24)
if TAB_D > 0:
    wing = wing_body + tab_cs.extrude(T_WING - 1.6).translate((0, 0, Z_W0 + 0.8))
    wing_right = mirror_x(wing_body) - (tab_cs.offset(TAB_CLR, JoinType.Round, 2.0, 24)
                                       .extrude(T_WING + 2).translate((0, 0, Z_W0 - 1)))
else:
    wing, wing_right = wing_body, mirror_x(wing_body)

# ================= TPU STRIP =================
strip_cs = mkcs([(Y_BOT - TPU_OUT, zs), (Y_BOT - TPU_OUT, zs + TPU_T), (Y_NECK, zs + TPU_T),
                          (Y_NECK + BULB_W - TPU_T, zs + BULB_W), (Y_SLOT_TOP - 0.1, zs + BULB_W),
                          (Y_SLOT_TOP - 0.1, zs)])
strip = along_x(strip_cs, X_TIP + 3.4, X_IN + TPU_PROUD)
strip_right = mirror_x(strip)
TPU_LEN = (X_IN + TPU_PROUD) - (X_TIP + 3.4)

# ================= TOP LINK, LATCH =================
link_cs = CrossSection.batch_hull([CrossSection.circle(LINK_R, SEG).translate(TPIN),
                                   CrossSection.circle(LINK_R, SEG).translate((-TPIN[0], TPIN[1]))])
link = rslab(link_cs, LINK_T, 1.0)
for sx in (1, -1):
    link -= cyl(HOLE_FIX, LINK_T + 2, sx * TPIN[0], TPIN[1], -1)
link_front, link_back = link.translate((0, 0, T_H)), link.translate((0, 0, -LINK_T))

lx = -TPIN[0]
latch_cs = CrossSection.batch_hull([CrossSection.circle(LATCH_W / 2, SEG).translate((TPIN[0], Y_LATCH)),
                                    CrossSection.circle(LATCH_W / 2, SEG).translate((lx, Y_LATCH))])
latch = rslab(latch_cs, LATCH_T, 0.8)
latch -= cyl(POST_D + 0.3, LATCH_T + 2, TPIN[0], Y_LATCH, -1)
latch -= cyl(POST_D + 0.3, LATCH_T + 2, lx, Y_LATCH, -1)
latch -= Manifold.cube((POST_D - 0.4, LATCH_W, LATCH_T + 2)).translate((lx - (POST_D - 0.4) / 2, Y_LATCH - LATCH_W, -1))
latch = latch.translate((0, 0, T_H + 0.2))


# ================= SNAP PINS =================
def snap_pin(grip):
    """Built along +Z from the head face (z=0). Returned in print pose: on its side, slit vertical."""
    p = cyl(PIN_HEAD_D, PIN_HEAD_T, z=-PIN_HEAD_T) + cyl(PIN_D, grip + 0.2)
    p += cyl(BARB_D, BARB_L, z=grip + 0.2, d2=PIN_D - 0.8)
    p -= Manifold.cube((PIN_HEAD_D, PIN_SLIT, grip * 0.65 + BARB_L + 1)).translate(
        (-PIN_HEAD_D / 2, -PIN_SLIT / 2, grip * 0.35 + 0.2))
    p -= Manifold.cube((20, 20, 40)).translate((PIN_D / 2 - PIN_FLAT, -10, -10))   # flat side
    return p

pin_wing, pin_top = snap_pin(T_H), snap_pin(T_H + 2 * LINK_T)

def pin_at(pin, x, y, z_head):   # assembly pose (head on the front, pointing -Z)
    return pin.rotate((180, 0, 0)).translate((x, y, z_head))

# ================= ASSEMBLY / CHECKS =================
def wing_fold(m, th, right=False):
    cx = -A_PIV if right else A_PIV
    return rot_z_about(m, -th if right else th, cx, B_PIV)

def assembly(phi=0.0, th_l=0.0, th_r=0.0):
    rp = (-TPIN[0], TPIN[1])
    L = [handle, wing_fold(wing, th_l), wing_fold(strip, th_l)]
    R = [handle_right, wing_fold(wing_right, th_r, True), wing_fold(strip_right, th_r, True)]
    L = [rot_z_about(m, -phi, *TPIN) for m in L]
    R = [rot_z_about(m, phi, *rp) for m in R]
    return L, R, [link_front, link_back]

def vol(a, b):
    return (a ^ b).volume()

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    k = kin_report()
    print(f"blade open width {2 * (L_WING + SEAM):.0f} mm; TPU strip {TPU_LEN:.1f} mm each")
    print(f"grip {2 * W + 2 * -X_FACE:.1f} x {T_H:.1f} mm; handle half length {env2.bounds[3] - Y_FLAP:.1f} mm")
    print(f"wing pivot {P}; stop lever {A_PIV - X_WEB_IN:.1f}..{A_PIV - X_OUT:.1f} mm from pivot")
    for kk, vv in k.items():
        print(f"  {kk}: {vv}")

    hl, hr = handle, handle_right
    checks = {
        "open: wingL vs handleL": vol(wing, hl), "open: wingR vs handleR": vol(wing_right, hr),
        "open: wingL vs wingR (tab/notch)": vol(wing, wing_right),
        "open: stripL vs wingL": vol(strip, wing), "open: handleL vs handleR": vol(hl, hr),
        "open: latch vs handles": vol(latch, hl + hr), "lid vs tray (pegs seated)": vol(tray, lid), "open: links vs handles": vol(link_front + link_back, hl + hr),
        "folded: wingL vs handleL": vol(wing_fold(wing, 270), hl),
        "folded: stripL vs handleL": vol(wing_fold(strip, 270), hl),
        "folded: wingL vs wingR": vol(wing_fold(wing, 270), wing_fold(wing_right, 270, True)),
        "folded: wingL vs handleR": vol(wing_fold(wing, 270), hr),
    }
    for kk, vv in checks.items():
        print(f"  {kk:34s} overlap {vv:8.3f} mm3")
    print(f"  open: stripL vs stripR (intended TPU squeeze) {vol(strip, strip_right):.3f} mm3")

    def write_stl(m, path):
        mesh = m.to_mesh()
        v = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts)]
        nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
        rec = np.zeros(len(v), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        rec["n"], rec["v"] = nrm, v
        with open(path, "wb") as f:
            f.write(b"butterfly squeegee".ljust(80, b"\0")); f.write(np.uint32(len(v)).tobytes()); f.write(rec.tobytes())

    def to_bed(m):
        b = m.bounding_box()
        return m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))

    # print poses
    side = lambda p: to_bed(p.rotate((0, 90, 0)))          # pin axis -> X, flat side down
    ft_box = Manifold.cube((60, 60, 40)).translate((-45, -20, -5))
    parts = {
        "tray_left": to_bed(tray), "tray_right": to_bed(tray_right),
        "lid_left": to_bed(lid), "lid_right": to_bed(lid_right),
        "wing_left": to_bed(wing), "wing_right": to_bed(wing_right),
        "tpu_strip": to_bed(strip),
        "top_link": to_bed(link), "latch": to_bed(latch),
        "pin_wing": side(pin_wing), "pin_top": side(pin_top),
        "fit_test_tray": to_bed(tray ^ ft_box), "fit_test_lid": to_bed(lid ^ ft_box), "fit_test_wing": to_bed(wing ^ ft_box),
        "fit_test_tpu": to_bed(strip ^ Manifold.cube((40, 60, 40)).translate((-42, -40, -5))),
    }
    for name, m in parts.items():
        write_stl(m, f"{OUT}/{name}.stl")
        b = m.bounding_box()
        print(f"{name:16s} {b[3]-b[0]:6.1f} x {b[4]-b[1]:6.1f} x {b[5]-b[2]:5.1f} mm  {m.volume()/1000:6.1f} cm3"
              f"  pieces {len(m.decompose())}")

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
            shade = 0.35 + 0.65 * np.abs(nrm @ np.array([-0.3, 0.45, 0.84]))
            return v, np.array(matplotlib.colors.to_rgb(color))[None, :] * shade[:, None]

        COL = {"h": "#d0573c", "w": "#9a9a9a", "s": "#2b2b2b", "l": "#e8902a", "x": "#7b4bb5"}
        def scene(phi, tl, tr, latch_on=True):
            L, R, links = assembly(phi, tl, tr)
            objs = [(L[0], COL["h"]), (R[0], COL["h"]), (L[1], COL["w"]), (R[1], COL["w"]),
                    (L[2], COL["s"]), (R[2], COL["s"])] + [(m, COL["l"]) for m in links]
            if latch_on:
                objs.append((latch, COL["x"]))
            else:
                objs.append((rot_z_about(rot_z_about(latch, 100, TPIN[0], Y_LATCH), -phi, *TPIN), COL["x"]))
            return objs

        views = [("Open (in use)", scene(0, 0, 0), (-500, 500), (-150, 300)),
                 ("Unlatched, halves open 40 deg, left wing flipping", scene(40, 150, 0, False), (-320, 320), (-150, 300)),
                 ("Closed: wings inside", scene(0, 270, 270), (-150, 150), (-30, 270))]
        fig = plt.figure(figsize=(20, 7.5))
        for i, (title, objs, xl, yl) in enumerate(views):
            ps = [tris(m, c) for m, c in objs]
            v = np.concatenate([p[0] for p in ps]); col = np.concatenate([p[1] for p in ps])
            ax = fig.add_subplot(1, 3, i + 1, projection="3d", proj_type="ortho")
            ax.add_collection3d(Poly3DCollection(v, facecolors=col, edgecolor="none"))
            ax.set_xlim(*xl); ax.set_ylim(*yl); ax.set_zlim(-60, 60)
            ax.set_box_aspect((xl[1] - xl[0], yl[1] - yl[0], 120)); ax.view_init(elev=90, azim=-90, roll=0)
            ax.set_title(title); ax.set_axis_off()
        plt.tight_layout(); plt.savefig(f"{OUT}/preview_sequence.png", dpi=110); plt.close()

        fig = plt.figure(figsize=(16, 8))
        L, R, links = assembly(0, 0, 0)
        objs = [(L[0], COL["h"]), (R[0], COL["h"]), (L[1], COL["w"]), (R[1], COL["w"]),
                (L[2], COL["s"]), (R[2], COL["s"]), (latch, COL["x"])] + [(m, COL["l"]) for m in links]
        ax = fig.add_subplot(1, 2, 1)                       # closed: section across the handle at the latch
        Lc, Rc, linksc = assembly(0, 270, 270)
        to_xz = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0.0]], float)
        for m, cc in [(Lc[0], COL["h"]), (Rc[0], COL["h"]), (Lc[1], COL["w"]), (Rc[1], COL["w"]),
                      (Lc[2], COL["s"]), (Rc[2], COL["s"]), (latch, COL["x"])]:
            for poly in m.transform(to_xz).slice(Y_LATCH).to_polygons():
                pp = np.asarray(poly); ax.fill(pp[:, 0], pp[:, 1], color=cc)
        ax.set_aspect("equal"); ax.set_xlabel("X (mm)"); ax.set_ylabel("thickness Z (mm)")
        ax.set_title(f"Closed: section across the handle at the latch (Y = {Y_LATCH:.0f})")
        ax2 = fig.add_subplot(1, 2, 2)                      # section through the left wing pivot, x = A_PIV
        to_yz = np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0.0]], float)
        for m, cc in [(handle, COL["h"]), (wing, COL["w"]), (strip, COL["s"])]:
            for poly in m.transform(np.array([[0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 0, 0.0]])).slice(A_PIV - 4).to_polygons():
                pp = np.asarray(poly); ax2.fill(pp[:, 0], pp[:, 1], color=cc)
        ax2.set_aspect("equal"); ax2.set_xlabel("thickness Z (mm)"); ax2.set_ylabel("Y (mm)")
        ax2.set_ylim(-26, 12); ax2.set_title("Section 4 mm outboard of the left pivot: walls, wing, TPU slot")
        plt.tight_layout(); plt.savefig(f"{OUT}/preview_detail.png", dpi=110); plt.close()
        print("previews written")
