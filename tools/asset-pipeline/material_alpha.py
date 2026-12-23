"""Material evidence shared by Blender, legacy batch inspection and tests."""
import json
import re
import struct


def paa_header(data):
    kind, = struct.unpack_from("<H", data)
    offset = 2
    flags = None
    while data[offset:offset+4] == b"GGAT":
        length, = struct.unpack_from("<I", data, offset+8)
        if data[offset+4:offset+8] == b"GALF" and length == 4:
            flags, = struct.unpack_from("<I", data, offset+12)
        offset += 12 + length
    return {"format": {0xff01: "DXT1", 0xff05: "DXT5"}.get(kind, hex(kind)),
            "flags": flags}


def rvmat_info(text):
    text = re.sub(r'/\*.*?\*/|//[^\n]*', '', text, flags=re.S)
    def field(name):
        m = re.search(rf'\b{name}\s*=\s*"([^"]+)"', text, re.I)
        return m[1] if m else None
    flags = re.search(r'\brenderFlags\s*\[\s*\]\s*=\s*\{([^}]*)\}', text, re.I)
    return {"pixel_shader": field("PixelShaderID"), "vertex_shader": field("VertexShaderID"),
            "render_flags": re.findall(r'"([^"]+)"', flags[1]) if flags else []}


def classify(texture, scalar, info):
    """Only binary coverage gets a midpoint test. Keep fractional opacity continuous."""
    flags = {f.casefold() for f in info.get("render_flags", [])}
    stats = texture.get("alpha", {})
    if scalar < 1 or stats.get("fractional"):
        return "BLEND", "fractional opacity"
    if not stats.get("zero"):
        return "OPAQUE", "no transparent texels"
    if flags & {"alphablend", "blend"} or texture.get("flags") == 1:
        return "BLEND", "blend flag"
    if (texture.get("format") == "DXT1" or texture.get("flags") == 2
            or "alphatest" in flags or (info.get("pixel_shader") or "").lower() == "superhair"):
        return "MASK", "binary coverage with cutout evidence"
    return "BLEND", "unknown binary semantics, preserve alpha"


def glb_materials(data, inspect=None):
    """Follow actual base colour references, including glTF defaults."""
    size, = struct.unpack_from("<I", data, 12)
    doc = json.loads(data[20:20+size])
    start = 28 + size
    images = {}
    rows = []
    for mat in doc.get("materials", []):
        pbr = mat.get("pbrMetallicRoughness", {})
        mode = mat.get("alphaMode", "OPAQUE")
        row = dict(name=mat.get("name"), mode=mode, doubleSided=mat.get("doubleSided", False),
                   opacity=pbr.get("baseColorFactor", [1]*4)[3])
        if mode == "MASK":
            row["cutoff"] = mat.get("alphaCutoff", 0.5)
        if "baseColorTexture" in pbr:
            tex = pbr["baseColorTexture"]
            index = doc["textures"][tex["index"]]["source"]
            img = doc["images"][index]
            row.update(image=img.get("name"), uv=tex.get("texCoord", 0))
            if inspect:
                if index not in images:
                    view = doc["bufferViews"][img["bufferView"]]
                    pos = start + view.get("byteOffset", 0)
                    images[index] = inspect(data[pos:pos+view["byteLength"]])
                row["alpha"] = images[index]
        rows.append(row)
    return rows
