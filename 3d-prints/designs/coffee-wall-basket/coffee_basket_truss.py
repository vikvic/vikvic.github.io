"""
Truss wall basket for 12 oz ground-coffee bags - Bambu Lab A1 mini.
Open back, triangular side frames, low front strip, bar floor.
Prints upright, square on the plate, no supports.
X = width, Y = depth (Y=0 is the wall), Z = up.
Usage: python3 coffee_basket_truss.py -> coffee_basket_truss.stl
"""
import math
import numpy as np
from manifold3d import Manifold, CrossSection

# ---------------- parameters (mm) ----------------
BED, MARGIN = 180.0, 2.0
BAG_DEPTH, CLEAR = 76.0, 4.0   # 3.0" bag gusset + slack
T_WALL   = 2.0      # front strip / side rail thickness
T_DIAG   = 3.0      # side diagonal thickness (X)
DIAG_W   = 8.0      # side diagonal width (in its plane)
POST_W   = 8.0      # side back post width (Y)
RAIL_H   = 8.0      # side bottom rail height
T_BOT    = 2.4      # floor thickness
FLOOR_BORDER = 6.0
BAR_W    = 4.0      # floor bar width
MAX_GAP  = 25.0     # max gap between floor bars
H_BACK   = 100.0    # height at the wall (diagonal runs from here to front-bottom)
FRONT_H  = 28.0     # front strip height
FLANGE_W, FLANGE_T = 12.0, 2.4
LIP_H    = 10.0     # rear lip on the floor's back edge
HOLE_D   = 4.4      # #8 / M4 screw
HOLE_Z   = H_BACK - 12.0

D = BAG_DEPTH + CLEAR + T_WALL
W = BED - 2 * MARGIN

def yz_to_xyz(m):          # 2D (u=y, v=z) extruded along e -> (x=e, y=u, z=v)
    return m.transform(np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float))

# ---------------- floor: frame + front-to-back bars ----------------
floor = Manifold.cube((W, D, T_BOT)) - Manifold.cube(
    (W - 2 * FLOOR_BORDER, D - 2 * FLOOR_BORDER, T_BOT + 2)).translate(
    (FLOOR_BORDER, FLOOR_BORDER, -1))
span = W - 2 * FLOOR_BORDER
n_bars = max(0, math.ceil((span - MAX_GAP) / (MAX_GAP + BAR_W)))
gap = (span - n_bars * BAR_W) / (n_bars + 1)
for i in range(n_bars):
    x = FLOOR_BORDER + gap * (i + 1) + BAR_W * i
    floor += Manifold.cube((BAR_W, D, T_BOT)).translate((x, 0, 0))

# ---------------- side frame (triangle) ----------------
L = math.hypot(D, H_BACK)
n = np.array([-H_BACK, -D]) / L                    # inward normal of hypotenuse
p0, p1 = np.array([0, H_BACK]), np.array([D, 0])
band = CrossSection([[tuple(p0), tuple(p0 + DIAG_W * n), tuple(p1 + DIAG_W * n), tuple(p1)]])
band = band ^ CrossSection.square((D, H_BACK))     # clip to the side envelope
diag = yz_to_xyz(band.extrude(T_DIAG))
post = Manifold.cube((T_WALL, POST_W, H_BACK))
rail = Manifold.cube((T_WALL, D, RAIL_H))
side = diag + post + rail
left = side
right = side.mirror((1, 0, 0)).translate((W, 0, 0))

# ---------------- front strip ----------------
front = Manifold.cube((W, T_WALL, FRONT_H)).translate((0, D - T_WALL, 0))

# ---------------- mounting flanges + rear lip ----------------
def teardrop(d):
    r = d / 2
    c = r * math.cos(math.radians(45))
    return CrossSection.circle(r, 48) + CrossSection([[(-c, c), (0, r * math.sqrt(2)), (c, c), (0, 0)]])

def flange(x0):
    f = Manifold.cube((FLANGE_W, FLANGE_T, H_BACK)).translate((x0, 0, 0))
    td = teardrop(HOLE_D).extrude(FLANGE_T + 2).transform(
        np.array([[1, 0, 0, 0], [0, 0, 1, -1], [0, 1, 0, 0]], float))
    return f - td.translate((x0 + FLANGE_W / 2, 0, HOLE_Z))

flanges = flange(T_WALL) + flange(W - T_WALL - FLANGE_W)
lip = Manifold.cube((W, FLANGE_T, LIP_H))

basket = floor + left + right + front + flanges + lip
b = basket.bounding_box()
basket = basket.translate((-(b[0] + b[3]) / 2, -(b[1] + b[4]) / 2, -b[2]))

# ---------------- export + report ----------------
mesh = basket.to_mesh()
verts = np.asarray(mesh.vert_properties)[:, :3]
tris = np.asarray(mesh.tri_verts)
v = verts[tris]
nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
with open("coffee_basket_truss.stl", "wb") as f:
    f.write(b"coffee_basket_truss".ljust(80, b"\0"))
    f.write(np.uint32(len(tris)).tobytes())
    rec = np.zeros(len(tris), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = nrm, v
    f.write(rec.tobytes())

vol = basket.volume() / 1000
print(f"outer {W:.0f} x {D:.0f} x {H_BACK:.0f} mm | floor bars: {n_bars}, gap {gap:.1f} mm")
print(f"diagonal angle from plate: {math.degrees(math.atan2(H_BACK, D)):.1f} deg")
print(f"side height at mid-depth: {H_BACK/2:.0f} mm")
print(f"volume {vol:.1f} cm3 ~ PLA {vol*1.24:.0f} g | status {basket.status()}")
