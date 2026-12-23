"""Source discovery, addon partial ordering and class resolution."""
from collections import defaultdict
from graphlib import TopologicalSorter, CycleError
from pathlib import Path

from .parser import Parser, preprocess


def discover(roots, diagnostics, exclude, files=None, verified=None):
    units = {}
    for label, directory in roots.items():
        root = Path(directory)
        if not root.is_dir():
            raise ValueError(f'Missing root {label}')
        paths = sorted(root.rglob('*')) if files is None else (root / name for name in files[label])
        for path in paths:
            if files is None and path.name.lower() not in ('config.cpp', 'config.bin'):
                continue
            unit = label + '/' + path.relative_to(root).as_posix()
            if any(unit.startswith(prefix.rstrip('/') + '/') for prefix in exclude):
                continue
            if path.suffix.lower() == '.bin':
                diagnostics.append(f'{unit}: binary not parsed')
                continue
            parser = None
            try:
                parser = Parser(preprocess(root, path, verified=(verified or {}).get(label)))
                events = list(parser.parse())
            except (ValueError, ArithmeticError, OSError, RecursionError) as exc:
                diagnostics.append(f'{unit} ({parser.loc if parser else "start"}): {exc}')
                continue
            for event in events:
                event.update(unit=unit, source=label + '/' + event['source'])
            units[unit] = events
    if not units:
        diagnostics.append("no readable config.cpp units")
    return units


def dependencies(units, after, diagnostics):
    providers = defaultdict(set)
    requires = {u: [] for u in units}
    graph = {u: set() for u in units}
    for unit, events in units.items():
        for event in events:
            parts = event['path'].split('/')
            if len(parts) != 2 or parts[0] != 'CfgPatches':
                continue
            if 'parent' in event:
                providers[parts[1]].add(unit)
                if event['parent']:
                    diagnostics.append(f"{event['source']}: inherited patch metadata unsupported")
            if event.get('key') == 'requiredAddons':
                values = event['value']
                if event['op'] != '=' or not isinstance(values, list) or not all(
                        isinstance(v, str) for v in values):
                    diagnostics.append(f"{event['source']}: unsupported requiredAddons")
                else:
                    requires[unit].extend(values)
    for unit, addons in requires.items():
        for addon in addons:
            matches = providers[addon]
            if len(matches) != 1:
                diagnostics.append(f'{unit}: {len(matches)} providers for {addon}')
            else:
                graph[unit].update(matches - {unit})
    for later, earlier in after:
        if earlier not in graph or later not in graph:
            raise ValueError(f'Unknown precedence pair {later}, {earlier}')
        graph[later].add(earlier)
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        diagnostics.append(f'addon cycle {exc.args[1]}: ignoring cross-unit precedence')
        order = sorted(units)
        graph = {u: set() for u in units}
    prior = {}
    for unit in order:
        prior[unit] = graph[unit].union(*(prior[x] for x in graph[unit]))
    return prior, requires, {k: sorted(v) for k, v in providers.items() if v}


def resolve(roots, after=(), exclude=(), *, files=None, verified=None, priorities=None):
    diagnostics = []
    units = discover(dict(sorted(roots.items())), diagnostics, exclude, files, verified)
    after = [list(pair) for pair in after]
    if priorities and len(set(priorities.values())) > 1:
        levels = {unit: priorities[unit.split('/', 1)[0]] for unit in units}
        after.extend([later, earlier] for later in units for earlier in units
                     if levels[later] > levels[earlier])
    prior, requires, providers = dependencies(units, after, diagnostics)
    declarations = defaultdict(list)
    writes = defaultdict(lambda: defaultdict(list))
    forwards = []
    for unit in prior:
        for event in units[unit]:
            path = event['path']
            if event.get('forward'):
                forwards.append(event)
            elif 'key' in event:
                writes[path][event['key']].append(event)
            else:
                declarations[path].append(event)
    if '' in writes:
        declarations[''] = []

    def ordered(events):
        return all(a['unit'] == b['unit'] or a['unit'] in prior[b['unit']]
                   for a, b in zip(events, events[1:]))

    classes = {}

    def visit(path, stack=()):
        if path in classes:
            return classes[path]
        if path in stack or path not in declarations:
            reason = 'cycle' if path in stack else 'missing parent'
            diagnostics.append(f'{reason}: {" -> ".join(stack + (path,))}')
            return dict(chain=[path], properties={}, complete=False)
        defs = declarations[path]
        bases = [d for d in defs if d['parent']]
        ambiguous = len({d['parent'] for d in bases}) > 1 and not ordered(bases)
        if ambiguous:
            diagnostics.append(f'{path}: ambiguous parent')
        parent = bases[-1]['parent'] if bases and not ambiguous else None
        chain, props, complete = [path], {}, not ambiguous
        if parent:
            scope = path.rpartition('/')[0]
            target = '/'.join(filter(None, [scope, parent]))
            # Nested class Foo: Foo extends the enclosing base's Foo.
            if target == path and scope and '/' in scope:
                outer = visit(scope, stack + (path,))
                target = next((a + '/' + parent for a in outer['chain'][1:]
                               if a + '/' + parent in declarations), target)
            if target not in declarations and parent in declarations:
                target = parent
            base = visit(target, stack + (path,))
            chain.extend(base['chain'])
            complete = base['complete']
            if path not in base['chain']:
                for key, prop in base['properties'].items():
                    props[key] = dict(prop, inherited=True)
        for key, events in writes[path].items():
            previous = props.get(key, {})
            history = previous.get('history', []) + events
            value = previous.get('value')
            state = 'overridden' if len(history) > 1 else 'explicit'
            # A final replacement supersedes incomparable prior writers if
            # every one is known to precede it. Retain their evidence.
            if not ordered(events) and not (
                events[-1]['op'] == '=' and all(ordered([e, events[-1]]) for e in events)
            ):
                state, value = 'ambiguous', None
                diagnostics.append(f'{path}.{key}: ambiguous load order')
            else:
                for event in events:
                    change = event['value']
                    if event['op'] == '=':
                        value = change
                        state = 'overridden' if len(history) > 1 else 'explicit'
                    elif not isinstance(value, list):
                        state, value = 'unresolved', None
                        diagnostics.append(f"{event['source']}: unknown array base {key}")
                    elif event['op'] == '+=':
                        value = value + change
                    else:
                        value = [v for v in value if v not in change]
            props[key] = dict(value=value, status=state, inherited=False,
                              declaring=path, history=history)
        classes[path] = dict(parent=parent, chain=chain, complete=complete,
                             declarations=defs, properties=props)
        return classes[path]

    for path in sorted(declarations):
        visit(path)

    # Project inherited nested trees for diff consumers as well as item views.
    # A direct child shadows that subtree unless its own base is explicit.
    children = defaultdict(list)
    for path in classes:
        scope, _, key = path.rpartition('/')
        if scope:
            children[scope].append(key)

    def project(path, stack=()):
        if path in stack:
            return
        own = set(children[path])
        for ancestor in classes[path]['chain'][1:]:
            if ancestor not in classes or ancestor in stack:
                continue
            for key in list(children[ancestor]):
                if key in own:
                    continue
                origin = ancestor + '/' + key
                child = path + '/' + key
                base = classes[origin]
                classes[child] = dict(parent=None, chain=[child] + base['chain'],
                                      complete=base['complete'], declarations=[],
                                      properties={k: dict(v, inherited=True)
                                                  for k, v in base['properties'].items()})
                own.add(key)
                children[path].append(key)
                project(child, stack + (path, ancestor))
    for path in list(classes):
        project(path)
    return dict(schema=1, classes=classes, diagnostics=sorted(set(diagnostics)),
                requires=requires, providers=providers, forwards=forwards, after=list(after))
