"""Usage: python3 make_bambu_3mf_multi.py OUT.3mf PLATE_NAME IN1.stl:NAME1 IN2.stl:NAME2 ...
Wrap several STLs as separate objects on one Bambu Studio plate (P2S, 256x256 bed), laid out
left-to-right with a gap, each with the same per-object print settings. No printer/filament presets
embedded: Bambu Studio keeps whatever printer + filament you have selected.
Settings below are tuned for soft TPU comfort pads (low walls, low gyroid infill, thin shells)."""
import sys, zipfile, trimesh

DST, PLATE = sys.argv[1], sys.argv[2]
INPUTS = [a.rsplit(':', 1) for a in sys.argv[3:]]
BED, GAP = 256.0, 15.0
SETTINGS = {                       # Bambu Studio per-object keys
    'wall_loops': '2',             # few walls = softer cushion
    'sparse_infill_density': '15%',
    'sparse_infill_pattern': 'gyroid',   # compresses evenly in all directions
    'top_shell_layers': '3',
    'bottom_shell_layers': '3',
    'enable_support': '0',
    'outer_wall_speed': '40',      # TPU: slow outer wall for a clean skin-contact surface
    'inner_wall_speed': '60',
    'sparse_infill_speed': '60',
    'internal_solid_infill_speed': '50',
    'top_surface_speed': '40',
    'gap_infill_speed': '30',
}

meshes = []
for path, name in INPUTS:
    m = trimesh.load(path)
    parts = m.split(only_watertight=False)
    if len(parts) > 1:                                    # drop degenerate slivers, keep the real body
        m = max(parts, key=lambda p: p.area)
    b = m.bounds
    m.apply_translation([-(b[0, 0] + b[1, 0]) / 2, -(b[0, 1] + b[1, 1]) / 2, -b[0, 2]])
    meshes.append((name, m))

total_w = sum(m.extents[0] for _, m in meshes) + GAP * (len(meshes) - 1)
max_d = max(m.extents[1] for _, m in meshes)
assert total_w <= BED - 10 and max_d <= BED - 10, f'does not fit: {total_w:.1f} x {max_d:.1f} mm'
x = BED / 2 - total_w / 2
placements = []
for _, m in meshes:
    placements.append(x + m.extents[0] / 2); x += m.extents[0] + GAP

objs, items, cfg_objs, insts = [], [], [], []
for i, ((name, m), px) in enumerate(zip(meshes, placements), start=1):
    verts = '\n'.join(f'     <vertex x="{a:.6f}" y="{b:.6f}" z="{c:.6f}"/>' for a, b, c in m.vertices)
    tris = '\n'.join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in m.faces)
    objs.append(f'  <object id="{i}" type="model">\n   <mesh>\n    <vertices>\n{verts}\n    </vertices>\n'
                f'    <triangles>\n{tris}\n    </triangles>\n   </mesh>\n  </object>')
    items.append(f'  <item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {px:.3f} {BED/2:.3f} 0" printable="1"/>')
    meta = '\n'.join(f'    <metadata key="{k}" value="{v}"/>' for k, v in SETTINGS.items())
    cfg_objs.append(f'''  <object id="{i}">
    <metadata key="name" value="{name}"/>
    <metadata key="extruder" value="1"/>
{meta}
    <part id="1" subtype="normal_part">
      <metadata key="name" value="{name}"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>''')
    insts.append(f'''    <model_instance>
      <metadata key="object_id" value="{i}"/>
      <metadata key="instance_id" value="0"/>
    </model_instance>''')

NL = '\n'
model = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">
 <metadata name="Application">BambuStudio-02.03.00.70</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Title">{PLATE}</metadata>
 <resources>
{NL.join(objs)}
 </resources>
 <build>
{NL.join(items)}
 </build>
</model>
'''
cfg = f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
{NL.join(cfg_objs)}
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="{PLATE}"/>
    <metadata key="locked" value="false"/>
{NL.join(insts)}
  </plate>
</config>
'''
ctypes = '''<?xml version="1.0" encoding="UTF-8"?>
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
with zipfile.ZipFile(DST, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('[Content_Types].xml', ctypes)
    z.writestr('_rels/.rels', rels)
    z.writestr('3D/3dmodel.model', model)
    z.writestr('Metadata/model_settings.config', cfg)
for (name, m), px in zip(meshes, placements):
    print(f'{name}: {len(m.faces)} tris, {m.extents.round(1)} mm, centre x={px:.1f}')
print('wrote', DST, f'layout {total_w:.1f} x {max_d:.1f} mm')
