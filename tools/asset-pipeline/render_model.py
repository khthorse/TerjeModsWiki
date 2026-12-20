"""Import one configured TerjeMedicine P3D appearance, render PNG and export GLB."""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import addon_utils
import bpy
from mathutils import Vector


def fail(message):
    raise RuntimeError(message)


def normalize_path(value):
    value = str(value or "").strip().replace("\\", "/")
    value = re.sub(r"^[A-Za-z]:/?", "", value).lstrip("/")
    lower = value.lower()
    marker = "terjemedicine/"
    if marker in lower:
        value = value[lower.index(marker):]
    return re.sub(r"^(?:\./)+", "", value)


def load_index(path):
    paths = json.loads(Path(path).read_text(encoding="utf-8"))
    exact = {p.lower(): p for p in paths}
    by_name = {}
    for item in paths:
        by_name.setdefault(Path(item).name.lower(), []).append(item)
    return exact, by_name


def resolve_repo_path(raw, exact, by_name, relative_to=None):
    if not raw:
        return None
    candidate = normalize_path(raw)
    if candidate.lower() in exact:
        return exact[candidate.lower()]
    if relative_to and not candidate.lower().startswith("terjemedicine/"):
        relative = (Path(relative_to).parent / candidate).as_posix()
        if relative.lower() in exact:
            return exact[relative.lower()]
    basename = Path(candidate).name.lower()
    matches = by_name.get(basename, [])
    if relative_to and matches:
        parent = str(Path(relative_to).parent).lower().rstrip("/") + "/"
        local = [x for x in matches if x.lower().startswith(parent)]
        if len(local) == 1:
            return local[0]
    if len(matches) == 1:
        return matches[0]
    return None


def vanilla_dependency(raw, relative_to=None):
    """Resolve explicit DZ paths only; never guess by basename across sources."""
    root = Path(os.environ.get("VANILLA_ROOT", "/work/vanilla")).resolve()
    candidate = normalize_path(raw)
    if not candidate.lower().startswith("dz/"):
        parent = normalize_path(relative_to or "")
        if not parent.lower().startswith("dz/"):
            return None
        candidate = str(Path(parent).parent / candidate)
    current = root
    for part in candidate.split("/"):
        if part in ("", ".", ".."):
            return None
        if not current.is_dir():
            return None
        matches = [p for p in current.iterdir() if p.name.casefold() == part.casefold()]
        if len(matches) != 1:
            return None
        current = matches[0]
    resolved = current.resolve()
    return resolved if resolved.is_relative_to(root) and resolved.is_file() else None


def fetch_asset(raw, job, exact, by_name, warnings, missing, relative_to=None):
    if not job.get("vanilla_root") and raw and (normalize_path(raw).lower().startswith("dz/") or (normalize_path(relative_to or "").lower().startswith("dz/") and not normalize_path(raw).lower().startswith(("terjemedicine/","terjeskills/","terjecore/")))):
        source = vanilla_dependency(raw, relative_to)
        if source:
            job.setdefault("private_vanilla_dependencies", set()).add(str(raw))
            return source
        missing.append(str(raw))
        return None
    repo_path = resolve_repo_path(raw, exact, by_name, relative_to)
    if not repo_path:
        if raw:
            missing.append(str(raw))
        return None
    if job.get("vanilla_root"):
        root = Path(job["vanilla_root"]).resolve()
        source = (root / repo_path).resolve()
        if not source.is_relative_to(root) or not source.is_file():
            missing.append(repo_path)
            return None
        return source
    target = Path(job["work_inputs"]) / repo_path
    if target.is_file():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        ["git", "-C", job["upstream"], "show", f'{job["revision"]}:{repo_path}'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode:
        warnings.append(f"Could not read upstream asset: {repo_path}")
        missing.append(repo_path)
        return None
    if result.stdout.startswith(b"version https://git-lfs.github.com/spec/"):
        warnings.append(f"Git LFS object unavailable: {repo_path}")
        missing.append(repo_path)
        return None
    target.write_bytes(result.stdout)
    return target


def decode_paa(path, colorspace):
    before = set(bpy.data.images)
    result = bpy.ops.dzob.import_paa(filepath=str(path))
    images = [
        image for image in bpy.data.images
        if image not in before and image.size[0] > 0 and image.size[1] > 0
    ]
    if "FINISHED" not in result or len(images) != 1:
        fail(f"PAA import failed: {path}; result={result}; decoded={len(images)}")
    image = images[0]
    image.colorspace_settings.name = colorspace
    return image


def load_image(raw, colorspace, relative_to, job, exact, by_name, cache, warnings, missing):
    if not raw or str(raw).startswith("#"):
        return None
    source = fetch_asset(raw, job, exact, by_name, warnings, missing, relative_to)
    if source is None:
        return None
    if source.suffix.lower() != ".paa":
        warnings.append(f"Unsupported texture format for automatic decoding: {source}")
        return None
    key = (str(source.resolve()), colorspace)
    if key not in cache:
        cache[key] = decode_paa(source, colorspace)
    image = cache[key]
    import hashlib
    record = {"requested": str(raw), "resolved": str(source), "colorspace": colorspace,
              "decoded_size": list(image.size), "source_bytes": source.stat().st_size,
              "sha256": hashlib.sha256(source.read_bytes()).hexdigest()}
    # PAA header: type, optional GGAT tags, palette, first mip dimensions.
    # Record only plausible dimensions; unsupported layouts stay unknown.
    import struct
    data = source.read_bytes()
    try:
        offset = 2
        while data[offset:offset+4] == b"GGAT":
            length = struct.unpack_from("<I", data, offset+8)[0]
            offset += 12 + length
        palette = struct.unpack_from("<H", data, offset)[0]
        offset += 2 + palette
        width, height = struct.unpack_from("<HH", data, offset)
        width &= 0x7fff
        if width and height and width <= 16384 and height <= 16384:
            record["first_mip_size"] = [width, height]
            if width > image.size[0] or height > image.size[1]:
                warnings.append(f"Decoded texture smaller than first PAA mip: {raw}")
    except (struct.error, IndexError):
        pass
    records = job.setdefault("texture_diagnostics", [])
    if record not in records:
        records.append(record)
    return image


def rvmat_texture(rvmat_path, stage):
    text = Path(rvmat_path).read_text(encoding="utf-8", errors="replace")
    match = re.search(
        rf"class\s+Stage{stage}\s*\{{.*?texture\s*=\s*\"([^\"]+)\"",
        text,
        re.IGNORECASE | re.DOTALL,
    )
    return match.group(1) if match else None


def material_maps(raw_material, relative_to, job, exact, by_name, cache, warnings, missing):
    if not raw_material:
        return {}
    rvmat_repo_path = normalize_path(raw_material) if normalize_path(raw_material).lower().startswith("dz/") else resolve_repo_path(raw_material, exact, by_name, relative_to)
    rvmat = fetch_asset(raw_material, job, exact, by_name, warnings, missing, relative_to)
    if rvmat is None:
        return {}
    result = {"rvmat_path": str(rvmat), "rvmat_repo_path": rvmat_repo_path}
    for stage, label in ((1, "normal"), (5, "smdi")):
        texture = rvmat_texture(rvmat, stage)
        if texture:
            image = load_image(
                texture, "Non-Color", rvmat_repo_path, job, exact, by_name,
                cache, warnings, missing
            )
            if image:
                result[label] = image
                result[label + "_source"] = texture
    return result


def make_material(name, image=None, color=(0.8, 0.8, 0.8, 1.0), maps=None):
    maps = maps or {}
    color = tuple(color) if color else (0.8, 0.8, 0.8, 1.0)
    if len(color) == 3:
        color = (*color, 1.0)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color[:3], 1.0)
    shader.inputs["Alpha"].default_value = float(color[3])
    shader.inputs["Roughness"].default_value = 0.58
    shader.inputs["Metallic"].default_value = 0.0
    mat.diffuse_color = color

    if image:
        node = nodes.new("ShaderNodeTexImage")
        node.image = image
        node.label = "DayZ base colour"
        links.new(node.outputs["Color"], shader.inputs["Base Color"])
        # Do not export every colour texture as a blended material. Only use
        # alpha when decoded pixels actually contain non-opaque values.
        # Cache the result per decoded Blender image.
        if "terje_has_alpha" not in image:
            from array import array
            pixels = array("f", [0.0]) * len(image.pixels)
            image.pixels.foreach_get(pixels)
            image["terje_has_alpha"] = any(a < 0.999 for a in pixels[3::4])
        if image["terje_has_alpha"]:
            links.new(node.outputs["Alpha"], shader.inputs["Alpha"])

    normal_image = maps.get("normal")
    if normal_image:
        node = nodes.new("ShaderNodeTexImage")
        node.image = normal_image
        node.label = "DayZ tangent normal"
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        flip_green = nodes.new("ShaderNodeMath")
        flip_green.operation = "SUBTRACT"
        flip_green.inputs[0].default_value = 1.0
        combine = nodes.new("ShaderNodeCombineColor")
        combine.mode = "RGB"
        normal = nodes.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value = 0.75
        links.new(node.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Red"], combine.inputs["Red"])
        links.new(separate.outputs["Green"], flip_green.inputs[1])
        links.new(flip_green.outputs[0], combine.inputs["Green"])
        links.new(separate.outputs["Blue"], combine.inputs["Blue"])
        links.new(combine.outputs["Color"], normal.inputs["Color"])
        links.new(normal.outputs["Normal"], shader.inputs["Normal"])

    smdi_image = maps.get("smdi")
    if smdi_image:
        node = nodes.new("ShaderNodeTexImage")
        node.image = smdi_image
        node.label = "DayZ specular/gloss"
        separate = nodes.new("ShaderNodeSeparateColor")
        separate.mode = "RGB"
        invert_gloss = nodes.new("ShaderNodeMath")
        invert_gloss.operation = "SUBTRACT"
        invert_gloss.inputs[0].default_value = 1.0
        links.new(node.outputs["Color"], separate.inputs["Color"])
        links.new(separate.outputs["Blue"], invert_gloss.inputs[1])
        links.new(invert_gloss.outputs[0], shader.inputs["Roughness"])
        specular_socket = shader.inputs.get("Specular IOR Level")
        if specular_socket:
            links.new(separate.outputs["Green"], specular_socket)

    mat.surface_render_method = "DITHERED"
    return mat


def get_props(material):
    try:
        return material.a3ob_properties_material
    except Exception:
        return None


def build_slot_material(old, slot_name, job, exact, by_name, cache, warnings, missing):
    if old is None:
        return make_material(slot_name)
    props = get_props(old)
    texture_type = str(getattr(props, "texture_type", "")) if props else ""
    texture_raw = getattr(props, "texture_path", None) if props else None
    material_raw = getattr(props, "material_path", None) if props else None
    color = tuple(getattr(props, "color_value", old.diffuse_color)) if props else tuple(old.diffuse_color)
    image = None
    if texture_type == "TEX" and texture_raw:
        image = load_image(
            texture_raw, "sRGB", job["model_path"], job, exact, by_name,
            cache, warnings, missing
        )
    maps = material_maps(
        material_raw, job["model_path"], job, exact, by_name,
        cache, warnings, missing
    )
    if image is None and material_raw:
        rvmat = maps.get("rvmat_path")
        if rvmat:
            stage0 = rvmat_texture(rvmat, 0)
            if stage0:
                image = load_image(
                    stage0, "sRGB", maps.get("rvmat_repo_path") or job["model_path"], job, exact, by_name,
                    cache, warnings, missing
                )
    if texture_type == "TEX" and texture_raw and image is None:
        warnings.append(f"Base texture unresolved for material {slot_name}: {texture_raw}")
    return make_material(slot_name, image=image, color=color, maps=maps)


def apply_materials(meshes, job, exact, by_name, warnings, missing):
    image_cache = {}
    original = {}
    for obj in meshes:
        mesh = obj.data
        if not mesh.uv_layers:
            warnings.append(f"Mesh has no UV layer: {obj.name}")
        else:
            mesh.uv_layers.active_index = 0
            mesh.uv_layers[0].active_render = True
        old_slots = list(mesh.materials)
        for index, old in enumerate(old_slots):
            if old is None:
                continue
            props = get_props(old)
            original_texture = getattr(props, "texture_path", None) if props else None
            original_material = getattr(props, "material_path", None) if props else None
            new = build_slot_material(
                old, old.name, job, exact, by_name,
                image_cache, warnings, missing
            )
            mesh.materials[index] = new
            old_slots[index] = {
                "texture": original_texture,
                "material": original_material,
                "color": tuple(old.diffuse_color),
            }
        original[obj.name] = old_slots

    overrides = []
    omitted_wearable_selections = []
    selections = job.get("selections", [])
    textures = job.get("textures", [])
    materials = job.get("materials", [])
    for index, selection in enumerate(selections):
        texture_raw = textures[index] if index < len(textures) else None
        material_raw = materials[index] if index < len(materials) else None
        if not texture_raw and not material_raw:
            continue
        applied_faces = 0
        found_group = False
        for obj in meshes:
            mesh = obj.data
            group = next(
                (g for g in obj.vertex_groups if g.name.casefold() == str(selection).casefold()),
                None,
            )
            if group is None:
                continue
            found_group = True
            members = {
                vertex.index for vertex in mesh.vertices
                if any(g.group == group.index and g.weight > 0 for g in vertex.groups)
            }
            faces = [
                polygon for polygon in mesh.polygons
                if all(vertex in members for vertex in polygon.vertices)
            ]
            if not faces:
                continue
            source_material = None
            for polygon in faces:
                slot = polygon.material_index
                if slot < len(original[obj.name]) and isinstance(original[obj.name][slot], dict):
                    source_material = original[obj.name][slot]
                    if source_material.get("material"):
                        break
            source_texture = source_material.get("texture") if source_material else None
            inferred_material = source_material.get("material") if source_material else None
            chosen_material = material_raw or inferred_material
            chosen_texture = texture_raw or source_texture
            image = load_image(
                chosen_texture, "sRGB", job["model_path"], job,
                exact, by_name, image_cache, warnings, missing
            ) if chosen_texture else None
            maps = material_maps(
                chosen_material, job["model_path"], job, exact, by_name,
                image_cache, warnings, missing
            )
            if chosen_texture and image is None:
                warnings.append(
                    f"Hidden selection texture unresolved: {selection} -> {chosen_texture}"
                )
            override = make_material(
                f"{job['id']}::{selection}", image=image,
                color=source_material.get("color", (0.8, 0.8, 0.8, 1.0)) if source_material else (0.8, 0.8, 0.8, 1.0),
                maps=maps,
            )
            mesh.materials.append(override)
            slot_index = len(mesh.materials) - 1
            for polygon in faces:
                polygon.material_index = slot_index
            applied_faces += len(faces)

        if not found_group:
            warnings.append(f"Hidden selection group not found in imported model: {selection}")
        elif applied_faces == 0:
            warnings.append(f"Hidden selection matched no complete faces: {selection}")
        else:
            overrides.append({
                "selection": selection,
                "texture": texture_raw,
                "material": material_raw,
                "faces": applied_faces,
            })
    # Clothing configs also list selections on separate worn-character models.
    # Only classify known worn selections as inapplicable when the inventory
    # appearance has a successfully applied camo override and no missing assets.
    family = {a.get("id") for a in job.get("aliases", [])}
    allowed = set()
    if job["model_path"].lower().startswith("dz/") and job.get("vanilla_config_source"):
        if "Bandana_ColorBase" in family:
            allowed = {"camofemale_h", "camofemale_m", "camomale_h", "camomale_m"}
        elif "SurgicalGloves_ColorBase" in family:
            allowed = {"camofemale", "camomale"}
    if allowed and not missing and any(o["selection"].casefold() in {"camo", "camoground"} and o["faces"] > 0 and o.get("texture") for o in overrides):
        prefix = "Hidden selection group not found in imported model: "
        for warning in list(warnings):
            if warning.startswith(prefix) and warning[len(prefix):].casefold() in allowed:
                omitted_wearable_selections.append(warning[len(prefix):])
                warnings.remove(warning)
    job["omitted_wearable_selections"] = sorted(set(omitted_wearable_selections))
    return overrides


def camera_orbit(view):
    x, y, z = (float(v) for v in view)
    gltf_x, gltf_y, gltf_z = x, z, -y
    radius = math.sqrt(gltf_x * gltf_x + gltf_y * gltf_y + gltf_z * gltf_z)
    theta = math.degrees(math.atan2(gltf_x, gltf_z))
    phi = math.degrees(math.acos(max(-1.0, min(1.0, gltf_y / radius))))
    return f"{theta:.1f}deg {phi:.1f}deg 100%"


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    parser = argparse.ArgumentParser()
    parser.add_argument("--job", required=True)
    options = parser.parse_args(args)
    job = json.loads(Path(options.job).read_text(encoding="utf-8"))
    output = Path(job["output"])
    output.mkdir(parents=True, exist_ok=True)
    if not job.get("vanilla_root"):
        job["work_inputs"] = str(Path(job["upstream"]).parent / "inputs" / job["revision"])
    exact, by_name = load_index(job["repo_paths_file"])
    warnings, missing = [], []

    module = addon_utils.enable("DZObjectBuilder", default_set=True, persistent=False)
    if module is None:
        fail("DayZ Object Builder could not be enabled")

    model_file = fetch_asset(job["model_path"], job, exact, by_name, warnings, missing)
    if model_file is None:
        fail(f'Model file unavailable: {job["model_path"]}')

    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    result = bpy.ops.dzob.import_p3d(filepath=str(model_file), first_lod_only=True, absolute_paths=False) if job.get("vanilla_root") or job["model_path"].lower().startswith("dz/") else bpy.ops.dzob.import_p3d(filepath=str(model_file), first_lod_only=True)
    if "FINISHED" not in result:
        fail(f"P3D import failed: {result}")
    meshes = [
        obj for obj in bpy.context.scene.objects
        if obj.type == "MESH" and len(obj.data.polygons)
    ]
    if not meshes:
        fail("No nonempty mesh imported")

    overrides = apply_materials(meshes, job, exact, by_name, warnings, missing)

    # Preserve named face selections as evidence; overlapping groups are normal.
    components = {}
    for obj in meshes:
        for group in obj.vertex_groups:
            members = {v.index for v in obj.data.vertices
                       if any(g.group == group.index and g.weight > 0 for g in v.groups)}
            count = sum(all(v in members for v in p.vertices) for p in obj.data.polygons)
            if count:
                components[group.name] = components.get(group.name, 0) + count
    # Split material slots by exact selection membership. The GLB preview can
    # hide these non-overlapping face partitions without changing source geometry.
    partitions = {}
    if components and not job.get("hidden_components"):
        for obj in meshes:
            mesh = obj.data
            names = {g.index:g.name for g in obj.vertex_groups if g.name in components}
            membership = [{names[g.group] for g in v.groups if g.group in names and g.weight > 0} for v in mesh.vertices]
            slots = {}
            for poly in mesh.polygons:
                groups = tuple(sorted(set.intersection(*(membership[v] for v in poly.vertices))))
                key = (poly.material_index, groups)
                if key not in slots:
                    old = mesh.materials[poly.material_index] if len(mesh.materials) else None
                    if old is None:
                        old = make_material("State fallback")
                    new = old.copy()
                    label = "statepart_" + str(len(partitions))
                    new.name = label
                    partitions[label] = list(groups)
                    mesh.materials.append(new)
                    slots[key] = len(mesh.materials)-1
                poly.material_index = slots[key]
    hidden = set(job.get("hidden_components", []))
    if hidden:
        import bmesh
        if not hidden.issubset(components):
            fail("Unknown named selections: " + str(sorted(hidden - components.keys())))
        for obj in meshes:
            ids = {g.index for g in obj.vertex_groups if g.name in hidden}
            # Match complete faces, not arbitrary shared vertices.
            memberships = [{g.group for g in v.groups if g.weight > 0} & ids for v in obj.data.vertices]
            remove = [p.index for p in obj.data.polygons
                      if set.intersection(*(memberships[v] for v in p.vertices))]
            bm = bmesh.new()
            bm.from_mesh(obj.data)
            bm.faces.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.faces[i] for i in remove], context="FACES")
            bm.to_mesh(obj.data)
            bm.free()
            obj.data.update()
        for obj in list(meshes):
            if not obj.data.polygons:
                meshes.remove(obj)
                bpy.data.objects.remove(obj, do_unlink=True)
        if not meshes:
            fail("State hides all geometry")
        bpy.context.view_layer.update()

    corners = [
        obj.matrix_world @ Vector(corner)
        for obj in meshes for corner in obj.bound_box
    ]
    low = Vector(tuple(min(point[i] for point in corners) for i in range(3)))
    high = Vector(tuple(max(point[i] for point in corners) for i in range(3)))
    center = (low + high) / 2
    dimensions = high - low
    size = max(dimensions)
    if size <= 0:
        fail("Degenerate model bounds")
    for obj in meshes:
        matrix = obj.matrix_world.copy()
        matrix.translation -= center
        obj.matrix_world = matrix
    bpy.context.view_layer.update()

    scene = bpy.context.scene
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from gpu_support import configure_cycles
    render_device = configure_cycles(scene)
    scene.cycles.samples = int(job.get("samples", 128))
    scene.cycles.use_denoising = True
    resolution = int(job.get("resolution", 1024))
    scene.render.resolution_x = scene.render.resolution_y = resolution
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

    scene.world = bpy.data.worlds.new("TerjeMods Studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.25

    thin_axis = min(range(3), key=lambda axis: dimensions[axis])
    direction = Vector((0.3, 0.3, 0.3))
    direction[thin_axis] = -1.0
    orientation = job.get("thumbnail_orientation")
    if orientation:
        theta, phi = map(math.radians, (orientation["theta"], orientation["phi"]))
        direction = Vector((math.sin(phi)*math.sin(theta), -math.sin(phi)*math.cos(theta), math.cos(phi)))
    direction.normalize()
    bpy.ops.object.camera_add(location=direction * size * 4)
    camera = bpy.context.object
    camera.name = "Thumbnail Camera"
    camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
    if orientation:
        camera.rotation_euler.rotate_axis("Z", math.radians(orientation.get("roll", 0)))
    camera.data.type = "ORTHO"
    camera.data.clip_start = max(size / 1000, 0.00001)
    camera.data.clip_end = size * 20
    scene.camera = camera

    render_corners = [
        obj.matrix_world @ Vector(corner)
        for obj in meshes for corner in obj.bound_box
    ]
    rotation = camera.rotation_euler.to_matrix()
    right = rotation @ Vector((1, 0, 0))
    up = rotation @ Vector((0, 1, 0))
    projected_x = [point.dot(right) for point in render_corners]
    projected_y = [point.dot(up) for point in render_corners]
    width = max(projected_x) - min(projected_x)
    height = max(projected_y) - min(projected_y)
    padding = 1.16
    camera.data.ortho_scale = max(width, height) * padding

    light_specs = [
        ("Key", (2, -2, 3), 340, 0.95),
        ("Fill", (-3, 1, 2), 105, 1.8),
        ("Rim", (1, 3, -1), 250, 0.75),
    ]
    for name, position, power, diameter in light_specs:
        bpy.ops.object.light_add(
            type="AREA",
            location=(rotation @ Vector(position)) * size,
        )
        light = bpy.context.object
        light.name = name
        light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
        light.data.energy = power * size * size
        light.data.shape = "DISK"
        light.data.size = diameter * size

    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    glb_path = output / "model.glb"
    export_result = bpy.ops.export_scene.gltf(
        filepath=str(glb_path),
        export_format="GLB",
        use_selection=True,
    )
    if "FINISHED" not in export_result or not glb_path.is_file():
        fail(f"GLB export failed: {export_result}")

    scene.render.filepath = str(output / "thumbnail.png")
    render_start = time.perf_counter()
    render_result = bpy.ops.render.render(write_still=True)
    if "FINISHED" not in render_result or not (output / "thumbnail.png").is_file():
        fail(f"Thumbnail render failed: {render_result}")
    render_seconds = round(time.perf_counter() - render_start, 3)

    view = list(direction)
    report = {
        "status": "needs-review" if warnings or missing else "rendered",
        "item_id": job["id"],
        "aliases": [x.get("id") for x in job.get("aliases", [])],
        "display_name": job.get("display_name"),
        "category": job.get("category"),
        "model_path": job["model_path"],
        "hidden_selection_overrides": overrides,
        "omitted_wearable_selections": job.get("omitted_wearable_selections", []),
        "texture_diagnostics": job.get("texture_diagnostics", []),
        "geometry_selections": components,
        "geometry_partitions": partitions,
        "hidden_components": sorted(hidden),
        "camera_view_blender_z_up": view,
        "thumbnail_orientation": orientation,
        "viewer_camera_orbit": camera_orbit(view),
        "quality": {
            "resolution": f"{resolution}x{resolution}",
            "cycles_samples": int(job.get("samples", 128)),
            "render_device": render_device,
            "render_seconds": render_seconds,
            "denoising": True,
            "camera": "Manual review orientation" if orientation else "Codeine-tested thinnest-axis 3/4 view",
            "frame_padding": padding,
            "transparent_background": True,
        },
        "warnings": sorted(set(warnings)),
        "missing_assets": sorted(set(missing)),
    }
    if job.get("private_vanilla_dependencies") or job["model_path"].lower().startswith("dz/"):
        report["publication"] = "private; contains vanilla dependencies; not cleared for redistribution"
        report["private_vanilla_dependencies"] = sorted(job.get("private_vanilla_dependencies", []))
    if job.get("vanilla_root"):
        report["publication"] = "private; not cleared for redistribution"
        report["source"] = "local vanilla DayZ installation"
        report["dependencies"] = job["dependencies"]
        report["limitations"] = "First imported LOD; approximate materials; no proxy recursion or config overrides."
    (output / "render-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print("RENDER COMPLETE:", job["id"], report["status"], output)


if __name__ == "__main__":
    main()
