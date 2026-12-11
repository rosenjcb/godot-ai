"""mockup: render a mock-up (mockups/<name>.json) to mockups/<name>.png: pilot art at scale 1 with the real
characters, seen through the game's camera. The pilot step of docs/pilot.spec.md. Needs a display (Godot
can't render headless); the scene is tools/mockup_scene/.

Usage:
  ./tools/mockup props_pilot
  ./tools/mockup props_pilot -Out /tmp/shot.png
"""
import os
import re

import _cli
from _common import ROOT, ToolError, find_godot, godot_lines, godot_quiet, read_json, run


def main(argv):
    a = _cli.parse(argv, {'Name': (_cli.STR, None), 'Out': (_cli.STR, None), 'Godot': (_cli.STR, None)},
                   positional=['Name'], doc=__doc__)
    if not a.Name:
        raise _cli.UsageError('the mock-up name is required: ./tools/mockup <name>')
    g = find_godot(a.Godot)
    layout = os.path.join(ROOT, 'mockups', a.Name + '.json')
    if not os.path.isfile(layout):
        raise ToolError('no layout %s' % layout)
    out = os.path.abspath(a.Out) if a.Out else os.path.join(ROOT, 'mockups', a.Name + '.png')
    size = (read_json(layout) or {}).get('size')
    res = '%dx%d' % (size[0], size[1]) if size else '1600x900'
    godot_quiet([g, '--headless', '--path', ROOT, '--import'])          # register MockupBuilder and new sheets
    before = os.path.getmtime(out) if os.path.exists(out) else None
    godot_lines([g, '--path', ROOT, '--resolution', res, '--script', 'res://tools/mockup_scene/mockup.gd', '--', layout, out],
                lambda l: re.search('mockup|error', l, re.I))
    if not os.path.isfile(out) or os.path.getmtime(out) == before:
        raise ToolError('mockup failed: %s was not written' % out)


if __name__ == '__main__':
    run(main)
