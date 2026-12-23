"""Project numeric evidence only from the private L01 shared resolver JSON."""
import json
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def project(classes, names):
    result = {}
    for name in sorted(names):
        row = {}
        for suffix, keys in [('', ['itemInfo', 'terjeSkinningExpModifier', 'terjeSkinningKnifeDamageModifier',
                                    'terjeOnButchFishingExp', 'repairableWithKits', 'repairCosts', 'itemsCargoSize', 'repairKitType', 'weight', 'heatIsolation', 'absorbency']),
                             ('/Cargo', ['itemsCargoSize']),
                             ('/DamageSystem/GlobalHealth/Health', ['hitpoints'])]:
            cls = classes.get('CfgVehicles/' + name + suffix, {})
            if not cls:
                continue
            for key in keys:
                prop = cls['properties'].get(key, {})
                if not cls.get('complete') and prop.get('declaring','').replace('cfgVehicles/', 'CfgVehicles/') != 'CfgVehicles/' + name + suffix:
                    continue
                value = prop.get('value')
                if key == 'itemInfo' and prop.get('status') in ('explicit', 'overridden') and isinstance(value, list):
                    row['knifeTag'] = 'Knife' in value
                    continue
                if prop.get('status') in ('explicit', 'overridden') and all(
                        type(v) in (float, int) for v in (value if isinstance(value, list) else [value])):
                    row[key] = value
        result[name] = row
    return result


if __name__ == '__main__':
    inventory = json.loads((ROOT / 'data/crafting.json').read_text())
    names = set(inventory['recipes']['CraftWoodenHook']['tools'])
    names.update('Shovel FieldShovel FarmingHoe FishingRod ImprovisedFishingRod BoneHook WoodenHook Hook CourierBag ImprovisedBag Carp Mackerel Catfish SteelheadTrout WalleyePollock Whetstone FurCourierBag FurImprovisedBag LongWoodenStick HandsCover_Improvised P1907_Bayonet'.split())
    # Stream only selected class records from the pretty-printed resolver export.
    paths = {'    "CfgVehicles/' + name + suffix + '": {' for name in names
             for suffix in ('', '/Cargo', '/DamageSystem/GlobalHealth/Health')}
    targets = ['BushHard_b_BetulaPendula_1f', 'BushHard_b_Gardenia_1s', 'TreeSoft_t_quercusRobur_2fb']
    paths.update('    "CfgNonAIVehicles/' + name + '": {' for name in targets)
    classes = {}
    with open(sys.argv[1], encoding='utf8') as stream:
        for line in stream:
            if line.rstrip().replace('cfgVehicles/', 'CfgVehicles/') in paths:
                key = line.split('"')[1]
                lines = ['{']
                for part in stream:
                    if part.startswith('    }'):
                        break
                    lines.append(part)
                classes[key.replace('cfgVehicles/', 'CfgVehicles/')] = json.loads(''.join(lines) + '}')
    plants = {}
    for target in targets:
        cls = classes['CfgNonAIVehicles/' + target]
        if not cls['complete']:
            raise ValueError(target)
        plants[target] = {k: v['value'] for k, v in cls['properties'].items()
                          if k in ('primaryOutput', 'primaryDropsAmount', 'secondaryOutput',
                                   'secondaryDropsAmount', 'toolDamage', 'cycleTimeOverride', 'barkType', 'isCuttable')
                          and v['status'] in ('explicit', 'overridden')}
    dayz = Path(sys.argv[2])
    import subprocess
    def git(*args):
        return subprocess.check_output(['git', '-C', dayz, *args], text=True).strip()
    if git('rev-parse', 'HEAD') != inventory['revisions']['dayz'] or git('status', '--porcelain'):
        raise ValueError('Expected clean pinned scripts')
    actions = {}
    for path in (dayz / 'scripts/4_world/entities/itembase').rglob('*.c'):
        if path.stem.lower() in {n.lower() for n in names}:
            for action in re.findall(r'^\s*AddAction\(Action(DigWorms|MineBush|MineTreeBark|MineTree)\);', path.read_text(encoding='utf8'), re.M):
                actions.setdefault(action, []).append(next(n for n in names if n.lower() == path.stem.lower()))
    actions = {k: sorted(set(v)) for k, v in sorted(actions.items())}
    items = project(classes, names)
    if not items['StoneKnife'].get('hitpoints'):
        raise ValueError('Check resolver output format and ancestry')
    (ROOT / 'data/survival-tools.json').write_text(json.dumps(
        dict(revisions=inventory['revisions'], items=items, plants=plants, actions=actions), indent=2) + '\n')
