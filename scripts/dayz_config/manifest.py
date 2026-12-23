"""Select local inputs for the shared configuration resolver."""
import hashlib
import json
import re
from pathlib import Path

from .asset_index import discover_index
from .engine import resolve


def _local(root, name):
    if not isinstance(name, str) or '\\' in name or ':' in name or any(
            part in ('', '.', '..') for part in name.split('/')):
        raise ValueError(f'Invalid source path {name!r}')
    path = root / name
    if path.resolve() != path:
        raise ValueError(f'Indirect source path {name}')
    return path


def _verified(root, label, hashes):
    if not isinstance(hashes, dict) or not hashes:
        raise ValueError(f'{label}: expected fingerprint map')
    inputs = {}
    for name, expected in hashes.items():
        path = _local(root, name)
        if not isinstance(expected, str) or not re.fullmatch('[0-9a-f]{64}', expected):
            raise ValueError(f'{label}/{name}: invalid fingerprint')
        data = path.read_bytes().replace(b'\r\n', b'\n')
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f'{label}/{name}: revision fingerprint mismatch')
        inputs[name] = data
    return inputs


def resolve_manifest(path):
    """Resolve explicit files or Asset Studio indexes relative to a local manifest."""
    path = Path(path)
    manifest = json.loads(path.read_text(encoding='utf-8-sig'))
    roots, files, verified, priorities = {}, {}, {}, {}
    for source in manifest['sources']:
        label = source['id']
        if not isinstance(label, str) or not re.fullmatch(r'[\w-][\w.-]*', label) or label in roots:
            raise ValueError(f'Invalid or duplicate source {label}')
        root = roots[label] = (path.parent / source['root']).resolve()
        priorities[label] = source.get('priority', 0)
        if type(priorities[label]) is not int:
            raise ValueError(f'{label}: expected integer priority')
        if ('index' in source) == ('files' in source):
            raise ValueError(f'{label}: specify either files or index')
        if 'index' in source:
            text, binary = discover_index(path.parent / source['index'])
            names = text + binary
        else:
            names = source['files']
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            raise ValueError(f'{label}: expected list of file names')
        if len(set(names)) != len(names):
            raise ValueError(f'{label}: expected unique files')
        if 'sha256' in source:
            verified[label] = _verified(root, label, source['sha256'])
        for name in names:
            entry = _local(root, name)
            if entry.suffix.lower() not in ('.cpp', '.bin'):
                raise ValueError(f'Invalid config {name}')
            if label in verified and entry.suffix.lower() == '.cpp' and name not in verified[label]:
                raise ValueError(f'{label}/{name}: missing fingerprint')
        files[label] = sorted(names)
    return resolve(roots, files=files, verified=verified, priorities=priorities)
