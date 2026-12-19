"""Stage a visually reviewed Codeine render in the wiki checkout.

Run on the host, not inside the read-only asset container.
Does not commit or push. Use --approve only after checking the PNG and GLB.
"""
import argparse
import base64
import hashlib
import io
import json
import math
import struct
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CLASS = "TerjePillsPainkillerTablets"
VERSION = "4.1.0"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def camera_orbit_from_blender_view(view):
    """Convert a Blender Z-up camera position to model-viewer/glTF Y-up orbit."""
    require(isinstance(view, (list, tuple)) and len(view) == 3,
            "Selected render view must contain a 3D camera direction")
    blender_x, blender_y, blender_z = (float(value) for value in view)
    # Blender Z-up -> glTF Y-up: (x, y, z) becomes (x, z, -y).
    gltf_x, gltf_y, gltf_z = blender_x, blender_z, -blender_y
    radius = math.sqrt(gltf_x * gltf_x + gltf_y * gltf_y + gltf_z * gltf_z)
    require(radius > 0 and math.isfinite(radius), "Invalid render camera direction")
    theta = math.degrees(math.atan2(gltf_x, gltf_z))
    phi = math.degrees(math.acos(max(-1.0, min(1.0, gltf_y / radius))))
    return f"{theta:.1f}deg {phi:.1f}deg 100%"


def download(url):
    with urllib.request.urlopen(url, timeout=90) as response:
        data = response.read(64 * 1024 * 1024 + 1)
    require(len(data) <= 64 * 1024 * 1024, "Download exceeds size limit")
    return data


def vendor():
    # Pin npm package version; verify package bytes against npm's SHA-512 integrity.
    meta = json.loads(download("https://registry.npmjs.org/@google%2fmodel-viewer/" + VERSION))
    require(meta["name"] == "@google/model-viewer" and meta["version"] == VERSION, "Unexpected viewer package")
    dist = meta["dist"]
    require(dist["tarball"].startswith("https://registry.npmjs.org/"), "Unexpected package host")
    data = download(dist["tarball"])
    integrity = "sha512-" + base64.b64encode(hashlib.sha512(data).digest()).decode()
    require(integrity in dist["integrity"].split(), "Viewer integrity mismatch")
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
        js = tar.extractfile("package/dist/model-viewer.min.js").read()
        license_text = tar.extractfile("package/LICENSE").read()
    require(b"Apache License" in license_text and len(js) > 100000, "Invalid viewer bundle")
    return {
        "assets/vendor/model-viewer.min.js": js,
        "assets/vendor/model-viewer.LICENSE.txt": license_text,
    }


def validate_glb(data):
    require(len(data) >= 20, "Truncated GLB")
    magic, version, total, length, kind = struct.unpack_from("<4sIIII", data)
    require(magic == b"glTF" and version == 2 and total == len(data) and kind == 0x4E4F534A and 20 + length <= total, "Invalid GLB header")
    doc = json.loads(data[20:20+length])
    require(doc.get("meshes") and doc.get("images") and doc.get("textures"), "Model has no mesh or textures")
    require(all("uri" not in x for x in doc.get("buffers", [])), "External model buffer")
    require(all("bufferView" in x and "uri" not in x for x in doc["images"]), "Texture not embedded")
    require(not doc.get("extensionsRequired"), "GLB requires extensions; review decoder dependencies")
    return doc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--approve", action="store_true", required=True,
                        help="Confirm the selected image and GLB have been visually reviewed")
    parser.add_argument("--image", choices=["codeine-hq.png", "codeine-other-side-hq.png"], default="codeine-hq.png")
    args = parser.parse_args()
    lock = read_json(ROOT / "research/source-lock.json")
    rev = lock["commit"]
    output = Path(__file__).resolve().parent / "work" / "output" / "codeine" / rev
    inputs, report = read_json(output / "inputs.json"), read_json(output / "render-report.json")
    require(inputs["revision"] == rev and inputs["class"] == CLASS and report["class"] == CLASS, "Wrong render revision or class")
    require(args.image in report.get("views", {}), "Render both sides using the latest renderer first")
    camera_orbit = camera_orbit_from_blender_view(report["views"][args.image])
    png, glb = (output / args.image).read_bytes(), (output / "codeine.glb").read_bytes()
    require(png.startswith(b"\x89PNG\r\n\x1a\n") and png[12:16] == b"IHDR" and struct.unpack_from(">II", png, 16) == (1024, 1024), "Invalid 1024px thumbnail")
    validate_glb(glb)
    catalog_path = ROOT / "data/item-catalog.raw.json"
    catalog = read_json(catalog_path)
    require(catalog["source"]["commit"] == rev, "Catalog revision mismatch")
    item = next(x for x in catalog["entries"] if x["id"] == CLASS)
    dest = "assets/items/" + CLASS
    image_path, model_path = dest + "/thumbnail.png", dest + "/model.glb"
    pending = vendor()
    pending.update({image_path: png, model_path: glb})
    provenance = {
        "upstream": lock["repository"], "revision": rev, "class": CLASS,
        "generator": "Blender 4.5.12 / DayZ Object Builder 5.1.2",
        "inputs": inputs["inputs"], "render_report": report,
        "selected_image": args.image, "viewer_camera_orbit": camera_orbit,
        "review": "visual approval by wiki maintainer",
        "sha256": {p: hashlib.sha256(b).hexdigest() for p,b in pending.items()},
        "viewer": {"package":"@google/model-viewer","version":VERSION,"license":"Apache-2.0"},
        "limitations": "Derived preview, not a pixel-exact in-game screenshot. Uses source base-colour, normal and specular/gloss maps; DayZ Super shader, environment reflections and blister refraction remain approximations."
    }
    pending[dest + "/provenance.json"] = (json.dumps(provenance, indent=2) + "\n").encode()
    pres = item.setdefault("presentation", {})
    pres["thumbnail"] = {"status":"verified","path":image_path,"kind":"source_model_render","source_revision":rev}
    pres["model"] = {"status":"verified","path":model_path,"kind":"source_model_glb","source_revision":rev,"camera_orbit":camera_orbit}
    for rel, data in pending.items():
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    catalog_path.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Prepared reviewed Codeine assets. Run scripts/build_site.py, inspect git diff, then commit and push.")
    for rel in pending:
        print(rel)


if __name__ == "__main__":
    main()
