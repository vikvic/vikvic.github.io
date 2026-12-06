"""Usage: python3 make_bambu_3mf.py IN.stl|IN.npz OUT.3mf NAME
IN.npz (vertices, faces, paint[bool per face]) adds Bambu fuzzy-skin paint on the flagged triangles
and sets fuzzy_skin = none ("None (allow paint)") with fine texture settings.
Wrap an STL as a Bambu Studio project 3MF with per-object print settings (no printer/filament
presets embedded: Bambu Studio keeps whatever printer + filament you have selected)."""
import sys, zipfile, uuid, numpy as np, trimesh

SRC, DST, NAME = sys.argv[1], sys.argv[2], sys.argv[3]
SETTINGS = {                       # Bambu Studio per-object keys
    'wall_loops': '6',
    'wall_generator': 'arachne',
    'sparse_infill_density': '15%',
    'sparse_infill_pattern': 'gyroid',
    'top_shell_layers': '5',
    'bottom_shell_layers': '4',
    'enable_support': '0',
}

import os
if os.environ.get('BRIM_WIDTH'):                  # e.g. BRIM_WIDTH=10 for tall parts with a small footprint
    SETTINGS.update({'brim_type': 'outer_only', 'brim_width': os.environ['BRIM_WIDTH']})
# Optional slow zone at the bottom (height-range modifier stored in Metadata/layer_config_ranges.xml):
# SLOW_BOTTOM=30 -> walls/infill slowed for z 0..30 mm, normal speed above. (Accelerations are global
# settings in Bambu Studio and cannot be set per height range.)
SLOW_SPEEDS = {'outer_wall_speed': '60', 'inner_wall_speed': '80', 'sparse_infill_speed': '80',
               'internal_solid_infill_speed': '80', 'gap_infill_speed': '40'}
slow_xml = None
if os.environ.get('SLOW_BOTTOM'):
    zmax = float(os.environ['SLOW_BOTTOM'])
    opts = '\n'.join(f'   <option opt_key="{k}">{v}</option>' for k, v in SLOW_SPEEDS.items())
    slow_xml = (f'<?xml version="1.0" encoding="utf-8"?>\n<objects>\n <object id="1">\n'
                f'  <range min_z="0" max_z="{zmax}">\n{opts}\n  </range>\n </object>\n</objects>\n')
paint = None
if SRC.endswith('.npz'):
    z = np.load(SRC)
    m = trimesh.Trimesh(z['vertices'], z['faces'], process=False); paint = z['paint']
    SETTINGS.update({'fuzzy_skin': 'none',                 # "None (allow paint)": fuzzy only where painted
                     'fuzzy_skin_thickness': '0.12',       # fine, abrasion-like (default 0.3)
                     'fuzzy_skin_point_distance': '0.3'})  # (default 0.8)
else:
    m = trimesh.load(SRC)
b = m.bounds; c = [(b[0, 0] + b[1, 0]) / 2, (b[0, 1] + b[1, 1]) / 2, b[0, 2]]
v = m.vertices - c                                   # object-local: centred in XY, z from 0
verts = '\n'.join(f'     <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>' for x, y, z in v)
tris = '\n'.join(f'     <triangle v1="{a}" v2="{b_}" v3="{c_}"' + (' paint_fuzzy_skin="4"' if paint is not None and paint[i] else '') + '/>'
                 for i, (a, b_, c_) in enumerate(m.faces))
U = lambda: str(uuid.uuid4())

model = f'''<?xml version="1.0" encoding="UTF-8"?>
<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021">
 <metadata name="Application">BambuStudio-02.03.00.70</metadata>
 <metadata name="BambuStudio:3mfVersion">1</metadata>
 <metadata name="Title">{NAME}</metadata>
 <resources>
  <object id="1" type="model">
   <mesh>
    <vertices>
{verts}
    </vertices>
    <triangles>
{tris}
    </triangles>
   </mesh>
  </object>
 </resources>
 <build>
  <item objectid="1" transform="1 0 0 0 1 0 0 0 1 128 128 0" printable="1"/>
 </build>
</model>
'''
meta = '\n'.join(f'    <metadata key="{k}" value="{val}"/>' for k, val in SETTINGS.items())
cfg = f'''<?xml version="1.0" encoding="UTF-8"?>
<config>
  <object id="1">
    <metadata key="name" value="{NAME}"/>
    <metadata key="extruder" value="1"/>
{meta}
    <part id="1" subtype="normal_part">
      <metadata key="name" value="{NAME}"/>
      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>
      <mesh_stat edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>
    </part>
  </object>
  <plate>
    <metadata key="plater_id" value="1"/>
    <metadata key="plater_name" value="{NAME}"/>
    <metadata key="locked" value="false"/>
    <model_instance>
      <metadata key="object_id" value="1"/>
      <metadata key="instance_id" value="0"/>
    </model_instance>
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
    if slow_xml:
        z.writestr('Metadata/layer_config_ranges.xml', slow_xml)
print('wrote', DST, len(m.faces), 'triangles')
