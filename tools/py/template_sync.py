"""template_sync: bring a game made from the godot-ai template up to date with a newer template release
(docs/template-sync.md).

A game made with "Use this template" shares no git history with the template, so this works per file.
template.lock.json (committed in the game) records the template commit the game last synced to: the base.
The template's engine (template.json "engine": tools/*, the test runner) isn't merged: it is installed from the
new release by install_tools.py (git-ignored in the game, never committed; edited engine files stop the sync
unless -Force), and so is its markdown ("base": CLAUDE.md, docs, skills, specs), which a game extends with its own
<name>.game.md next to each file instead of editing it. For every other file the template tracks (content:
runtime scripts, tests, hooks), except
the game-owned ones in template.json "exclude" and the game's own "skip" list in the lock:

  yours = template's new version             nothing to do
  yours = any earlier template version       replaced by the new version (you never edited it)
  only the template changed it               replaced
  only you changed it                        kept
  both changed it                            three-way merge (git merge-file); overlaps are left
                                             as <<<<<<< conflict markers for you to resolve
  the template deleted it                    deleted, unless you edited it (then kept, reported)
  you deleted it                             stays deleted (reported if the template changed it)
  binary file changed on both sides          yours kept; the template's saved as <file>.template

Nothing is committed: review `git diff`, resolve conflicts, run the tests, then commit.

Usage:
  ./tools/template_sync -Check            # is there a newer release? what changed?
  ./tools/template_sync                   # sync to the newest release
  ./tools/template_sync -WhatIf           # list what it would do, change nothing
  ./tools/template_sync -Version v1.2.0   # a given release
  ./tools/template_sync -Ref main         # the template's main branch, between releases
  ./tools/template_sync -Adopt            # first time: find the template commit this game matches, write template.lock.json
  ./tools/template_sync -Adopt -Base v1.0.0   # ... or say which one
  # a game that doesn't have this tool yet: run the template's copy against it
  ~/godot_ai/tools/template_sync -Root ~/Documents/my-game -Adopt
Options: -Repo <git url or path> (default: the lock, then template.json), -Root <game> (default: this project),
         -Force (run with uncommitted changes, and overwrite engine files edited by hand)
"""
import datetime
import fnmatch
import json
import os
import re
import shutil
import subprocess
import tempfile

import _cli
from _common import ROOT, ToolError, dumps_json, paint, read_json, run, say


class Git(object):
    def __init__(self, root):
        self.root = root

    def out(self, *args, **kw):
        r = subprocess.run(['git', '-C', self.root] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           input=kw.get('input'))
        if r.returncode != 0 and not kw.get('ok_fail'):
            raise ToolError('git %s failed (%d): %s' % (' '.join(args), r.returncode, r.stderr.decode('utf-8', 'replace').strip()))
        return r if kw.get('raw') else r.stdout.decode('utf-8', 'replace')

    def lines(self, *args):
        return [l for l in self.out(*args).splitlines() if l]

    def blob(self, sha):
        return self.out('cat-file', 'blob', sha, raw=True).stdout

    def tree(self, commit):
        """path -> blob sha, for every file in a commit."""
        m = {}
        for entry in self.out('ls-tree', '-r', '-z', commit, raw=True).stdout.split(b'\0'):
            if not entry:
                continue
            meta, path = entry.split(b'\t', 1)
            parts = meta.split(b' ')
            if parts[1] == b'blob':
                m[path.decode('utf-8')] = parts[2].decode()
        return m

    def executables(self, commit):
        """Paths with mode 100755 in a commit (the bash launchers)."""
        out = set()
        for entry in self.out('ls-tree', '-r', '-z', commit, raw=True).stdout.split(b'\0'):
            if entry and entry.startswith(b'100755 '):
                out.add(entry.split(b'\t', 1)[1].decode('utf-8'))
        return out

    def resolve(self, what):
        names = [what]
        if re.match(r'^v?\d+\.\d+\.\d+$', what):       # a release, tagged with or without the v
            names.append(what[1:] if what.startswith('v') else 'v' + what)
        refs = ['refs/template/tags/' + n for n in names] + ['refs/template/heads/' + what, what]
        for ref in refs:
            r = self.out('rev-parse', '--verify', '--quiet', ref + '^{commit}', raw=True, ok_fail=True)
            sha = r.stdout.decode().strip()
            if r.returncode == 0 and sha:
                return sha
        raise ToolError("No template release, branch or commit named '%s'." % what)


def load_installer(git, commit, tmpdir):
    """install_tools.py as the target release has it (None for releases before the engine was installed)."""
    t = git.tree(commit)
    if 'install_tools.py' not in t:
        return None
    path = os.path.join(tmpdir, 'install_tools_%s.py' % commit[:12])
    with open(path, 'wb') as f:
        f.write(git.blob(t['install_tools.py']))
    import importlib.util
    spec = importlib.util.spec_from_file_location('install_tools_%s' % commit[:12], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write_lock(path, lock):
    """LF and UTF-8 on every OS, so the lock doesn't churn between checkouts."""
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(dumps_json(lock))


def version_key(tag):
    return tuple(int(x) for x in tag.lstrip('vV').split('.'))


def is_binary(b):
    return b'\0' in b[:8000]


def main(argv):
    a = _cli.parse(argv, {'Version': (_cli.STR, None), 'Ref': (_cli.STR, None), 'Adopt': (_cli.FLAG, False),
                          'Base': (_cli.STR, None), 'Check': (_cli.FLAG, False), 'Repo': (_cli.STR, None),
                          'Root': (_cli.STR, None), 'Force': (_cli.FLAG, False), 'WhatIf': (_cli.FLAG, False)}, doc=__doc__)
    dry = a.WhatIf
    root = os.path.abspath(os.path.expanduser(a.Root)) if a.Root else ROOT
    if not os.path.isdir(root):
        raise ToolError('no folder %s' % a.Root)
    git = Git(root)
    lock_path = os.path.join(root, 'template.lock.json')
    lock = read_json(lock_path)
    local_cfg = read_json(os.path.join(root, 'template.json'))
    script_cfg = read_json(os.path.join(ROOT, 'template.json'))
    cfgs = [c for c in (lock, local_cfg, script_cfg) if c]
    repo = a.Repo or next((c.get('repo') for c in cfgs if c.get('repo')), None)
    if not repo:
        raise ToolError("Don't know the template's repo: pass -Repo <git url or path>.")
    branch = next((c.get('branch') for c in cfgs if c.get('branch')), 'main')

    if not lock and local_cfg:
        origin = git.out('remote', 'get-url', 'origin', raw=True, ok_fail=True).stdout.decode().strip()
        if origin and re.sub(r'\.git$', '', origin) == re.sub(r'\.git$', '', repo):
            raise ToolError('This is the template itself (origin is %s). Sync runs in the games made from it.' % origin)

    # fetch the template into refs/template/* (never pushed; tags kept out of the game's own tags)
    say('Fetching the template from %s' % repo)
    git.out('fetch', '--quiet', '--no-tags', '--force', repo, '+refs/heads/*:refs/template/heads/*', '+refs/tags/*:refs/template/tags/*')

    def label(sha):
        tags = git.lines('for-each-ref', '--points-at', sha, '--format=%(refname:lstrip=3)', 'refs/template/tags')
        return tags[0] if tags else '%s@%s' % (branch, sha[:7])

    releases = sorted((t for t in git.lines('for-each-ref', '--format=%(refname:lstrip=3)', 'refs/template/tags')
                       if re.match(r'^v?\d+\.\d+\.\d+$', t)), key=version_key)
    latest = releases[-1] if releases else None

    def excludes(commit):
        cfg = {}
        t = git.tree(commit)
        if 'template.json' in t:
            cfg = json.loads(git.blob(t['template.json']).decode('utf-8-sig'))
        return [p for p in list(cfg.get('exclude') or []) + list((lock or {}).get('skip') or []) + ['template.lock.json'] if p]

    def excluded(path, patterns):
        return any(fnmatch.fnmatchcase(path.lower(), p.lower()) for p in patterns)

    def local_blobs(paths):
        """Local file -> blob sha (normalised by .gitattributes, written to the object store so it can be merged)."""
        existing = [p for p in paths if os.path.isfile(os.path.join(root, p))]
        if not existing:
            return {}
        r = subprocess.run(['git', '-c', 'core.safecrlf=false', '-C', root, 'hash-object', '-w', '--stdin-paths'],
                           input='\n'.join(existing).encode('utf-8') + b'\n', stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode:
            raise ToolError('git hash-object failed: ' + r.stderr.decode('utf-8', 'replace'))
        shas = r.stdout.decode().split()
        return dict(zip(existing, shas))

    today = datetime.date.today().isoformat()

    # -Adopt: which template commit is this game closest to?
    if a.Adopt:
        if a.Base:
            base_sha = git.resolve(a.Base)
        else:
            commits = git.lines('rev-list', '--first-parent', '-n', '400', 'refs/template/heads/' + branch)
            trees = [(c, git.tree(c)) for c in commits]
            excl = excludes(commits[0])
            every = sorted(set(p for _, t in trees for p in t if not excluded(p, excl)))
            local = local_blobs(every)
            scores = []
            for c, t in trees:
                paths = [p for p in t if not excluded(p, excl)]
                match = sum(1 for p in paths if local.get(p) == t[p])
                scores.append((match, len(paths), c))
            best = sorted(scores, key=lambda s: -s[0])[:3]          # stable: ties keep the newest first
            say('Closest template commits (files identical / files in that commit):')
            for match, total, c in best:
                say('  %-14s %4d / %-4d %s' % (label(c), match, total, git.out('log', '-1', '--format=%s', c).strip()))
            base_sha = best[0][2]
        new_lock = {'repo': repo, 'branch': branch, 'version': label(base_sha), 'commit': base_sha, 'synced': today,
                    'skip': [s for s in ((lock or {}).get('skip') or []) if s]}
        if dry:
            say('What if: write template.lock.json at %s' % new_lock['version'])
        else:
            write_lock(lock_path, new_lock)
            say('Adopted: template.lock.json records %s (%s). Now sync: ./tools/template_sync -WhatIf' % (new_lock['version'], base_sha))
        return 0

    if not lock:
        raise ToolError('No template.lock.json in %s. Run once with -Adopt (it finds the template commit this game '
                        'was made from), then sync.' % root)
    base_sha = git.resolve(lock['commit'])
    target = a.Ref or a.Version or latest or branch
    target_sha = git.resolve(target)
    target_label = label(target_sha)

    if a.Check:
        say('This game: template %s (synced %s). Newest release: %s.' % (lock.get('version'), lock.get('synced'), latest or 'none yet'))
        if base_sha == target_sha:
            say('Up to date.')
            return 0
        say('Template changes since %s, up to %s:' % (lock.get('version'), target_label))
        for l in git.lines('log', '--oneline', '--no-decorate', '%s..%s' % (base_sha, target_sha)):
            say('  ' + l)
        say('Release notes: CHANGELOG.md in the template. Sync: ./tools/template_sync')
        return 0

    if base_sha == target_sha:
        say('Already at %s.' % target_label)
        return 0
    if git.out('merge-base', '--is-ancestor', target_sha, base_sha, raw=True, ok_fail=True).returncode == 0:
        raise ToolError("The game is already past %s (it's at %s). Pick a newer -Version or -Ref." % (target_label, lock.get('version')))
    if not a.Force and not dry and git.out('status', '--porcelain').strip():
        raise ToolError('Uncommitted changes in %s. Commit or stash them first, so the sync is its own diff (or pass -Force).' % root)

    # plan
    base_tree = git.tree(base_sha)
    new_tree = git.tree(target_sha)
    excl = excludes(target_sha)
    history = {}          # path -> every blob the template ever had there (up to the target)
    for c in git.lines('rev-list', '-n', '400', target_sha):
        for p, sha in git.tree(c).items():
            history.setdefault(p, set()).add(sha)
    # files the template removed go first, so a new file can take the place of a removed folder
    # (tools/mockup/ became the tools/mockup launcher)
    # the engine (template.json "engine": the tools) isn't merged: install_tools.py installs it, git-ignored
    tmp_inst = tempfile.mkdtemp(prefix='template_install_')
    installer = load_installer(git, target_sha, tmp_inst)
    engine = []
    if installer:
        engine = installer.engine_patterns(root, target_sha)[0] + installer.engine_patterns(root, base_sha)[0]
        try:                                    # refuse before touching anything if engine files were edited
            installer.install(root, target_sha, old_commit=base_sha, force=a.Force, dry=True)
        except installer.InstallError as e:
            shutil.rmtree(tmp_inst, ignore_errors=True)
            raise ToolError(str(e))
    paths = sorted((p for p in set(base_tree) | set(new_tree) if not excluded(p, excl) and not excluded(p, engine)),
                   key=lambda p: (p in new_tree, p))
    local = local_blobs(paths)

    execs = git.executables(target_sha)
    written = []
    report = {k: [] for k in ('updated', 'added', 'removed', 'merged', 'conflict', 'kept', 'note')}
    tmp = tempfile.mkdtemp(prefix='template_sync_')

    def write_blob(path, sha):
        if dry:
            return
        full = os.path.join(root, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        if os.path.isdir(full):
            raise ToolError("The template's new %s would replace the folder %s, which still holds files: move them, then "
                            "git checkout -- . to undo this partial sync and run it again." % (path, path))
        with open(full, 'wb') as f:
            f.write(git.blob(sha))
        written.append(path)

    try:
        for p in paths:
            b, t, l = base_tree.get(p), new_tree.get(p), local.get(p)
            pristine = bool(l) and (l == b or l in history.get(p, ()))
            if l and l == t:
                continue
            if not l:
                if not t:
                    continue
                if not b:
                    write_blob(p, t)
                    report['added'].append(p)
                    continue
                if t != b:
                    report['note'].append('%s (you deleted it; the template changed it: left deleted. Its new version: '
                                          'git show %s:%s in the template)' % (p, target_label, p))
                continue
            if not t:
                if pristine:
                    if not dry:
                        os.remove(os.path.join(root, p))
                        d = os.path.dirname(os.path.join(root, p))     # drop folders it leaves empty
                        while os.path.normcase(os.path.abspath(d)) != os.path.normcase(os.path.abspath(root)) and not os.listdir(d):
                            os.rmdir(d)
                            d = os.path.dirname(d)
                    report['removed'].append(p)
                elif b:
                    report['kept'].append('%s (the template deleted it; you changed it)' % p)
                continue
            if pristine:
                write_blob(p, t)
                report['updated'].append(p)
                continue
            if t == b:
                continue            # only you changed it
            # both sides changed: three-way merge
            ours, theirs = git.blob(l), git.blob(t)
            base_bytes = git.blob(b) if b else b''
            if is_binary(ours) or is_binary(theirs):
                if not dry:
                    with open(os.path.join(root, p + '.template'), 'wb') as f:
                        f.write(theirs)
                report['conflict'].append("%s (binary: yours kept, the template's is %s.template)" % (p, p))
                continue
            o, bf, tf = (os.path.join(tmp, n) for n in ('ours', 'base', 'theirs'))
            for path, data in ((o, ours), (bf, base_bytes), (tf, theirs)):
                with open(path, 'wb') as f:
                    f.write(data)
            r = subprocess.run(['git', 'merge-file', '-L', 'yours', '-L', 'template %s' % lock.get('version'),
                                '-L', 'template %s' % target_label, o, bf, tf])
            n = r.returncode
            if n < 0 or n > 127:
                raise ToolError('git merge-file failed on %s' % p)
            if not dry:
                shutil.copyfile(o, os.path.join(root, p))
            if n > 0:
                report['conflict'].append('%s (%d conflict%s)' % (p, n, 's' if n > 1 else ''))
            else:
                report['merged'].append(p)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    engine_rep = None
    if installer:
        try:
            engine_rep = installer.install(root, target_sha, old_commit=base_sha, force=a.Force, dry=dry)
        except installer.InstallError as e:
            raise ToolError(str(e))
        finally:
            shutil.rmtree(tmp_inst, ignore_errors=True)

    say('')
    say('Template %s -> %s%s' % (lock.get('version'), target_label, ' (what if: nothing written)' if dry else ''))
    titles = [('updated', 'updated (unchanged by you)', 'green'), ('added', 'added', 'green'), ('removed', 'removed', 'green'),
              ('merged', 'merged cleanly (both changed)', 'green'), ('conflict', 'CONFLICTS: resolve the <<<<<<< markers', 'red'),
              ('kept', 'kept yours', 'yellow'), ('note', 'notes', 'yellow')]
    for k, title, colour in titles:
        if report[k]:
            say('%s (%d):' % (title, len(report[k])), colour)
            for x in report[k]:
                say('  ' + x)
    if engine_rep:
        installer.summary(engine_rep, say=say, dry=dry)
    if dry:
        return 0
    # executables (the bash launchers) keep their mode: chmod here, and in git's index where the file system
    # doesn't record it (Windows), so they arrive executable on macOS and Linux
    exe = [p for p in written if p in execs]
    if exe:
        for p in exe:
            full = os.path.join(root, p)
            os.chmod(full, os.stat(full).st_mode | 0o111)
        if git.out('config', '--get', 'core.fileMode', raw=True, ok_fail=True).stdout.decode().strip() == 'false':
            git.out('add', '--chmod=+x', '--', *exe)
            say('Staged %d executable launcher%s with +x (this file system does not keep the mode).' % (len(exe), '' if len(exe) == 1 else 's'))
    write_lock(lock_path, {'repo': repo, 'branch': branch, 'version': target_label, 'commit': target_sha, 'synced': today,
                           'skip': [s for s in (lock.get('skip') or []) if s]})
    say('')
    say('Next: read the template\'s CHANGELOG.md for %s, %sreview git diff, run ./tests/run_tests, then commit '
        '("Sync with the godot-ai template %s").' % (target_label, 'resolve the conflicts, ' if report['conflict'] else '', target_label))
    return 0


if __name__ == '__main__':
    run(main)
