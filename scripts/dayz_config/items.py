"""Read-only item projection. Never merge research data into publication inputs."""
from copy import deepcopy

FIELDS = """scope displayName descriptionShort weight itemSize varQuantityInit
varQuantityMin varQuantityMax varQuantityDestroyOnMin varQuantityFloat
stackedUnit quantityBar quantityShow quantityShowUnit quantityConsumption
liquidContainerType varLiquidTypeInit attachments inventorySlot itemsCargoSize
model hiddenSelections hiddenSelectionsTextures hiddenSelectionsMaterials""".split()


def item(snapshot, identifier, catalogue=None, runtime=None):
    path = 'CfgVehicles/' + identifier
    record = snapshot['classes'][path]
    props = record['properties']
    nested = {name[len(path)+1:]: child for name, child in snapshot['classes'].items()
              if name.startswith(path + '/')}
    result = dict(id=identifier, **record, nested=nested,
                  unavailable=[k for k in FIELDS if k not in props or props[k]['value'] is None],
                  runtime=runtime or {})
    if catalogue is not None:
        result['catalogue'] = next((e for e in catalogue['entries'] if e['id'] == identifier), None)
    return deepcopy(result)


def semantic(record):
    # Exclude physical locations while retaining direct edits and their origins.
    return {key: dict(value=p['value'], status=p['status'], inherited=p['inherited'],
                      declarations=[[e['path'], e['unit'], e['op'], e['value']]
                                    for e in p['history']])
            for key, p in record['properties'].items()}


def compare(old, new):
    a, b = old['classes'], new['classes']
    changes = {}
    for path in sorted(a.keys() & b.keys()):
        left, right = semantic(a[path]), semantic(b[path])
        change = {k: [a[path][k], b[path][k]] for k in ('chain', 'complete')
                  if a[path][k] != b[path][k]}
        for key in sorted(left.keys() | right.keys()):
            before, after = left.get(key), right.get(key)
            if before == after:
                continue
            flags = ['inherited' if (after or before)['inherited'] else 'direct']
            if key in ('displayName', 'descriptionShort') or 'STR_' in str([before, after]):
                flags.append('localization')
            if before and before['value'] is not None and (not after or after['value'] is None):
                flags.append('newlyUnavailable')
            change.setdefault('properties', {})[key] = dict(before=before, after=after, flags=flags)
        if change:
            changes[path] = change
    return dict(schema=1, added=sorted(b.keys()-a.keys()), removed=sorted(a.keys()-b.keys()),
                changed=changes, dependencies={k: [old[k], new[k]]
                for k in ('requires', 'providers', 'after') if old[k] != new[k]})
