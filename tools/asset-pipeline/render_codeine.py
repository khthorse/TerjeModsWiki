"""First Codeine render: explicit hidden-selection override, base-color materials.

RVMAT normal/specular maps and glass are not yet matched to the game.
Outputs are candidates for visual review, never automatically published.
"""
import json
from pathlib import Path
import bpy
from mathutils import Vector


def decode(path):
    path = Path(path)
    previous = set(bpy.data.images)
    result = bpy.ops.dzob.import_paa(filepath=str(path))
    images = [i for i in bpy.data.images if i not in previous and i.size[0] > 0 and i.size[1] > 0]
    if "FINISHED" not in result or len(images) != 1:
        raise RuntimeError(f"Texture import failed: {path}")
    return images[0]


def material(name, image=None, color=(1,1,1,1)):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color[:3], 1)
    shader.inputs["Roughness"].default_value = 0.5
    shader.inputs["Alpha"].default_value = color[3]
    mat.diffuse_color = color
    if image:
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        mat.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    if color[3] < 1:
        mat.surface_render_method = "DITHERED"
    return mat


def render(meshes, image, texture_path, output):
    output = Path(output)
    base_images = {texture_path.name.lower():image}
    mapped = 0
    report = []
    codeine = material("Codeine tablets", image)
    for obj in meshes:
        mesh = obj.data
        if len(mesh.uv_layers) == 0:
            raise RuntimeError("Model has no UV mapping")
        mesh.uv_layers.active_index = 0
        mesh.uv_layers[0].active_render = True
        group = next((g for g in obj.vertex_groups if g.name.lower()=="tablets"), None)
        if group is None:
            raise RuntimeError("No tablets hidden selection")
        members = {v.index for v in mesh.vertices if any(g.group==group.index and g.weight>0 for g in v.groups)}
        original_slots = list(mesh.materials)
        overrides = []
        for face in mesh.polygons:
            if all(v in members for v in face.vertices):
                overrides.append(face.index)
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
            print("MATERIAL SOURCE", index, props.texture_type, props.texture_path, props.material_path)
            if props.texture_type == "TEX":
                name = props.texture_path.replace("\\","/").split("/")[-1].lower()
                if not name:
                    raise RuntimeError("Missing texture name")
                if name not in base_images:
                    base_images[name] = decode(texture_path.parent / name)
                replacement = material(name, base_images[name])
            elif props.texture_type == "COLOR":
                replacement = material(old.name, color=tuple(props.color_value))
            else:
                raise RuntimeError(f"Unsupported procedural material: {old.name}")
            mesh.materials[index] = replacement
        mesh.materials.append(codeine)
        slot = len(mesh.materials)-1
        for idx in overrides:
            mesh.polygons[idx].material_index = slot
        mapped += len(overrides)
        report.append({"mesh":obj.name,"faces":len(mesh.polygons),"overridden_faces":len(overrides)})
    if not mapped:
        raise RuntimeError("No texture override applied")
    print("CODEINE OVERRIDDEN FACES:", mapped)
    # Center geometry and preserve scale for GLB; all ten tablet bones remain visible.
    corners = [obj.matrix_world @ Vector(c) for obj in meshes for c in obj.bound_box]
    low = Vector(tuple(min(v[i] for v in corners) for i in range(3)))
    high = Vector(tuple(max(v[i] for v in corners) for i in range(3)))
    center = (low+high)/2
    dims = high-low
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
    result = bpy.ops.export_scene.gltf(filepath=str(output / "codeine.glb"), export_format="GLB", use_selection=True)
    if "FINISHED" not in result:
        raise RuntimeError(f"GLB export failed: {result}")

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = 512
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    scene.world.node_tree.nodes.get("Background").inputs["Strength"].default_value = 0.5
    thin = min(range(3),key=lambda i:dims[i])
    direction = Vector((0.3,0.3,0.3))
    # The first candidate showed the positive thin-axis face. Prefer the opposite face.
    direction[thin] = -1.0
    direction.normalize()
    bpy.ops.object.camera_add(location=direction*size*4)
    camera = bpy.context.object
    camera.rotation_euler = (-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = size*1.5
    camera.data.clip_start = max(size/1000, 0.00001)
    scene.camera = camera
    # Keep lighting on the viewed face regardless of the model axis.
    lights = []
    for name, position, power in [("Key",(2,-2,3),180),("Fill",(-3,1,2),90),("Rim",(1,3,-1),100)]:
        bpy.ops.object.light_add(type="AREA", location=(camera.rotation_euler.to_matrix() @ Vector(position))*size)
        light = bpy.context.object
        light.name = name
        light.rotation_euler = (-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy = power*size*size
        light.data.shape = "DISK"
        light.data.size = size*2
        lights.append((light, Vector(position)))

    def render_view(view_direction, filename):
        camera.location = view_direction.normalized()*size*4
        camera.rotation_euler = (-camera.location).to_track_quat("-Z","Y").to_euler()
        rotation = camera.rotation_euler.to_matrix()
        for light, position in lights:
            light.location = (rotation @ position)*size
            light.rotation_euler = (-light.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath = str(output / filename)
        bpy.ops.render.render(write_still=True)

    # Save both faces so the user can choose the preferred inventory angle.
    other = direction.copy()
    other[thin] *= -1
    render_view(other, "codeine-other-side.png")
    render_view(direction, "codeine.png")
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "render-candidate.blend"))
    (output / "render-report.json").write_text(json.dumps({"status":"candidate","class":"TerjePillsPainkillerTablets","meshes":report,"views":{"codeine.png":list(direction),"codeine-other-side.png":list(other)},"limitations":["Base-color materials only","RVMAT and glass approximations","Hidden selection face mapping needs visual review"]},indent=2)+"\n")
    print("RENDER CANDIDATE OK:", output)
