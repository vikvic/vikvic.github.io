"""Usage: python3 split_bin.py bin.stl OUT_DIR   (bin.stl = mesh extracted from the original 3MF, model coords centred)
Split Tesla Model 3 trash bin into 4 pieces for a Bambu A1 mini (180^3) with glue tabs.

Seam 1: plane x=0 (left/right). Overlap tabs on left pieces' inner wall faces, protruding +X.
Seam 2: tilted plane containing X axis (diagonal in side profile). Overlap tabs on the back
        wall inner face (from the upper-back piece) + full-thickness finger tabs in the side wall.
All pieces print side-wall-down (no supports).
"""
import numpy as np, trimesh, manifold3d as m3, sys, json
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
from shapely import affinity

SRC = sys.argv[1]; OUT = sys.argv[2]
T_TAB = 2.0      # tab thickness (mm)
OV = 15.0        # seam-1 tab overlap each side of the cut (mm)
W_TAB = 25.0     # seam-1 tab width along the wall (mm)
CLR = 0.15       # finger notch clearance per side (mm)

src = trimesh.load(SRC)
def to_m(tm): return m3.Manifold(m3.Mesh(vert_properties=np.asarray(tm.vertices, np.float32),
                                         tri_verts=np.asarray(tm.faces, np.uint32)))
def to_t(mf):
    mm = mf.to_mesh(); return trimesh.Trimesh(mm.vert_properties[:, :3].astype(np.float64), mm.tri_verts, process=False)
BIN = to_m(src)

# ---- seam 2 plane (in YZ): point c, line dir d, normal n pointing to lower-front piece A
d2 = np.array([np.cos(np.radians(150)), np.sin(np.radians(150))])
n2 = np.array([-d2[1], d2[0]])            # (-0.5,-0.866)
c2 = n2 * -18.0
off2 = float(n2 @ c2)                     # n.p > off2  -> A side
N3 = [0.0, n2[0], n2[1]]

# ---- helpers
def sec_poly(x):
    s = src.section([1, 0, 0], [x, 0, 0])
    polys = [Polygon(e[:, [1, 2]]).buffer(0) for e in s.discrete]
    polys.sort(key=lambda p: -p.area)
    P = polys[0]
    for q in polys[1:]:
        P = P.symmetric_difference(q)
    return P.buffer(0)

def yz_extrude(poly, x0, x1):
    """Extrude a shapely polygon in the YZ plane along X from x0 to x1."""
    polys = [poly] if isinstance(poly, Polygon) else list(poly.geoms)
    rings = []
    for p in polys:
        p = p.simplify(0.02)
        ext = np.array(p.exterior.coords)[:-1]
        if Polygon(ext).exterior.is_ccw is False: ext = ext[::-1]
        rings.append(ext)
        for h in p.interiors:
            hh = np.array(h.coords)[:-1]
            if Polygon(hh).exterior.is_ccw: hh = hh[::-1]
            rings.append(hh)
    cs = m3.CrossSection(rings, m3.FillRule.NonZero)
    solid = cs.extrude(x1 - x0)   # (a,b,h)
    M = [[0, 0, 1, x0], [1, 0, 0, 0], [0, 1, 0, 0]]  # x=h+x0, y=a, z=b
    return solid.transform(M)

# ---- seam-1 tabs from the x=0 profile (floor / front / back walls are X-extrusions)
P0 = sec_poly(0.0)
hull = P0.convex_hull
cav = hull.difference(P0)
cav = max(cav.geoms, key=lambda g: g.area) if isinstance(cav, MultiPolygon) else cav
band = P0.buffer(T_TAB, join_style=2).intersection(cav)   # 2 mm strip on the inside of walls
embed = P0.buffer(T_TAB - 0.3, join_style=2).intersection(cav.buffer(0.6, join_style=2))  # slightly smaller strip sunk 0.6 mm into the wall (no coincident faces)

def patch(approx, w=W_TAB):
    q = P0.exterior.interpolate(P0.exterior.project(Point(approx)))
    sq = Point(q).buffer(w / 2, cap_style=3)  # square, axis aligned
    # rotate square to wall direction
    s = P0.exterior.project(q); a = np.array(P0.exterior.interpolate(s - 3).coords[0]); b = np.array(P0.exterior.interpolate(s + 3).coords[0])
    ang = np.degrees(np.arctan2(*(b - a)[::-1]))
    sq = affinity.rotate(sq, ang, origin=q)
    pt = band.intersection(sq); pe = embed.intersection(sq.buffer(-0.3, join_style=2))
    pt = pt.buffer(-0.1, join_style=2).buffer(0.1, join_style=2)   # remove pinches / slivers
    pe = pe.buffer(-0.1, join_style=2).buffer(0.1, join_style=2)
    if isinstance(pt, MultiPolygon): pt = max(pt.geoms, key=lambda g: g.area)
    if isinstance(pe, MultiPolygon): pe = max(pe.geoms, key=lambda g: g.area)
    return pt, pe

def side(pt):  # +1 for A, -1 for B
    c = np.array(pt.centroid.coords[0]); return 1 if n2 @ c > off2 else -1

seam1_spots = [(-60, -95), (-15, -95), (30, -95),       # floor
               (-91, -62), (-90, -32),                 # front wall
               (61, -62),                              # back wall (A part)
               (73, 0), (78, 27)]                      # back wall (B part)
tabsA, tabsB = [], []
for sp in seam1_spots:
    pt, pe = patch(sp)
    # make sure the patch is entirely on one side of seam 2 with margin
    dist = min(abs(n2 @ np.array(c) - off2) for c in pt.exterior.coords)
    assert dist > 2.5, (sp, dist)
    (tabsA if side(pt) > 0 else tabsB).append((pt, pe))

# ---- seam-2 back-wall crossing frame (from the x=0 profile)
cut_line = LineString([c2 - d2 * 400, c2 + d2 * 400])
# inner face of back wall = the point on P0 boundary along cut line near back wall
wall_hits = [np.array(g.coords[0]) for g in getattr(P0.exterior.intersection(cut_line), 'geoms', []) if g.coords[0][0] > 40]
wall_hits.sort(key=lambda p: p[0])
O = wall_hits[0]                                   # inner face point (smaller y)
s = P0.exterior.project(Point(O)); a = np.array(P0.exterior.interpolate(s - 8).coords[0]); b = np.array(P0.exterior.interpolate(s + 8).coords[0])
U = (b - a) / np.linalg.norm(b - a)
if U[1] < 0: U = -U                               # pointing up (into B)
W = np.array([-U[1], U[0]])
if (W @ (np.array([0, -20]) - O)) < 0: W = -W      # pointing into cavity
print('seam2 back wall inner point', O, 'U', U, 'W', W)

def seam2_tab(x1, x2, up=OV, down=12.0):
    """Tab on back-wall inner face, spanning u in [-down, up] (u<0 lies on piece A), X in [x1,x2].
    The part over A is tapered 45 deg at both X ends so it prints without support."""
    poly = [(up, x1), (up, x2), (0, x2), (-down, x2 - down), (-down, x1 + down), (0, x1)]  # (u, x) CCW?
    if Polygon(poly).exterior.is_ccw is False: poly = poly[::-1]
    cs = m3.CrossSection([np.array(poly)], m3.FillRule.NonZero)
    sol = cs.extrude(T_TAB)  # (p=u, q=x, r=v)
    # world = [x=q, y=Oy+p*Uy+r*Wy, z=Oz+p*Uz+r*Wz]
    Mx = np.array([[0, 1, 0], [U[0], 0, W[0]], [U[1], 0, W[1]]])
    flip = np.linalg.det(Mx) < 0
    if flip:
        # flip r direction by extruding into -r then mirroring isn't needed: rebuild with r reversed
        sol = sol.translate([0, 0, -T_TAB])   # r in [-T,0]; with W column negated -> [0,T] along W
        Mx = Mx @ np.diag([1, 1, -1])
    # embed part: sunk 0.6 mm into B's own wall over u in [1, up]
    pe = [(up - 0.3, x1 + 0.3), (up - 0.3, x2 - 0.3), (1, x2 - 0.3), (1, x1 + 0.3)]
    if Polygon(pe).exterior.is_ccw is False: pe = pe[::-1]
    se = m3.CrossSection([np.array(pe)], m3.FillRule.NonZero).extrude(1.2).translate([0, 0, -0.6])
    if np.linalg.det(Mx) < 0: se = se.mirror([0, 0, 1])
    sol = sol + se
    # 45-deg ramps under both X ends of the attached part (either end can face down when printing)
    def slab(u0, u1, q0, q1, r0, r1):
        return m3.Manifold.cube([u1 - u0, q1 - q0, r1 - r0]).translate([u0, q0, r0])
    sgn = -1 if flip else 1
    def rr(r0, r1): return (r0, r1) if sgn > 0 else (-r1, -r0)
    for qe, dq in ((x1, -1), (x2, 1)):
        a = slab(0.7, up - 0.6, min(qe, qe - dq * 0.5), max(qe, qe - dq * 0.5), *rr(0.05, T_TAB - 0.05))
        b = slab(0.7, up - 0.6, min(qe + dq * T_TAB, qe + dq * (T_TAB - 0.01)), max(qe + dq * T_TAB, qe + dq * (T_TAB - 0.01)), *rr(-0.45, 0.05))
        sol = sol + m3.Manifold.batch_hull([a, b])
    M = np.hstack([Mx, np.array([[0], [O[0]], [O[1]]])])
    return sol.transform(M.tolist())

# ---- side wall fingers (seam 2), in YZ
PS = sec_poly(-117.5)
seg = PS.intersection(cut_line)
seg = max(getattr(seg, 'geoms', [seg]), key=lambda g: g.length)
e0, e1 = np.array(seg.coords[0]), np.array(seg.coords[-1])
if e0[0] > e1[0]: e0, e1 = e1, e0                 # e0 front, e1 back
# usable span: from front edge +12 to back-wall inner face (O projected on line) -12
span_end = (O - c2) @ d2 * d2 + c2
L_use = np.linalg.norm(span_end - e0)
FW, FL = 18.0, 10.0                               # finger width (along cut), depth beyond cut
fingers = []
dirv = (span_end - e0) / np.linalg.norm(span_end - e0)
for frac in (0.2, 0.5, 0.8):
    cpt = e0 + dirv * (12 + frac * (L_use - 24))
    p1, p2 = cpt - dirv * FW / 2, cpt + dirv * FW / 2
    k = FL / abs(U @ n2)                          # length along -U to reach FL beyond cut
    back = 0.6 * U                                # small overlap into B for fusion
    poly = Polygon([p1 + back, p2 + back, p2 - U * k, p1 - U * k])
    fingers.append(poly)
print('side seam length', round(seg.length, 1), 'usable', round(L_use, 1))

def finger_solid(polys, xside, clr=0.0):
    out = None
    for p in polys:
        pp = p.buffer(clr, join_style=2) if clr else p
        if xside < 0: s = yz_extrude(pp, -120.0 - (1 if clr else 0), -115.0 + (0.01 if not clr else 0.0))
        else:         s = yz_extrude(pp, 115.0 - (0.0 if clr else 0.01), 120.0 + (1 if clr else 0))
        out = s if out is None else out + s
    return out

# ---- cut pieces
R_, L_ = BIN.split_by_plane([1, 0, 0], 0.0)
def split2(h):
    A, B = h.split_by_plane(N3, off2)
    return A, B
LA, LB = split2(L_); RA, RB = split2(R_)

# seam-1 tabs on left pieces
def s1tab(pt, pe):  # free part over the right piece + part sunk into own wall (fuses cleanly)
    sol = yz_extrude(pt, -0.5, OV) + yz_extrude(pe, -OV, 0.0)
    # 45-deg ramp under the tab's lower end (x=-OV is 'down' when the left piece prints) -> no ledge
    wall_part = pe.difference(band.buffer(0.01))
    if not wall_part.is_empty:
        if isinstance(wall_part, MultiPolygon): wall_part = max(wall_part.geoms, key=lambda g: g.area)
        ramp = m3.Manifold.batch_hull([yz_extrude(pe, -OV, -OV + 0.01), yz_extrude(wall_part, -OV - T_TAB, -OV - T_TAB + 0.01)])
        sol = sol + ramp
    return sol
for pt, pe in tabsA: LA = LA + s1tab(pt, pe)
for pt, pe in tabsB: LB = LB + s1tab(pt, pe)
# seam-2 back wall tabs on B pieces
for (x1, x2) in [(-100, -68), (-56, -24)]:
    LB = LB + seam2_tab(x1, x2)
    RB = RB + seam2_tab(-x2, -x1)
# fingers: on B, notches in A
LB = LB + finger_solid(fingers, -1); LA = LA - finger_solid(fingers, -1, CLR)
RB = RB + finger_solid(fingers, +1); RA = RA - finger_solid(fingers, +1, CLR)

pieces = {'LA_left_lower_front': LA, 'LB_left_upper_back': LB, 'RA_right_lower_front': RA, 'RB_right_upper_back': RB}

# ---- checks
names = list(pieces)
for i in range(4):
    for j in range(i + 1, 4):
        v = (pieces[names[i]] ^ pieces[names[j]]).volume()
        print('overlap', names[i], names[j], round(v, 2))
print('original vol', round(BIN.volume(), 1), 'sum', round(sum(p.volume() for p in pieces.values()), 1))

# ---- orient for printing: side wall on bed, rotate to fit 180x180, center at (90,90)
def fit_angle(pts2):
    from scipy.spatial import ConvexHull
    h = pts2[ConvexHull(pts2).vertices]; best = (1e9, 0, 0, 0)
    for a in np.arange(0, 180, 0.5):
        r = np.radians(a); R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])
        q = h @ R.T; w, hh = q.max(0) - q.min(0)
        if max(w, hh) < best[0]: best = (max(w, hh), a, w, hh)
    return best

report = {}
for name, mf in pieces.items():
    tm = to_t(mf.simplify(0.01))
    tm.vertices = np.round(tm.vertices, 4); tm.merge_vertices()
    tm.update_faces(tm.nondegenerate_faces(height=1e-6)); tm.remove_unreferenced_vertices(); tm.fill_holes(); tm.fix_normals()
    if not tm.is_watertight:
        print('WARN not watertight', name, len(tm.faces), mf.status(), tm.body_count)
    th = -90 if name.startswith('L') else 90
    tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(th), [0, 1, 0]))
    best = fit_angle(tm.vertices[:, :2])
    tm.apply_transform(trimesh.transformations.rotation_matrix(np.radians(best[1]), [0, 0, 1]))
    b = tm.bounds; tm.apply_translation([90 - (b[0, 0] + b[1, 0]) / 2, 90 - (b[0, 1] + b[1, 1]) / 2, -b[0, 2]])
    tm.export(f'{OUT}/{name}.stl')
    chk = trimesh.load(f'{OUT}/{name}.stl')
    if not chk.is_watertight: print('WARN reloaded STL not watertight', name)
    report[name] = dict(size=np.round(tm.extents, 1).tolist(), rot_deg=float(best[1]), volume_cm3=round(tm.volume / 1000, 1),
                        watertight=bool(tm.is_watertight), bodies=int(tm.body_count))
print(json.dumps(report, indent=1))
