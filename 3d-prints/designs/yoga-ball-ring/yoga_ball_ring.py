"""Usage: python3 yoga_ball_ring.py OUT_DIR
Segmented stability ring for a large exercise ball (ball rests on the floor; ring stops rolling).
PETG, prints upright (bottom on bed), no supports. Segments join with 2 dovetails each.

Profile (r = radius from ball axis, z = height):
  - inner face follows the ball sphere (diameter D, sitting on the floor) from Z_LO to H
  - underside has a triangular channel with 45 deg sides (saves plastic, prints without supports)
  - top edges rounded (FILLET); bottom edges left sharp so they sit flat on the bed
"""
import sys, json, numpy as np, trimesh, manifold3d as m3
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity

OUT = sys.argv[1]
D = 557.0          # ball diameter (mm): 175 cm circumference / pi (nominal 55 cm ball)
R = D / 2
Z_LO = 30.0        # lowest ball-contact height
H = 70.0           # ring height (top of contact band)
TOP_W = 20.0       # flat top width outside the contact band
SKIN = 7.0         # min plastic above the underside channel
FOOT = 12.0        # outer foot width beside the channel
FILLET = 6.0
BED = 245.0        # usable bed (256 with margin)
CLR = 0.2          # dovetail clearance per side
TL = 15.0          # dovetail length

zs = lambda r: R - np.sqrt(max(R * R - r * r, 0.0))     # sphere height at radius r
rs = lambda z: np.sqrt(z * (2 * R - z))                  # sphere radius at height z

r_in, r_top = rs(Z_LO), rs(H)
Ro = r_top + TOP_W
TONGUES = [(r_in + 14.6, 16.0, 24.0), (Ro - 18.0, 16.0, 24.0)]   # (radius centre, neck width, head width)
# --- solid profile: inner vertical wall, sphere arc, flat top, outer wall
zz = np.linspace(Z_LO, H, 60)
pts = [(r_in, 0.0)] + [(rs(z), z) for z in zz] + [(Ro, H), (Ro, 0.0)]
P = Polygon(pts)
# --- underside 45 deg channel: outer side z = b - r, apex as high as SKIN allows
b = Ro - FOOT
c = r_in + FOOT
r_ap, z_ap = (b + c) / 2, (b - c) / 2
assert z_ap <= zs(r_ap) - SKIN, ('channel too tall for skin', z_ap, zs(r_ap))
P = P.difference(Polygon([(c, -1), (b, -1), (b, 0), (r_ap, z_ap), (c, 0)]))
# --- round convex corners except at the bed: extend feet downward, open, clip
feet = P.intersection(box(0, 0, Ro + 1, 0.5))
feet = [feet] if feet.geom_type == 'Polygon' else list(feet.geoms)
ext = unary_union([P] + [unary_union([f, affinity.translate(f, 0, -3 * FILLET)]).convex_hull for f in feet])
P = ext.buffer(-FILLET, join_style=1).buffer(FILLET, join_style=1).intersection(box(0, 0, Ro + 1, H + 1))
P = P.simplify(0.02)
assert P.geom_type == 'Polygon', P.geom_type

ring = np.array(P.exterior.coords)[:-1]
if not Polygon(ring).exterior.is_ccw: ring = ring[::-1]
CS = m3.CrossSection([ring], m3.FillRule.NonZero)
FULL = CS.revolve(1440, 360.0)

def prism(poly_xy, z0=-1.0, z1=H + 1.0):
    p = np.array(poly_xy.exterior.coords)[:-1]
    if not Polygon(p).exterior.is_ccw: p = p[::-1]
    return m3.CrossSection([p], m3.FillRule.NonZero).extrude(z1 - z0).translate([0, 0, z0])

def tongue_plan(ang, rc, wn, wh, grow=0.0):
    """Dovetail in plan view at the radial face at angle ang (deg), protruding +tangential."""
    a = np.radians(ang); er = np.array([np.cos(a), np.sin(a)]); et = np.array([-np.sin(a), np.cos(a)])
    uv = [(rc - wn / 2, -0.5), (rc + wn / 2, -0.5), (rc + wh / 2, TL), (rc - wh / 2, TL)]
    poly = Polygon([tuple(u * er + v * et) for u, v in uv])
    poly = poly.buffer(-1.0, join_style=1).buffer(1.0, join_style=1)   # soften corners
    return poly.buffer(grow, join_style=2) if grow else poly

def make_segment(n):
    d = 360.0 / n
    seg = CS.revolve(max(16, int(1440 / n)), d)
    for rc, wn, wh in TONGUES:
        seg = seg + (prism(tongue_plan(d, rc, wn, wh)) ^ FULL)                       # tongue at end
        seg = seg - prism(tongue_plan(0.0, rc, wn, wh, CLR), -2.0, H + 2.0)          # socket at start
    return seg

def fit(pts2):
    from scipy.spatial import ConvexHull
    h = pts2[ConvexHull(pts2).vertices]; best = (1e9, 0, 0, 0)
    for a in np.arange(0, 180, 0.5):
        t = np.radians(a); Rm = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])
        q = h @ Rm.T; w, hh = q.max(0) - q.min(0)
        if max(w, hh) < best[0]: best = (max(w, hh), a, w, hh)
    return best

for n in range(3, 17):
    seg = make_segment(n)
    mm = seg.to_mesh(); tm = trimesh.Trimesh(mm.vert_properties[:, :3].astype(float), mm.tri_verts, process=True)
    best = fit(tm.vertices[:, :2])
    if best[0] <= BED: break

tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(best[1]), [0, 0, 1]))
bb = tm.bounds; tm.apply_translation([128 - (bb[0, 0] + bb[1, 0]) / 2, 128 - (bb[0, 1] + bb[1, 1]) / 2, -bb[0, 2]])
tm.export(f'{OUT}/yoga_ring_segment_x{n}.stl')

# assembled preview (all segments)
asm = None
for k in range(n):
    s = make_segment(n).rotate([0, 0, k * 360.0 / n])
    asm = s if asm is None else asm + s
am = asm.to_mesh(); trimesh.Trimesh(am.vert_properties[:, :3], am.tri_verts).export(f'{OUT}/yoga_ring_assembled_preview.stl')

# profile check: overhang on the channel and cross-section numbers
vol = tm.volume; area = tm.area
est_g = 1.27 * (area * 1.7 + 0.15 * max(vol - area * 1.7, 0)) / 1000   # ~4 walls, 15% infill (rough)
print(json.dumps(dict(
    segments=n, ball_D=D, ring_inner_r_floor=round(r_in, 1), contact_r_top=round(r_top, 1), outer_r=round(Ro, 1),
    outer_diameter=round(2 * Ro, 1), height=H, channel=dict(r_from=round(c, 1), r_to=round(b, 1), apex_z=round(z_ap, 1)),
    seg_bbox_mm=np.round(tm.extents, 1).tolist(), watertight=bool(tm.is_watertight), bodies=int(tm.body_count),
    seg_solid_cm3=round(vol / 1000, 1), seg_est_g=round(est_g), ring_est_g=round(est_g * n),
    profile_area_mm2=round(P.area)), indent=1))
