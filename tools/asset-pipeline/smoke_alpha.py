"""Run inside the pinned Blender image. No game assets needed."""
import sys
import struct
import tempfile
from pathlib import Path

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_model import load_image, make_material, embedded_stats
from material_alpha import glb_materials
from audit_alpha import transparent_pixels

addon_utils.enable("DZObjectBuilder", default_set=True)
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "test.paa"
    # One BC1 block, one transparent selector and fifteen opaque black pixels.
    path.write_bytes(struct.pack("<H8sIIHHH", 0xff01, b"GGATGALF", 4, 2, 0, 4, 4)
                     + b"\x08\0\0" + struct.pack("<HHI", 0, 65535, 3) + bytes(6))
    assert transparent_pixels(path.read_bytes()) == 1
    image = load_image(path.name, "sRGB", "", {"vanilla_root": folder},
                       {path.name: path.name}, {}, {}, [], [])
    image.colorspace_settings.name = "sRGB"
    cube = bpy.data.objects["Cube"]
    cube.data.materials.clear()
    cube.data.materials.append(make_material("cutout", image=image))
    model = path.with_suffix(".glb")
    bpy.ops.export_scene.gltf(filepath=str(model), export_format="GLB")
    mat, = glb_materials(model.read_bytes(), embedded_stats)
    assert mat["mode"] == "MASK" and mat["cutoff"] == .5 and mat["doubleSided"], mat
    assert mat["alpha"]["zero"] == 1 and mat["alpha"]["opaque"] == 15, mat
    print("BC1 round trip passed", mat)
