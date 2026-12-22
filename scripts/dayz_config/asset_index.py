"""Read discovery lists from vanilla_config_index.build, never flattened class data."""
import json
from pathlib import Path


def discover_index(path):
    index = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(index, dict) or index.get('schema') != 2:
        raise ValueError('expected Asset Studio schema 2')

    def paths(key, suffix):
        names = index.get(key)
        if not isinstance(names, list):
            raise ValueError(f'expected a list for {key}')
        # The manifest loader checks root containment and uniqueness for all selectors.
        if any(not isinstance(name, str) or Path(name).suffix.lower() != suffix
               for name in names):
            raise ValueError(f'invalid extension in {key}')
        return sorted(names)

    return paths('text_configs', '.cpp'), paths('binary_configs', '.bin')
