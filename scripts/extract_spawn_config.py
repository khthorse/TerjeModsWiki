"""Select reviewed L01 numeric facts from a private shared-resolver snapshot.

Run: py -3.12 -m scripts.extract_spawn_config PRIVATE.json --output data/spawn-config.json
Full snapshots and input fingerprints must remain outside the repository.
"""
import argparse
import json
from pathlib import Path

NAMES = ('Roadflare', 'SewingKit', 'Matchbox', 'PetrolLighter', 'HandDrillKit',
         'HandDrillKitBirch', 'HandDrillKitPalm', 'TerjeSurgicalTool_ColorBase',
         'TerjeSurgicalTool_White', 'TerjeSurgicalTool_Ceramic')
FIELDS = {'': ('varQuantityInit', 'varQuantityMin', 'varQuantityMax',
               'varQuantityDestroyOnMin', 'terjeOverrideSurgeryConsumeQuantity'),
          '/EnergyManager': ('energyAtSpawn', 'energyStorageMax', 'energyUsagePerSecond'),
          '/DamageSystem/GlobalHealth/Health': ('hitpoints',)}


def select(snapshot):
    entries = []
    for name in NAMES:
        path = 'CfgVehicles/' + name
        cls = snapshot['classes'][path]
        if not cls['complete']:
            raise ValueError(f'Incomplete ancestry: {name}')
        fields = {}
        for suffix, keys in FIELDS.items():
            props = snapshot['classes'].get(path + suffix, {}).get('properties', {})
            for key in keys:
                field = suffix.lstrip('/') + ('/' if suffix else '') + key
                prop = props.get(key)
                if prop and prop['status'] not in ('explicit', 'overridden'):
                    raise ValueError(f'Unresolved property: {name}/{field}')
                fields[field] = prop if prop else {'status': 'absent', 'value': None}
        entries.append({'id': name, 'chain': cls['chain'], 'status': 'raw_config',
                        'properties': fields})
    values = {e['id']: {k: v['value'] for k, v in e['properties'].items()} for e in entries}
    flare = values['Roadflare']
    energy = flare['EnergyManager/energyStorageMax']
    if energy is None:
        energy = flare['EnergyManager/energyAtSpawn']
    def attempts(name, debit):
        v = values[name]
        import math
        return math.ceil((v['varQuantityMax'] - v['varQuantityMin']) / debit)
    return {'scope': 'Reviewed local extraction; build and server parity unknown. Absent fields are not zero.',
            'terje_commit': 'e924a028ac68bd433786c4394ee5ec4759998984',
            'vanilla_script_commit': '806f1085c4f350b96ea2adfb314d16738f634659',
            'review': 'research/config-resolution.md#l01-first-configuration-phase-issue-45',
            'entries': entries,
            'derived': {'status': 'conditional_calculation',
                        'Roadflare': {'capacity_from_script_fallback': energy,
                                      'theoretical_burn_seconds': energy / flare['EnergyManager/energyUsagePerSecond']},
                        'SewingKit': {'attempts_from_configured_maximum': attempts('SewingKit', values['SewingKit']['terjeOverrideSurgeryConsumeQuantity'])},
                        'Matchbox': {'attempts_from_configured_maximum': attempts('Matchbox', 1)},
                        'PetrolLighter': {'attempts_from_configured_maximum': attempts('PetrolLighter', 0.5)},
                        'HandDrillKit': {'attempts_from_full_health_with_TerjeSkills': values['HandDrillKit']['DamageSystem/GlobalHealth/Health/hitpoints'] / 20}}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('snapshot', type=Path)
    cli.add_argument('--output', type=Path, required=True)
    args = cli.parse_args()
    result = select(json.loads(args.snapshot.read_text(encoding='utf-8')))
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
