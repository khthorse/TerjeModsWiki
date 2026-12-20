"""Select a Cycles device explicitly; usable on both CPU and NVIDIA workers."""
import json
import os
import time
import bpy


def configure_cycles(scene, requested=None):
    requested = (requested or os.environ.get("RENDER_DEVICE", "CPU")).upper()
    scene.render.engine = "CYCLES"
    if requested == "CPU":
        scene.cycles.device = "CPU"
        result = {"requested": requested, "backend": "CPU", "devices": ["CPU"]}
        print("CYCLES DEVICE:", json.dumps(result), flush=True)
        return result
    if requested not in ("AUTO", "OPTIX", "CUDA"):
        raise ValueError("RENDER_DEVICE must be CPU, AUTO, OPTIX or CUDA")
    prefs = bpy.context.preferences.addons["cycles"].preferences
    failures = []
    for backend in (("OPTIX", "CUDA") if requested == "AUTO" else (requested,)):
        try:
            prefs.compute_device_type = backend
            prefs.refresh_devices()
            selected = [d for d in prefs.devices if d.type == backend]
            if not selected:
                raise RuntimeError("no compatible GPU detected")
            for device in prefs.devices:
                device.use = device.type == backend
            scene.cycles.device = "GPU"
            result = {"requested": requested, "backend": backend,
                      "devices": [d.name for d in selected]}
            print("CYCLES DEVICE:", json.dumps(result), flush=True)
            return result
        except Exception as exc:
            failures.append(f"{backend}: {exc}")
    raise RuntimeError("No requested GPU available; refusing silent CPU fallback: " + "; ".join(failures))


def doctor():
    # The factory cube, camera and light form an actual tiny render test.
    scene = bpy.context.scene
    device = configure_cycles(scene)
    if device["backend"] == "CPU":
        raise RuntimeError("gpu-doctor requires the GPU compose override")
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 128
    scene.render.resolution_percentage = 100
    start = time.perf_counter()
    result = bpy.ops.render.render()
    if "FINISHED" not in result:
        raise RuntimeError(f"GPU render failed: {result}")
    print("GPU DOCTOR OK:", json.dumps({**device, "render_seconds": round(time.perf_counter()-start, 3)}), flush=True)


if __name__ == "__main__":
    doctor()
