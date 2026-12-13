"""check_pixellab_project: every PixelLab asset the game uses belongs to the game (docs/pixellab-project.spec.md).

Checks art/pixellab_project.json (name, folder_id, tag) and that every entry of anims/pixellab.json and
props/pixellab.json has "project": "<this game's tag>". The tools have no PixelLab API key, so this check
is offline: filing assets in the folder (add_to_project) and tagging them (update_character_tags,
update_object_tags) are MCP calls the skills make. -List prints those calls for every manifest asset.

Usage:
  ./tools/check_pixellab_project            # check; exit 1 on a problem
  ./tools/check_pixellab_project -List      # the PixelLab assets the manifests use, and the MCP calls that file and tag them
  ./tools/check_pixellab_project -Fix       # write this game's "project" on every manifest entry (after the MCP calls)
Options: -Root <project>
"""
import os

import _cli
import _project as pp
from _common import ROOT, read_json, run, say, write_json


def main(argv):
    a = _cli.parse(argv, {'Fix': (_cli.FLAG, False), 'List': (_cli.FLAG, False), 'Root': (_cli.STR, None)}, doc=__doc__)
    root = os.path.abspath(a.Root or ROOT)
    ident = pp.load(root)
    entries = pp.entries(root)
    if ident is None:
        if not entries:
            say('No %s and nothing in the manifests yet: nothing to check' % pp.PATH)
            return 0
        say('No %s: this game has no PixelLab identity yet. Set it up (setup-project skill, step "PixelLab project"), '
            'then backfill (docs/pixellab-project.spec.md, Backfill).' % pp.PATH, 'red')
        return 1
    problems = pp.identity_problems(ident)
    if problems:
        for p in problems:
            say(p, 'red')
        return 1
    tag, folder = ident['tag'], ident['folder_id']

    if a.List:
        assets = pp.pixellab_assets(root)
        say('%d PixelLab assets in the manifests of %s (folder %s, tag %s):' % (len(assets), ident['name'], folder, tag))
        for i, kind, label in assets:
            say('  %-9s %s  %s' % (kind, i, label))
        say('\nFor each: add_to_project(project_id="%s", asset_id=<id>); then, for characters and objects, read its tags '
            '(list_characters/list_objects) and set them to the old ones plus "%s" and "in-game", without "pilot" or "unused" '
            '(update_character_tags / update_object_tags replace the whole set). Jobs: file them if add_to_project takes '
            'the id; skip one it refuses.' % (folder, tag))

    if a.Fix:
        changed = 0
        for path in pp.MANIFESTS:
            full = os.path.join(root, path)
            man = read_json(full, None)
            if not man:
                continue
            for v in man.values():
                for e in (v if isinstance(v, list) else [v]):
                    if isinstance(e, dict) and e.get('project') != tag:
                        e['project'] = tag
                        changed += 1
            write_json(full, man)
        say('Set "project": "%s" on %d manifest entries' % (tag, changed))
        entries = pp.entries(root)

    bad = [(m, label, pp.entry_problem(e, tag)) for m, label, e in entries if pp.entry_problem(e, tag)]
    if bad:
        say('PixelLab project check failed (%d):' % len(bad), 'red')
        for m, label, p in bad:
            say('  %s: %s: %s' % (m, label, p))
        say('File and tag them on PixelLab (./tools/check_pixellab_project -List), then -Fix.')
        return 1
    say('PixelLab project check OK (%s, %d manifest entries)' % (tag, len(entries)))
    return 0


if __name__ == '__main__':
    run(main)
