"""Helpers for level generators (tools/gen_<level>.py, run with ./tools/gen <level>).

A level is never hand-edited: a generator places props from props/catalog.json at scale 1 and writes the
.tscn (docs/props-pipeline.md, "Generating a level"). Collision boxes come from the art through
props/collision.json (docs/collision.spec.md), never from typed numbers.

A minimal generator, tools/gen_yard.py:

    from level_kit import Level

    lv = Level()
    lv.add_ext_resource('Script', 'res://levels/door.gd', 'door')   # fixed resources, written first
    lv.add_node_group('Props')
    lv.add_prop('fixtures/crate#0', 120, 40, 'Props', solid=True)   # origin = where it touches the ground
    lv.add_prop('fixtures/door#0', 300, 0, 'Props', extra='script = ExtResource("door")')
    lv.save('levels/yard.tscn', 'Yard')

Nodes
  add_prop(ref, x, y, parent='.', solid=False, z=0, extra='', type='', region=None, scale=1)
             ref is '<cat/name>#<frame>'. A Sprite2D anchored at its base, in a Node2D (or StaticBody2D with
             solid=True, or `type`); with `type` the caller sets any collision layers (in extra or the node's script)
  last_prop()                      the node path of the last add_prop (to add children to it)
  add_box(path, x, y, w, h)        a RectangleShape2D under a body (bounds, things with no sprite)
  add_rect_shape(w, h)             a RectangleShape2D sub-resource; returns its id for SubResource("<id>")
  add_group(name, parent='.', ysort=False) / add_node_group(name, parent='.') (a y-sorted Node2D)
  add_line(text)                   raw .tscn lines, for nodes the kit has no helper for
Buildings that fade and open (levels/occlusion.spec.md; cells are [x0, y0, x1, y1] inclusive, `tile` px each)
  add_occluder(name, base_y, zone, inside=(), opens=False, min_alpha=0.28, interior='', hole=None, parent='.',
               tile=32)        a node in group "occluder" at y = base_y (the footprint's south edge, px), under a
                               y-sorted parent; add the building's front and roof under the returned path
  add_interior(name, parent='.')   a hidden y-sorted node for a hall's inside (floor, walls, furniture); pass its
                               name as `interior` of the hall's occluder (a sibling)
  add_occlusion(map_w, map_h, z=40) the Occlusion node (res://levels/occlusion.gd) over the level, after the rest
Resources
  add_ext_resource(type, res_path, id)      fixed ext_resources, written first, in order
  resource_id(res_path, type='', prefix='r') an ext_resource added on first use (textures, instanced scenes)
  tex_id(key)                               the sheet texture of a catalog key
  catalog                                   props/catalog.json
Write
  save(rel_path, root_name, groups=(), ysort=True)
"""
import os
import re

import _collision
from _common import ROOT, ToolError, fmt, read_json, say, write_text


def num(v):
    return fmt(float(v), 0, 3)


class Level(object):
    def __init__(self, project=ROOT):
        self.project = project
        self.catalog = read_json(os.path.join(project, 'props/catalog.json'), {}) or {}
        self._fixed = []           # fixed ext_resource lines
        self._res = {}             # res path -> (id, type), added on first use, in order
        self._subs = []
        self._nodes = []
        self._sub_n = 0
        self._names = {}
        self._last = ''

    # ------------------------------------------------------------------------------- resources
    def add_ext_resource(self, type, res_path, id):
        self._fixed.append('[ext_resource type="%s" path="%s" id="%s"]' % (type, res_path, id))

    def resource_id(self, res_path, type='', prefix='r'):
        if res_path not in self._res:
            if not type:
                type = 'PackedScene' if res_path.endswith('.tscn') else 'Texture2D'
            self._res[res_path] = ('%s%d' % (prefix, len(self._res) + 1), type)
        return self._res[res_path][0]

    def tex_id(self, key):
        e = self.catalog.get(key)
        if not e:
            raise ToolError('no catalog entry %s (props/catalog.json)' % key)
        return self.resource_id(e['sheet'], 'Texture2D', 't')

    # ----------------------------------------------------------------------------------- nodes
    def unique_name(self, base):
        n = re.sub(r'[^A-Za-z0-9_]', '', base)
        if n in self._names:
            self._names[n] += 1
            n = '%s_%d' % (n, self._names[n])
        else:
            self._names[n] = 1
        return n

    def add_line(self, s):
        self._nodes.append(s + '\n')

    def add_group(self, name, parent='.', ysort=False):
        self.add_line('[node name="%s" type="Node2D" parent="%s"]' % (name, parent))
        if ysort:
            self.add_line('y_sort_enabled = true')
        self.add_line('')

    def add_node_group(self, name, parent='.'):
        self.add_group(name, parent, ysort=True)

    # ------------------------------------------------------------------------------ occlusion
    def add_occluder(self, name, base_y, zone, inside=(), opens=False, min_alpha=0.28, interior='', hole=None,
                     parent='.', tile=32):
        """A building's outside for levels/occlusion.gd: a Node2D in group "occluder" sorted at base_y, with its
        zone (cells its outside covers), inside (cells that count as in it: a hall's inside and doors, a gate's
        passes), whether it opens (a hall), how far it fades, its interior node (a sibling's name) and the hole
        (px rect [x, y, w, h]; default: the zone's box) kept lit while it is open. Returns its node path: add the
        front and roof sprites under it, positioned relative to base_y."""
        def r2i(r):
            return 'Rect2i(%d, %d, %d, %d)' % (r[0], r[1], r[2] - r[0] + 1, r[3] - r[1] + 1)
        name = self.unique_name(name)
        self.add_line('[node name="%s" type="Node2D" parent="%s" groups=["occluder"]]' % (name, parent))
        self.add_line('position = Vector2(0, %s)' % num(base_y))
        self.add_line('metadata/zone = %s' % r2i(zone))
        self.add_line('metadata/inside = [%s]' % ', '.join(r2i(r) for r in inside))
        self.add_line('metadata/opens = %s' % ('true' if opens else 'false'))
        self.add_line('metadata/min_alpha = %s' % num(min_alpha))
        if interior:
            self.add_line('metadata/interior = NodePath("../%s")' % interior)
        if opens:
            if hole is None:
                hole = [zone[0] * tile, zone[1] * tile, (zone[2] - zone[0] + 1) * tile, (zone[3] - zone[1] + 1) * tile]
            self.add_line('metadata/hole = Rect2(%s)' % ', '.join(num(v) for v in hole))
        self.add_line('')
        return name if parent == '.' else '%s/%s' % (parent, name)

    def add_interior(self, name, parent='.'):
        """A hall's inside: hidden until levels/occlusion.gd opens the hall. Returns its node path."""
        name = self.unique_name(name)
        self.add_line('[node name="%s" type="Node2D" parent="%s"]' % (name, parent))
        self.add_line('visible = false\ny_sort_enabled = true')
        self.add_line('')
        return name if parent == '.' else '%s/%s' % (parent, name)

    def add_occlusion(self, map_w, map_h, z=40, tile=32):
        """The Occlusion node: fades and opens every occluder in the level for the player (call it last)."""
        self.add_ext_resource('Script', 'res://levels/occlusion.gd', 'occlusion')
        self.add_line('[node name="Occlusion" type="Node2D" parent="."]')
        self.add_line('z_index = %d\nscript = ExtResource("occlusion")' % z)
        self.add_line('map_rect = Rect2(0, 0, %s, %s)' % (num(map_w), num(map_h)))
        if tile != 32:
            self.add_line('tile = %d' % tile)
        self.add_line('')

    def add_prop(self, ref, x, y, parent='.', solid=False, z=0, extra='', type='', region=None, scale=1):
        """A prop from the catalog, anchored at its base (offset = (0, -frame_height/2)), at scale 1."""
        folder, _, frame = ref.partition('#')
        frame = int(frame or 0)
        tid = self.tex_id(folder)
        e = self.catalog[folder]
        h = region[3] if region else e['frame_height']
        name = self.unique_name('%s_%d' % (folder.split('/')[-1], frame))
        node_type = type or ('StaticBody2D' if solid else 'Node2D')
        self.add_line('[node name="%s" type="%s" parent="%s"]' % (name, node_type, parent))
        self.add_line('position = Vector2(%s, %s)' % (num(x), num(y)))
        if solid and not type:
            self.add_line('collision_layer = 1\ncollision_mask = 0')
        if z:
            self.add_line('z_index = %d' % z)
        if extra:
            self.add_line(extra)
        self.add_line('')
        path = name if parent == '.' else '%s/%s' % (parent, name)
        self.add_line('[node name="Sprite2D" type="Sprite2D" parent="%s"]' % path)
        if scale != 1:
            self.add_line('scale = Vector2(%s, %s)' % (num(scale), num(scale)))
        self.add_line('texture = ExtResource("%s")' % tid)
        if int(e['frames']) > 1:
            self.add_line('hframes = %d\nframe = %d' % (int(e['frames']), frame))
        if region:
            self.add_line('region_enabled = true\nregion_rect = Rect2(%s)' % ', '.join(num(v) for v in region))
        self.add_line('offset = Vector2(0, %s)' % num(-h / 2.0))
        self.add_line('')
        self._last = path
        if solid:
            b = _collision.prop_box(self.catalog, folder, frame, self.project)
            self.add_box(path, b['X'], b['Y'], b['W'], b['H'])
        return path

    def last_prop(self):
        return self._last

    def add_rect_shape(self, w, h):
        self._sub_n += 1
        sid = 's%d' % self._sub_n
        self._subs.append('[sub_resource type="RectangleShape2D" id="%s"]\nsize = Vector2(%s, %s)\n\n' % (sid, num(w), num(h)))
        return sid

    def add_box(self, path, x, y, w, h):
        sid = self.add_rect_shape(w, h)
        self.add_line('[node name="CollisionShape2D%d" type="CollisionShape2D" parent="%s"]' % (self._sub_n, path))
        self.add_line('position = Vector2(%s, %s)' % (num(x), num(y)))
        self.add_line('shape = SubResource("%s")' % sid)
        self.add_line('')

    # ----------------------------------------------------------------------------------- write
    def save(self, rel_path, root_name, groups=(), ysort=True):
        """Write the scene: a Node2D root (y-sorted unless ysort=False) with everything added."""
        out = ['[gd_scene format=3]\n', '\n']
        out += [l + '\n' for l in self._fixed]
        out += ['[ext_resource type="%s" path="%s" id="%s"]\n' % (t, p, i) for p, (i, t) in self._res.items()]
        out.append('\n')
        out += self._subs
        g = (' groups=[%s]' % ', '.join('"%s"' % x for x in groups)) if groups else ''
        root = '[node name="%s" type="Node2D"%s]' % (root_name, g)
        if ysort:
            root += '\ny_sort_enabled = true'
        out.append(root + '\n\n')
        out += self._nodes
        write_text(os.path.join(self.project, rel_path), ''.join(out))
        msg = 'wrote %s : %d resources, %d shapes' % (rel_path, len(self._res), self._sub_n)
        say(msg)
        return msg
