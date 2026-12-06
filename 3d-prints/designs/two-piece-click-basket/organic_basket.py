"""
Two-piece rectangular basket with slotted walls/floor - Bambu Lab A1 mini (180 x 180 x 180).
Each half fits 176 x 176 x 88 mm (2 mm bed margin). Assembled: ~344 x 176 x 88 mm.

Joint (glueless, click-together, 2 prints): drop B straight down onto A until both latches click.
  - Walls: at each side wall B has a vertical dovetail key that drops into a dovetail slot in a
    post on A. Holds both faces: locks sideways (Y) and pull-apart (X).
  - Floor: 3 jigsaw knobs on B drop into sockets in A's floor (keeps the floor seam closed).
  - Lift-off (Z): a horizontal cantilever latch arm on B (inside face of each wall) clicks a hook
    into a pocket in A's post. Arm runs along the build plate (flex in-plane with the layers),
    tapered 1.6 -> 1.0 mm, ~0.9% strain at 1.0 mm hook depth. Release: pull the arm tip inward.
Patterns: vertical slots with 45-deg pointed tops on the walls (ribs run floor-to-rim),
          slots across the width on the floor (ribs span the short direction).
Support-free rules:
  - joint posts/keys/slots are plan-view shapes extruded straight up (no overhangs)
  - latch arm underside slopes 45 deg; hook lead-in 30 deg from vertical
  - wall holes pointed at 45 deg; floor holes sit on the plate
  - vertical corners rounded in plan, inward rolled rim (45-deg underside), 45 deg bottom chamfer
X = length, Y = width, Z = up.  Usage: python3 organic_basket.py
"""
import math
import numpy as np
from shapely.geometry import Polygon, box
from shapely.geometry.polygon import orient
from manifold3d import Manifold, CrossSection, JoinType

# ---------------- parameters (mm) ----------------
BED, MARGIN = 180.0, 2.0
MAXD = BED - 2 * MARGIN          # 176: max extent of each piece in X, Y, Z
W = MAXD                          # basket width
H = MAXD / 2                      # basket height (88 mm)
P_KNOB = 8.0                      # how far B's floor knobs reach into A (B's longest protrusion)
LA = MAXD                         # piece A length (= seam position)
LT = LA + MAXD - P_KNOB           # total assembled length (B incl. knobs = 176)
T_WALL, T_BOT = 1.2, 2.4          # walls 1.2 mm, floor 2.4 mm
R_CORNER = 14.0                   # vertical corner radius (outer)
RIM_D = 4.0                       # rolled rim bead diameter (curls inward, outer face flush)
RIM_R = RIM_D / 2
RIM_UC = RIM_R + 0.05             # bead centre, measured inward from the outer wall face
RIM_ZC = H - RIM_R                # bead centre height (walls rise to here)
CHAMFER = 0.6

SLOT_W = 9.0                      # slot width (walls and floor)
WALL_ROWS, FLOOR_ROWS = 2, 3      # slot rows (brick-staggered)
RIB = 3.2                         # strut width between holes
R_HOLE = 2.5                      # hole corner rounding
MIN_HOLE_AREA = 35.0
BORDER = 5.6                      # solid band at floor / corners (-20%, was 7)
TOP_BAND = 8.0                    # solid band under the rim (-20%, was 10)
SEAM_BAND = 18.0                  # solid band on B's side of the seam (covers the latch block)
SEAM_BAND_A = 16.0                # solid band on A's side (covers the post)

# floor knobs (piece B) / sockets (piece A)
KNOB_Y = [W * 0.25, W * 0.5, W * 0.75]
NECK_W, HEAD_R = 4.5, 3.0
CLEAR = 0.2
# wall dovetail joint: post on A with a slot, key on B. u = inward distance from the outer face
POST_W = 12.0                     # post depth (u): dovetail slot + latch pocket side by side
POST_A, BLOCK_B = 12.0, 14.0      # post length on A / key + latch-root block on B
KEY_D = 6.0                       # key reach past the seam
KEY_C = 5.0                       # key centreline (u)
KEY_NECK, KEY_HEAD = 3.6, 6.0     # slot width at the seam / at the far end (dovetail flare)
DT_CLR = 0.15                     # clearance per flank
# click latch: arm on B runs along the inside face of A's post, hook clicks into a pocket
ARM_ROOT = 12.0                   # arm root, inside B's block
ARM_L = 18.0                      # free arm length (tip reaches 6 mm past the seam)
ARM_GAP = 0.3                     # arm to post face
ARM_T0, ARM_T1 = 1.6, 1.0         # arm thickness at root / tip
HOOK_D, HOOK_LEN = 1.0, 4.0       # hook depth into the pocket / hook length along x
HOOK_LAND = 1.0                   # vertical land under the catch face
HOOK_Z = 46.0                     # catch face height (flat, 90 deg = no accidental release)
ARM_ZTOP = 50.0                   # arm top edge
POCKET_CLR = 0.2


def M(rows):
    return np.array(rows, dtype=float)

XZ = M([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]])   # 2D(u=x, v=z), extrude -> +y
YZ = M([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])   # 2D(u=y, v=z), extrude -> +x

# ---------------- Voronoi pattern ----------------
def roof(p):
    """Cut a 45-deg peak at the top vertex so the hole needs no bridging."""
    xs, ys = p.exterior.coords.xy
    i = int(np.argmax(ys))
    xt, yt = xs[i], ys[i]
    big = 1000
    return p.intersection(Polygon([(xt - big, yt - big), (xt, yt), (xt + big, yt - big)]))

def slot_polys(u0, u1, v0, v1, n_rows, pointed):
    """Brick-staggered slots, long along v, on a global u grid (continuous across the seam)."""
    L = (v1 - v0 - (n_rows - 1) * RIB) / n_rows
    p, w = SLOT_W + RIB, SLOT_W
    out = []
    for k in range(n_rows):
        va, vb = v0 + k * (L + RIB), v0 + k * (L + RIB) + L
        off = p / 2 if k % 2 else 0.0
        for i in range(int((u0 - off) // p) - 1, int((u1 - off) // p) + 2):
            c = i * p + off
            if pointed:
                pts = [(c - w / 2, va), (c + w / 2, va), (c + w / 2, vb - w / 2), (c, vb), (c - w / 2, vb - w / 2)]
            else:
                pts = [(c - w / 2, va), (c + w / 2, va), (c + w / 2, vb), (c - w / 2, vb)]
            out.append(Polygon(pts))
    return out

def holes(polys, region, wall, swap=False):
    """Clip, round, re-point (walls), drop slivers -> CrossSection. swap: polys are (v,u) -> (u,v)."""
    import shapely
    out = []
    for p in polys:
        h = p.intersection(region)
        if h.is_empty or h.geom_type != "Polygon":
            continue
        h = h.buffer(-R_HOLE, resolution=8).buffer(R_HOLE, resolution=8)
        if h.is_empty or h.geom_type != "Polygon":
            continue
        if wall:
            h = roof(h)
        if h.geom_type != "Polygon" or h.area < MIN_HOLE_AREA:
            continue
        if shapely.maximum_inscribed_circle(h).length < 2.0:      # narrower than 4 mm -> skip
            continue
        out.append(list(orient(h, 1.0).exterior.coords)[:-1])
    return CrossSection(out) if out else CrossSection()

z0, z1 = T_BOT + BORDER, H - TOP_BAND
FY0, FY1 = T_WALL + BORDER, W - T_WALL - BORDER
SIDE_SLOTS = slot_polys(0, LT, z0, z1, WALL_ROWS, True)          # (x, z)
END_SLOTS = slot_polys(0, W, z0, z1, WALL_ROWS, True)            # (y, z)
FLOOR_SLOTS = slot_polys(0, LT, FY0, FY1, FLOOR_ROWS, False)     # (x, y), long across the width

# ---------------- piece builder ----------------
def footprint(x0, x1, round_left, d=0.0):
    """Plan outline with two rounded corners; d insets it (same corner centres, aligned segments)."""
    R, r = R_CORNER, R_CORNER - d
    if round_left:
        cx = x0 + R
        return (CrossSection.square((x1 - cx, W - 2 * d)).translate((cx, d))
                + CrossSection.square((x1 - x0 - 2 * d, W - 2 * R)).translate((x0 + d, R))
                + CrossSection.circle(r, 96).translate((cx, R))
                + CrossSection.circle(r, 96).translate((cx, W - R)))
    cx = x1 - R
    return (CrossSection.square((cx - x0, W - 2 * d)).translate((x0, d))
            + CrossSection.square((x1 - x0 - 2 * d, W - 2 * R)).translate((x0 + d, R))
            + CrossSection.circle(r, 96).translate((cx, R))
            + CrossSection.circle(r, 96).translate((cx, W - R)))

def rim_profile(umap):
    """Wall + rolled-rim cross-section in (u, z); u = distance inward from the outer wall face.
    Round on top, 45-deg underside on the inner side (support-free), outer side flush with the wall."""
    from shapely.geometry import Point
    k = RIM_R * math.sqrt(0.5)
    zl = RIM_ZC - k - (RIM_UC + k - (T_WALL - 0.05))      # where the 45-deg underside enters the wall
    loc = Point(RIM_UC, RIM_ZC).buffer(RIM_R, resolution=12).union(
        Polygon([(0.1, RIM_ZC), (RIM_UC + k, RIM_ZC - k), (T_WALL - 0.05, zl), (0.1, zl)]))
    loc = loc.union(box(0, 0, T_WALL, RIM_ZC))          # full wall section, floor to rim
    pts = [(umap(u), v) for u, v in loc.exterior.coords[:-1]]
    return CrossSection([list(orient(Polygon(pts), 1.0).exterior.coords)[:-1]])

def rim(x0, x1, round_left):
    """Walls with rolled rim: one profile swept along straight runs + revolved corners."""
    R = R_CORNER
    def run_x(xa, xb, outer_y, sgn):          # along X, wall outer face at outer_y
        return rim_profile(lambda u: outer_y + sgn * u).extrude(xb - xa).transform(YZ).translate((xa, 0, 0))
    def run_y(ya, yb, outer_x, sgn):          # along Y, wall outer face at outer_x
        return rim_profile(lambda u: outer_x + sgn * u).extrude(yb - ya).transform(XZ).translate((0, ya, 0))
    def corner(cx, cy, start_deg):
        ring = rim_profile(lambda u: R - u).revolve(24, 90)   # 24/90deg = same angles as circle(R, 96)
        return ring.rotate((0, 0, start_deg)).translate((cx, cy, 0))
    e = 0.05
    if round_left:
        parts = [run_x(x0 + R - e, x1, 0, 1), run_x(x0 + R - e, x1, W, -1),
                 run_y(R - e, W - R + e, x0, 1),
                 corner(x0 + R, R, 180), corner(x0 + R, W - R, 90)]
    else:
        parts = [run_x(x0, x1 - R + e, 0, 1), run_x(x0, x1 - R + e, W, -1),
                 run_y(R - e, W - R + e, x1, -1),
                 corner(x1 - R, R, 270), corner(x1 - R, W - R, 0)]
    return sum(parts[1:], parts[0])

def knob():
    """Floor jigsaw knob on B, reaching -x into A, centred on y=0."""
    neck = CrossSection.square((3.5, NECK_W)).translate((LA - 2.5, -NECK_W / 2))
    head = CrossSection.circle(HEAD_R, 64).translate((LA - P_KNOB + HEAD_R, 0))
    k = neck + head
    return k.offset(0.8, JoinType.Round, 2.0, 32).offset(-0.8, JoinType.Round, 2.0, 32)  # fillet neck

def plan_cs(pts_xu, right):
    """(x, u) points -> CrossSection in (x, y) for the left (y=u) or right (y=W-u) wall."""
    pts = [(x, W - u if right else u) for x, u in pts_xu]
    return CrossSection([list(orient(Polygon(pts), 1.0).exterior.coords)[:-1]])

def rounded_block(xa, xb, ua, ub, r, corner_x, right):
    """Block in (x, u) with its inner corner (u=ub, x=corner_x) rounded in plan."""
    from shapely.geometry import Point
    sx = 1 if corner_x == xb else -1
    cx, cu = corner_x - sx * r, ub - r
    shp = box(xa, ua, xb, ub).difference(box(min(corner_x, cx), cu, max(corner_x, cx), ub)).union(
        Point(cx, cu).buffer(r, resolution=16)).intersection(box(xa, ua, xb, ub))
    return plan_cs(list(shp.exterior.coords)[:-1], right)

def dovetail(x_mouth, x_far, neck, head):
    return [(x_mouth, KEY_C - neck / 2), (x_far, KEY_C - head / 2),
            (x_far, KEY_C + head / 2), (x_mouth, KEY_C + neck / 2)]

def joint_parts(right):
    S = LA
    post = rounded_block(S - POST_A, S, 0, POST_W, 3.0, S - POST_A, right).extrude(H)
    u_face = POST_W + ARM_GAP                       # arm's post-side face
    block = rounded_block(S, S + BLOCK_B, 0, u_face - 1.0, 1.0, S + BLOCK_B, right).extrude(H)
    key = plan_cs(dovetail(S + 0.5, S - KEY_D, KEY_NECK - 2 * DT_CLR, KEY_HEAD - 2 * DT_CLR), right)
    key = key.offset(-0.8, JoinType.Round, 2.0, 16).offset(0.8, JoinType.Round, 2.0, 16)
    k0 = key.offset(-0.6, JoinType.Round, 2.0, 16).extrude(0.01)          # bottom chamfer
    key = Manifold.batch_hull([k0, key.extrude(H - 0.6).translate((0, 0, 0.6))])
    slot = plan_cs(dovetail(S + 1.0, S - KEY_D - 0.3, KEY_NECK, KEY_HEAD), right)
    slot = slot.offset(-1.0, JoinType.Round, 2.0, 16).offset(1.0, JoinType.Round, 2.0, 16)
    lead = Manifold.batch_hull([slot.extrude(0.01).translate((0, 0, H - 1.2)),
                                slot.offset(1.2, JoinType.Round, 2.0, 16).extrude(0.01).translate((0, 0, H + 0.01))])
    slot = slot.extrude(H + 2).translate((0, 0, -1)) + lead                 # 45-deg lead-in at top

    # ---- latch arm (B): plan = tapered beam + root pad + root fillet; side = 45-deg underside
    xr, xt = S + ARM_ROOT, S + ARM_ROOT - ARM_L
    pad = [(xr, u_face - 3.0), (S + BLOCK_B, u_face - 3.0), (S + BLOCK_B, u_face + ARM_T0), (xr, u_face + ARM_T0)]  # overlaps block
    beam = [(xt, u_face), (xr + 0.01, u_face), (xr + 0.01, u_face + ARM_T0), (xt, u_face + ARM_T1)]
    from shapely.geometry import Point
    fil = box(xr - 1.0, u_face - 1.0, xr, u_face).difference(Point(xr - 1.0, u_face - 1.0).buffer(1.0, resolution=16))
    arm_plan = plan_cs(pad, right) + plan_cs(beam, right) + plan_cs(list(fil.exterior.coords)[:-1], right)
    z_tip_bot = HOOK_Z - HOOK_LAND - HOOK_D / math.tan(math.radians(30)) - 1.0
    side = CrossSection([[(xt, z_tip_bot), (S + BLOCK_B, z_tip_bot - (S + BLOCK_B - xt)),
                          (S + BLOCK_B, ARM_ZTOP), (xt, ARM_ZTOP)]])
    arm = arm_plan.extrude(H) ^ side.extrude(W + 2).transform(XZ).translate((0, -1, 0))
    # hook on the arm's post-side face: flat catch on top, vertical land, 30-deg lead-in below
    ramp = HOOK_D / math.tan(math.radians(30))
    hp = [(u_face + 0.3, HOOK_Z), (u_face - HOOK_D, HOOK_Z), (u_face - HOOK_D, HOOK_Z - HOOK_LAND),
          (u_face, HOOK_Z - HOOK_LAND - ramp), (u_face + 0.3, HOOK_Z - HOOK_LAND - ramp)]
    hp = [((W - u) if right else u, z) for u, z in hp]
    hook = CrossSection([list(orient(Polygon(hp), 1.0).exterior.coords)[:-1]])
    hook = hook.extrude(HOOK_LEN).transform(YZ).translate((xt, 0, 0))
    arm += hook
    # pocket in A's post face that the hook clicks into
    pz0, pz1 = HOOK_Z - HOOK_LAND - ramp - 0.3, HOOK_Z + POCKET_CLR
    pu0, pu1 = POST_W - HOOK_D - 0.2, POST_W + 0.5
    if right:
        pu0, pu1 = W - pu1, W - pu0
    pocket = Manifold.cube((HOOK_LEN + 0.6, pu1 - pu0, pz1 - pz0)).translate((xt - 0.3, pu0, pz0))
    return post, block, key, slot, arm, pocket

def build(piece):
    A = piece == "A"
    x0, x1 = (0.0, LA) if A else (LA, LT)
    fp = footprint(x0, x1, round_left=A)
    floor = footprint(x0 + (0.3 if A else 0), x1 - (0 if A else 0.3), round_left=A, d=0.3).extrude(T_BOT)
    body = rim(x0, x1, A) + floor
    joints = [joint_parts(False), joint_parts(True)]
    for post, block, key, slot, arm, pocket in joints:
        body += post if A else block

    # usable hole spans along X for this piece (corner + seam bands kept solid)
    if A:
        ux0, ux1 = x0 + R_CORNER + BORDER, x1 - SEAM_BAND_A
    else:
        ux0, ux1 = x0 + SEAM_BAND, x1 - R_CORNER - BORDER
    wall_region = box(ux0, z0, ux1, z1)

    # side walls
    for name, y in (("left", -1.0), ("right", W - T_WALL - 1.0)):
        cs = holes(SIDE_SLOTS, wall_region, wall=True)
        body -= cs.extrude(T_WALL + 2).transform(XZ).translate((0, y, 0))
    # end wall
    xe = x0 - 1.0 if A else x1 - T_WALL - 1.0
    cs = holes(END_SLOTS, box(R_CORNER + BORDER, z0, W - R_CORNER - BORDER, z1), wall=True)
    body -= cs.extrude(T_WALL + 2).transform(YZ).translate((xe, 0, 0))
    # floor
    fx0 = (x0 + T_WALL + BORDER) if A else (x0 + SEAM_BAND)
    fx1 = (x1 - SEAM_BAND_A) if A else (x1 - T_WALL - BORDER)
    floor_region = box(fx0, FY0, fx1, FY1)
    body -= holes(FLOOR_SLOTS, floor_region, wall=False).extrude(T_BOT + 2).translate((0, 0, -1))

    # bottom chamfer (elephant-foot relief)
    slab0 = fp.offset(-CHAMFER, JoinType.Round, 2.0, 96).extrude(0.01)
    slab1 = fp.offset(0.2, JoinType.Round, 2.0, 96).extrude(H + 5).translate((0, 0, CHAMFER + 0.2))  # 45deg, clear of wall faces
    body = body ^ Manifold.batch_hull([slab0, slab1])

    k = knob()
    for post, block, key, slot, arm, pocket in joints:
        body = (body - slot - pocket) if A else (body + key + arm)
    if A:
        sock = k.offset(CLEAR, JoinType.Round, 2.0, 32)
        for y in KNOB_Y:
            body -= sock.translate((0, y)).extrude(T_BOT + 2).translate((0, 0, -1))
    else:
        for y in KNOB_Y:
            body += k.translate((0, y)).extrude(T_BOT)
    return body

def save_3mf(m, path):
    import trimesh
    mesh = m.to_mesh()
    t = trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=False)
    t.export(path)

def save_stl(m, path):
    mesh = m.to_mesh()
    verts = np.asarray(mesh.vert_properties)[:, :3]
    tris = np.asarray(mesh.tri_verts)
    v = verts[tris]
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    rec = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = n, v
    with open(path, "wb") as f:
        f.write(path.encode()[:80].ljust(80, b"\0"))
        f.write(np.uint32(len(tris)).tobytes())
        f.write(rec.tobytes())

if __name__ == "__main__":
    parts = {"A": build("A"), "B": build("B")}
    save_stl(parts["A"] + parts["B"], "organic_basket_assembly_preview.stl")
    for name, m in parts.items():
        b = m.bounding_box()
        m = m.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))
        save_stl(m, f"organic_basket_{name}.stl")
        save_3mf(m, f"organic_basket_{name}.3mf")
        b = m.bounding_box()
        vol = m.volume() / 1000
        print(f"{name}: {b[3]-b[0]:.1f} x {b[4]-b[1]:.1f} x {b[5]-b[2]:.1f} mm | "
              f"{vol:.0f} cm3 ~ {vol*1.24:.0f} g PLA | genus {m.genus()} | {m.status()}")
    print(f"assembled: {LT:.0f} x {W:.0f} x {H:.0f} mm, "
          f"inner volume ~ {(LT-2*T_WALL)*(W-2*T_WALL)*(H-T_BOT)/1e6:.1f} L")

# ---------------- latch test coupon ----------------
def coupon():
    """Slice of the left-wall joint (post + slot + pocket on A; key + latch arm on B), 56 mm tall.
    Print both, drop B onto A: it should click, hold, and release by pulling the arm tip inward."""
    from manifold3d import Manifold
    S, ztop = LA, 56.0
    cut_a = Manifold.cube((16 + 0.01, 22, ztop)).translate((S - 16, -1, 0))
    cut_b = Manifold.cube((22, 22, ztop)).translate((S - 8, -1, 0))
    a = build("A") ^ cut_a
    b = build("B") ^ cut_b
    # slot lead-in at the coupon's top (the full part has it at the rim)
    slot = joint_parts(False)[3]
    lead = slot ^ Manifold.cube((40, 40, 1.4)).translate((S - 20, -1, H - 1.4))
    a -= lead.translate((0, 0, ztop - H))
    return a, b

if __name__ == "__main__" and "--coupon" in __import__("sys").argv:
    ca, cb = coupon()
    for name, m in (("A", ca), ("B", cb)):
        bb = m.bounding_box()
        m = m.translate((-(bb[0] + bb[3]) / 2, -(bb[1] + bb[4]) / 2, -bb[2]))
        save_stl(m, f"latch_coupon_{name}.stl"); save_3mf(m, f"latch_coupon_{name}.3mf")
        bb = m.bounding_box()
        print(f"coupon {name}: {bb[3]-bb[0]:.1f} x {bb[4]-bb[1]:.1f} x {bb[5]-bb[2]:.1f} mm, {m.volume()/1000*1.24:.1f} g")
