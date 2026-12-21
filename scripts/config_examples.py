"""Generate small, pinned research examples without bundling game data."""
import json
import subprocess
import sys
from pathlib import Path

from dayz_config.engine import resolve
from dayz_config.items import item

RESEARCH = Path(__file__).resolve().parents[1] / 'research'
DRINKS = ['TerjeDrink' + name for name in ('MadBull', 'Gang', 'Yaguar', 'Prayboy', '6Energy')]
EXAMPLES = DRINKS + ['TerjePillsPainkillerTablets', 'TerjePlaster', 'TerjeBookAthletic1',
                     'CharcoalTablets']
KEYS = """scope medSleepingIncrementValue medSleepingIncrementTimeSec medPainkillerLevel
medPainkillerTimeSec medPainkillerMaxTimeSec overdosedIncrement medBloodStop terjeSkillId
medAntipoisonLevel varQuantityInit varQuantityMax liquidContainerType""".split()


def examples(root):
    lock = json.loads((RESEARCH/'source-lock.json').read_text())

    def git(*args):
        return subprocess.check_output(['git', '-C', root, *args], text=True).strip()

    if git('rev-parse', 'HEAD') != lock['commit'] or git('status', '--porcelain'):
        raise ValueError('Expected clean source-lock checkout')
    snapshot = resolve({'mod': root}, exclude=['mod/WIKI'])
    rows = []
    for name in EXAMPLES:
        record = item(snapshot, name)
        rows.append(dict(id=name, chain=record['chain'], complete=record['complete'],
                         properties={k: dict(value=p['value'], source=p['history'][-1]['source'],
                                             declaring=p['declaring'], status=p['status'])
                                     for k, p in record['properties'].items() if k in KEYS}))
    return dict(schema=1, revision=lock['commit'], examples=rows)


if __name__ == '__main__':
    print(json.dumps(examples(sys.argv[1]), indent=2, sort_keys=True))
