"""Read the `resource_ids` of *.spec.md files and work out which PixelLab assets a spec's sources use.
Used by check_spec_assets (pre-commit) and fetch_spec_assets.

resource_ids entries (frontmatter, flow list):
    character:<uuid>     a PixelLab character   (anims/pixellab.json; tools/fetch_character)
    map_object:<uuid>    a PixelLab map object  (props/pixellab.json; tools/fetch_pixellab)
    object:<uuid>        a PixelLab object      (props/pixellab.json)
    props:<cat/name>     a whole prop sheet from props/pixellab.json. Use it for sheets made of many
                         objects (a food or decor set) or of non-PixelLab frames (url/file).
"""
import os
import re

from _common import read_json

_KEY = re.compile(r'^([A-Za-z_][\w-]*):\s*(.*)$')


def _unquote(s):
    return s.strip().strip('"\'')


def read_frontmatter(path):
    with open(path, encoding='utf-8-sig') as f:
        lines = f.read().splitlines()
    fm = {}
    if not lines or lines[0].strip() != '---':
        return fm
    for line in lines[1:]:
        if line.strip() == '---':
            break
        m = _KEY.match(line)
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        lm = re.match(r'^\[(.*)\]$', v)
        if lm:
            fm[k] = [x for x in (_unquote(p) for p in lm.group(1).split(',')) if x]
        else:
            fm[k] = _unquote(v)
    return fm


def ids_of(fm, key='resource_ids'):
    v = fm.get(key)
    if not v:
        return []
    return [x for x in (v if isinstance(v, list) else [v]) if x]


class Manifests(object):
    def __init__(self, root):
        self.characters = read_json(os.path.join(root, 'anims/pixellab.json'), {}) or {}
        props = read_json(os.path.join(root, 'props/pixellab.json'), {}) or {}
        self.props = {k: (v if isinstance(v, list) else [v]) for k, v in props.items()}

    def folder_of(self, character_id):
        for f, c in self.characters.items():
            if c.get('id') == character_id:
                return f
        return None


def source_assets(path, man):
    """Assets a source file uses directly: res://anims/<folder>/... and res://props/<cat>/<name>.png.
    PackedScene instances aren't followed: each scene's own spec covers its own art."""
    out = []
    if not os.path.isfile(path) or not re.search(r'\.(tscn|tres|gd)$', path):
        return out
    with open(path, encoding='utf-8-sig', errors='replace') as f:
        text = f.read()
    for m in re.finditer(r'res://anims/([^/"]+)/', text):
        if m.group(1) in man.characters:
            out.append('anims:' + m.group(1))
    for m in re.finditer(r'res://props/([a-z0-9_]+/[a-z0-9_]+)\.png', text):
        if m.group(1) in man.props:
            out.append('props:' + m.group(1))
    seen = []
    for a in out:
        if a not in seen:
            seen.append(a)
    return seen


def covered(asset, ids, man):
    """Is an asset ("anims:<folder>" / "props:<key>") covered by a spec's resource_ids?"""
    kind, name = asset.split(':', 1)
    if kind == 'anims':
        return 'character:%s' % man.characters[name].get('id') in ids
    if 'props:' + name in ids:
        return True
    entries = man.props[name]
    sheet_ids = ['%s:%s' % (e.get('kind'), e.get('id')) for e in entries if e.get('kind') in ('map_object', 'object')]
    return len(sheet_ids) > 0 and len(sheet_ids) == len(entries) and all(s in ids for s in sheet_ids)


def wanted_id(asset, man):
    """The resource_ids entry that covers an asset."""
    kind, name = asset.split(':', 1)
    if kind == 'anims':
        return 'character:%s' % man.characters[name].get('id')
    e = man.props[name]
    if len(e) == 1 and e[0].get('kind') in ('map_object', 'object'):
        return '%s:%s' % (e[0]['kind'], e[0]['id'])
    return 'props:' + name


def check_id(entry, man):
    """None if a resource_ids entry exists in the manifests, else the problem."""
    m = re.match(r'^(character|map_object|object|props):(.+)$', entry)
    if not m:
        return "'%s' is not character:<uuid>, map_object:<uuid>, object:<uuid> or props:<category/name>" % entry
    kind, val = m.group(1), m.group(2)
    if kind == 'character':
        if not man.folder_of(val):
            return 'character %s is not in anims/pixellab.json (add it: tools/fetch_character -Id %s -Folder <Name>)' % (val, val)
    elif kind == 'props':
        if val not in man.props:
            return 'prop sheet %s is not in props/pixellab.json' % val
    elif not any(e.get('id') == val and e.get('kind') == kind for es in man.props.values() for e in es):
        return '%s %s is not in props/pixellab.json' % (kind, val)
    return None
