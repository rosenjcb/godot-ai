"""build_spriteframes: build a Godot 4 SpriteFrames resource (<Character>/sprite_frames.tres) from a
character folder.

Expected layout (the same layout the character-export zip uses, see docs/animation-pipeline.md):
  <Character>/
    metadata.json                         (optional)
    rotations/<direction>.png             -> animation "idle_<direction>"   (1 frame; an animation folder
                                             named Idle replaces the still in the directions it has)
    animations/<Anim>/<direction>/frame_000.png ...
                                          -> animation "<anim>_<direction>" (lowercase)
    animations/<Anim>/<direction>/frames.json   (optional per-frame timing: { "delays_ms": [...] })

Usage:
  ./tools/build_spriteframes -Character anims/Hero [-Fps 12] [-Out <file>]
"""
import os

import _cli
from _common import ToolError, fmt, listdir, num, project_root_above, read_json, run, say, to_res, write_text


def build(char_dir, fps=10.0, out=None, quiet=False):
    char_dir = os.path.abspath(char_dir)
    if not os.path.isdir(char_dir):
        raise ToolError('no folder %s' % char_dir)
    root = project_root_above(char_dir)
    exts = []

    def add_tex(p):
        exts.append(to_res(p, root))
        return len(exts)

    anims = []
    rot = os.path.join(char_dir, 'rotations')
    for name in listdir(rot, dirs=False, suffix='.png'):
        anims.append({'name': 'idle_' + name[:-4].lower(), 'speed': 5.0,
                      'frames': [(add_tex(os.path.join(rot, name)), 1.0)]})
    anim_root = os.path.join(char_dir, 'animations')
    for anim in listdir(anim_root, dirs=True):
        for d in listdir(os.path.join(anim_root, anim), dirs=True):
            dd = os.path.join(anim_root, anim, d)
            pngs = [n for n in listdir(dd, dirs=False, suffix='.png') if n.startswith('frame_')]
            if not pngs:
                continue
            speed = float(fps)
            durations = [1.0] * len(pngs)
            meta = read_json(os.path.join(dd, 'frames.json'))
            if meta and len(meta.get('delays_ms') or []) == len(pngs):
                delays = meta['delays_ms']
                avg = sum(delays) / float(len(delays))
                speed = round(1000 / avg, 3)        # 1 / average delay; durations keep uneven timing
                durations = [round(x / avg, 4) for x in delays]
            anims.append({'name': '%s_%s' % (anim.lower(), d.lower()), 'speed': speed,
                          'frames': [(add_tex(os.path.join(dd, p)), durations[i]) for i, p in enumerate(pngs)]})
    # an animated idle replaces the still for its directions (last wins: animations come after the stills)
    seen = set()
    kept = []
    for a in reversed(anims):
        if a['name'] in seen:
            continue
        seen.add(a['name'])
        kept.insert(0, a)
    anims = kept
    if not anims:
        raise ToolError('Nothing found under %s (need rotations/ and/or animations/)' % char_dir)

    lines = ['[gd_resource type="SpriteFrames" format=3]', '']
    lines += ['[ext_resource type="Texture2D" path="%s" id="%d"]' % (p, i + 1) for i, p in enumerate(exts)]
    lines += ['', '[resource]']
    strs = []
    for a in anims:
        fs = ', '.join('{\n"duration": %s,\n"texture": ExtResource("%d")\n}' % (fmt(dur, 1, 4), tid) for tid, dur in a['frames'])
        strs.append('{\n"frames": [%s],\n"loop": true,\n"name": &"%s",\n"speed": %s\n}' % (fs, a['name'], fmt(a['speed'], 1, 3)))
    lines.append('animations = [%s]' % ', '.join(strs))
    out = out or os.path.join(char_dir, 'sprite_frames.tres')
    write_text(out, '\n'.join(lines) + '\n')
    if not quiet:
        say('Wrote ' + to_res(out, root))
        for a in anims:
            say('  %-24s %3d frames  %s fps' % (a['name'], len(a['frames']), num(a['speed'])))
    return out


def main(argv):
    a = _cli.parse(argv, {'Character': (_cli.STR, None), 'Fps': (_cli.FLOAT, 10.0), 'Out': (_cli.STR, None)},
                   positional=['Character'], doc=__doc__)
    if not a.Character:
        raise _cli.UsageError('-Character <folder> is required')
    build(a.Character, a.Fps, a.Out)


if __name__ == '__main__':
    run(main)
