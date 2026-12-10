"""Declaration spans for the supported flat Dafny fragment.

Dafny remains the syntax/type authority. On accepted sources the last top-level
brace pair in each declaration is its body, not a set/map literal in its header.
"""

import re
from .sandbox import Rejected


def mask(source):
    chars = list(source)
    i = 0
    while i < len(source):
        start = i
        if source.startswith('//', i):
            j = source.find('\n', i)
            i = len(source) if j < 0 else j
        elif source.startswith('/*', i):
            i += 2
            depth = 1
            while i < len(source) and depth:
                if source.startswith('/*', i):
                    depth += 1
                    i += 2
                elif source.startswith('*/', i):
                    depth -= 1
                    i += 2
                else:
                    i += 1
            if depth:
                raise Rejected('unterminated comment')
        elif source[i] in '"\'':
            quote = source[i]
            i += 1
            while i < len(source):
                if source[i] == '\\':
                    i += 2
                elif source[i] == quote:
                    i += 1
                    break
                else:
                    i += 1
            else:
                raise Rejected('unterminated literal')
        else:
            i += 1
            continue
        chars[start:i] = ['\n' if c == '\n' else ' ' for c in source[start:i]]
    return ''.join(chars)


def declarations(source):
    code = mask(source)
    depth = 0
    groups = []
    starts = []
    opening = None
    pattern = re.compile(
        r'(?:(ghost|twostate)\s+)?(method|lemma|predicate|function)\s+([A-Za-z_]\w*)\s*(?=[(<])'
    )
    for token in re.finditer(r'\b\w+\b|[{}]', code):
        word = token[0]
        if word == '{':
            if depth == 0:
                opening = token.start()
            depth += 1
        elif word == '}':
            depth -= 1
            if depth < 0:
                raise Rejected('unbalanced declaration')
            if depth == 0:
                groups.append((opening, token.end()))
        elif depth == 0:
            m = pattern.match(code, token.start())
            if m and not (starts and token.start() < starts[-1]['signature']):
                starts.append(
                    dict(name=m[3], kind=m[2], modifier=m[1], start=m.start(), signature=m.end())
                )
    if depth:
        raise Rejected('unbalanced declaration')
    for n, d in enumerate(starts):
        limit = starts[n + 1]['start'] if n + 1 < len(starts) else len(code)
        pairs = [g for g in groups if d['signature'] <= g[0] < limit]
        if not pairs:
            raise Rejected('declaration has no body')
        d['body'], d['end'] = pairs[-1]
        if code[d['end'] : limit].strip():
            raise Rejected('unsupported declaration suffix')
    return starts


def method(source, name):
    ds = [d for d in declarations(source) if d['kind'] == 'method' and d['name'] == name]
    if len(ds) != 1:
        raise Rejected('helper declaration missing or ambiguous')
    return ds[0]
