"""fetch_pixellab: THE way props get into the game. Every prop sheet in props/ is built from props/pixellab.json.

props/pixellab.json (committed) records every PixelLab asset the game uses:
    { "category/name": [ { "id": "<uuid>", "kind": "map_object", "prompt": "...", "view": "low top-down" }, ... ] }
The list order is the frame order of props/<category>/<name>.png.

Each entry is downloaded once (cache: .cache/pixellab/<id>.png, git-ignored), trimmed to its opaque pixels
unless it has "trim": false (so the bottom of every frame is where the object meets the ground), and packed
into its sheet (pack_props). Packing is incremental, so existing frame indices never change.

kind:  map_object  -> https://api.pixellab.ai/mcp/map-objects/<id>/download   (create_map_object)
       object      -> https://api.pixellab.ai/mcp/objects/<id>/download       (1-direction object, e.g. made on the website)
       url         -> the entry's "url" field (tiles from get_tiles_pro, get_image results, ...)
       file        -> the entry's "url" is a committed PNG under props/_source/ (an image edited by hand or by a script)

Usage:
  ./tools/fetch_pixellab -Key props/crate -Id 1d9219d4-... -Prompt "wooden crate of apples"   # record + pull one asset
  ./tools/fetch_pixellab                          # re-pull everything (only downloads what isn't cached)
  ./tools/fetch_pixellab -NoTrim -Key ... -Id ... # keep the full canvas (tiles)
  ./tools/fetch_pixellab -Remove props/bad_group  # drop a group from the manifest, catalog and props/
  ./tools/fetch_pixellab -Rebuild buildings/storefront   # re-pack a group from the manifest in order (frames replaced in place)
  # a pilot (free hand drawing, docs/pilot.spec.md), then its promotion once the user approves it
  ./tools/fetch_pixellab -Key fixtures/stall -Id file-fixtures-stall -Kind file -Url props/_source/fixtures/stall.png -NoTrim \\
      -Stage pilot -Style blocky -Recipe props/_source/fixtures/stall.recipe.json -Prompt "hand-drawn: market stall"
  ./tools/fetch_pixellab -Promote fixtures/stall  # stage pilot -> final (no re-pack)
Options: -Kind map_object|object|url|file, -Url, -Prompt, -View "low top-down", -Stage pilot|final, -Recipe,
         -Style, -Manifest props/pixellab.json, -Cache .cache/pixellab
"""
import os
import re

import _cli
from _common import ROOT, ToolError, download, from_res, read_json, run, say, sorted_dict, write_json
from _png import Img
from pack_props import Packer

KINDS = ('map_object', 'object', 'url', 'file')


def _remove_sheet(cat, key, with_import):
    sheet = from_res(cat[key]['sheet'])
    for p in ([sheet, sheet + '.import'] if with_import else [sheet]):
        if os.path.exists(p):
            os.remove(p)


def fetch(a):
    os.chdir(ROOT)
    manifest = a.Manifest
    man = read_json(manifest, {}) or {}
    man = {k: (v if isinstance(v, list) else [v]) for k, v in man.items()}

    if a.Remove:
        # drop a whole group: manifest, catalog, sheet (grep levels/ and tools/gen_* for references first!)
        packer = Packer('props')
        if a.Remove in packer.catalog:
            _remove_sheet(packer.catalog, a.Remove, True)
            del packer.catalog[a.Remove]
        write_json(packer.catalog_path, packer.catalog)
        man.pop(a.Remove, None)
        write_json(manifest, man)
        packer.contact_sheet()
        say('Removed ' + a.Remove)
        return

    if a.Rebuild:
        # forget the packed sheet so the group is packed fresh, frame i = manifest entry i
        if a.Rebuild not in man:
            raise ToolError('no group %s in %s' % (a.Rebuild, manifest))
        packer = Packer('props')
        if a.Rebuild in packer.catalog:
            _remove_sheet(packer.catalog, a.Rebuild, False)
            del packer.catalog[a.Rebuild]
        write_json(packer.catalog_path, packer.catalog)
        say('Rebuilding %s from %s' % (a.Rebuild, manifest))

    if a.Promote:
        if a.Promote not in man:
            raise ToolError('no group %s in %s' % (a.Promote, manifest))
        for e in man[a.Promote]:
            e['stage'] = 'final'
        write_json(manifest, man)
        say('Promoted %s to final (%d entries)' % (a.Promote, len(man[a.Promote])))
        return

    if a.Id:
        if a.Kind not in KINDS:
            raise _cli.UsageError('-Kind is one of %s' % ', '.join(KINDS))
        if a.Stage not in ('', 'pilot', 'final'):
            raise _cli.UsageError('-Stage is pilot or final')
        if a.Stage == 'pilot':
            if a.Kind not in ('url', 'file'):
                raise ToolError('-Stage pilot is for free hand drawings: use -Kind file or url')
            if not a.Recipe or not os.path.exists(a.Recipe):
                raise ToolError('-Stage pilot needs -Recipe <existing recipe json under props/_source/>')
        if not a.Key or not re.match(r'^[a-z0-9_]+/[a-z0-9_]+$', a.Key):
            raise ToolError("-Key must be category/name in snake_case (got '%s')" % (a.Key or ''))
        if a.Kind in ('url', 'file') and not a.Url:
            raise ToolError('-Kind %s needs -Url' % a.Kind)
        lst = list(man.get(a.Key, []))
        if not any(e.get('id') == a.Id for e in lst):
            e = {'id': a.Id, 'kind': a.Kind, 'prompt': a.Prompt, 'view': a.View}
            if a.Url:
                e['url'] = a.Url
            if a.NoTrim:
                e['trim'] = False
            if a.Stage:
                e['stage'] = a.Stage
            if a.Style:
                e['style'] = a.Style
            if a.Recipe:
                e['recipe'] = a.Recipe.replace('\\', '/')
            lst.append(e)
        man[a.Key] = lst
        man = sorted_dict(man)
        write_json(manifest, man)
    if not man:
        say('Nothing in %s' % manifest)
        return

    os.makedirs(a.Cache, exist_ok=True)
    packer = Packer('props')
    for k in man.keys():
        raw = 'PL_' + k.replace('/', '__')
        frames = []
        first_meta = None
        for i, e in enumerate(man[k]):
            cached = os.path.join(a.Cache, '%s.png' % e.get('id'))
            if e.get('kind') == 'file':
                cached = e.get('url') or ''
                if not os.path.isfile(cached):
                    raise ToolError('%s [%d]: missing local file %s' % (k, i, cached))
            if not os.path.isfile(cached):
                u = {'map_object': 'https://api.pixellab.ai/mcp/map-objects/%s/download' % e.get('id'),
                     'object': 'https://api.pixellab.ai/mcp/objects/%s/download' % e.get('id'),
                     'url': e.get('url')}.get(e.get('kind'))
                if not u:
                    raise ToolError('%s [%d]: unknown kind %s' % (k, i, e.get('kind')))
                say('  download %s [%d] %s' % (k, i, e.get('id')))
                download(u, cached, retries=3, wait=5)
                with open(cached, 'rb') as f:
                    sig = f.read(2)
                if sig != b'\x89P':
                    os.remove(cached)
                    raise ToolError('%s [%d]: download is not a PNG (still generating, or a ZIP?): %s' % (k, i, u))
            name = raw if i == 0 else '%s_%d' % (raw, i + 1)
            img = Img.load(cached)
            if e.get('trim', True) is not False:
                x, y, w, h = img.opaque_rect()
                if w > 0:
                    img = img.crop(x, y, w, h)
            frames.append((name, img))
            if i == 0:
                first_meta = {'prompt': e.get('prompt'), 'view': e.get('view')}
        if frames:      # the catalog keeps the prompt and view of the group's first entry
            packer.pack_group(k, frames, first_meta, raw)
    packer.save()


def main(argv):
    a = _cli.parse(argv, {
        'Key': (_cli.STR, None), 'Id': (_cli.STR, None), 'Kind': (_cli.STR, 'map_object'), 'Url': (_cli.STR, None),
        'Prompt': (_cli.STR, ''), 'View': (_cli.STR, 'low top-down'), 'NoTrim': (_cli.FLAG, False),
        'Remove': (_cli.STR, None), 'Stage': (_cli.STR, ''), 'Recipe': (_cli.STR, None), 'Style': (_cli.STR, ''),
        'Promote': (_cli.STR, None), 'Rebuild': (_cli.STR, None),
        'Manifest': (_cli.STR, 'props/pixellab.json'), 'Cache': (_cli.STR, '.cache/pixellab')}, doc=__doc__)
    # paths the user typed are relative to where they ran the tool; the tool works from the project root
    for opt in ('Recipe', 'Manifest', 'Cache'):
        v = getattr(a, opt)
        if v and not os.path.isabs(v) and os.path.exists(v) and os.path.abspath(v).startswith(ROOT):
            setattr(a, opt, os.path.relpath(os.path.abspath(v), ROOT))
    fetch(a)


if __name__ == '__main__':
    run(main)
