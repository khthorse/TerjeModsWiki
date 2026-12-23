"""Strict text-config subset. A failed translation unit contributes no declarations."""
import math
import operator
import re

TOKEN = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\["]|""|[^"\n])*"|'
                   r'0[xX][\da-fA-F]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?|'
                   r'\$?\w+|\+=|-=|\S', re.S)
IDENT = re.compile(r'[A-Za-z_]\w*')
OPS = {'+': operator.add, '-': operator.sub, '*': operator.mul, '/': operator.truediv}


class FingerprintError(RuntimeError):
    """Input integrity failures must abort even when syntax errors are recoverable."""


def preprocess(root, path, defines=None, stack=(), verified=None):
    """Emit (token, location), sharing object macros across included files."""
    if defines is None:
        defines = {}
    name = path.resolve().relative_to(root.resolve()).as_posix()
    if name in stack:
        raise ValueError(f'include cycle at {name}')
    if verified is None:
        source = path.read_text(encoding='utf-8-sig')
    else:
        # Parse exactly the bytes checked by the manifest, including nested includes.
        if name not in verified:
            raise FingerprintError(f'{name}: missing fingerprint')
        source = verified[name].decode('utf-8-sig')
    lines = {}
    line, end = 1, 0
    for match in TOKEN.finditer(source):
        line += source.count('\n', end, match.start())
        token = match[0]
        if not token.startswith(('//', '/*')):
            lines.setdefault(line, []).append(token)
        line += token.count('\n')
        end = match.end()

    def expand(word, seen=()):
        if word in seen:
            raise ValueError(f'{loc}: recursive macro {word}')
        if word in defines:
            for part in defines[word]:
                yield from expand(part, seen + (word,))
        else:
            yield word, loc

    for number, words in lines.items():
        loc = f'{name}:{number}'
        if words[0] != '#':
            for word in words:
                yield from expand(word)
        elif len(words) == 3 and words[1] == 'include' and words[2].startswith('"'):
            rel = words[2][1:-1].replace('\\', '/')
            target = root / rel.lstrip('/') if rel.startswith('/') else path.parent / rel
            if verified is None and not target.is_file():
                raise ValueError(f'{loc}: missing include {rel}')
            yield from preprocess(root, target, defines, stack + (name,), verified)
        elif len(words) >= 3 and words[1] == 'define' and IDENT.fullmatch(words[2]):
            if re.search(r'#\s*define\s+\w+\(', source.splitlines()[number-1]) or '\\' in words:
                raise ValueError(f'{loc}: unsupported macro')
            defines[words[2]] = words[3:]
        elif len(words) == 3 and words[1] == 'undef':
            defines.pop(words[2], None)
        else:
            raise ValueError(f'{loc}: unsupported directive {words[1:]}')


class Parser:
    def __init__(self, tokens):
        self.tokens = iter(tokens)
        self.word, self.loc = '', 'start'
        self.take()

    def take(self, expected=None):
        word = self.word
        if expected is not None and word != expected:
            raise ValueError(f'{self.loc}: expected {expected}, got {word!r}')
        self.word, self.loc = next(self.tokens, ('', self.loc))
        return word

    def identifier(self):
        if not IDENT.fullmatch(self.word):
            raise ValueError(f'{self.loc}: expected identifier, got {self.word!r}')
        return self.take()

    def number(self, minimum=0):
        word = self.word
        if word == '(':
            self.take()
            n = self.number()
            self.take(')')
        elif word in ('+', '-'):
            n = (1 if self.take() == '+' else -1) * self.number(3)
        elif re.match(r'[\d.]', word):
            self.take()
            n = int(word, 16) if word.lower().startswith('0x') else (
                int(word) if word.isdecimal() else float(word))
        else:
            raise ValueError(f'{self.loc}: unsupported expression {word!r}')
        while self.word in OPS:
            priority = 1 if self.word in '+-' else 2
            if priority < minimum:
                break
            op = self.take()
            n = OPS[op](n, self.number(priority+1))
        if not math.isfinite(n):
            raise ValueError(f'{self.loc}: non-finite number')
        return n

    def value(self):
        if self.word == '{':
            self.take()
            values = []
            while self.word != '}':
                values.append(self.value())
                if self.word != ',':
                    break
                self.take()
            self.take('}')
            return values
        if self.word.startswith('"') and len(self.word) >= 2:
            return self.take()[1:-1].replace('""', '"').replace('\\"', '"')
        if self.word.startswith('$'):
            return self.take()
        return self.number()

    def parse(self, prefix=''):
        while self.word and self.word != '}':
            loc = self.loc
            if self.word == 'class':
                self.take()
                name = prefix + self.identifier()
                parent = None
                if self.word == ':':
                    self.take()
                    parent = self.identifier()
                if self.word == ';' and not parent:
                    yield dict(path=name, source=loc, forward=True)
                else:
                    self.take('{')
                    yield dict(path=name, source=loc, parent=parent)
                    yield from self.parse(name + '/')
                    self.take('}')
            elif self.word != ';':
                key = self.identifier()
                array = self.word == '['
                if array:
                    self.take()
                    self.take(']')
                op = self.take() if array and self.word in ('+=', '-=') else self.take('=')
                value = self.value()
                if array != isinstance(value, list):
                    raise ValueError(f'{loc}: array type mismatch')
                yield dict(path=prefix.rstrip('/'), source=loc, key=key, op=op, value=value)
            self.take(';')
        if not prefix and self.word:
            raise ValueError(f'{self.loc}: unexpected closing brace')
