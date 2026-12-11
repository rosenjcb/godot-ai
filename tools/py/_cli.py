"""Command-line options for the tools, spelled the same on every OS.

    ./tools/fetch_pixellab -Key props/crate -Id 1d92... -NoTrim
    ./tools/fetch_character -Folder Hero -Rename Long_prompt_name=Fall,Other=Run

Option names are case-insensitive, and also accepted as --kebab-case (--no-trim). A value can follow
the name (-Key a/b) or be joined to it (-Key:a/b, -Key=a/b). Switches take an optional :true/:false.
List options take comma-separated values, and several words in a row. Map options take name=value items.
"""
import sys

FLAG, STR, INT, FLOAT, LIST, MAP = 'flag', 'str', 'int', 'float', 'list', 'map'


class UsageError(Exception):
    pass


def _norm(name):
    return name.replace('-', '').replace('_', '').lower()


def _is_option(tok):
    if len(tok) < 2 or not tok.startswith('-'):
        return False
    body = tok.lstrip('-')
    if not body:
        return False
    # -5, -1.5 and -.5 are values (negative numbers), not options
    return not (body[0].isdigit() or (body[0] == '.' and len(body) > 1 and body[1].isdigit()))


class Args(object):
    def __repr__(self):
        return 'Args(%r)' % self.__dict__


def parse(argv, options, positional=(), doc=''):
    """options: {'Key': (kind, default)}; positional: option names filled by bare words, in order.

    Returns an Args object with one attribute per option (the name as declared)."""
    if any(a in ('-h', '-?', '--help', '-Help', '-help') for a in argv):
        print((doc or '').strip())
        sys.exit(0)
    by_norm = {_norm(k): k for k in options}
    out = Args()
    for k, (kind, default) in options.items():
        setattr(out, k, list(default) if isinstance(default, list) else dict(default) if isinstance(default, dict) else default)
    pos = list(positional)
    i = 0
    n = len(argv)
    while i < n:
        tok = argv[i]
        i += 1
        if not _is_option(tok):
            if not pos:
                raise UsageError("unexpected argument '%s'" % tok)
            name = pos.pop(0)
            setattr(out, name, _convert(name, options[name][0], [tok], getattr(out, name)))
            continue
        body = tok.lstrip('-')
        inline = None
        joined = False
        for sep in (':', '='):
            if sep in body:
                body, inline = body.split(sep, 1)
                joined = True
                break
        name = by_norm.get(_norm(body))
        if name is None:
            raise UsageError("unknown option -%s (options: %s)" % (body, ', '.join('-' + k for k in options)))
        if name in pos:
            pos.remove(name)
        kind = options[name][0]
        if kind == FLAG:
            if joined:
                if inline == '' and i < n:          # PowerShell splits -Flag:$false into "-Flag:" "False"
                    inline = argv[i]
                    i += 1
                setattr(out, name, _bool(name, inline))
            else:
                setattr(out, name, True)
            continue
        if kind in (LIST, MAP):
            words = []
            if joined and inline != '':
                words.append(inline)
            while i < n and not _is_option(argv[i]):
                words.append(argv[i])
                i += 1
            if not words:
                raise UsageError('-%s needs a value' % name)
            setattr(out, name, _convert(name, kind, words, getattr(out, name)))
            continue
        if joined and inline != '':
            value = inline
        else:
            if i >= n:
                raise UsageError('-%s needs a value' % name)
            value = argv[i]
            i += 1
        setattr(out, name, _convert(name, kind, [value], None))
    return out


def _bool(name, v):
    s = str(v).strip().lstrip('$').lower()
    if s in ('true', '1', 'yes', 'on'):
        return True
    if s in ('false', '0', 'no', 'off'):
        return False
    raise UsageError('-%s takes true or false, not %s' % (name, v))


def _convert(name, kind, words, current):
    try:
        if kind == STR:
            return words[0]
        if kind == INT:
            return int(words[0])
        if kind == FLOAT:
            return float(words[0])
    except ValueError:
        raise UsageError('-%s: %s is not a number' % (name, words[0]))
    items = [p.strip() for w in words for p in w.split(',') if p.strip() != '']
    if kind == LIST:
        return list(current or []) + items
    if kind == MAP:
        m = dict(current or {})
        for it in items:
            if '=' not in it:
                raise UsageError('-%s takes name=value items, not %s' % (name, it))
            k, v = it.split('=', 1)
            m[k.strip().strip('\'"')] = v.strip().strip('\'"')
        return m
    raise UsageError('bad option kind %s' % kind)


def floats(name, values, count=None):
    try:
        out = [float(v) for v in values]
    except ValueError:
        raise UsageError('-%s takes numbers' % name)
    if count is not None and values and len(out) != count:
        raise UsageError('-%s takes %d numbers' % (name, count))
    return out
