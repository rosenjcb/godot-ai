"""fetch_spec_assets: pull the PixelLab assets a spec lists in its frontmatter `resource_ids`
(format: tools/py/_spec_assets.py). Characters go through fetch_character (by the folder the manifest
records for that id; -Folder names a character that isn't recorded yet). Prop ids and sheets re-run
fetch_pixellab, which rebuilds every sheet incrementally from cache, so only missing images download.

Usage:
  ./tools/fetch_spec_assets -Spec characters/enemies/enemy.spec.md
  ./tools/fetch_spec_assets -Spec characters/npcs/npc.spec.md -WhatIf     # just list what it would fetch
"""
import os

import _cli
from _common import ROOT, ToolError, run, say
import _spec_assets as sa
import fetch_character
import fetch_pixellab


def main(argv):
    a = _cli.parse(argv, {'Spec': (_cli.STR, None), 'Folder': (_cli.STR, None), 'WhatIf': (_cli.FLAG, False)},
                   positional=['Spec'], doc=__doc__)
    if not a.Spec:
        raise _cli.UsageError('-Spec <file> is required')
    spec = os.path.abspath(a.Spec)
    if not os.path.isfile(spec):
        raise ToolError('no spec %s' % a.Spec)
    man = sa.Manifests(ROOT)
    ids = sa.ids_of(sa.read_frontmatter(spec))
    if not ids:
        raise ToolError('%s has no resource_ids' % a.Spec)
    props = False
    for i in ids:
        kind, _, val = i.partition(':')
        if kind == 'character':
            f = man.folder_of(val)
            target = f or a.Folder
            if a.WhatIf:
                say('What if: fetch character %s -> anims/%s' % (val, target))
                continue
            if f:
                fetch_character.fetch(folder=f)
            elif a.Folder:
                fetch_character.fetch(folder=a.Folder, cid=val)
            else:
                raise ToolError("character %s isn't in anims/pixellab.json; pass -Folder <Name> to add it" % val)
        else:
            problem = sa.check_id(i, man)
            if problem:
                raise ToolError(problem)
            props = True
            say('prop %s (props/pixellab.json)' % i)
    if props:
        if a.WhatIf:
            say('What if: fetch_pixellab (props/pixellab.json)')
        else:
            fetch_pixellab.main([])


if __name__ == '__main__':
    run(main)
