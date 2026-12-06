"""Usage: python3 yoga_ball_ring_hollow.py OUT_DIR
Low-material stability ring for a 55 cm exercise ball (ball rests on the floor; ring stops rolling).
Bambu P2S (256^3), PETG, prints upright, no supports.

Profile = hollow triangle (A-frame with a floor tie):
  - legs at 60 deg from horizontal, wall T; floor plate TB ties the legs so the A can't spread
  - ball touches the rounded apex (radius RF) at height Z_C; apex is tangent to the ball sphere
  - enclosed internal void -> slicer prints walls only (set wall loops so walls print solid)
Segment ends are solid blocks that carry one dovetail joint.
"""
import sys, json, numpy as np, trimesh, manifold3d as m3
from shapely.geometry import Polygon, Point, box

OUT = sys.argv[1]
D = 557.0          # ball diameter (mm): 175 cm circumference / pi
R = D / 2
Z_C = 45.0         # ball contact height
RF = 10.0          # apex (contact) radius
LEG = 60.0         # leg angle from horizontal (>=45 -> no supports)
T = 2.5            # leg wall thickness (6 loops x 0.42 mm)
TB = 1.6           # floor tie thickness
BLOCK = 24.0       # solid end-block length (mm, at tongue radius)
TL, WN, WH = 14.0, 18.0, 26.0   # dovetail length, neck, head
CLR = 0.2          # dovetail clearance per side
BED = 245.0        # P2S 256 bed with margin

# --- outer profile
r_c = np.sqrt(Z_C * (D - Z_C))
n = np.array([r_c, Z_C - R]) / R                 # ball centre -> contact point (unit)
C = np.array([r_c, Z_C]) + RF * n                # apex fillet centre (inside the ring)
a = np.radians(LEG)
t1 = C + RF * np.array([-np.sin(a), np.cos(a)])  # tangent point, inner leg
t2 = C + RF * np.array([np.sin(a), np.cos(a)])   # tangent point, outer leg
r_if = t1[0] - t1[1] / np.tan(a)
r_of = t2[0] + t2[1] / np.tan(a)
arc = [C + RF * np.array([np.sin(th), np.cos(th)]) for th in np.linspace(-a, a, 41)]
OUTER = Polygon([(r_if, 0)] + [tuple(p) for p in arc] + [(r_of, 0)])
OUTER = OUTER.intersection(box(r_if + 1.0, 0, r_of - 1.0, 999))          # blunt the floor toes

# --- internal void: legs offset by T, floor at TB, short flat roof below the apex (narrow bridge)
def leg_line_z(r, tp, side):        # offset leg line, z at radius r
    nrm = np.array([-np.sin(a), np.cos(a)]) if side < 0 else np.array([np.sin(a), np.cos(a)])
    q = tp - T * nrm
    return q[1] + (r - q[0]) * np.tan(a) * (1 if side < 0 else -1)
def solve(f, lo, hi):
    for _ in range(80):
        m = (lo + hi) / 2
        (lo, hi) = (m, hi) if f(lo) * f(m) > 0 else (lo, m)
    return (lo + hi) / 2
roof = C[1] + RF - T - 2.5
ri0 = solve(lambda r: leg_line_z(r, t1, -1) - TB, r_if - 20, C[0])
ro0 = solve(lambda r: leg_line_z(r, t2, +1) - TB, C[0], r_of + 20)
ri1 = solve(lambda r: leg_line_z(r, t1, -1) - roof, r_if - 20, C[0] + 20)
ro1 = solve(lambda r: leg_line_z(r, t2, +1) - roof, C[0] - 20, r_of + 20)
VOID = Polygon([(ri0, TB), (ro0, TB), (ro1, roof), (ri1, roof)])
SHELL = OUTER.difference(VOID)
bridge = ro1 - ri1
apex_wall = min(Point(p).distance(VOID.exterior) for p in arc[5:-5])

def cs(poly):
    p = np.array(poly.exterior.coords)[:-1]
    if not Polygon(p).exterior.is_ccw: p = p[::-1]
    return m3.CrossSection([p], m3.FillRule.NonZero)
CS_SOLID = cs(OUTER)
FULL = CS_SOLID.revolve(1440, 360.0)
VOID3 = cs(VOID).revolve(1440, 360.0)

def prism(poly, z0=-1.0, z1=200.0):
    return cs(poly).extrude(z1 - z0).translate([0, 0, z0])

RT = C[0]                                           # tongue radius = apex radius (tallest section)
def tongue_plan(ang, grow=0.0):
    q = np.radians(ang); er = np.array([np.cos(q), np.sin(q)]); et = np.array([-np.sin(q), np.cos(q)])
    uv = [(RT - WN / 2, -0.5), (RT + WN / 2, -0.5), (RT + WH / 2, TL), (RT - WH / 2, TL)]
    p = Polygon([tuple(u * er + v * et) for u, v in uv]).buffer(-1, join_style=1).buffer(1, join_style=1)
    return p.buffer(grow, join_style=2) if grow else p

def make_segment(N):
    d = 360.0 / N
    b = np.degrees(BLOCK / RT)
    seg = CS_SOLID.revolve(max(16, int(1440 / N)), d)
    void = VOID3 ^ CS_SOLID.revolve(max(16, int(1440 / N)), d - 2 * b).rotate([0, 0, b])   # void only between end blocks
    seg = seg - void
    seg = seg + (prism(tongue_plan(d)) ^ FULL)
    seg = seg - prism(tongue_plan(0.0, CLR), -2.0)
    return seg

def fit(pts2):
    from scipy.spatial import ConvexHull
    h = pts2[ConvexHull(pts2).vertices]; best = (1e9, 0)
    for ang in np.arange(0, 180, 0.5):
        q = np.radians(ang); Rm = np.array([[np.cos(q), -np.sin(q)], [np.sin(q), np.cos(q)]])
        w = np.ptp(np.asarray(h @ Rm.T), axis=0)
        if w.max() < best[0]: best = (w.max(), ang)
    return best

def to_tm(mf):
    mm = mf.to_mesh(); return trimesh.Trimesh(mm.vert_properties[:, :3].astype(float), mm.tri_verts, process=True)

for N in range(3, 17):
    tm = to_tm(make_segment(N)); best = fit(tm.vertices[:, :2])
    if best[0] <= BED: break
tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(best[1]), [0, 0, 1]))
bb = tm.bounds; tm.apply_translation([128 - bb[:, 0].mean(), 128 - bb[:, 1].mean(), -bb[0, 2]])
tm.export(f'{OUT}/yoga_ring_hollow_segment_x{N}.stl')

asm = None
for k in range(N):
    s = make_segment(N).rotate([0, 0, k * 360.0 / N]); asm = s if asm is None else asm + s
to_tm(asm).export(f'{OUT}/yoga_ring_hollow_assembled_preview.stl')

# --- checks & estimates
ball = Point(0, R).buffer(R, 512)
interf = OUTER.intersection(ball).area
shell_ring_cm3 = SHELL.area * 2 * np.pi * SHELL.centroid.x / 1000          # full-ring shell, solid plastic
block_solid_cm3 = (OUTER.area - SHELL.area) * BLOCK * 2 * N / 1000         # extra solid in end blocks
est_g = 1.27 * (shell_ring_cm3 + 0.35 * block_solid_cm3)                   # blocks ~35% effective (walls+15% infill)
phi = np.arccos((R - Z_C) / R)
print(json.dumps(dict(
    segments=N, ball_D=D, contact=dict(r=round(r_c, 1), z=Z_C), apex_top_z=round(C[1] + RF, 1),
    floor_r=[round(r_if, 1), round(r_of, 1)], outer_diameter=round(2 * r_of, 1),
    profile_area_mm2=dict(shell=round(SHELL.area), solid=round(OUTER.area)), void_roof_bridge_mm=round(bridge, 1),
    min_wall_at_apex_mm=round(apex_wall, 2), ball_interference_mm2=round(interf, 3),
    seg_bbox_mm=np.round(tm.extents, 1).tolist(), watertight=bool(tm.is_watertight), bodies=int(tm.body_count),
    est_ring_g=round(est_g), climb_ratio=round(np.tan(phi), 2)), indent=1))
