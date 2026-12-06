"""Usage: python3 make_squeegee_plates.py [OUT_DIR]   (run after butterfly_squeegee.py)
Writes one Bambu Studio .3mf per P2S plate (256 x 256 bed) from the squeegee STLs. Positions are baked
into the meshes; no printer/filament presets are embedded (Bambu Studio keeps what you have selected).
Pick PLA for the PLA plates and TPU for the strip plate."""
import sys, zipfile, numpy as np, trimesh
from shapely.geometry import MultiPoint
from shapely.affinity import rotate as srot, translate as stra

D = sys.argv[1] if len(sys.argv) > 1 else "squeegee_v2"
BED, MARGIN = 256.0, 5.0
PLA = {'wall_loops': '3', 'sparse_infill_density': '20%', 'sparse_infill_pattern': 'gyroid',
       'top_shell_layers': '4', 'bottom_shell_layers': '4', 'enable_support': '0'}
PIN = dict(PLA, wall_loops='6', sparse_infill_density='100%')          # pins: solid
TPU = {'wall_loops': '3', 'sparse_infill_density': '100%', 'sparse_infill_pattern': 'zig-zag',
       'top_shell_layers': '3', 'bottom_shell_layers': '3', 'enable_support': '0',
       'outer_wall_speed': '30', 'inner_wall_speed': '40', 'internal_solid_infill_speed': '40',
       'top_surface_speed': '30', 'gap_infill_speed': '30'}


def load(name):
    m = trimesh.load(f"{D}/{name}.stl")
    b = m.bounds
    m.apply_translation([-(b[0, 0] + b[1, 0]) / 2, -(b[0, 1] + b[1, 1]) / 2, -b[0, 2]])
    return m


def placed(name, x, y, rot=0.0, settings=PLA, label=None):
    m = load(name)
    if rot:
        m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(rot), [0, 0, 1]))
    m.apply_translation([x, y, 0])
    return (label or name, m, settings)


def pair_diagonal(na, nb):
    a, b = load(na), load(nb)
    fa = MultiPoint(a.vertices[:, :2]).convex_hull
    fb = MultiPoint(b.vertices[:, :2]).convex_hull
    best = None
    for ang in np.arange(38, 52.1, 1.0):
        ra, rb = srot(fa, ang, origin=(0, 0)), srot(fb, ang, origin=(0, 0))
        ux, uy = np.cos(np.radians(ang + 90)), np.sin(np.radians(ang + 90))
        vx, vy = np.cos(np.radians(ang)), np.sin(np.radians(ang))
        for d in np.arange(30, 45, 0.5):
            for s in np.arange(-50, 51, 2):
                tb = stra(rb, ux * d + vx * s, uy * d + vy * s)
                if ra.distance(tb) < 6:
                    continue
                x0, y0, x1, y1 = ra.union(tb).bounds
                side = max(x1 - x0, y1 - y0)
                if best is None or side < best[0]:
                    best = (side, ang, ux * d + vx * s, uy * d + vy * s, (x0 + x1) / 2, (y0 + y1) / 2)
    side, ang, dx, dy, cx, cy = best
    c = BED / 2
    return [placed(na, c - cx, c - cy, ang), placed(nb, c - cx + dx, c - cy + dy, ang)]


def rows(items, gap=8.0):
    """items: list of (name, settings, count). Shelf-pack left-to-right, rows bottom-to-top."""
    out, x, y, row_h = [], MARGIN, MARGIN, 0.0
    for name, st, n in items:
        e = load(name).extents
        for i in range(n):
            if x + e[0] > BED - MARGIN:
                x, y, row_h = MARGIN, y + row_h + gap, 0.0
            out.append(placed(name, x + e[0] / 2, y + e[1] / 2, settings=st, label=f"{name}_{i+1}" if n > 1 else name))
            x += e[0] + gap; row_h = max(row_h, e[1])
    assert y + row_h <= BED - MARGIN, f"plate overflow ({y + row_h:.0f} mm)"
    return out


def write_3mf(path, plate_name, objs):
    for name, m, _ in objs:
        b = m.bounds
        assert b[0, 0] >= MARGIN - 0.5 and b[0, 1] >= MARGIN - 0.5 and b[1, 0] <= BED - MARGIN + 0.5 \
            and b[1, 1] <= BED - MARGIN + 0.5, f"{name} off the bed: {b.round(1)}"
    res, items, cfg, inst = [], [], [], []
    for i, (name, m, st) in enumerate(objs, start=1):
        v = "\n".join(f'     <vertex x="{a:.4f}" y="{b:.4f}" z="{c:.4f}"/>' for a, b, c in m.vertices)
        t = "\n".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
        res.append(f'  <object id="{i}" type="model">\n   <mesh>\n    <vertices>\n{v}\n    </vertices>\n'
                   f'    <triangles>\n{t}\n    </triangles>\n   </mesh>\n  </object>')
        items.append(f'  <item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 0 0 0" printable="1"/>')
        meta = "\n".join(f'    <metadata key="{k}" value="{val}"/>' for k, val in st.items())
        cfg.append(f'''  <object id="{i}">
    <metadata key="name" value="{name}"/>
    <metadata key="extruder" value="1"/>
{meta}
    <part id="1" subtype="normal_part">
      <metadata key="name" value="{name}"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
    </part>
  </object>''')
        inst.append(f'    <model_instance>\n      <metadata key="object_id" value="{i}"/>\n'
                    f'      <metadata key="instance_id" value="0"/>\n    </model_instance>')
    NL = "\n"
    model = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">
 <metadata name="Application">BambuStudio-02.03.00.70</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Title">{plate_name}</metadata>
 <resources>
{NL.join(res)}
 </resources>
 <build>
{NL.join(items)}
 </build>
</model>
'''
    conf = f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
{NL.join(cfg)}
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="{plate_name}"/>
    <metadata key="locked" value="false"/>
{NL.join(inst)}
  </plate>
</config>
'''
    ct = '''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="png" ContentType="image/png"/>
</Types>
'''
    rels = '''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
'''
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct); z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", model); z.writestr("Metadata/model_settings.config", conf)
    print(f"{path}: {len(objs)} objects")
    return objs


plates = {
    "Squeegee 0 - fit test PLA": rows([("fit_test_tray", PLA, 1), ("fit_test_lid", PLA, 1), ("fit_test_wing", PLA, 1),
                                       ("pin_wing", PIN, 2)]),
    "Squeegee 1 - handle trays PLA": pair_diagonal("tray_left", "tray_right"),
    "Squeegee 1b - handle lids PLA": pair_diagonal("lid_left", "lid_right"),
    "Squeegee 2 - wings and small parts PLA": rows([("wing_left", PLA, 1), ("wing_right", PLA, 1),
                                                     ("top_link", PLA, 2), ("latch", PLA, 1),
                                                     ("pin_wing", PIN, 3), ("pin_top", PIN, 3)]),
    "Squeegee 3 - TPU strips": rows([("tpu_strip", TPU, 2), ("fit_test_tpu", TPU, 1)], gap=10),
}
all_objs = {}
for pname, objs in plates.items():
    fn = f"{D}/{pname.replace(' - ', ' ').replace(' ', '_')}.3mf"
    all_objs[pname] = write_3mf(fn, pname, objs)

if "--layout" in sys.argv:
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, 5, figsize=(25, 5.4))
    for ax, (pname, objs) in zip(axs, all_objs.items()):
        ax.add_patch(plt.Rectangle((0, 0), BED, BED, fill=False, lw=1.5))
        for name, m, st in objs:
            hull = MultiPoint(m.vertices[:, :2]).convex_hull
            xs, ys = hull.exterior.xy
            ax.fill(xs, ys, color="#2b2b2b" if st is TPU else ("#7b4bb5" if st is PIN else "#d0573c"), alpha=0.8)
        ax.set_xlim(-5, BED + 5); ax.set_ylim(-5, BED + 5); ax.set_aspect("equal"); ax.set_title(pname, fontsize=10)
        ax.set_xticks([]); ax.set_yticks([])
    plt.tight_layout(); plt.savefig(f"{D}/preview_plates.png", dpi=90)
    print("layout preview written")
