"""fit_collision: fit every character's collision capsule to its art, check that nothing drifted, and draw a
preview sheet of every collision box over its sprite (docs/collision.spec.md).

Rules live in props/collision.json (one per asset: sprite or footprint). Props in levels get their boxes when
the level generator runs (tools/gen_<level>.py via tools/py/level_kit.py); this tool fits the hand-made
character scenes (characters/**/*.tscn): the CollisionShape2D that is a direct child of the body gets a
CapsuleShape2D filling the box measured from anims/<Name>/rotations.

Usage:
  ./tools/fit_collision            # fit every character scene and write props/_preview/collision_sheet.png
  ./tools/fit_collision -Check     # change nothing; list scenes whose capsule doesn't match (exit 1)
  ./tools/fit_collision -Scene characters/npcs/shopkeeper.tscn
  ./tools/fit_collision -NoPreview
"""
import math
import os
import re

import _cli
import _collision as col
from _common import ROOT, ToolError, fmt, from_res, read_json, rel, run, say, sort_culture, walk_files
from _png import Img


def F(v):
    return fmt(v, 1, 4)


def fit_scene(path, check):
    """Returns (status, summary) or None when the scene isn't a character."""
    r = rel(path)
    with open(path, 'rb') as f:
        text = f.read().decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in text else '\n'
    blocks = re.split(r'(?m)^(?=\[)', text)
    sf = re.search(r'\[ext_resource type="SpriteFrames" path="res://(anims/[^/"]+)/sprite_frames\.tres" id="([^"]+)"\]', text)
    if not sf:
        return None
    anims = sf.group(1)
    sprite_i = shape_i = -1
    for i, b in enumerate(blocks):
        if re.match(r'^\[node name="[^"]+" type="AnimatedSprite2D" parent="\."', b):
            sprite_i = i
        if re.match(r'^\[node name="[^"]+" type="CollisionShape2D" parent="\."', b):
            shape_i = i
    if sprite_i < 0 or shape_i < 0:
        return None
    if re.search(r'(?m)^scale = ', blocks[sprite_i]):
        raise ToolError('%s : the sprite is scaled; characters are drawn at scale 1' % r)
    off = re.search(r'(?m)^offset = Vector2\(([-\d.]+), ([-\d.]+)\)', blocks[sprite_i])
    ox = float(off.group(1)) if off else 0.0
    oy = float(off.group(2)) if off else 0.0

    box = col.character_box(anims, ox, oy)
    cap = col.capsule_for(box)
    sm = re.search(r'(?m)^shape = SubResource\("([^"]+)"\)', blocks[shape_i])
    shape_id = sm.group(1) if sm else ''
    sub_i = -1
    for i, b in enumerate(blocks):
        if re.match(r'^\[sub_resource type="\w+" id="%s"\]' % re.escape(shape_id), b):
            sub_i = i
    if sub_i < 0:
        raise ToolError('%s : shape %s not found' % (r, shape_id))

    # the capsule and the node as they should be
    sub = '[sub_resource type="CapsuleShape2D" id="%s"]%s' % (shape_id, nl) + 'radius = %s%s' % (F(cap['Radius']), nl) + \
          'height = %s%s%s' % (F(cap['Height']), nl, nl)
    parts = re.split(r'\r?\n', blocks[shape_i], 1)
    header, rest = parts[0], (parts[1] if len(parts) > 1 else '')
    kept = [l for l in re.split(r'\r?\n', rest) if not re.match(r'^(position|rotation|shape) = ', l)]
    while kept and kept[-1] == '':
        kept.pop()
    lines = [header]
    if cap['Rotation'] != 0:
        lines.append('rotation = 1.5707964')
    lines.append('position = Vector2(%s, %s)' % (F(box['X']), F(box['Y'])))
    lines += kept
    lines.append('shape = SubResource("%s")' % shape_id)
    node = nl.join(lines) + nl + nl

    blocks[sub_i] = sub
    blocks[shape_i] = node
    new = ''.join(blocks)
    summary = '%s (%s, %s): box %s x %s at (%s, %s)' % (r, anims, col.rule(anims).get('mode'), F(box['W']), F(box['H']), F(box['X']), F(box['Y']))
    if new != text:
        if check:
            return ('drift', summary)
        with open(path, 'wb') as f:
            f.write(new.encode('utf-8'))
        return ('fitted', summary)
    return ('ok', summary)


def preview():
    catalog = read_json(os.path.join(ROOT, 'props/catalog.json'), {}) or {}
    Z, PAD, LABEL = 2, 8, 14
    cells = []
    for key in sort_culture(col.rules().keys()):
        if key.startswith('anims/'):
            png = os.path.join(ROOT, key, 'rotations', 'south.png')
            if not os.path.isfile(png):
                continue
            img = col.load_image(png)
            fw, fh = img.width, img.height
            b = col.character_box(key, 0, 0)       # frame pixels: offset 0, origin at the frame centre
            cells.append({'label': key[len('anims/'):], 'img': img, 'src': (0, 0, fw, fh), 'box': b, 'ox': fw / 2.0, 'oy': fh / 2.0,
                          'op': col.opaque_rect(png)})
        else:
            e = catalog.get(key)
            if not e:
                continue
            png = from_res(e['sheet'])
            img = col.load_image(png)
            fw, fh = int(e['frame_width']), int(e['frame_height'])
            for fr in range(int(e['frames'])):
                cells.append({'label': '%s#%d' % (key, fr), 'img': img, 'src': (fr * fw, 0, fw, fh), 'box': col.prop_box(catalog, key, fr),
                              'ox': fw / 2.0, 'oy': float(fh), 'op': col.opaque_rect(png, fr * fw, 0, fw, fh)})
    if not cells:
        say('preview: no collision rules with art yet')
        return
    cell_w = max(c['src'][2] for c in cells) * Z + 2 * PAD
    cell_h = max(c['src'][3] for c in cells) * Z + 2 * PAD + LABEL
    cols = max(1, int(math.floor(1800 / cell_w)))
    rows = int(math.ceil(len(cells) / float(cols)))
    sheet = Img(cols * cell_w, rows * cell_h)
    sheet.clear(58, 60, 66, 255)
    for i, c in enumerate(cells):
        x0 = (i % cols) * cell_w + PAD
        y0 = (i // cols) * cell_h + PAD + LABEL
        sx, sy, sw, sh = c['src']
        sheet.text(x0, y0 - LABEL, c['label'], (255, 255, 255, 255), 2)
        sheet.draw(c['img'], x0, y0, sx, sy, sw, sh, sw * Z, sh * Z)
        op = c['op']
        sheet.rect(x0 + op[0] * Z, y0 + op[1] * Z, op[2] * Z, op[3] * Z, (255, 255, 255, 160), 1, True)
        b = c['box']
        bx = (b['X'] - b['W'] / 2 + c['ox']) * Z
        by = (b['Y'] - b['H'] / 2 + c['oy']) * Z
        sheet.rect(int(round(x0 + bx)), int(round(y0 + by)), int(round(b['W'] * Z)), int(round(b['H'] * Z)), (255, 60, 60, 255), 2, False)
    out = os.path.join(ROOT, 'props/_preview/collision_sheet.png')
    sheet.save(out)
    say('preview: %s (red = collision box, dashed = opaque pixels)' % out.replace('\\', '/'))


def main(argv):
    a = _cli.parse(argv, {'Scene': (_cli.STR, None), 'Check': (_cli.FLAG, False), 'NoPreview': (_cli.FLAG, False)}, doc=__doc__)
    if a.Scene:
        p = a.Scene if os.path.isabs(a.Scene) else os.path.join(ROOT, a.Scene)
        if not os.path.isfile(p):
            raise ToolError('no scene %s' % a.Scene)
        scenes = [p]
    else:
        scenes = walk_files(os.path.join(ROOT, 'characters'), '.tscn')
    bad = []
    for s in scenes:
        res = fit_scene(s, a.Check)
        if not res:
            continue
        status, summary = res
        if status == 'drift':
            bad.append(summary)
        else:
            say('%-7s %s' % (status, summary))
    if a.Check and bad:
        for b in bad:
            say('DRIFT   ' + b, 'red')
        say('run ./tools/fit_collision to fit them')
        return 1
    if a.Check or a.NoPreview:
        return 0
    preview()
    return 0


if __name__ == '__main__':
    run(main)
