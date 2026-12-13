#!/usr/bin/env python3
"""install_tools: install the godot-ai template's engine (its tools) and base files (its markdown) into a game.

A game commits its own work and the template content it merges (runtime scripts, tests), but not the template's
engine (tools/*, the test runner and test_case.gd: "engine" in template.json) nor its base files (every markdown
file it ships: CLAUDE.md, docs, skills, specs: "base"). Those are installed from the template release pinned in
template.lock.json and listed in a managed block of .gitignore, like packages pinned by a lock file, and never
edited in the game. A game extends the engine with files of its own (tools/gen_<level>.py, its own tools), and a
base file with its own file next to it, <name>.game.md (art-style.spec.md -> art-style.game.spec.md, SKILL.md ->
SKILL.game.md, CLAUDE.md -> CLAUDE.game.md), which wins where the two disagree (docs/template-sync.md).

Run it once after cloning a game (and the pre-commit hook runs it if the engine is missing):
    python3 install_tools.py            (Windows: python install_tools.py)
    python3 install_tools.py -WhatIf    show what it would do
    python3 install_tools.py -Force     overwrite engine and base files edited by hand
    python3 install_tools.py -Check     list installed files that differ from the pinned release, and the game's
                                        .game.md files
tools/template_sync runs the same install when it moves the game to a new release. In the template repo itself
(no template.lock.json) the engine is committed, and this does nothing.

Standard library only, Python 3.8+, any OS. Needs git, and the template repo once (to fetch the pinned release).
"""
import fnmatch
import json
import os
import posixpath
import subprocess
import sys

BEGIN = '# >>> template engine: installed by install_tools.py at the release in template.lock.json. Do not edit >>>'
END = '# <<< template engine <<<'


class InstallError(Exception):
    pass


def _git(root, *args, **kw):
    r = subprocess.run(['git', '-C', root] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       input=kw.get('input'))
    if r.returncode and not kw.get('ok_fail'):
        raise InstallError('git %s failed: %s' % (' '.join(args[:3]), r.stderr.decode('utf-8', 'replace').strip()))
    return r


def tree(root, commit):
    """path -> (mode, blob sha) for every file in a commit."""
    out = {}
    for entry in _git(root, 'ls-tree', '-r', '-z', commit).stdout.split(b'\0'):
        if not entry:
            continue
        meta, path = entry.split(b'\t', 1)
        mode, typ, sha = meta.decode().split(' ')
        if typ == 'blob':
            out[path.decode('utf-8')] = (mode, sha)
    return out


def blob(root, sha):
    return _git(root, 'cat-file', 'blob', sha).stdout


def matches(path, patterns):
    return any(fnmatch.fnmatchcase(path.lower(), p.lower()) for p in patterns)


def config(root, commit, files=None):
    """template.json of a commit (its engine and exclude patterns)."""
    files = files if files is not None else tree(root, commit)
    if 'template.json' not in files:
        return {}
    return json.loads(blob(root, files['template.json'][1]).decode('utf-8-sig'))


def overlay_of(path):
    """The game's own file that extends a base file: docs/art-style.spec.md -> docs/art-style.game.spec.md,
    SKILL.md -> SKILL.game.md, CLAUDE.md -> CLAUDE.game.md. None for a file that isn't markdown."""
    d, n = posixpath.split(path)
    for ext in ('.spec.md', '.md'):
        if n.lower().endswith(ext):
            return posixpath.join(d, n[:-len(ext)] + '.game' + n[-len(ext):])
    return None


def is_overlay(path):
    return path.lower().endswith(('.game.md', '.game.spec.md'))


def engine_patterns(root, commit):
    """The installed files' patterns (engine and base) and the excluded ones, of a template commit."""
    cfg = config(root, commit)
    return list(cfg.get('engine') or []) + list(cfg.get('base') or []), list(cfg.get('exclude') or []) + ['*.game.md', '*.game.spec.md']


def engine_of(root, commit):
    """path -> (mode, sha) of the engine files of a template commit."""
    files = tree(root, commit)
    cfg = config(root, commit, files)
    eng = (cfg.get('engine') or []) + (cfg.get('base') or [])
    excl = (cfg.get('exclude') or []) + ['*.game.md', '*.game.spec.md']
    return {p: v for p, v in files.items() if matches(p, eng) and not matches(p, excl)}


def ensure_commit(root, commit, repo):
    if _git(root, 'rev-parse', '--verify', '--quiet', commit + '^{commit}', ok_fail=True).returncode == 0:
        return
    if not repo:
        raise InstallError('template commit %s is not here and template.lock.json has no repo to fetch it from' % commit)
    print('Fetching the template from %s' % repo)
    _git(root, 'fetch', '--quiet', '--no-tags', '--force', repo,
         '+refs/heads/*:refs/template/heads/*', '+refs/tags/*:refs/template/tags/*')
    if _git(root, 'rev-parse', '--verify', '--quiet', commit + '^{commit}', ok_fail=True).returncode:
        raise InstallError('the template has no commit %s (template.lock.json)' % commit)


def read_block(root):
    path = os.path.join(root, '.gitignore')
    if not os.path.isfile(path):
        return []
    with open(path, encoding='utf-8-sig') as f:
        lines = f.read().splitlines()
    if BEGIN not in lines:
        return []
    i = lines.index(BEGIN)
    out = []
    for l in lines[i + 1:]:
        if l == END:
            break
        if l.startswith('/') and not l.endswith('/'):     # files; /.venv/ is not one
            out.append(l[1:])
    return out


def write_block(root, paths):
    path = os.path.join(root, '.gitignore')
    lines = []
    if os.path.isfile(path):
        with open(path, encoding='utf-8-sig') as f:
            lines = f.read().splitlines()
    if BEGIN in lines:
        i = lines.index(BEGIN)
        j = lines.index(END, i) if END in lines[i:] else len(lines) - 1
        del lines[i:j + 1]
        while lines and lines[-1] == '':
            lines.pop()
    if paths:
        lines += ([''] if lines else []) + [BEGIN] + ['/' + p for p in sorted(paths)] + ['/.venv/'] + [END]
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


def local_blobs(root, paths):
    """Local file -> blob sha (as git would store it), for the files that exist."""
    existing = [p for p in paths if os.path.isfile(os.path.join(root, p))]
    if not existing:
        return {}
    r = _git(root, '-c', 'core.safecrlf=false', 'hash-object', '--stdin-paths', input='\n'.join(existing).encode('utf-8'))
    return dict(zip(existing, r.stdout.decode().split()))


def _prune_dirs(root, d):
    root = os.path.normcase(os.path.abspath(root))
    while os.path.normcase(os.path.abspath(d)) != root and os.path.isdir(d) and not os.listdir(d):
        os.rmdir(d)
        d = os.path.dirname(d)


def where(p):
    o = overlay_of(p)
    return '%s  ->  %s' % (p, o) if o else p


def install(root, commit, old_commit=None, force=False, dry=False, say=print):
    """Make the engine files exactly those of `commit`. `old_commit` is the release the game had (its files are
    the ones that may be replaced or removed without -Force). Returns a report dict."""
    root = os.path.abspath(root)
    target = engine_of(root, commit)
    old_files = tree(root, old_commit) if old_commit else {}
    eng, excl = engine_patterns(root, commit)
    if old_commit:
        eng = eng + engine_patterns(root, old_commit)[0]
    # what was installed (or vendored) before: the managed block, and the old release's files that are engine now
    before = set(read_block(root)) | {p for p in old_files if matches(p, eng) and not matches(p, excl)}
    new_tree = tree(root, commit)
    gone = sorted(p for p in before if p not in target and p not in new_tree)
    local = local_blobs(root, list(target) + gone)
    rep = {'written': [], 'same': 0, 'removed': [], 'edited': [], 'untracked': []}
    for p in sorted(set(target) | set(gone)):
        l = local.get(p)
        if l is None or (p in target and l == target[p][1]):
            continue
        if old_files.get(p, (None, None))[1] == l:
            continue                    # the old release's file: safe to replace or remove
        rep['edited'].append(p)         # changed by hand, or a file of the game's own in the engine's place
    if rep['edited'] and not force:
        raise InstallError('template files edited in this game (they are the template\'s: fix a tool upstream or add '
                           'one of your own; put a markdown change in the game\'s own file named here). Your versions '
                           'stay in git if they were committed (git show HEAD:<file>). Pass -Force to overwrite:\n  '
                           + '\n  '.join(where(p) for p in rep['edited']))
    for p in gone:                      # first, so a new file can take the place of a removed folder
        full = os.path.join(root, p)
        if os.path.isfile(full):
            rep['removed'].append(p)
            if not dry:
                os.remove(full)
                _prune_dirs(root, os.path.dirname(full))
    for p in sorted(target):
        mode, sha = target[p]
        full = os.path.join(root, p)
        if local.get(p) == sha:
            rep['same'] += 1
        else:
            rep['written'].append(p)
            if not dry:
                if os.path.isdir(full):
                    raise InstallError('%s is a folder; the engine file %s goes there: move its contents away' % (p, p))
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, 'wb') as f:
                    f.write(blob(root, sha))
        if mode == '100755' and not dry and os.name != 'nt':
            os.chmod(full, os.stat(full).st_mode | 0o111)
    # engine files are git-ignored, not committed: stop tracking any the game committed before
    tracked = [x for x in _git(root, 'ls-files', '-z', '--', *(sorted(target) + gone)).stdout.decode('utf-8').split('\0') if x] \
        if (target or gone) else []
    rep['untracked'] = tracked
    if not dry:
        for i in range(0, len(tracked), 100):
            _git(root, 'rm', '--cached', '--quiet', '--ignore-unmatch', '--', *tracked[i:i + 100])
        write_block(root, list(target))
    return rep


def summary(rep, say=print, dry=False):
    w = 'would be ' if dry else ''
    say('Template files (engine and base): %d %sinstalled, %d already current, %d %sremoved.' % (len(rep['written']), w, rep['same'], len(rep['removed']), w))
    if rep['untracked']:
        say('  %d template files were committed in this game: %sstaged as removed from git (kept on disk, git-ignored now).'
            % (len(rep['untracked']), 'would be ' if dry else ''))
    if rep['edited']:
        say('  overwrote edited template files: ' + ', '.join(rep['edited']))


def check(root, commit, skip=()):
    """Engine and base files that differ from the release `commit` (edited by hand) or are missing, and the game's
    .game.md files with the base file each extends (None: the template has no such file)."""
    want = {p: v for p, v in engine_of(root, commit).items() if not matches(p, skip)}
    local = local_blobs(root, list(want))
    rep = {'edited': sorted(p for p in want if p in local and local[p] != want[p][1]),
           'missing': sorted(p for p in want if p not in local), 'overlays': []}
    found = _git(root, 'ls-files', '-z', '--cached', '--others', '--exclude-standard', '--',
                 '*.game.md', '*.game.spec.md').stdout.decode('utf-8').split('\0')
    by_overlay = {overlay_of(p): p for p in want}
    for p in sorted(set(x for x in found if x and os.path.isfile(os.path.join(root, x)))):
        rep['overlays'].append((p, by_overlay.get(p)))
    return rep


def main(argv):
    flags = {a.lstrip('-').lower() for a in argv}
    if flags & {'h', 'help', '?'}:
        print(__doc__)
        return 0
    root = os.path.dirname(os.path.abspath(__file__))
    for i, a in enumerate(argv):
        if a.lstrip('-').lower() == 'root' and i + 1 < len(argv):
            root = os.path.abspath(argv[i + 1])
    lock_path = os.path.join(root, 'template.lock.json')
    if not os.path.isfile(lock_path):
        print('No template.lock.json: this is the template itself (its engine is committed), or a game that has not '
              'adopted it yet (tools/template_sync -Adopt). Nothing to install.')
        return 0
    with open(lock_path, encoding='utf-8-sig') as f:
        lock = json.load(f)
    if 'check' in flags:
        try:
            ensure_commit(root, lock['commit'], lock.get('repo'))
            rep = check(root, lock['commit'], skip=lock.get('skip') or [])
        except InstallError as e:
            print('ERROR: %s' % e, file=sys.stderr)
            return 1
        bad = False
        if rep['missing']:
            bad = True
            print('Template files missing (python3 install_tools.py installs them):\n  ' + '\n  '.join(rep['missing']),
                  file=sys.stderr)
        if rep['edited']:
            bad = True
            print('Template files edited in this game (they are the template\'s %s; the next install or sync stops on '
                  'them). Put each markdown change in the game\'s own file named here, then python3 install_tools.py '
                  '-Force:\n  %s' % (lock.get('version'), '\n  '.join(where(p) for p in rep['edited'])), file=sys.stderr)
        orphans = [p for p, b in rep['overlays'] if not b]
        if orphans:
            print('WARNING: game files extending a template file that does not exist (renamed or removed by the template? '
                  'move or merge them):\n  ' + '\n  '.join(orphans), file=sys.stderr)
        if not bad:
            n = len(rep['overlays']) - len(orphans)
            print('Template %s: installed files match the release; %d game file%s extend%s them.'
                  % (lock.get('version'), n, '' if n == 1 else 's', 's' if n == 1 else ''))
        return 1 if bad else 0
    try:
        ensure_commit(root, lock['commit'], lock.get('repo'))
        dry = 'whatif' in flags
        rep = install(root, lock['commit'], old_commit=lock['commit'], force='force' in flags, dry=dry)
    except InstallError as e:
        print('ERROR: %s' % e, file=sys.stderr)
        return 1
    print('Template %s' % lock.get('version'))
    summary(rep, dry=dry)
    venv_py = os.path.join(root, 'tools', 'py', '_venv.py')
    if not dry and os.path.isfile(venv_py) and not os.environ.get('GODOT_AI_NO_VENV'):
        # the tools' packages (tools/requirements.txt) into .venv; the launchers would do it on first use anyway
        if subprocess.run([sys.executable, venv_py], stdout=subprocess.DEVNULL).returncode:
            print('WARNING: .venv is not set up (see above); the launchers will try again on first use.', file=sys.stderr)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
