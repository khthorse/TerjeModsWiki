import shutil
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

with tempfile.TemporaryDirectory() as temp:
    root = Path(temp)
    with ZipFile(sys.argv[1]) as archive:
        for entry in archive.infolist():
            if not (root / entry.filename).resolve().is_relative_to(root):
                raise ValueError("Unsafe ZIP path")
        archive.extractall(root)
    manifests = [p for p in root.rglob("blender_manifest.toml")
                 if (p.parent / "__init__.py").is_file()]
    if len(manifests) != 1:
        raise ValueError("Expected one add-on manifest")
    target = Path("/opt/blender-scripts/addons/DZObjectBuilder")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(manifests[0].parent, target)
