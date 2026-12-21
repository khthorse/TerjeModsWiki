"""Strict text config reader. Preserve ordered operations instead of collapsing properties."""
import math
import re
from pathlib import Path

WORD = r'[A-Za-z_]\w*'
NUMBER = r'0[xX][0-9a-fA-F]+|(?:\d+\.?\d*|\.\d+)(?:[Ee][+-]?\d+)?'
STRING = r'"(?:[^"\n]|"")*"'
LEX = re.compile(fr'{STRING}|{NUMBER}|{WORD}|\+=|-=|[^\s]')
COMMENTS = re.compile(fr'{STRING}|//[^\n]*|/\*[\s\S]*?\*/')


def inside(root, name):
    path = (root / name.replace("\\", "/")).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"outside source root: {name}")
    return path


def tokens(root, filename, macros, stack=()):
    path = inside(root, filename)
    if path in stack or len(stack) >= 64:
        raise ValueError(f"recursive or deep include: {filename}")
    source = path.read_text(encoding="utf-8-sig")
    source = COMMENTS.sub(lambda m: m[0] if m[0].startswith('"')
                          else ' ' + '\n' * m[0].count('\n'), source)

    def expand(token, seen=()):
        if token not in macros:
            yield token
        elif token in seen:
            raise ValueError(f"{where}: recursive macro {token}")
        else:
            for part in macros[token]:
                yield from expand(part, seen + (token,))

    for line, raw in enumerate(source.split('\n'), 1):
        where = f"{path.relative_to(root).as_posix()}:{line}"
        if raw.lstrip().startswith('#'):
            directive = raw.strip()
            inc = re.fullmatch(r'#\s*include\s*"([^"]+)"', directive)
            define = re.fullmatch(fr'#\s*define\s+({WORD})(?:\s+(.+))?', directive)
            undef = re.fullmatch(fr'#\s*undef\s+({WORD})', directive)
            if inc:
                name = inc[1].replace('\\', '/')
                base = root if name.startswith('/') else path.parent
                yield from tokens(root, str(base / name.lstrip('/')), macros, stack + (path,))
            elif define and not directive.endswith('\\') and '#' not in (define[2] or ''):
                macros[define[1]] = LEX.findall(define[2] or '')
            elif undef:
                macros.pop(undef[1], None)
            else:
                raise ValueError(f"{where}: unsupported {directive}")
        else:
            for token in LEX.findall(raw):
                for value in expand(token):
                    yield value, where


class Reader:
    def __init__(self, stream):
        self.stream = iter(stream)
        self.take()

    def take(self, expected=None):
        if expected and self.t != expected:
            self.fail(f"expected {expected}")
        old = getattr(self, 't', None)
        self.t, self.where = next(self.stream, ('', 'EOF'))
        return old

    def fail(self, msg):
        raise ValueError(f"{self.where}: {msg}, got {self.t!r}")

    def word(self):
        if not re.fullmatch(WORD, self.t):
            self.fail("expected identifier")
        return self.take()

    def number(self, minimum=0):
        if self.t == '(':
            self.take()
            result = self.number()
            self.take(')')
        elif self.t in ('+', '-'):
            result = (1 if self.take() == '+' else -1) * self.number(3)
        elif re.fullmatch(NUMBER, self.t):
            raw = self.take()
            result = (int(raw, 16) if raw.lower().startswith('0x') else
                      int(raw) if raw.isdigit() else float(raw))
        else:
            self.fail("unsupported expression")
        precedence = {'+': 1, '-': 1, '*': 2, '/': 2}
        while precedence.get(self.t, -1) >= minimum:
            op = self.take()
            rhs = self.number(precedence[op] + 1)
            if op == '+':
                result += rhs
            elif op == '-':
                result -= rhs
            elif op == '*':
                result *= rhs
            elif rhs:
                result /= rhs
            else:
                self.fail("division by zero")
        if not math.isfinite(result):
            self.fail("non-finite expression")
        return result

    def value(self):
        if self.t == '{':
            self.take()
            values = []
            while self.t != '}':
                values.append(self.value())
                if self.t != ',':
                    break
                self.take()
            self.take('}')
            return values
        if re.fullmatch(STRING, self.t):
            return self.take()[1:-1].replace('""', '"')
        return self.number()

    def block(self, path=()):
        while self.t and self.t != '}':
            if self.t == ';':
                self.take()
                continue
            where = self.where
            if self.t == 'class':
                self.take()
                child = path + (self.word(),)
                if self.t == ';':
                    self.take()
                    yield child, None, 'forward', None, where
                    continue
                parent = None
                if self.t == ':':
                    self.take()
                    parent = self.word()
                self.take('{')
                yield child, None, 'class', parent, where
                yield from self.block(child)
                self.take('}')
            else:
                key = self.word()
                array = self.t == '['
                if array:
                    self.take()
                    self.take(']')
                if self.t not in (('=', '+=', '-=') if array else ('=',)):
                    self.fail("unsupported assignment")
                op = self.take()
                if array != (self.t == '{'):
                    self.fail("array shape mismatch")
                yield path, key, op, self.value(), where
            self.take(';')


def parse(root, filename):
    reader = Reader(tokens(Path(root).resolve(), filename, {}))
    rows = list(reader.block())
    if reader.t:
        reader.fail("unexpected delimiter")
    return rows
