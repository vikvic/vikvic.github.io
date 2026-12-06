"""Usage: python3 yoga_ball_ring_lean.py OUT_DIR
Low-material stability ring for a 55 cm exercise ball (ball rests on the floor; ring stops rolling).
Bambu P2S (256^3), PETG, prints upright, no supports.

Profile = hollow right-ish triangle leaning outward:
  - vertical inner wall, outer leg aligned with the ball's contact force (angle = 90 - contact angle)
  - ball touches the rounded top (radius RF) at height Z_C; the top is tangent to the ball sphere
  - floor plate TB ties the legs; enclosed void -> slicer prints walls only
  - pad pockets sit in local floor thickenings (pucks); solid end blocks carry the dovetail
"""
import sys, json, numpy as np, trimesh, manifold3d as m3
from shapely.geometry import Polygon, Point, box

OUT = sys.argv[1]
D = 557.0          # ball diameter (mm): 175 cm circumference / pi
R = D / 2
Z_C = 55.0         # ball contact height
RF = 10.0          # top (contact) radius
T = 2.5            # wall thickness (6 loops x 0.42 mm)
TB = 1.6           # floor plate thickness
BLOCK = 18.0       # solid end-block length (mm, at tongue radius): socket 14.2 + ~3.5 wall
PUCK_H = 3.5       # local floor thickness under each pad (pocket leaves 2.5 mm)
PAD_D, PAD_H = 20.0, 1.0   # pad pocket diameter / depth (fits 19 mm = 3/4" round pads)
TL, WN, WH = 14.0, 18.0, 26.0   # dovetail length, neck, head
CLR = 0.2          # dovetail clearance per side
BED = 245.0        # P2S 256 bed with margin

# --- outer profile
phi = np.arccos((R - Z_C) / R)                   # contact force angle from vertical
AO = np.pi / 2 - phi                             # outer leg angle from horizontal (aligned with force)
assert np.degrees(AO) >= 45, 'outer leg would need supports'
r_c = np.sqrt(Z_C * (D - Z_C))
n = np.array([r_c, Z_C - R]) / R
C = np.array([r_c, Z_C]) + RF * n                # top fillet centre
t2 = C + RF * np.array([np.sin(AO), np.cos(AO)])
r_iw = C[0] - RF                                 # vertical inner wall
r_of = t2[0] + t2[1] / np.tan(AO)
arc = [C + RF * np.array([np.sin(th), np.cos(th)]) for th in np.linspace(-np.pi / 2, AO, 61)]
OUTER = Polygon([(r_iw, 0)] + [tuple(p) for p in arc] + [(r_of, 0)])
OUTER = OUTER.intersection(box(0, 0, r_of - 1.0, 999))                 # blunt the outer toe

# --- void: walls >= T everywhere, floor TB, flat roof where the inner arc reaches 45 deg (short bridge)
roof = C[1] + (RF - T) * np.cos(np.radians(45)) - 0.3
ext = OUTER.union(box(r_iw, -(T - TB), r_of - 1.0, 0.01))
VOID = ext.buffer(-T, join_style=1).intersection(box(0, TB, 999, roof))
VOID = VOID.simplify(0.01)
SHELL = OUTER.difference(VOID)
top_edge = [p for p in VOID.exterior.coords if abs(p[1] - roof) < 1e-6]
bridge = max(p[0] for p in top_edge) - min(p[0] for p in top_edge)
apex_wall = min(Point(p).distance(VOID.exterior) for p in arc)

def cs(poly):
    p = np.array(poly.exterior.coords)[:-1]
    if not Polygon(p).exterior.is_ccw: p = p[::-1]
    return m3.CrossSection([p], m3.FillRule.NonZero)
CS_SOLID = cs(OUTER)
FULL = CS_SOLID.revolve(1440, 360.0)
VOID3 = cs(VOID).revolve(1440, 360.0)

def prism(poly, z0=-1.0, z1=200.0):
    return cs(poly).extrude(z1 - z0).translate([0, 0, z0])

RT = r_iw + WH / 2 + 2.0                         # tongue near the tall inner wall
R_PAD = (r_iw + r_of) / 2

def tongue_plan(ang, grow=0.0):
    q = np.radians(ang); er = np.array([np.cos(q), np.sin(q)]); et = np.array([-np.sin(q), np.cos(q)])
    uv = [(RT - WN / 2, -0.5), (RT + WN / 2, -0.5), (RT + WH / 2, TL), (RT - WH / 2, TL)]
    p = Polygon([tuple(u * er + v * et) for u, v in uv]).buffer(-1, join_style=1).buffer(1, join_style=1)
    return p.buffer(grow, join_style=2) if grow else p

def wedge(a0, a1):                               # solid profile between two angles (deg)
    return CS_SOLID.revolve(max(8, int((a1 - a0) * 4)), a1 - a0).rotate([0, 0, a0])

def make_segment(N):
    d = 360.0 / N
    b = np.degrees(BLOCK / RT)
    pads = [d / 4, 3 * d / 4]                    # pads every 360/(2N) deg around the ring
    seg = wedge(0, d)
    seg = seg - (VOID3 ^ (wedge(0, d) - wedge(0, b) - wedge(d - b, d)))
    for pa in pads:
        q = np.radians(pa); xy = [R_PAD * np.cos(q), R_PAD * np.sin(q)]
        puck = m3.Manifold.cylinder(PUCK_H, PAD_D / 2 + 3.0, PAD_D / 2 + 3.0, 96).translate(xy + [0.0])
        seg = seg + (puck ^ wedge(0, d))         # thicken floor locally (inside the void)
        seg = seg - m3.Manifold.cylinder(PAD_H + 0.5, PAD_D / 2, PAD_D / 2, 96).translate(xy + [-0.5])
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

if __name__ == '__main__':
    for N in range(3, 17):
        tm = to_tm(make_segment(N)); best = fit(tm.vertices[:, :2])
        if best[0] <= BED: break
    tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(best[1]), [0, 0, 1]))
    bb = tm.bounds; tm.apply_translation([128 - bb[:, 0].mean(), 128 - bb[:, 1].mean(), -bb[0, 2]])
    tm.export(f'{OUT}/yoga_ring_lean_segment_x{N}.stl')
    asm = None
    for k in range(N):
        s_ = make_segment(N).rotate([0, 0, k * 360.0 / N]); asm = s_ if asm is None else asm + s_
    to_tm(asm).export(f'{OUT}/yoga_ring_lean_assembled_preview.stl')

    ball = Point(0, R).buffer(R, 1024)
    shell_cm3 = SHELL.area * 2 * np.pi * SHELL.centroid.x / 1000
    extra_solid_cm3 = ((OUTER.area - SHELL.area) * 2 * BLOCK + 2 * np.pi * (PAD_D / 2 + 3) ** 2 * PUCK_H) * N / 1000
    est_g = 1.27 * (shell_cm3 + 0.35 * extra_solid_cm3)       # solid bits ~35% effective (walls + 15% infill)
    print(json.dumps(dict(
        segments=N, ball_D=D, contact=dict(r=round(r_c, 1), z=Z_C, force_deg_from_vertical=round(np.degrees(phi), 1)),
        outer_leg_deg=round(np.degrees(AO), 1), top_z=round(C[1] + RF, 1), inner_wall_r=round(r_iw, 1),
        outer_floor_r=round(r_of, 1), outer_diameter=round(2 * r_of, 1), base_width=round(r_of - r_iw, 1),
        shell_mm2=round(SHELL.area), void_roof_bridge_mm=round(bridge, 1), min_top_wall_mm=round(apex_wall, 2),
        ball_interference_mm2=round(OUTER.intersection(ball).area, 3), seg_bbox_mm=np.round(tm.extents, 1).tolist(),
        watertight=bool(tm.is_watertight), est_ring_g=round(est_g), pads=2 * N, climb_ratio=round(np.tan(phi), 2)), indent=1))
