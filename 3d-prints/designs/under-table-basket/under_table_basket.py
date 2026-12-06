"""Under-table basket / shelf, modular (stackable with mounting tape), triangle-cutout walls.

Use coordinates (as mounted):  X = width 240, Y = depth 160 (front y=0, back y=160), Z = height 80.
  - Open top: U-shaped when seen from the front. An inward flange (as wide as the hole-free floor strip,
    2.4 mm thick) runs along the top of each side wall: tape surface to the table (tape only, no screw holes).
  - Floor (z 0..3.2): two solid side-to-side strips for stiffness; flat underside = tape interface for the next module below; 12 mm solid side
    strips that line up with the flanges (tape for the next basket below); triangle cutouts between.
  - Side walls: triangle cutouts.
  - Front + back open: the floor bends up into a 10 mm lip flared outward at 45 deg (no ledge under it);
    side-wall bottom corners follow the same 45-deg line. Top edge of the lip is flush with the end.

Print orientation: standing on the FRONT open end (Y up). Every wall is then vertical, no supports.
Triangles point along +/-Y (= print up), so only short flat bridges (< 10 mm) occur.
Outputs: under_table_basket.stl (use orientation), under_table_basket_print.stl (print orientation),
         under_table_basket_preview.png
"""
import math
import numpy as np
import manifold3d
from manifold3d import Manifold, CrossSection, JoinType

# ---------------- parameters (mm) ----------------
W, D, H = 240.0, 160.0, 80.0      # outer width, depth, height
N_BANDS, BAND_W = 2, 16.0          # solid floor strips running side to side (stiffen the 240 mm span)
T_SIDE = 2.4                      # side wall thickness (6 x 0.4 lines)
T_PLATE = 3.2                     # floor thickness (8 x 0.4 lines)
T_FLANGE = 2.4                    # top flange thickness (6 x 0.4 lines)
R_OUT = 4.0                       # outer corner radius of the tube
R_IN = 0.6                        # inner corner radius (small so screw heads clear it)
LIP_H = 10.0                      # lip height above floor top
LIP_T = 2.4                       # lip plate thickness (perpendicular to the 45-deg plate)
EDGE_R = 1.0                      # edge rounding on lip profile

# triangle pattern (hole_pattern_reference.md: 13.2 mm side, 2.0 mm rib, 1 mm corner fillet, alt up/down)
import os
TRI_SIDE = float(os.environ.get("TRI_SIDE", 13.2))
RIB, FILLET = 2.0, 1.0
BORDER = 5.0                      # solid frame along free edges

# mounting
STRIP = 18.0                      # min width of the solid floor strip (tape interface for the basket below)
# tape texture: straight grooves running front-to-back (= print-vertical, so no overhangs) on the
# flange tops and on the floor-underside strips
TEXTURE = int(os.environ.get("TEXTURE", 0))   # 1 = modeled grooves (cut contact area ~30%); default smooth
GROOVE_W, GROOVE_D, GROOVE_P = 0.8, 0.4, 2.4     # width, depth, pitch -> ~67% of the face stays flat

FT = T_PLATE                      # floor top z
TB = H - T_FLANGE                 # flange underside z

EPS = 0.01


def rrect(x0, y0, x1, y1, r):
    return CrossSection.square((x1 - x0 - 2 * r, y1 - y0 - 2 * r)).translate((x0 + r, y0 + r)).offset(r, JoinType.Round, circular_segments=48)


def round_convex(cs, r):
    return cs.offset(-r, JoinType.Round, circular_segments=32).offset(r, JoinType.Round, circular_segments=32)


def tri_holes(u0, u1, v0, v1, keepouts=()):
    """Alternating up/down equilateral triangle holes, pointing along +/-v. Only holes fully inside the zone."""
    d = math.sqrt(3) / 2 * TRI_SIDE + 1.5 * RIB          # row height (line spacing of the triangular grid)
    L = 2 * d / math.sqrt(3)                               # grid triangle side
    rin = TRI_SIDE / (2 * math.sqrt(3))                    # hole inradius
    nrows = int((v1 - v0 + RIB) // d)
    vs = v0 + ((v1 - v0) - nrows * d) / 2                  # centre rows vertically
    holes = []
    for j in range(nrows):
        for k in range(-40, 40):
            # grid triangles in row j: up (apex +v) and down (apex -v), alternating every L/2
            for up in (True, False):
                cu = (k * L + (j % 2) * L / 2) + (0 if up else L / 2)
                cv = vs + j * d + (d / 3 if up else 2 * d / 3)
                s = 1 if up else -1
                pts = [(cu, cv + s * 2 * rin), (cu - TRI_SIDE / 2, cv - s * rin), (cu + TRI_SIDE / 2, cv - s * rin)]
                holes.append(pts if up else pts[::-1])   # keep CCW winding
    # centre horizontally: find extent of kept holes for offset 0, then shift
    def inside(pts, du):
        us = [p[0] + du for p in pts]; vs_ = [p[1] for p in pts]
        if not all(u0 + EPS <= u <= u1 - EPS for u in us) or not all(v0 - EPS <= v <= v1 + EPS for v in vs_):
            return False
        for (a0, a1, b0, b1) in keepouts:          # keep a rib-width of solid around keep-out boxes
            if min(us) < a1 + RIB and max(us) > a0 - RIB and min(vs_) < b1 + RIB and max(vs_) > b0 - RIB:
                return False
        return True
    # choose du so pattern is symmetric in the zone
    best = None
    for du in np.linspace(0, L, 200, endpoint=False):
        kept = [p for p in holes if inside(p, du)]
        if not kept:
            continue
        us = [q[0] + du for p in kept for q in p]
        score = (len(kept), -abs((min(us) - u0) - (u1 - max(us))))
        if best is None or score > best[0]:
            best = (score, du, kept)
    _, du, kept = best
    polys = [[(q[0] + du, q[1]) for q in p] for p in kept]
    cs = CrossSection([p for p in polys[:1]])
    for p in polys[1:]:
        cs = cs + CrossSection([p])
    # fillet hole corners
    cs = cs.offset(-FILLET, JoinType.Round, circular_segments=24).offset(FILLET, JoinType.Round, circular_segments=24)
    return cs, len(polys)


def teardrop(d, tip=(0, 1)):
    """Teardrop in (a,b) plane, tip toward +b (print up)."""
    r = d / 2
    c = CrossSection.circle(r, 48)
    k = r / math.sqrt(2)
    tipcs = CrossSection([[(-k, k), (0, r * math.sqrt(2)), (k, k), (0, 0)]])
    return c + tipcs


# ---------------- tube body: cross-section in XZ, extruded along Y ----------------
lip_zone = LIP_H + 4                                # keep walls/floor solid where the lips attach
# floor pattern in N_BANDS+1 zones separated by solid side-to-side strips; each zone centred on its own
fy0, fy1 = lip_zone + RIB, D - lip_zone - RIB
zone_h = (fy1 - fy0 - N_BANDS * BAND_W) / (N_BANDS + 1)
floor_cs, n_floor = None, 0
for k in range(N_BANDS + 1):
    z0 = fy0 + k * (zone_h + BAND_W)
    cs_k, n_k = tri_holes(STRIP, W - STRIP, z0, z0 + zone_h)
    floor_cs = cs_k if floor_cs is None else floor_cs + cs_k
    n_floor += n_k
# flange width = width of the hole-free floor strip below it (at least STRIP)
FLANGE_W = max(STRIP, math.ceil(max(floor_cs.bounds()[0], W - floor_cs.bounds()[2]) * 2) / 2)
outer = rrect(0, 0, W, H, R_OUT)
inner = rrect(T_SIDE, FT, W - T_SIDE, H + 10, R_IN)          # open top -> U
sec = outer - inner
for x0 in (0, W - FLANGE_W):                                   # top flanges (tape surface)
    fl = CrossSection.square((FLANGE_W, T_FLANGE)).translate((x0, TB)) ^ outer
    sec = sec + round_convex(fl, EDGE_R)
sec = sec.offset(1.0, JoinType.Round, circular_segments=32).offset(-1.0, JoinType.Round, circular_segments=32)  # fillet flange-wall joint
sec = sec ^ outer
# CrossSection (u,v) -> extrude along w; map (u,v,w) -> (x=u, y=w, z=v)
UVW_TO_XZY = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0]], float)
body = sec.extrude(D).transform(UVW_TO_XZY)

# ---------------- lips (profile in YZ, extruded along X) ----------------
# map (u=y, v=z, w=x) -> (x=w, y=u, z=v)
YZX = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]], float)
# The floor bends straight up into a 45-deg lip (no ledge under it): the floor underside turns
# into the lip's outer face along the line z = A - y; the end is a short vertical face at y=0
# (sits on the bed when printing).
c45 = LIP_T * math.sqrt(2)                          # vertical extent of the 45-deg plate thickness
KNEE_R = 4.0                                        # outer bend radius
envelope = outer.extrude(D).transform(UVW_TO_XZY)


def end_lip(rounded):
    """Lip + matching underside cut for the FRONT end (y=0). rounded=False keeps the tip sharp so the
    end face is a full-height flat strip on the bed (front end prints on the bed)."""
    comp = EDGE_R * (1 / math.sin(math.radians(22.5)) - 1) * math.cos(math.radians(22.5)) if rounded else 0.0
    top = FT + LIP_H + comp                         # rounded tip then ends at FT + LIP_H
    a = top - c45                                   # outer face meets z=0 at y=a, and y=0 at z=a
    prof = CrossSection([[(0, a - 1), (a, -1), (a + c45 + 1, -1), (0, top)]])   # CCW, 1 mm proud of the cut line
    if rounded:
        prof = round_convex(prof, EDGE_R)
    prof = prof + CrossSection.square((30, FT + 1)).translate((0, -1))           # merge with a floor strip
    prof = prof.offset(2.0, JoinType.Round, circular_segments=32).offset(-2.0, JoinType.Round, circular_segments=32)  # inner fillet
    prof = prof ^ CrossSection.square((30, top + 1)).translate((0, FT - 0.5))
    lip = prof.extrude(W - 2).transform(YZX).translate((1, 0, 0)) ^ envelope
    cut = CrossSection([[(-1, a + 1), (-1, -5), (D / 2, -5), (D / 2, 0), (a, 0)]])
    cut = cut.offset(KNEE_R, JoinType.Round, circular_segments=48).offset(-KNEE_R, JoinType.Round, circular_segments=48)
    cut = cut.extrude(W + 2).transform(YZX).translate((-1, 0, 0))
    return lip, cut, a


lip_f, cut_f, A_FRONT = end_lip(rounded=False)      # bed end: flat, sharp-edged strip for adhesion
lip_b, cut_b, A_BACK = end_lip(rounded=True)
mirror_back = lambda m: m.mirror((0, 1, 0)).translate((0, D, 0))
body = body + lip_f + mirror_back(lip_b)
body = body - cut_f - mirror_back(cut_b)
A = max(A_FRONT, A_BACK)                            # floor underside is flat beyond y = A + KNEE_R

# ---------------- triangle cutouts ----------------
# side walls: plane (u=z, v=y), cut straight through both walls along X
wall_cs, n_wall = tri_holes(FT + 4.0, TB - 4.0, BORDER, D - BORDER,
                            keepouts=[(0, FT + LIP_H + 2, 0, lip_zone), (0, FT + LIP_H + 2, D - lip_zone, D)])
# map (u=z, v=y, w=x) -> (x=w, y=v, z=u)
ZYX = np.array([[0, 0, 1, 0], [0, 1, 0, 0], [1, 0, 0, 0]], float)
wall_cut = wall_cs.extrude(W + 2).transform(ZYX).translate((-1, 0, 0))
# floor: plane (u=x, v=y), cut along Z through floor only
floor_cut = floor_cs.extrude(FT + 2).translate((0, 0, -1))
body = body - wall_cut - floor_cut

# ---------------- tape texture ----------------
n_grooves = 0
if TEXTURE:
    flat0, flat1 = R_OUT + 0.5, FLANGE_W - EDGE_R - 0.5          # flat part of the strip (left side)
    n = int((flat1 - flat0 - GROOVE_W) // GROOVE_P) + 1
    x_first = flat0 + ((flat1 - flat0) - (GROOVE_W + (n - 1) * GROOVE_P)) / 2 + GROOVE_W / 2
    xs = [x_first + i * GROOVE_P for i in range(n)]
    xs = xs + [W - x for x in xs]                                  # mirror to the right side
    y_flat = A + KNEE_R + 1                                        # floor underside is flat beyond the bends
    grooves = []
    for x in xs:
        grooves.append(Manifold.cube((GROOVE_W, D + 2, GROOVE_D + 1)).translate((x - GROOVE_W / 2, -1, H - GROOVE_D)))       # flange top
        grooves.append(Manifold.cube((GROOVE_W, D - 2 * y_flat, GROOVE_D + 1)).translate((x - GROOVE_W / 2, y_flat, -1)))   # floor underside
    body = body - Manifold.batch_boolean(grooves, manifold3d.OpType.Add) if hasattr(Manifold, "batch_boolean") else body
    n_grooves = len(xs)



assert body.status().name == "NoError", body.status()
mesh = body.to_mesh()

import trimesh
tm = trimesh.Trimesh(mesh.vert_properties[:, :3], mesh.tri_verts, process=False)
print('watertight', tm.is_watertight, 'genus', body.genus(), 'tris', len(tm.faces))
assert tm.is_watertight
tm.export("under_table_basket.stl")
# print orientation: front open end (y=0) on the bed, Y becomes up
Rx = trimesh.transformations.rotation_matrix(math.radians(90), [1, 0, 0])
tp = tm.copy(); tp.apply_transform(Rx); tp.apply_translation(-tp.bounds[0])
tp.export("under_table_basket_print.stl")

# ---------------- fuzzy-skin paint on the tape faces (Bambu Studio 2.2+ reads paint_fuzzy_skin) ----------------
# Split the mesh at the edge of each floor tape strip so painted triangles stop exactly there, then flag
# triangles on the flange tops (normal +Z at z=H) and on the floor-underside strips (normal -Z at z=0).
PAINT_X = FLANGE_W - 0.5                                   # strip edge (floor holes start ~0.2 mm beyond FLANGE_W - 0.5)
def _split_x(m, x):
    a = m.slice_plane([x, 0, 0], [-1, 0, 0]); b = m.slice_plane([x, 0, 0], [1, 0, 0])
    out = trimesh.util.concatenate([a, b]); out.merge_vertices(); return out
pm = _split_x(_split_x(tm, PAINT_X), W - PAINT_X)
pm.update_faces(pm.nondegenerate_faces()); pm.remove_unreferenced_vertices()
assert pm.is_watertight, "split mesh not watertight"
c, n = pm.triangles_center, pm.face_normals
paint = ((n[:, 2] > 0.999) & (np.abs(c[:, 2] - H) < 1e-3)) | \
        ((n[:, 2] < -0.999) & (np.abs(c[:, 2]) < 1e-3) & ((c[:, 0] < PAINT_X) | (c[:, 0] > W - PAINT_X)))
pp = pm.copy(); pp.apply_transform(Rx); pp.apply_translation(-pp.bounds[0])          # print orientation
np.savez("under_table_basket_print_painted.npz", vertices=pp.vertices, faces=pp.faces, paint=paint)
print(f"fuzzy-skin painted area: {pm.area_faces[paint].sum() / 100:.1f} cm2 on {paint.sum()} triangles")
print(f"bounds (use) {tm.bounds[1] - tm.bounds[0]}")
print(f"bounds (print) {tp.bounds[1] - tp.bounds[0]}")
print(f"volume {tm.volume / 1000:.1f} cm3 -> PLA ~{tm.volume / 1000 * 1.24:.0f} g (solid; slicer value will be close since walls are thin)")
print(f"triangle holes: {n_wall} per side wall, {n_floor} in floor; flange width {FLANGE_W} mm; {n_grooves} tape grooves per face pair")

# ---------------- preview ----------------
if os.environ.get("OLD_PREVIEW"):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    v = tm.vertices[tm.faces]
    nrm = tm.face_normals
    shade = 0.35 + 0.65 * np.abs(nrm @ np.array([-0.35, -0.55, 0.76]))
    col = np.array(matplotlib.colors.to_rgb("#d08c3c"))[None, :] * shade[:, None]
    fig = plt.figure(figsize=(16, 6))
    for i, (title, el, az) in enumerate([("Front-left, from below (as mounted)", -25, -60),
                                         ("Back-right, from above", 30, 120),
                                         ("Looking in from the front", 0, -90)]):
        ax = fig.add_subplot(1, 3, i + 1, projection="3d", proj_type="ortho")
        ax.add_collection3d(Poly3DCollection(v, facecolors=col, edgecolor="none"))
        ax.set_xlim(-15, 135); ax.set_ylim(0, 150); ax.set_zlim(-35, 115)
        ax.set_box_aspect((150, 150, 150)); ax.view_init(el, az); ax.set_title(title); ax.set_axis_off()
    plt.tight_layout(); plt.savefig("under_table_basket_preview.png", dpi=110); plt.close()
    print("preview written")
