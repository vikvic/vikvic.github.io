"""
Exact-geometry (B-rep) STEP export of the butterfly squeegee for SolidWorks / Fusion / Onshape / Shapr3D.
Rebuilds every part in CadQuery (OpenCascade) from the parameters in butterfly_squeegee.py, so the
STEP has real planes, cylinders, arcs and fillets (not triangles).

Outputs (assembly pose = open, in use; X along blade, Y up the handle, Z thickness, Z 0 = back face):
  squeegee_step/butterfly_squeegee_assembly.step   all parts positioned, named, coloured
  squeegee_step/parts/<part>.step                  one solid per file, same coordinates

Usage: python3 butterfly_squeegee_cad.py   (needs butterfly_squeegee.py next to it)
"""
import math, os
import cadquery as cq
import butterfly_squeegee as S     # parameters + derived values (also builds the mesh model, ~1 s)

OUT = "squeegee_step"
TX, TY = S.TPIN


def fillet_safe(wp, sel, r):
    try:
        return wp.edges(sel).fillet(r) if sel else wp.edges().fillet(r)
    except Exception as e:
        print(f"  (fillet {r} on '{sel}' skipped: {e.__class__.__name__})")
        return wp


def cylz(d, h, x, y, z, d2=None):
    if d2 is None:
        return cq.Workplane("XY").add(cq.Solid.makeCylinder(d / 2, h, cq.Vector(x, y, z)))
    return cq.Workplane("XY").add(cq.Solid.makeCone(d / 2, d2 / 2, h, cq.Vector(x, y, z)))


def envelope(z0, h):
    """Handle half outline (left): rounded bottom corners, semicircular cap about the top pin."""
    r = 3.0
    wp = (cq.Workplane("XY", origin=(0, 0, z0))
          .moveTo(S.X_OUT + r, S.Y_FLAP).lineTo(S.X_FACE - r, S.Y_FLAP)
          .radiusArc((S.X_FACE, S.Y_FLAP + r), -r)
          .lineTo(S.X_FACE, TY)
          .threePointArc((TX, TY + S.CAP_R), (S.X_OUT, TY))
          .lineTo(S.X_OUT, S.Y_FLAP + r)
          .radiusArc((S.X_OUT + r, S.Y_FLAP), -r).close())
    return wp.extrude(h)


# ---------------- tray (left) ----------------
tray = envelope(0, S.Z_LID)
try:
    tray = tray.faces("<Z").edges().chamfer(1.2)
except Exception as e:
    print("  (tray chamfer skipped)", e)
c = math.sqrt(0.5)
pocket = (cq.Workplane("XY", origin=(0, 0, S.Z_CH0))
          .moveTo(S.X_OUT - 5, S.Y_FLAP - 5).lineTo(S.X_FACE + 5, S.Y_FLAP - 5)
          .lineTo(S.X_FACE + 5, S.Y_CH_TOP).lineTo(S.X_WEB_IN + 1, S.Y_CH_TOP)
          .threePointArc((S.X_WEB_IN + 1 - c, S.Y_CH_TOP - 1 + c), (S.X_WEB_IN, S.Y_CH_TOP - 1))
          .lineTo(S.X_WEB_IN, 0).lineTo(S.X_OUT - 5, 0).close()
          .extrude(S.Z_LID - S.Z_CH0 + 1))
tray = tray.cut(pocket)
tray = tray.cut(cylz(S.HOLE_FIX, S.T_H + 2, *S.P, -1)).cut(cylz(S.HOLE_ROT, S.T_H + 2, TX, TY, -1))
for px, py in S.PEGS:
    tray = tray.union(cylz(S.PEG_D, S.PEG_H, px, py, S.Z_LID - 0.001))

# ---------------- lid (left / right) ----------------
lid_base = fillet_safe(envelope(S.Z_LID, S.T_WALL), ">Z", min(S.EDGE_R, S.T_WALL - 0.4))
lid_base = lid_base.cut(cylz(S.HOLE_FIX, S.T_H + 2, *S.P, -1)).cut(cylz(S.HOLE_ROT, S.T_H + 2, TX, TY, -1))
for px, py in S.PEGS:
    lid_base = lid_base.cut(cylz(S.PEG_HOLE, S.PEG_H + 0.25, px, py, S.Z_LID - 0.01))


def snap_post(x, y):
    p = cylz(S.POST_D, S.POST_H, x, y, S.T_H - 0.01)
    p = p.union(cylz(S.POST_D + 0.6, 1.4, x, y, S.T_H + S.POST_H - 0.05, d2=S.POST_D - 0.8))
    slit = cq.Workplane("XY").box(S.POST_D + 2, 1.2, S.POST_H + 2, centered=(True, True, False)) \
        .translate((x, y, S.T_H + 0.8))
    return p.cut(slit)


def catch_post(x, y):
    p = cylz(S.POST_D, S.POST_H, x, y, S.T_H - 0.01)
    p = p.union(cylz(S.POST_D, 0.45, x, y, S.T_H + S.POST_H - 0.05, d2=S.POST_D + 0.8))
    return p.union(cylz(S.POST_D + 0.8, 0.5, x, y, S.T_H + S.POST_H + 0.35, d2=S.POST_D))


lid = lid_base.union(snap_post(TX, S.Y_LATCH))
tray_right = tray.mirror("YZ")
lid_right = lid_base.mirror("YZ").union(catch_post(-TX, S.Y_LATCH))

# ---------------- wings ----------------
wing_body = cq.Workplane("XY").box(S.L_WING, S.H_BODY, S.T_WING, centered=False) \
    .translate((S.X_TIP, S.Y_BOT, S.Z_W0))
wing_body = fillet_safe(wing_body, "|Z", 2.0)
wing_body = fillet_safe(wing_body, "not |Z", 0.8)
cl, zs = S.SLOT_CLR, S.Z_W0 + S.SLOT_Z
slot_pts = [(S.Y_BOT - 1, zs - cl), (S.Y_BOT - 1, zs + S.TPU_T + cl), (S.Y_NECK, zs + S.TPU_T + cl),
            (S.Y_NECK + S.BULB_W - S.TPU_T, zs + S.BULB_W + cl), (S.Y_SLOT_TOP, zs + S.BULB_W + cl),
            (S.Y_SLOT_TOP, zs - cl)]
slot = cq.Workplane("YZ", origin=(S.X_TIP + 3, 0, 0)).polyline(slot_pts).close() \
    .extrude((S.X_IN + 1) - (S.X_TIP + 3))
wing_body = wing_body.cut(slot)
fric = (cylz(S.HOLE_FRIC, S.T_WING + 2, *S.P, S.Z_W0 - 1)
        .union(cq.Workplane("XY").box(7, S.FRIC_SLOT, S.T_WING + 2, centered=False)
               .translate((S.A_PIV - 7, S.B_PIV - S.FRIC_SLOT / 2, S.Z_W0 - 1)))
        .union(cylz(1.8, S.T_WING + 2, S.A_PIV - 7, S.B_PIV, S.Z_W0 - 1)))
wing_body = wing_body.cut(fric)


def tab_solid(grow, z0, h):
    pts = [(S.X_IN - 0.5, S.Y_SLOT_TOP + 0.6), (S.X_IN + S.TAB_D, (S.Y_SLOT_TOP + 0.6 - 1.2) / 2),
           (S.X_IN - 0.5, -1.2)]
    w = cq.Workplane("XY", origin=(0, 0, z0)).polyline(pts).close()
    if grow:
        w = cq.Workplane("XY", origin=(0, 0, z0)).add(w.wires().val().offset2D(grow, "arc")[0]).toPending()
    s = w.extrude(h)
    return fillet_safe(s, "|Z", 0.4) if not grow else s


if S.TAB_D > 0:
    wing = wing_body.union(tab_solid(0, S.Z_W0 + 0.8, S.T_WING - 1.6))
    wing_right = wing_body.mirror("YZ").cut(tab_solid(S.TAB_CLR, S.Z_W0 - 1, S.T_WING + 2))
else:
    wing, wing_right = wing_body, wing_body.mirror("YZ")

# ---------------- TPU strips ----------------
strip_pts = [(S.Y_BOT - S.TPU_OUT, zs), (S.Y_BOT - S.TPU_OUT, zs + S.TPU_T), (S.Y_NECK, zs + S.TPU_T),
             (S.Y_NECK + S.BULB_W - S.TPU_T, zs + S.BULB_W), (S.Y_SLOT_TOP - 0.1, zs + S.BULB_W),
             (S.Y_SLOT_TOP - 0.1, zs)]
x0s = S.X_TIP + 3.4
strip = cq.Workplane("YZ", origin=(x0s, 0, 0)).polyline(strip_pts).close().extrude((S.X_IN + S.TPU_PROUD) - x0s)
strip_right = strip.mirror("YZ")

# ---------------- top links, latch ----------------
def stadium(x_half, r, y, z0, h):
    return cq.Workplane("XY", origin=(0, y, z0)).slot2D(2 * x_half + 2 * r, 2 * r).extrude(h)

link = fillet_safe(stadium(abs(TX), S.LINK_R, TY, 0, S.LINK_T), None, 1.0)
for sx in (1, -1):
    link = link.cut(cylz(S.HOLE_FIX, S.LINK_T + 2, sx * TX, TY, -1))
link_front, link_back = link.translate((0, 0, S.T_H)), link.translate((0, 0, -S.LINK_T))

zl = S.T_H + 0.2
latch = fillet_safe(stadium(abs(TX), S.LATCH_W / 2, S.Y_LATCH, zl, S.LATCH_T), None, 0.8)
latch = latch.cut(cylz(S.POST_D + 0.3, S.LATCH_T + 2, TX, S.Y_LATCH, zl - 1))
latch = latch.cut(cylz(S.POST_D + 0.3, S.LATCH_T + 2, -TX, S.Y_LATCH, zl - 1))
latch = latch.cut(cq.Workplane("XY").box(S.POST_D - 0.4, S.LATCH_W, S.LATCH_T + 2, centered=False)
                  .translate((-TX - (S.POST_D - 0.4) / 2, S.Y_LATCH - S.LATCH_W, zl - 1)))

# ---------------- snap pins ----------------
def snap_pin(grip):
    p = cylz(S.PIN_HEAD_D, S.PIN_HEAD_T, 0, 0, -S.PIN_HEAD_T).union(cylz(S.PIN_D, grip + 0.2, 0, 0, 0))
    p = p.union(cylz(S.BARB_D, S.BARB_L, 0, 0, grip + 0.2, d2=S.PIN_D - 0.8))
    p = p.cut(cq.Workplane("XY").box(S.PIN_HEAD_D, S.PIN_SLIT, grip * 0.65 + S.BARB_L + 1, centered=(True, True, False))
              .translate((0, 0, grip * 0.35 + 0.2)))
    return p.cut(cq.Workplane("XY").box(20, 20, 40, centered=False).translate((S.PIN_D / 2 - S.PIN_FLAT, -10, -10)))

pin_w, pin_t = snap_pin(S.T_H), snap_pin(S.T_H + 2 * S.LINK_T)

def pin_pose(p, x, y, z_head):
    return p.rotate((0, 0, 0), (1, 0, 0), 180).translate((x, y, z_head))

# ---------------- export ----------------
os.makedirs(f"{OUT}/parts", exist_ok=True)
parts = {
    "tray_left": (tray, (0.82, 0.34, 0.24)), "tray_right": (tray_right, (0.82, 0.34, 0.24)),
    "lid_left": (lid, (0.86, 0.42, 0.30)), "lid_right": (lid_right, (0.86, 0.42, 0.30)),
    "wing_left": (wing, (0.62, 0.62, 0.62)), "wing_right": (wing_right, (0.62, 0.62, 0.62)),
    "tpu_strip_left": (strip, (0.15, 0.15, 0.15)), "tpu_strip_right": (strip_right, (0.15, 0.15, 0.15)),
    "top_link_front": (link_front, (0.91, 0.56, 0.16)), "top_link_back": (link_back, (0.91, 0.56, 0.16)),
    "latch": (latch, (0.48, 0.29, 0.71)),
    "pin_wing_left": (pin_pose(pin_w, *S.P, S.T_H), (0.48, 0.29, 0.71)),
    "pin_wing_right": (pin_pose(pin_w, -S.A_PIV, S.B_PIV, S.T_H), (0.48, 0.29, 0.71)),
    "pin_top_left": (pin_pose(pin_t, TX, TY, S.T_H + S.LINK_T), (0.48, 0.29, 0.71)),
    "pin_top_right": (pin_pose(pin_t, -TX, TY, S.T_H + S.LINK_T), (0.48, 0.29, 0.71)),
}
mesh_ref = {"tray_left": S.tray, "lid_left": S.lid, "wing_left": S.wing, "wing_right": S.wing_right,
            "tpu_strip_left": S.strip, "top_link_front": S.link_front, "latch": S.latch}
asm = cq.Assembly(name="butterfly_squeegee")
for name, (wp, rgb) in parts.items():
    solid = wp.val() if len(wp.vals()) == 1 else wp.combine().val()
    cq.exporters.export(cq.Workplane().add(solid), f"{OUT}/parts/{name}.step")
    asm.add(solid, name=name, color=cq.Color(*rgb))
    ref = mesh_ref.get(name)
    extra = f"  mesh model {ref.volume()/1000:6.2f} cm3" if ref is not None else ""
    print(f"{name:18s} valid {solid.isValid()}  solids {len(wp.solids().vals())}  {solid.Volume()/1000:6.2f} cm3{extra}")
asm.save(f"{OUT}/butterfly_squeegee_assembly.step")
print("wrote", f"{OUT}/butterfly_squeegee_assembly.step", "and", len(parts), "part files")
