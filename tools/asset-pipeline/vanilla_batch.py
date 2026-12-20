"""Private inventory of explicitly referenced vanilla medical models; no publication."""
import hashlib
import json
import os
import subprocess
from pathlib import Path

from render_all import discover_jobs, write_json


def inventory(revision, upstream, wiki, work, scan=False, limit=None):
    _, _, stats = discover_jobs(revision, upstream, wiki)
    groups = {}
    unsupported = []
    refs = list(stats["vanilla_references"])
    unresolved = list(stats["unresolved_model_classes"])
    # The locally tested base class has no explicit model in the mod config.
    if not any(x["id"] == "PainkillerTablets" for x in refs):
        refs.append({"id": "PainkillerTablets", "name": "Vanilla Codeine",
                     "model": "DZ/gear/medical/painkillers2.p3d",
                     "selections": [], "textures": [], "materials": [],
                     "evidence": "Locally verified vanilla Codeine probe; base game model."})
        unresolved = [x for x in unresolved if x["id"] != "PainkillerTablets"]
    for ref in refs:
        model = ref["model"].replace("\\", "/").lstrip("/")
        if not model.casefold().startswith("dz/") or not model.casefold().endswith(".p3d"):
            unsupported.append(ref)
            continue
        key = model.casefold()
        group = groups.setdefault(key, {"model": model, "items": []})
        group["items"].append(ref)
    jobs = sorted(groups.values(), key=lambda x: x["model"].casefold())
    output = work / "vanilla-dependencies" / revision
    output.mkdir(parents=True, exist_ok=True)
    plan = {"revision": revision, "model_count": len(jobs), "models": jobs,
            "unresolved_inheritance": unresolved, "other_model_references": unsupported,
            "scope": "Explicit mod configuration model references plus verified Codeine; external class inheritance and overrides not resolved.",
            "publication": "private"}
    write_json(output / "plan.json", plan)
    print("VANILLA PLAN:", json.dumps({"unique_models": len(jobs),
          "item_references": sum(len(x["items"]) for x in jobs),
          "unresolved_inheritance": len(unresolved),
          "other_model_references": len(unsupported)}), flush=True)
    for job in jobs:
        print(job["model"], "|", ", ".join(x["id"] for x in job["items"]), flush=True)
    if not scan:
        return
    selected = jobs if limit is None else jobs[:limit]
    aggregate = {}
    results = []
    for i, job in enumerate(selected, 1):
        key = hashlib.sha256(job["model"].casefold().encode()).hexdigest()[:16]
        report = output / "models" / (key + ".json")
        report.unlink(missing_ok=True)
        print(f"[{i}/{len(selected)}] DEPENDENCIES {job['model']}", flush=True)
        try:
            subprocess.run(["blender", "-b", "--factory-startup", "-t",
                            os.environ.get("RENDER_THREADS", "4"), "--python-exit-code", "1",
                            "--python", "/opt/pipeline/vanilla_probe.py", "--",
                            "--model", job["model"], "--output", str(report)], check=True)
            result = json.loads(report.read_text(encoding="utf-8"))
            for dep in result["dependencies"]:
                name = dep["path"].casefold()
                if name in aggregate and aggregate[name]["sha256"] != dep["sha256"]:
                    raise ValueError("Conflicting hashes for " + dep["path"])
                aggregate[name] = dep
            results.append({"model": job["model"], "report": str(report.relative_to(output)),
                            "status": "needs-review" if result["missing"] or result["notes"] else "scanned",
                            "missing": result["missing"], "notes": result["notes"]})
        except (OSError, subprocess.CalledProcessError, ValueError, KeyError) as exc:
            results.append({"model": job["model"], "status": "failed", "error": str(exc)})
        write_json(output / "manifest.json", {"revision": revision, "selected": len(selected),
                   "completed": len(results), "results": results,
                   "dependencies": sorted(aggregate.values(), key=lambda x: x["path"].casefold()),
                   "bytes": sum(x["bytes"] for x in aggregate.values()),
                   "publication": "private", "scope": plan["scope"] + " First imported LOD and text RVMAT paths only; excludes proxy recursion and config overrides."})
    print("VANILLA DEPENDENCIES:", json.dumps({"selected_models": len(selected),
          "scanned": sum(x["status"] == "scanned" for x in results),
          "needs_review": sum(x["status"] == "needs-review" for x in results),
          "failed": sum(x["status"] == "failed" for x in results),
          "unique_files": len(aggregate), "bytes": sum(x["bytes"] for x in aggregate.values()),
          "manifest": str(output / "manifest.json")}), flush=True)
