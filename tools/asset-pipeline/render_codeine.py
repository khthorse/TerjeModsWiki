"""High-quality Codeine render using the source DayZ material maps.

The render remains a review candidate. It preserves an already-approved GLB
and writes separate *_hq.png files so the current thumbnail is not overwritten.
"""
import json
import re
from pathlib import Path
import bpy
from mathutils import Vector


def decode(path, colorspace="sRGB"):
    path = Path(path)
    previous = set(bpy.data.images)
    result = bpy.ops.dzob.import_paa(filepath=str(path))
    images = [i for i in bpy.data.images
              if i not in previous and i.size[0] > 0 and i.size[1] > 0]
    if "FINISHED" not in result or len(images) != 1:
        raise RuntimeError(f"Texture import failed: {path}")
    image = images[0]
    image.colorspace_settings.name = colorspace
    return image


def load_paa(path, colorspace, cache):
    path = Path(path)
    key = str(path.resolve())
    if key not in cache:
        if not path.is_file():
            raise FileNotFoundError(f"Required material texture missing: {path}")
        cache[key] = decode(path, colorspace)
    return cache[key]


def rvmat_stage_texture(rvmat_path, stage):
    text = Path(rvmat_path).read_text(encoding="utf-8", errors="replace")
    match = re.search(
        rf"class\s+Stage{stage}\s*\{{.*?texture\s*=\s*\"([^\"]+)\"",
        text, re.IGNORECASE | re.DOTALL
    )
    if not match:
        return None
    return Path(match.group(1).replace("\\", "/")).name


def material_maps(material_path, texture_root, image_cache):
    if not material_path:
        return {}
    rvmat_name = Path(str(material_path).replace("\\", "/")).name
    rvmat_path = Path(texture_root) / rvmat_name
    if not rvmat_path.is_file():
        print("RVMAT NOT FOUND:", rvmat_path)
        return {}
    result = {}
    for stage, label in ((1, "normal"), (5, "smdi")):
        filename = rvmat_stage_texture(rvmat_path, stage)
        if not filename:
            continue
        path = Path(texture_root) / filename
        if not path.is_file():
            print("RVMAT MAP NOT FOUND:", path)
            continue
        result[label] = load_paa(path, "Non-Color", image_cache)
        result[label + "_file"] = filename
    return result


def material(name, image=None, color=(1, 1, 1, 1),
             normal_image=None, smdi_image=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color[:3], 1)
    shader.inputs["Alpha"].default_value = color[3]
    shader.inputs["Roughness"].default_value = 0.58
    shader.inputs["Metallic"].default_value = 0.0
    mat.diffuse_color = color

    if image:
        node = nodes.new("ShaderNodeTexImage")
        node.image = image
        node.label = "DayZ base colour (_co)"
        links.new(node.outputs["Color"], shader.inputs["Base Color"])

    if normal_image:
        node = nodes.new("ShaderNodeTexImage")
        node.image = normal_image
        node.label = "DayZ tangent normal (_nohq)"
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        separate.label = "DirectX normal channels"
        flip_green = nodes.new("ShaderNodeMath")
        flip_green.operation = "SUBTRACT"
        flip_green.inputs[0].default_value = 1.0
        combine = nodes.new("ShaderNodeCombineColor")
        combine.mode = "RGB"
        normal = nodes.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value = 0.75
        # DayZ uses DirectX tangent-space normals; Blender expects OpenGL Y.
        links.new(node.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Red"], combine.inputs["Red"])
        links.new(separate.outputs["Green"], flip_green.inputs[1])
        links.new(flip_green.outputs[0], combine.inputs["Green"])
        links.new(separate.outputs["Blue"], combine.inputs["Blue"])
        links.new(combine.outputs["Color"], normal.inputs["Color"])
        links.new(normal.outputs["Normal"], shader.inputs["Normal"])

    if smdi_image:
        node = nodes.new("ShaderNodeTexImage")
        node.image = smdi_image
        node.label = "DayZ specular/gloss (_smdi)"
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        invert_gloss = nodes.new("ShaderNodeMath")
        invert_gloss.operation = "SUBTRACT"
        invert_gloss.inputs[0].default_value = 1.0
        # DayZ SMDI blue stores gloss; Blender roughness is its inverse.
        links.new(node.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Blue"], invert_gloss.inputs[1])
        links.new(invert_gloss.outputs[0], shader.inputs["Roughness"])
        specular_socket = shader.inputs.get("Specular IOR Level")
        if specular_socket:
            links.new(separate.outputs["Green"], specular_socket)

    if color[3] < 1:
        mat.surface_render_method = "DITHERED"
    return mat


def render(meshes, image, texture_path, output):
    output = Path(output)
    texture_root = Path(texture_path).parent
    image_cache = {}
    base_images = {Path(texture_path).name.lower(): image}
    mapped = 0
    report = []
    maps_used = {}

    codeine_maps = material_maps("capsule.rvmat", texture_root, image_cache)
    codeine = material(
        "Codeine tablets", image,
        normal_image=codeine_maps.get("normal"),
        smdi_image=codeine_maps.get("smdi")
    )
    maps_used["Codeine tablets"] = {
        key: value for key, value in codeine_maps.items() if key.endswith("_file")
    }

    for obj in meshes:
        mesh = obj.data
        if len(mesh.uv_layers) == 0:
            raise RuntimeError("Model has no UV mapping")
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active_render = True
        group = next((g for g in obj.vertex_groups if g.name.lower() == "tablets"), None)
        if group is None:
            raise RuntimeError("No tablets hidden selection")
        members = {
            v.index for v in mesh.vertices
            if any(g.group == group.index and g.weight > 0 for g in v.groups)
        }
        original_slots = list(mesh.materials)
        overrides = [
            face.index for face in mesh.polygons
            if all(v in members for v in face.vertices)
        ]
        if not overrides:
            raise RuntimeError("Hidden selection contains no complete faces")
        override_set = set(overrides)
        used = {f.material_index for f in mesh.polygons if f.index not in override_set}
        for index, old in enumerate(original_slots):
            if index not in used:
                continue
            if old is None:
                raise RuntimeError("Unresolved source material")
            props = old.a3ob_properties_material
            print("MATERIAL SOURCE", index, props.texture_type,
                  props.texture_path, props.material_path)
            if props.texture_type == "TEX":
                name = props.texture_path.replace("\\", "/").split("/")[-1].lower()
                if not name:
                    raise RuntimeError("Missing texture name")
                if name not in base_images:
                    base_images[name] = load_paa(
                        texture_root / name, "sRGB", image_cache
                    )
                maps = material_maps(props.material_path, texture_root, image_cache)
                replacement = material(
                    name, base_images[name],
                    normal_image=maps.get("normal"),
                    smdi_image=maps.get("smdi")
                )
                maps_used[old.name] = {
                    key: value for key, value in maps.items() if key.endswith("_file")
                }
            elif props.texture_type == "COLOR":
                replacement = material(old.name, color=tuple(props.color_value))
            else:
                raise RuntimeError(f"Unsupported procedural material: {old.name}")
            mesh.materials[index] = replacement
        mesh.materials.append(codeine)
        slot = len(mesh.materials) - 1
        for idx in overrides:
            mesh.polygons[idx].material_index = slot
        mapped += len(overrides)
        report.append({
            "mesh": obj.name, "faces": len(mesh.polygons),
            "overridden_faces": len(overrides)
        })

    if not mapped:
        raise RuntimeError("No texture override applied")
    print("CODEINE OVERRIDDEN FACES:", mapped)

    # Center geometry while retaining the previously reviewed viewing direction.
    corners = [obj.matrix_world @ Vector(c) for obj in meshes for c in obj.bound_box]
    low = Vector(tuple(min(v[i] for v in corners) for i in range(3)))
    high = Vector(tuple(max(v[i] for v in corners) for i in range(3)))
    center = (low + high) / 2
    dims = high - low
    size = max(dims)
    if size <= 0:
        raise RuntimeError("Degenerate model bounds")
    for obj in meshes:
        obj.location -= center
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]

    # Preserve the already-approved GLB. This pass is specifically for the PNG.
    glb_path = output / "codeine.glb"
    glb_status = "preserved existing approved GLB"
    if not glb_path.is_file():
        result = bpy.ops.export_scene.gltf(
            filepath=str(glb_path), export_format="GLB", use_selection=True
        )
        if "FINISHED" not in result:
            raise RuntimeError(f"GLB export failed: {result}")
        glb_status = "created GLB because no approved GLB existed"

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 128
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 1024
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 15
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    available_looks = {
        item.identifier
        for item in scene.view_settings.bl_rna.properties["look"].enum_items
    }
    if "AgX - Medium High Contrast" in available_looks:
        scene.view_settings.look = "AgX - Medium High Contrast"

    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.25
    thin = min(range(3), key=lambda i: dims[i])
    direction = Vector((0.3, 0.3, 0.3))
    # Preserve the reviewed front face, not the reverse of the blister pack.
    direction[thin] = -1.0
    direction.normalize()
    bpy.ops.object.camera_add(location=direction * size * 4)
    camera = bpy.context.object
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = size * 1.5  # PNG views are fitted individually below
    camera.data.clip_start = max(size / 1000, 0.00001)
    scene.camera = camera

    lights = []
    light_specs = [
        ("Key", (2, -2, 3), 340, 0.95),
        ("Fill", (-3, 1, 2), 105, 1.8),
        ("Rim", (1, 3, -1), 250, 0.75),
    ]
    for name, position, power, diameter in light_specs:
        bpy.ops.object.light_add(
            type="AREA",
            location=(camera.rotation_euler.to_matrix() @ Vector(position)) * size
        )
        light = bpy.context.object
        light.name = name
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = power * size * size
        light.data.shape = "DISK"
        light.data.size = diameter * size
        lights.append((light, Vector(position)))

    # Fit each PNG view to the projected object bounds. This is deliberately
    # separate from the GLB: the web 3D viewer uses its own auto-fit camera.
    render_corners = [
        obj.matrix_world @ Vector(c)
        for obj in meshes for c in obj.bound_box
    ]
    view_scales = {}
    PNG_FRAME_PADDING = 1.16

    def render_view(view_direction, filename):
        camera.location = view_direction.normalized() * size * 4
        camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
        rotation = camera.rotation_euler.to_matrix()
        right = rotation @ Vector((1, 0, 0))
        up = rotation @ Vector((0, 1, 0))
        projected_x = [corner.dot(right) for corner in render_corners]
        projected_y = [corner.dot(up) for corner in render_corners]
        projected_width = max(projected_x) - min(projected_x)
        projected_height = max(projected_y) - min(projected_y)
        # Square PNG: the larger projected dimension determines the frame.
        # 1.16 leaves a small safety margin while keeping the item prominent.
        camera.data.ortho_scale = max(projected_width, projected_height) * PNG_FRAME_PADDING
        view_scales[filename] = camera.data.ortho_scale

        for light, position in lights:
            light.location = (rotation @ position) * size
            light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(output / filename)
        bpy.ops.render.render(write_still=True)

    other = direction.copy()
    other[thin] *= -1
    render_view(other, "codeine-other-side-hq.png")
    render_view(direction, "codeine-hq.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "render-candidate-hq.blend"))
    (output / "render-report.json").write_text(json.dumps({
        "status": "candidate",
        "class": "TerjePillsPainkillerTablets",
        "meshes": report,
        "views": {
            "codeine-hq.png": list(direction),
            "codeine-other-side-hq.png": list(other)
        },
        "quality": {
            "resolution": "1024x1024",
            "cycles_samples": 128,
            "denoising": True,
            "camera_framing": {
                "method": "projected bounding-box fit",
                "padding_factor": PNG_FRAME_PADDING,
                "ortho_scale_by_view": view_scales
            },
            "color_management": "AgX / Medium High Contrast when available",
            "normal_maps": "RVMAT Stage1 (_nohq), DirectX Y converted for Blender",
            "specular_maps": "RVMAT Stage5 (_smdi), blue gloss converted to roughness"
        },
        "material_maps": maps_used,
        "glb": glb_status,
        "limitations": [
            "DayZ Super shader and environment reflections are approximated in Blender",
            "Blister transparency/refraction remains an approximation",
            "Review both PNG and existing GLB before staging"
        ]
    }, indent=2) + "\n")
    print("HIGH-QUALITY RENDER CANDIDATES OK:", output)
