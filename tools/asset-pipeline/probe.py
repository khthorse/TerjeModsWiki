"""Geometry and texture compatibility check; not a production render."""
import sys
from pathlib import Path
import addon_utils
import bpy

args = sys.argv[sys.argv.index("--")+1:]
# Register an in-memory preferences entry before the add-on register() runs.
# Factory startup and no save_userpref() keep this isolated to this process.
module = addon_utils.enable("DZObjectBuilder", default_set=True, persistent=False)
if module is None:
    raise RuntimeError("DayZ Object Builder could not be enabled")
print("DZOB enabled:", module.bl_info.get("version"))
print("P3D operator:", bpy.ops.dzob.import_p3d.get_rna_type().identifier)
print("PAA operator:", bpy.ops.dzob.import_paa.get_rna_type().identifier)
if args[0] == "doctor":
    print("DOCTOR OK")
else:
    model, texture, output = map(Path, args[1:])
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.dzob.import_p3d(filepath=str(model), first_lod_only=True)
    if "FINISHED" not in result:
        raise RuntimeError(f"P3D import failed: {result}")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and len(o.data.polygons)]
    if not meshes:
        raise RuntimeError("No nonempty meshes imported")
    for obj in meshes:
        print("MESH", obj.name, "vertices", len(obj.data.vertices), "faces", len(obj.data.polygons))
        print("MATERIALS", [m.name if m else None for m in obj.data.materials])
        print("SELECTIONS", [g.name for g in obj.vertex_groups])
    previous = set(bpy.data.images)
    result = bpy.ops.dzob.import_paa(filepath=str(texture))
    images = [i for i in bpy.data.images if i not in previous and i.size[0] > 0 and i.size[1] > 0]
    if "FINISHED" not in result or len(images) != 1:
        raise RuntimeError(f"PAA import failed: {result}; decoded images: {len(images)}")
    img = images[0]
    print("TEXTURE", img.name, tuple(img.size))
    img.filepath_raw = str(output / "decoded-texture.png")
    img.file_format = "PNG"
    img.save()
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "import-diagnostic.blend"))
    print("PROBE OK: geometry and texture imported separately; material binding and rendering not yet verified")
    if args[0] == "render":
        sys.path.insert(0, "/opt/pipeline")
        from render_codeine import render
        render(meshes, img, texture, output)
