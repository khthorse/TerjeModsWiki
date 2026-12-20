"""Stage hash-approved public batch previews into the local wiki; never push."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from stage_codeine import validate_glb, camera_orbit_from_blender_view

ROOT = Path(__file__).resolve().parents[2]

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def source_authorization(job, report, policy):
    def normalize(path):
        return str(path).replace("\\", "/").lstrip("/").casefold()
    paths = [job["model_path"], *report.get("private_vanilla_dependencies", [])]
    paths.extend(p for p in job.get("textures", []) if p and normalize(p).startswith(("dz/", "terjemedicine/", "terjeskills/")))
    paths.extend(t["requested"] for t in report.get("texture_diagnostics", []) if t.get("requested") and normalize(t["requested"]).startswith(("dz/", "terjemedicine/", "terjeskills/")))
    sources = {}
    for path in paths:
        normalized = normalize(path)
        rule = next((r for r in policy["sources"] if normalized.startswith(r["prefix"].casefold())), None)
        if not rule or rule.get("allow_preview") is not True:
            raise ValueError("Source not authorized by project policy: " + str(path))
        sources[rule["prefix"]] = rule["holder"]
    return {"project":policy["project"],"purpose":policy["purpose"],"authorization_basis":policy["authorization_basis"],"sources":sources}

def stage(batch, wiki=ROOT):
    batch, wiki = Path(batch).resolve(), Path(wiki).resolve()
    lock = read(wiki / "research/source-lock.json")
    policy = read(wiki / "tools/asset-pipeline/release-policy.json")
    manifest = read(batch / "manifest.json")
    decisions_path = batch / "thumbnail-review.json"
    decisions = read(decisions_path) if decisions_path.is_file() else {}
    catalog_path = wiki / "data/item-catalog.raw.json"
    catalog = read(catalog_path)
    if manifest["revision"] != lock["commit"] or catalog["source"]["commit"] != lock["commit"]:
        raise ValueError("Source revision mismatch")
    entries = {e["id"]: e for e in catalog["entries"]}
    pending = {}
    staged, skipped = [], []
    appearances = {}
    touched = set()
    for job in manifest["results"]:
        ident = job["id"]
        d = decisions.get(ident, {})
        if d.get("reference_only"):
            skipped.append({"id":ident,"reason":"Reference only"})
            for a in job.get("aliases", []):
                if a["id"] in entries:
                    touched.add(a["id"])
            continue
        if d.get("decision") != "approved" or d.get("model_decision") != "approved":
            missing_approvals = []
            if d.get("decision") != "approved": missing_approvals.append("PNG")
            if d.get("model_decision") != "approved": missing_approvals.append("3D")
            skipped.append({"id":ident,"reason":"Approval required: " + " and ".join(missing_approvals)})
            continue
        folder = (batch / job["output_rel"]).resolve()
        if not folder.is_relative_to(batch):
            raise ValueError("Invalid batch path")
        try:
            report = read(folder / "render-report.json")
            payload = read(folder / "job.json")
            if report.get("status") != "rendered" or report.get("warnings") or report.get("missing_assets"):
                raise ValueError("Render is not clean")
            if payload.get("revision") != lock["commit"] or report.get("item_id") != ident:
                raise ValueError("Render provenance mismatch")
            authorization = source_authorization(job, report, policy)
            # Older reports did not track mixed-source provenance. Require the
            # current geometry inventory as a minimum renderer generation marker.
            if "geometry_selections" not in report:
                raise ValueError("Older report; rerender with current renderer before staging")
            aliases = [a["id"] for a in job.get("aliases", [])]
            if not aliases or not all(a in entries for a in aliases):
                raise ValueError("No matching catalog entries")
            if not re.fullmatch(r"[A-Za-z0-9_-]+", ident):
                raise ValueError("Invalid item ID")
            png = (folder / "thumbnail.png").read_bytes()
            glb = (folder / "model.glb").read_bytes()
            if digest(png) != d.get("fingerprint") or digest(glb) != d.get("model_fingerprint"):
                raise ValueError("Approval hashes are stale")
            if not png.startswith(bytes.fromhex("89504e470d0a1a0a")):
                raise ValueError("Invalid PNG")
            validate_glb(glb)
            orbit = report.get("viewer_camera_orbit") or camera_orbit_from_blender_view(report["camera_view_blender_z_up"])
            dest = "assets/items/" + ident
            thumb, model = dest + "/thumbnail.png", dest + "/model.glb"
            pending[thumb], pending[model] = png, glb
            pending[dest + "/provenance.json"] = (json.dumps({"revision":lock["commit"],"report":report,"release_authorization":authorization,"sha256":{thumb:digest(png),model:digest(glb)},"review":"independent PNG and GLB approvals"},indent=2)+"\n").encode()
            for alias in aliases:
                touched.add(alias)
                pres = {}
                pres["thumbnail"] = {"status":"verified","path":thumb,"kind":"source_model_render","source_revision":lock["commit"]}
                pres["model"] = {"status":"verified","path":model,"kind":"source_model_glb","source_revision":lock["commit"],"camera_orbit":orbit}
                appearances.setdefault(alias, []).append({"id":ident,"label":job.get("state_label") or job.get("appearance_label") or entries[alias].get("presentation",{}).get("label") or job["display_name"],"primary":bool(d.get("primary")),**pres})
            staged.append(ident)
        except (ValueError, KeyError, OSError) as exc:
            skipped.append({"id":ident,"reason":str(exc)})
    for alias in touched:
        pres = entries[alias].setdefault("presentation", {})
        options = appearances.get(alias, [])
        options.sort(key=lambda x: (not x["primary"], x["id"]))
        if options:
            pres["appearances"] = options
            pres["thumbnail"] = options[0]["thumbnail"]
            pres["model"] = options[0]["model"]
            pres["primary_appearance"] = options[0]["id"]
        else:
            for key in ("appearances","thumbnail","model","primary_appearance"):
                pres.pop(key, None)
    for rel, data in pending.items():
        target = (wiki / rel).resolve()
        if not target.is_relative_to((wiki / "assets").resolve()):
            raise ValueError("Invalid destination")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    if touched:
        tmp = catalog_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        tmp.replace(catalog_path)
    return {"staged":staged,"skipped":skipped}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--approve",action="store_true",required=True)
    p.add_argument("--root",type=Path)
    args = p.parse_args()
    rev = read(ROOT / "research/source-lock.json")["commit"]
    print(json.dumps(stage(args.root or Path(__file__).parent / "work/output/models" / rev),indent=2))
