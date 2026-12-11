"""template_release: publish a template release (maintainers of the template only; docs/template-sync.md).
Games sync to releases with tools/template_sync.

1. Checks: this is the template (no template.lock.json), on the release branch, clean, up to date with
   origin, and the version is newer than the last release.
2. Runs the tests and the pre-commit checks (skip with -SkipTests).
3. Renames CHANGELOG.md's "## Unreleased" section to "## vX.Y.Z (date)", adds a fresh empty Unreleased
   section, commits "Release vX.Y.Z".
4. Tags vX.Y.Z (annotated, with the changelog section as its message), pushes the branch and tag.
5. Creates the GitHub release with the same notes if the gh CLI is installed and logged in; otherwise
   prints the URL to create it by hand. The tag alone is enough for syncing.

Usage:
  ./tools/template_release -Version v1.1.0 -WhatIf   # show what it would do
  ./tools/template_release -Version v1.1.0
"""
import datetime
import os
import re
import shutil
import subprocess
import tempfile

import _cli
from _common import ROOT, ToolError, read_json, run, say
import check_brainstorms
import check_spec_assets
import run_tests


def git(*args):
    r = subprocess.run(['git', '-C', ROOT] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode:
        raise ToolError('git %s failed: %s' % (' '.join(args), r.stderr.decode('utf-8', 'replace').strip()))
    return r.stdout.decode('utf-8', 'replace').strip()


def vkey(tag):
    return tuple(int(x) for x in tag.lstrip('vV').split('.'))


def main(argv):
    a = _cli.parse(argv, {'Version': (_cli.STR, None), 'SkipTests': (_cli.FLAG, False), 'WhatIf': (_cli.FLAG, False)},
                   positional=['Version'], doc=__doc__)
    version = a.Version or ''
    if not re.match(r'^v?\d+\.\d+\.\d+$', version):
        raise _cli.UsageError('-Version X.Y.Z (or vX.Y.Z) is required')
    if os.path.exists(os.path.join(ROOT, 'template.lock.json')):
        raise ToolError('This is a game made from the template (it has template.lock.json). Releases are made in the template repo.')
    cfg = read_json(os.path.join(ROOT, 'template.json'), {}) or {}
    branch = cfg.get('branch') or 'main'
    if git('rev-parse', '--abbrev-ref', 'HEAD') != branch:
        raise ToolError('Release from %s.' % branch)
    if git('status', '--porcelain'):
        raise ToolError('Uncommitted changes: commit them first.')
    git('fetch', '--quiet', '--tags', 'origin')
    if git('rev-parse', 'HEAD') != git('rev-parse', 'origin/' + branch):
        raise ToolError("%s isn't the same as origin/%s: pull or push first." % (branch, branch))
    tags = sorted((t for t in git('tag', '--list').splitlines() if re.match(r'^v?\d+\.\d+\.\d+$', t)), key=vkey)
    if tags and vkey(version) <= vkey(tags[-1]):
        raise ToolError("%s isn't newer than the last release, %s." % (version, tags[-1]))

    # the release notes: the Unreleased section
    cl_path = os.path.join(ROOT, 'CHANGELOG.md')
    with open(cl_path, encoding='utf-8-sig') as f:
        cl = f.read().replace('\r\n', '\n')
    m = re.search(r'(?ms)^## Unreleased[ \t]*\n(.*?)(?=^## |\Z)', cl)
    if not m:
        raise ToolError('CHANGELOG.md has no "## Unreleased" section.')
    notes = m.group(1).strip()
    if not notes:
        raise ToolError('The Unreleased section of CHANGELOG.md is empty: write what changed (and what games must do after syncing) first.')

    if not a.SkipTests:
        say('Running the tests and checks')
        if run_tests.run_tests():
            raise ToolError('Tests failed.')
        if check_spec_assets.main([]):
            raise ToolError('Spec asset check failed.')
        if check_brainstorms.main([]):
            raise ToolError('Brainstorm check failed.')

    date = datetime.date.today().isoformat()
    new_cl = cl[:m.start()] + '## Unreleased\n\n## %s (%s)\n\n%s\n\n' % (version, date, notes) + cl[m.end():]
    if a.WhatIf:
        say('What if: commit, tag, push and publish %s from %s, notes:\n%s\n' % (version, branch, notes))
        return 0

    with open(cl_path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(new_cl)
    git('add', 'CHANGELOG.md')
    git('commit', '--quiet', '-m', 'Release ' + version)
    fd, notes_file = tempfile.mkstemp(suffix='.md')
    os.close(fd)
    try:
        with open(notes_file, 'w', encoding='utf-8', newline='\n') as f:
            f.write('%s\n\n%s\n' % (version, notes))
        git('tag', '-a', version, '-F', notes_file)
        git('push', '--quiet', 'origin', branch, version)
        say('Pushed %s.' % version)
        repo = re.sub(r'^https://github\.com/', '', re.sub(r'\.git$', '', cfg.get('repo') or ''))
        if shutil.which('gh'):
            with open(notes_file, 'w', encoding='utf-8', newline='\n') as f:
                f.write(notes + '\n')
            r = subprocess.run(['gh', 'release', 'create', version, '--repo', repo, '--title', version, '--notes-file', notes_file, '--verify-tag'])
            if r.returncode:
                say('WARNING: gh release create failed; the tag is pushed, so games can sync. Create the release page by hand: '
                    'https://github.com/%s/releases/new?tag=%s' % (repo, version), 'yellow')
        else:
            say("gh isn't installed: the tag is pushed, so games can sync. For a release page: https://github.com/%s/releases/new?tag=%s" % (repo, version))
    finally:
        os.remove(notes_file)
    return 0


if __name__ == '__main__':
    run(main)
