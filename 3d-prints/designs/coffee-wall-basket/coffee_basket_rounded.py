"""
Rounded, sparse-lattice wall basket for 12 oz ground-coffee bags - Bambu Lab A1 mini.
Open back, prints upright, square on the plate, NO supports.
Rounding rules used (all support-free):
  - front vertical corners: rounded in plan (no effect on overhangs)
  - top rims: half-round caps (curve faces up)
  - flange top corners: rounded (curve faces up)
  - lattice holes: side/bottom vertices rounded, TOP vertex kept pointed (45 deg)
  - bottom outer edge: 45 deg chamfer, not a round (a round there would overhang)
X = width, Y = depth (Y=0 is the wall), Z = up.
Usage: python3 coffee_basket_rounded.py -> coffee_basket_rounded.stl
"""
import math
import numpy as np
from manifold3d import Manifold, CrossSection, JoinType

# ---------------- parameters (mm) ----------------
BED, MARGIN = 180.0, 2.0
BAG_DEPTH, CLEAR = 76.0, 4.0
T_WALL   = 2.0
T_BOT    = 2.4
H_BACK   = 100.0
H_FRONT  = 70.0
BORDER   = 6.0
RIB      = 3.0
BASE_PITCH = 14.0 + RIB * math.sqrt(2)
SPARSITY = 1.5                                   # 1.5 = 50% more sparse than original
DIA      = BASE_PITCH * SPARSITY - RIB * math.sqrt(2)
R_CORNER = 6.0      # front vertical corner radius (outer)
R_HOLE   = 2.0      # lattice hole corner radius (top vertex stays sharp on walls)
R_FLANGE = 6.0      # flange top-inner corner radius
CHAMFER  = 0.8      # bottom outer edge chamfer (also cuts elephant foot)
FLANGE_W, FLANGE_T = 12.0, 2.4
LIP_H    = 10.0
HOLE_D   = 4.4
HOLE_Z   = H_BACK - 12.0

D = BAG_DEPTH + CLEAR + T_WALL
W = BED - 2 * MARGIN
RIM_R = T_WALL / 2

def ztop(y):
    """Wall top height: slopes along the sides, flat at H_FRONT round the front corners."""
    return H_BACK + (H_FRONT - H_BACK) * min(max(y, 0) / (D - R_CORNER), 1.0)

def M(rows):
    return np.array(rows, dtype=float)

YZ = M([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]])     # 2D(u=y,v=z), extrude->x
XZ = M([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]])     # 2D(u=x,v=z), extrude->y (mirrored ok)

# ---------------- hole patterns ----------------
def diamonds(xmin, xmax, ymin, ymax, top=None, sharp_top=True):
    h = DIA / 2
    p = DIA + RIB * math.sqrt(2)
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    nx, ny = int((xmax - xmin) / p) + 2, int((ymax - ymin) / p) + 2
    polys, caps = [], []
    for i in range(-nx, nx + 1):
        for j in range(-ny, ny + 1):
            for ox, oy in ((0, 0), (p / 2, p / 2)):
                x, y = cx + i * p + ox, cy + j * p + oy
                if not (xmin - h <= x <= xmax + h and ymin - h <= y <= ymax + h):
                    continue
                hh, yc = h, y
                t = top(x) if top else ymax
                if y + h > t:                    # shrink instead of flat-topping
                    bot = y - h
                    hh = (t - bot) / 2
                    if hh < 2.0:
                        continue
                    yc = bot + hh
                polys.append([(x + hh, yc), (x, yc + hh), (x - hh, yc), (x, yc - hh)])
                caps.append([(x - hh / 2, yc + hh / 2), (x + hh / 2, yc + hh / 2), (x, yc + hh)])
    cs = CrossSection(polys)
    rounded = cs.offset(-R_HOLE, JoinType.Round, 2.0, 32).offset(R_HOLE, JoinType.Round, 2.0, 32)
    if sharp_top:
        rounded = rounded + CrossSection(caps)   # restore pointed 45-degree tops
    return rounded

def holes(inner_pts, top=None, sharp_top=True):
    inner = CrossSection([inner_pts])
    b = inner.bounds()
    return diamonds(b[0], b[2], b[1], b[3], top, sharp_top) ^ inner

# ---------------- footprint (front corners rounded) ----------------
R = R_CORNER
def footprint(y0=0.0):
    return (CrossSection.square((W, D - R - y0)).translate((0, y0))
            + CrossSection.square((W - 2 * R, D - y0)).translate((R, y0))
            + CrossSection.circle(R, 64).translate((R, D - R))
            + CrossSection.circle(R, 64).translate((W - R, D - R)))

fp = footprint()

# ---------------- floor ----------------
floor_holes = holes([(BORDER, BORDER), (W - BORDER, BORDER),
                     (W - BORDER, D - BORDER), (BORDER, D - BORDER)], sharp_top=False)
floor = (fp - floor_holes).extrude(T_BOT)

# ---------------- wall shell (front + sides, open back) ----------------
inner_fp = footprint(-10.0).offset(-T_WALL, JoinType.Round, 2.0, 64)
shell = (fp - inner_fp).extrude(H_BACK)
profile = CrossSection([[(-1, -1), (D + 1, -1), (D + 1, H_FRONT - RIM_R),
                         (D - R, H_FRONT - RIM_R), (0, H_BACK - RIM_R), (-1, H_BACK - RIM_R)]])
shell = shell ^ profile.extrude(W + 2).translate((0, 0, -1)).transform(YZ)

# front lattice: cut along Y through the front wall
fz0 = T_BOT
f_holes = holes([(R + 2, fz0 + BORDER), (W - R - 2, fz0 + BORDER),
                 (W - R - 2, H_FRONT - BORDER), (R + 2, H_FRONT - BORDER)])
f_cut = f_holes.extrude(T_WALL + 2).transform(XZ).translate((0, D - T_WALL - 1, 0))

# side lattice: cut along X through both side walls
y0, y1 = BORDER, D - T_WALL - BORDER
s_holes = holes([(y0, fz0 + BORDER), (y1, fz0 + BORDER),
                 (y1, ztop(y1) - BORDER), (y0, ztop(y0) - BORDER)],
                top=lambda y: ztop(y) - BORDER)
s_cut = s_holes.extrude(W + 2).translate((0, 0, -1)).transform(YZ)

walls = shell - f_cut - s_cut

# ---------------- half-round rim ----------------
def rim_path():
    c = RIM_R
    pts = [(c, 0.0), (c, D - R)]
    for k in range(1, 12):
        a = math.pi - k * (math.pi / 2) / 12
        pts.append((R + (R - c) * math.cos(a), D - R + (R - c) * math.sin(a)))
    pts += [(R, D - c), (W - R, D - c)]
    for k in range(1, 12):
        a = math.pi / 2 - k * (math.pi / 2) / 12
        pts.append((W - R + (R - c) * math.cos(a), D - R + (R - c) * math.sin(a)))
    pts += [(W - c, D - R), (W - c, 0.0)]
    return [(x, y, ztop(y) - RIM_R) for x, y in pts]

pts = rim_path()
ball = Manifold.sphere(RIM_R, 24)
rim = Manifold()
for a, b in zip(pts[:-1], pts[1:]):
    rim += Manifold.batch_hull([ball.translate(a), ball.translate(b)])
rim = rim ^ Manifold.cube((W + 2, D + 2, H_BACK + 2)).translate((-1, 0, -1))  # trim behind wall

# ---------------- flanges (rounded top-inner corner) + rear lip ----------------
def teardrop(d):
    r = d / 2
    c = r * math.cos(math.radians(45))
    return CrossSection.circle(r, 48) + CrossSection([[(-c, c), (0, r * math.sqrt(2)), (c, c), (0, 0)]])

def flange(x0, inner_right):
    plate = CrossSection.square((FLANGE_W, H_BACK)).translate((x0, 0))
    cx = x0 + FLANGE_W - R_FLANGE if inner_right else x0 + R_FLANGE
    corner_box = CrossSection.square((R_FLANGE, R_FLANGE)).translate(
        (cx if inner_right else x0, H_BACK - R_FLANGE))
    plate = (plate - corner_box) + CrossSection.circle(R_FLANGE, 48).translate(
        (cx, H_BACK - R_FLANGE)) ^ CrossSection.square((FLANGE_W, H_BACK)).translate((x0, 0))
    plate = plate - teardrop(HOLE_D).translate((x0 + FLANGE_W / 2, HOLE_Z))
    return plate.extrude(FLANGE_T).transform(XZ)

flanges = flange(T_WALL, True) + flange(W - T_WALL - FLANGE_W, False)
lip = Manifold.cube((W, FLANGE_T, LIP_H))

basket = floor + walls + rim + flanges + lip

# ---------------- bottom chamfer ----------------
slab0 = fp.offset(-CHAMFER, JoinType.Round, 2.0, 64).extrude(0.01)
slab1 = fp.extrude(H_BACK + 5).translate((0, 0, CHAMFER))
basket = basket ^ Manifold.batch_hull([slab0, slab1])

b = basket.bounding_box()
basket = basket.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))

# ---------------- export + report ----------------
mesh = basket.to_mesh()
verts = np.asarray(mesh.vert_properties)[:, :3]
tris = np.asarray(mesh.tri_verts)
v = verts[tris]
nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
with open("coffee_basket_rounded.stl", "wb") as f:
    f.write(b"coffee_basket_rounded".ljust(80, b"\0"))
    f.write(np.uint32(len(tris)).tobytes())
    rec = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = nrm, v
    f.write(rec.tobytes())

bb = basket.bounding_box()
vol = basket.volume() / 1000
print(f"bbox {bb[3]-bb[0]:.1f} x {bb[4]-bb[1]:.1f} x {bb[5]-bb[2]:.1f} mm | hole size {DIA:.1f}")
print(f"volume {vol:.1f} cm3 ~ PLA {vol*1.24:.0f} g | status {basket.status()}")
