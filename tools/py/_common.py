"""Shared by the Python tools: project paths, errors, JSON in the repo's format, Godot, sorting, output."""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request

import _cli

TOOLS_PY = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(TOOLS_PY))      # the project: tools/py/ -> tools/ -> root


class ToolError(Exception):
    """A failure the user can act on: printed as 'ERROR: <message>', exit code 1."""


def run(main):
    """Run a tool's main(argv); turn errors into a message and an exit code."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)
        except (AttributeError, ValueError):
            pass
    if os.name == 'nt':
        os.system('')          # turn on ANSI colours in the Windows console
    try:
        code = main(sys.argv[1:])
    except (ToolError, _cli.UsageError) as e:
        sys.stdout.flush()
        print(paint('ERROR: %s' % e, 'red'), file=sys.stderr)
        code = 1
    except KeyboardInterrupt:
        code = 130
    except BrokenPipeError:             # output piped into head/less that closed early: not an error
        try:
            sys.stdout = open(os.devnull, 'w')
        except OSError:
            pass
        code = 0
    sys.exit(code or 0)


# ------------------------------------------------------------------------------------------- output

_COLOURS = {'red': '31', 'green': '32', 'yellow': '33', 'cyan': '36'}


def paint(text, colour):
    if not sys.stdout.isatty() or os.environ.get('NO_COLOR'):
        return text
    return '\033[%sm%s\033[0m' % (_COLOURS[colour], text)


def say(text='', colour=None):
    print(paint(text, colour) if colour else text, flush=True)


def warn(text):
    say('WARNING: ' + text, 'yellow')


def num(v):
    """A number as PowerShell prints it by default: 10 -> '10', 12.5 -> '12.5'."""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return repr(v) if isinstance(v, float) else str(v)


def fmt(v, min_dec, max_dec):
    """.NET custom number formats: fmt(v, 1, 4) is '0.0###', fmt(v, 0, 3) is '0.###'."""
    s = '%.*f' % (max_dec, v)
    if '.' in s:
        whole, dec = s.split('.')
        dec = dec.rstrip('0')
        if len(dec) < min_dec:
            dec = dec + '0' * (min_dec - len(dec))
        s = whole + ('.' + dec if dec else '')
    if s.startswith('-') and float(s) == 0:
        s = s[1:]
    return s


# --------------------------------------------------------------------------------------------- paths

def rel(path, start=ROOT):
    return os.path.relpath(path, start).replace('\\', '/')


def to_res(path, root=ROOT):
    return 'res://' + rel(os.path.abspath(path), root)


def from_res(res, root=ROOT):
    return os.path.join(root, res[len('res://'):] if res.startswith('res://') else res)


def project_root_above(path):
    """The folder holding project.godot at or above path."""
    p = os.path.abspath(path)
    while True:
        if os.path.isfile(os.path.join(p, 'project.godot')):
            return p
        parent = os.path.dirname(p)
        if parent == p:
            raise ToolError('No project.godot above %s' % path)
        p = parent


SKIP_DIRS = {'.godot', '.git', '.cache', 'node_modules', '__pycache__'}


def walk_files(root, suffix):
    """Every file under root whose name ends with suffix, skipping .godot, .git, .cache, node_modules."""
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        out.extend(os.path.join(d, f) for f in sorted(files) if f.endswith(suffix))
    return out


def listdir(path, dirs=None, suffix=None):
    """Entries of a folder sorted like the PowerShell tools sorted them (culture order)."""
    if not os.path.isdir(path):
        return []
    out = []
    for name in os.listdir(path):
        full = os.path.join(path, name)
        if dirs is True and not os.path.isdir(full):
            continue
        if dirs is False and not os.path.isfile(full):
            continue
        if suffix and not name.lower().endswith(suffix):
            continue
        out.append(name)
    return sorted(out, key=culture_key)


# ------------------------------------------------------------------------------------- sort order
# The PowerShell tools sorted with Sort-Object (ICU culture order, case-insensitive), and that order is
# baked into catalog.json, the manifests and sprite_frames.tres. Sorting the same way keeps those files
# byte-identical when a tool rewrites them: punctuation before digits before letters, '_' before '/'.

_PUNCT = ' \t_-,;:!?.\'"()[]{}@*/\\&#%`^+<=>|~$'


def _weight(ch):
    i = _PUNCT.find(ch)
    if i >= 0:
        return (0, i)
    if ch.isdigit():
        return (1, ord(ch))
    if ch.isalpha():
        return (2, ord(ch.lower()))
    return (3, ord(ch))


def culture_key(s):
    return (tuple(_weight(c) for c in s), s.swapcase())


def sort_culture(items, key=None):
    return sorted(items, key=(lambda x: culture_key(key(x))) if key else culture_key)


# ---------------------------------------------------------------------------------------------- JSON

def read_json(path, default=None):
    if not os.path.isfile(path):
        return default
    with open(path, encoding='utf-8-sig') as f:
        return json.load(f)


def dumps_json(data):
    """The format the repo's JSON files are in (PowerShell 7 ConvertTo-Json): 2-space indent, UTF-8."""
    return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def write_text(path, text):
    """UTF-8 without BOM, LF line ends, on every OS."""
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)


def write_json(path, data):
    write_text(path, dumps_json(data))


def sorted_dict(d):
    return {k: d[k] for k in sort_culture(d.keys())}


# --------------------------------------------------------------------------------------------- Godot

def find_godot(explicit=None):
    """$GODOT, else .godot-path in the project root (one line, git-ignored), else godot/godot4 on PATH,
    else the macOS app bundle."""
    if explicit:
        return explicit
    env = os.environ.get('GODOT')
    if env and os.path.exists(env):
        return env
    gp = os.path.join(ROOT, '.godot-path')
    if os.path.isfile(gp):
        with open(gp, encoding='utf-8-sig') as f:
            p = f.read().strip().strip('"')
        if p and os.path.exists(p):
            return p
        raise ToolError(".godot-path points at '%s', which doesn't exist. Fix it or set $GODOT." % p)
    for name in ('godot', 'godot4'):
        w = shutil.which(name)
        if w:
            return w
    for app in ('/Applications/Godot.app', os.path.expanduser('~/Applications/Godot.app')):
        exe = os.path.join(app, 'Contents/MacOS/Godot')
        if os.path.exists(exe):
            return exe
    raise ToolError('Godot not found. Put the full path to the Godot 4 executable in .godot-path '
                    '(project root) or set $GODOT.')


def godot_lines(cmd, keep=None, cwd=None):
    """Run Godot, stream its output (stdout and stderr) line by line through keep(); return the exit code."""
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=cwd)
    for raw in p.stdout:
        line = raw.decode('utf-8', 'replace').rstrip('\r\n')
        if keep is None or keep(line):
            print(line, flush=True)
    return p.wait()


def godot_quiet(cmd):
    return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode


# ------------------------------------------------------------------------------------------ download

def download(url, out, retries=3, wait=5):
    """Fetch url to the file out, retrying. Falls back to curl when Python has no CA certificates
    (python.org builds on macOS until 'Install Certificates' is run)."""
    tmp = out + '.part'
    last = None
    for attempt in range(retries + 1):
        if attempt:
            time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'godot-ai-tools'})
            with urllib.request.urlopen(req, timeout=120) as r, open(tmp, 'wb') as f:
                shutil.copyfileobj(r, f)
            os.replace(tmp, out)
            return
        except urllib.error.HTTPError as e:
            last = 'HTTP %s' % e.code
        except urllib.error.URLError as e:
            if 'CERTIFICATE' in str(e.reason).upper() and shutil.which('curl'):
                r = subprocess.run(['curl', '-fsSL', '--retry', str(retries), '-o', tmp, url])
                if r.returncode == 0:
                    os.replace(tmp, out)
                    return
                last = 'curl exit %d' % r.returncode
                break
            last = str(e.reason)
        except OSError as e:
            last = str(e)
    if os.path.exists(tmp):
        os.remove(tmp)
    raise ToolError('download failed (%s): %s' % (last, url))
