"""measure_anchor: find where a character's feet sit in its frames and print the AnimatedSprite2D offset
that puts the node origin at the feet (offset.y = canvas_center - feet_y).

The frames the game plays decide the anchor: idle and walk. PixelLab template animations are often drawn
a few px higher on the canvas than the rotations (8-13 px seen on v3-reference characters), so measuring
the stills would leave the animated sprite floating above its shadow. Other animations come next (but not
attacks and falls, which crouch or reach down), and the rotations only when there is no animation yet.

Usage:
  ./tools/measure_anchor -Character anims/Hero [-MaxFrames 64]
"""
import os
import re

import _cli
from _common import ToolError, run, say
from _png import Img


def _frames(char_dir):
    """Every animation frame, in the order the PowerShell tool listed them (folders A-Z, then files)."""
    out = []
    for d, dirs, files in os.walk(os.path.join(char_dir, 'animations')):
        dirs.sort(key=str.upper)
        out.extend(os.path.join(d, f) for f in sorted(files, key=str.upper) if re.match(r'(?i)^frame_.*\.png$', f))
    return out


def measure(char_dir, max_frames=64, quiet=False):
    char_dir = os.path.abspath(char_dir)
    every = _frames(char_dir)
    rel = lambda p: os.path.relpath(p, char_dir).replace('\\', '/')
    pngs = [p for p in every if re.match(r'^animations/(Idle|Walk)/', rel(p), re.I)]
    if not pngs:
        pngs = [p for p in every if not re.match(r'^animations/(Attack\w*|Fall)/', rel(p), re.I)]
    if not pngs:
        rot = os.path.join(char_dir, 'rotations')
        pngs = [os.path.join(rot, n) for n in sorted(os.listdir(rot), key=str.upper) if n.lower().endswith('.png')] if os.path.isdir(rot) else []
    pngs = pngs[:max_frames]
    if not pngs:
        raise ToolError('No PNGs under %s' % char_dir)
    feet = []
    w = h = 0
    for p in pngs:
        img = Img.load(p)
        w, h = img.width, img.height
        x, y, rw, rh = img.opaque_rect()
        if rw > 0:
            feet.append(y + rh - 1)          # the lowest row with any non-transparent pixel
    if not feet:
        raise ToolError('No opaque pixels in the frames of %s' % char_dir)
    feet_y = sorted(feet)[len(feet) // 2]       # median, robust to a raised foot
    offset_y = round(h / 2) - feet_y
    if not quiet:
        say('canvas %dx%d, feet at y=%d (median of %d frames)' % (w, h, feet_y, len(feet)))
        say('AnimatedSprite2D offset = Vector2(0, %d)' % offset_y)
    return {'Width': w, 'Height': h, 'FeetY': feet_y, 'OffsetY': offset_y}


def main(argv):
    a = _cli.parse(argv, {'Character': (_cli.STR, None), 'MaxFrames': (_cli.INT, 64)}, positional=['Character'], doc=__doc__)
    if not a.Character:
        raise _cli.UsageError('-Character <folder> is required')
    measure(a.Character, a.MaxFrames)


if __name__ == '__main__':
    run(main)
