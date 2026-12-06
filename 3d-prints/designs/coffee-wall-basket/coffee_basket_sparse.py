"""
Wall basket for 12 oz ground-coffee bags - Bambu Lab A1 mini (180x180x180).
Open back (wall is the back), diamond lattice, prints upright with no supports.
Coordinates: X = width, Y = depth (Y=0 is the wall), Z = up.
Usage: python3 coffee_basket_sparse.py  -> writes coffee_basket_sparse.stl
"""
import math
import numpy as np
from manifold3d import Manifold, CrossSection

# ---------------- parameters (mm) ----------------
BED        = 180.0
MARGIN     = 2.0      # keep-out from each bed edge
BAG_DEPTH  = 76.0     # 3.0" gusset - largest common 12 oz supermarket bag
CLEAR      = 4.0      # slack for bag bulge
T_WALL     = 2.0      # vertical wall thickness (5 lines @ 0.4 nozzle)
T_BOT      = 2.4      # bottom thickness
H_BACK     = 100.0    # side-wall height at the wall
H_FRONT    = 70.0     # front-wall height
BORDER     = 6.0      # solid frame around every lattice panel
RIB        = 3.0      # rib width between diamonds
BASE_PITCH = 14.0 + RIB * math.sqrt(2)   # original mesh spacing (18.2 mm)
SPARSITY   = 1.5      # mesh spacing multiplier (1.5 = 50% more sparse)
DIA        = BASE_PITCH * SPARSITY - RIB * math.sqrt(2)  # diamond hole, vertex to vertex
FLANGE_W   = 12.0     # inward mounting flange (in the wall plane), full height
FLANGE_T   = 2.4
LIP_H      = 10.0     # rear lip along the bottom back edge
HOLE_D     = 4.4      # screw hole (#8 / M4)
HOLE_Z     = H_BACK - 12.0
DIAGONAL   = False    # True = rotate 45 deg on the bed (only wins if depth < ~73 mm)

D = BAG_DEPTH + CLEAR + T_WALL           # outer depth
usable = BED - 2 * MARGIN
W_straight = usable
W_diag = usable * math.sqrt(2) - D
W = W_diag if DIAGONAL else W_straight

# ---------------- helpers ----------------
def diamonds(xmin, xmax, ymin, ymax, top=None):
    """Diamond lattice covering a box, centred on it.
    Holes that would be cut flat by the top edge are shrunk so they keep a
    45-degree pointed top (no bridging)."""
    h = DIA / 2
    p = DIA + RIB * math.sqrt(2)
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    nx = int((xmax - xmin) / p) + 2
    ny = int((ymax - ymin) / p) + 2
    polys = []
    for i in range(-nx, nx + 1):
        for j in range(-ny, ny + 1):
            for ox, oy in ((0, 0), (p / 2, p / 2)):
                x, y = cx + i * p + ox, cy + j * p + oy
                if not (xmin - h <= x <= xmax + h and ymin - h <= y <= ymax + h):
                    continue
                hh, yc = h, y
                t = top(x) if top else ymax
                if y + h > t:                       # would get a flat ceiling
                    bot = y - h
                    hh = (t - bot) / 2
                    if hh < 2.0:
                        continue
                    yc = bot + hh
                polys.append([(x + hh, yc), (x, yc + hh), (x - hh, yc), (x, yc - hh)])
    return CrossSection(polys)

def lattice_panel(outer_pts, inner_pts, top=None):
    outer = CrossSection([outer_pts])
    inner = CrossSection([inner_pts])
    b = inner.bounds()
    holes = diamonds(b[0], b[2], b[1], b[3], top) ^ inner   # clip sides/bottom only
    return outer - holes

def teardrop(d):
    """2D teardrop, point toward +v, so a horizontal hole prints without support."""
    r = d / 2
    circ = CrossSection.circle(r, 48)
    tip = CrossSection([[(-r * math.cos(math.radians(45)), r * math.sin(math.radians(45))),
                         (0, r * math.sqrt(2)),
                         (r * math.cos(math.radians(45)), r * math.sin(math.radians(45))),
                         (0, 0)]])
    return circ + tip

def ztop(y):
    return H_BACK + (H_FRONT - H_BACK) * y / D

# ---------------- bottom (on the bed) ----------------
bot2d = lattice_panel([(0, 0), (W, 0), (W, D), (0, D)],
                      [(BORDER, BORDER), (W - BORDER, BORDER),
                       (W - BORDER, D - BORDER), (BORDER, D - BORDER)])
bottom = bot2d.extrude(T_BOT)

# ---------------- front wall (plane XZ at y = D) ----------------
fz0 = T_BOT
front2d = lattice_panel([(0, 0), (W, 0), (W, H_FRONT), (0, H_FRONT)],
                        [(BORDER + T_WALL, fz0 + BORDER),
                         (W - BORDER - T_WALL, fz0 + BORDER),
                         (W - BORDER - T_WALL, H_FRONT - BORDER),
                         (BORDER + T_WALL, H_FRONT - BORDER)])
# 2D (u,v) extruded e -> (x=u, y=D-e, z=v)
front = front2d.extrude(T_WALL).transform(np.array([[1, 0, 0, 0],
                                                    [0, 0, -1, D],
                                                    [0, 1, 0, 0]], dtype=float))

# ---------------- side walls (plane YZ) ----------------
side_outer = [(0, 0), (D, 0), (D, H_FRONT), (0, H_BACK)]
y0, y1 = BORDER, D - T_WALL - BORDER
side_inner = [(y0, fz0 + BORDER), (y1, fz0 + BORDER),
              (y1, ztop(y1) - BORDER), (y0, ztop(y0) - BORDER)]
side2d = lattice_panel(side_outer, side_inner, top=lambda y: ztop(y) - BORDER)
# 2D (u=y, v=z) extruded e -> (x=e, y=u, z=v)
side = side2d.extrude(T_WALL).transform(np.array([[0, 0, 1, 0],
                                                  [1, 0, 0, 0],
                                                  [0, 1, 0, 0]], dtype=float))
left = side
right = side.translate((W - T_WALL, 0, 0))

# ---------------- mounting flanges + rear lip (in the wall plane) ----------------
def flange(x0):
    f = Manifold.cube((FLANGE_W, FLANGE_T, H_BACK)).translate((x0, 0, 0))
    td = teardrop(HOLE_D).extrude(FLANGE_T + 2)          # axis along +Z
    td = td.transform(np.array([[1, 0, 0, 0],
                                [0, 0, 1, -1],
                                [0, 1, 0, 0]], dtype=float))  # axis along Y, tip +Z
    hx = x0 + FLANGE_W / 2
    return f - td.translate((hx, 0, HOLE_Z))

fl_l = flange(T_WALL)
fl_r = flange(W - T_WALL - FLANGE_W)
lip = Manifold.cube((W, FLANGE_T, LIP_H))

basket = bottom + front + left + right + fl_l + fl_r + lip

if DIAGONAL:
    basket = basket.rotate((0, 0, 45))
b = basket.bounding_box()
basket = basket.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))

# ---------------- export + report ----------------
mesh = basket.to_mesh()
verts = np.asarray(mesh.vert_properties)[:, :3]
tris = np.asarray(mesh.tri_verts)

def write_stl(path):
    v = verts[tris]
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    with open(path, "wb") as f:
        f.write(b"coffee_basket_sparse".ljust(80, b"\0"))
        f.write(np.uint32(len(tris)).tobytes())
        rec = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
        rec["n"], rec["v"] = n, v
        f.write(rec.tobytes())

write_stl("coffee_basket_sparse.stl")
vol = basket.volume() / 1000.0
bb = basket.bounding_box()
print(f"outer W x D x H : {W:.1f} x {D:.1f} x {H_BACK:.1f} mm")
print(f"interior        : {W - 2*T_WALL:.1f} wide x {D - T_WALL:.1f} deep "
      f"({W - 2*T_WALL - 2*FLANGE_W:.1f} wide at the wall, between flanges)")
print(f"bed footprint   : {bb[3]-bb[0]:.1f} x {bb[4]-bb[1]:.1f} x {bb[5]-bb[2]:.1f}")
print(f"width straight  : {W_straight:.1f}  | width diagonal: {W_diag:.1f}")
print(f"volume          : {vol:.1f} cm3  ~ PLA {vol*1.24:.0f} g (solid; walls print ~solid anyway)")
print(f"manifold genus/status ok: {basket.status()}")
