"""Collision boxes measured from the art (docs/collision.spec.md).

Every collision shape of a prop or character comes from its rule in props/collision.json and the opaque
pixels of its frame, never from numbers typed into a generator or a scene:
  sprite    : the box is the opaque rectangle of the frame (snug to the whole graphic)
  footprint : as wide as the opaque pixels, `depth` px deep, ending at the opaque bottom (the floor patch it
              stands on; you can walk behind its upper part)

prop_box(catalog, key, frame)       the box of a catalog prop frame, in node coordinates (origin = base centre)
character_box(anims_dir, ox, oy)    the box of a character (median over its 8 idle rotations), in node coordinates
capsule_for(box)                    a CapsuleShape2D (radius, height, rotation) that fills a box
Boxes are dicts: X, Y (centre), W, H.
"""
import math
import os

from _common import ROOT, ToolError, from_res, read_json
from _png import Img

_images = {}
_rules = None


def load_image(path):
    """Decoded once per run (keyed by path and modification time)."""
    k = (os.path.abspath(path), os.path.getmtime(path))
    if k not in _images:
        _images[k] = Img.load(path)
    return _images[k]


def opaque_rect(path, rx=0, ry=0, rw=0, rh=0):
    img = load_image(path)
    if rw <= 0:
        return img.opaque_rect()
    return img.opaque_rect(rx, ry, rw, rh)


def rules(root=ROOT):
    j = read_json(os.path.join(root, 'props/collision.json'), {}) or {}
    return {k: v for k, v in j.items() if not k.startswith('_')}


def rule(key):
    global _rules
    if _rules is None:
        _rules = rules()
    r = _rules.get(key)
    if not r:
        raise ToolError("no collision rule for '%s': add one to props/collision.json (docs/collision.spec.md)" % key)
    return r


def resolve_box(r, x, y, w, h, ox, oy):
    """Opaque rect (x, y, w, h in frame pixels) -> box by rule. ox/oy shift frame pixels to node coordinates."""
    left = x + ox
    bottom = y + h + oy
    mode = r.get('mode')
    if mode == 'sprite':
        top = y + oy
    elif mode == 'footprint':
        d = float(r.get('depth') or 0)
        if d <= 0:
            raise ToolError('footprint rule needs depth > 0')
        top = bottom - min(d, h)
    else:
        raise ToolError("unknown collision mode '%s'" % mode)
    return {'X': left + w / 2.0, 'Y': (top + bottom) / 2.0, 'W': float(w), 'H': float(bottom - top)}


def prop_box(catalog, key, frame, root=ROOT):
    """Box of frame `frame` of catalog prop `key`, for a Sprite2D anchored at its base (offset = (0, -frame_height/2))."""
    r = rule(key)
    e = catalog.get(key)
    if not e:
        raise ToolError('no catalog entry %s' % key)
    fw, fh = int(e['frame_width']), int(e['frame_height'])
    x, y, w, h = opaque_rect(from_res(e['sheet'], root), frame * fw, 0, fw, fh)
    if w == 0:
        raise ToolError('%s#%d has no opaque pixels' % (key, frame))
    return resolve_box(r, x, y, w, h, -fw / 2.0, -float(fh))


def _median(a):
    s = sorted(a)
    n = len(s)
    return s[(n - 1) // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def character_box(anims_dir, offset_x, offset_y, root=ROOT):
    """Box of a character from its anims/<Name>/rotations, for an AnimatedSprite2D with offset (centred). Median
    edges over the 8 rotations: one shape fits every facing without the widest pose (a held board) ruling."""
    r = rule(anims_dir)
    rot = os.path.join(root, anims_dir, 'rotations')
    pngs = [os.path.join(rot, n) for n in sorted(os.listdir(rot))] if os.path.isdir(rot) else []
    pngs = [p for p in pngs if p.lower().endswith('.png')]
    if not pngs:
        raise ToolError('no rotations under %s' % anims_dir)
    l, t, rt, b = [], [], [], []
    fw = fh = 0
    for p in pngs:
        fw, fh = Img.size(p)
        x, y, w, h = opaque_rect(p)
        l.append(x)
        t.append(y)
        rt.append(x + w)
        b.append(y + h)
    x0, y0, x1, y1 = _median(l), _median(t), _median(rt), _median(b)
    return resolve_box(r, x0, y0, x1 - x0, y1 - y0, offset_x - fw / 2.0, offset_y - fh / 2.0)


def capsule_for(b):
    """A capsule filling box b: lying down (rotation 90 deg) when wider than tall."""
    if b['W'] >= b['H']:
        return {'Radius': b['H'] / 2, 'Height': b['W'], 'Rotation': math.pi / 2}
    return {'Radius': b['W'] / 2, 'Height': b['H'], 'Rotation': 0.0}
