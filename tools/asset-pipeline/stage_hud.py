"""Stage reviewed HUD atlas sprites. Run on the host."""
import argparse,json,re,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--approve",action="store_true",required=True)
    p.parse_args()
    path=ROOT/"data/medical-icons.raw.json"
    doc=json.loads(path.read_text())
    rev=json.loads((ROOT/"research/source-lock.json").read_text())["commit"]
    if doc["source"]["commit"]!=rev:raise ValueError("Revision mismatch")
    source=Path(__file__).resolve().parent/"work/output/hud"/rev/"sprites"
    copies=[]
    for i in doc["entries"]:
        name=re.search(r"image:(\w+)$",i["asset"]).group(1)
        data=(source/(name+".png")).read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n") or data[12:16]!=b"IHDR":raise ValueError(name)
        w,h=struct.unpack_from(">II",data,16)
        if w<70 or h<70:raise ValueError("Sprite unexpectedly small: "+name)
        rel="assets/icons/hud/"+name+".png"
        if i.get("visual") and i["visual"].get("kind")=="upstream_documentation_icon":i["documentation_visual"]=i["visual"]
        i["visual"]={"kind":"upstream_hud_atlas_sprite","path":rel,"source_path":"TerjeMedicine/Textures/icon_medicine.edds","imageset":"TerjeMedicine/Textures/icon_medicine.imageset","sprite":name,"width":w,"height":h,"source_revision":rev}
        copies.append((ROOT/rel,data))
    for target,data in copies:
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
    path.write_text(json.dumps(doc,indent=2,ensure_ascii=False)+"\n")
    print("Staged",len(copies),"reviewed sprites; validate and commit.")
if __name__=="__main__":main()
