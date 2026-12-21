"""Run from repository root with python -m scripts.dayz_config."""
import argparse
import json
import sys
from pathlib import Path

from .engine import resolve
from .items import compare, item


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument('--root', action='append', metavar='LABEL=DIR')
    modes.add_argument('--diff', nargs=2, metavar=('OLD', 'NEW'))
    cli.add_argument('--after', nargs=2, action='append', default=[], metavar=('LATER', 'EARLIER'))
    cli.add_argument('--exclude', action='append', default=[])
    cli.add_argument('--items', nargs='+')
    cli.add_argument('--catalogue')
    cli.add_argument('--output', required=True, type=Path)
    args = cli.parse_args()
    if args.diff:
        result = compare(*map(read, args.diff))
    else:
        roots = dict(s.split('=', 1) for s in args.root)
        if len(roots) != len(args.root):
            cli.error('Use unique labels')
        result = resolve(roots, args.after, args.exclude)
        print(f"{len(result['classes'])} classes, {len(result['diagnostics'])} diagnostics",
              file=sys.stderr)
        if args.items:
            catalogue = read(args.catalogue) if args.catalogue else None
            result['items'] = [item(result, name, catalogue) for name in args.items]
            del result['classes'], result['forwards']
    args.output.write_text(json.dumps(result, sort_keys=True, ensure_ascii=False,
                                      indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
