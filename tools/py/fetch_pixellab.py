"""fetch_pixellab: THE way props get into the game. Every prop sheet in props/ is built from props/pixellab.json.

props/pixellab.json (committed) records every PixelLab asset the game uses:
    { "category/name": [ { "id": "<uuid>", "kind": "map_object", "prompt": "...", "view": "low top-down",
                           "project": "<game tag>" }, ... ] }
The list order is the frame order of props/<category>/<name>.png. "project" is the game's tag from
art/pixellab_project.json, written on every new entry (docs/pixellab-project.spec.md): file the asset in the
game's PixelLab folder and tag it "in-game" too.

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
      -Stage pilot -Style <house style> -Recipe props/_source/fixtures/stall.recipe.json -Prompt "hand-drawn: market stall"
  ./tools/fetch_pixellab -Promote fixtures/stall  # approved: stage pilot -> drawn (still programmer art; no re-pack)
  # finishing (docs/art-finish.spec.md): only a recorded PixelLab pass, or the user's explicit acceptance, makes art final
  ./tools/fetch_pixellab -Finish fixtures/stall -Frame 0 -DetailJob <job id> -Url props/_source/fixtures/stall.detail.png
  ./tools/fetch_pixellab -Finish tiles/grass -SourceJob <job id>           # PixelLab made the whole image
  ./tools/fetch_pixellab -Finish fx/shadow -Accept "2-colour blob, nothing to detail (user, 2026-12-10)"
Options: -Kind map_object|object|url|file, -Url, -Prompt, -View "low top-down", -Stage pilot|drawn|final, -Recipe,
         -Style, -Finish <cat/name> [-Frame N] with -DetailJob <id[,id]> | -SourceJob <id> | -Accept "<reason>",
         -Manifest props/pixellab.json, -Cache .cache/pixellab

Stages of a hand-made (file/url) entry: pilot (awaiting approval) -> drawn (approved, programmer art: art debt)
-> final (with detail_job, source_job or accepted). PixelLab objects (map_object/object) are generated: no stage.
"""
import os
import re

import _cli
from _common import ROOT, ToolError, download, from_res, read_json, run, say, sorted_dict, write_json
from _png import Img
from pack_props import Packer
import _finish as fin
import _project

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
        n = 0
        for e in man[a.Promote]:
            if e.get('stage') == 'pilot':
                e['stage'] = 'drawn'
                n += 1
        write_json(manifest, man)
        Packer('props').contact_sheet()        # its frames' tags change
        say('Promoted %s: %d pilot entries are drawn now (approved programmer art: art debt until finished with '
            '-Finish, see ./tools/art_debt)' % (a.Promote, n))
        return

    if a.Finish:
        finish(a, man, manifest)
        a.Rebuild = a.Finish if a.Url else None        # a new image for a frame: re-pack the group in place
        if not a.Rebuild:
            Packer('props').contact_sheet()    # same pixels, new tags
            return
        packer = Packer('props')
        if a.Rebuild in packer.catalog:
            _remove_sheet(packer.catalog, a.Rebuild, False)
            del packer.catalog[a.Rebuild]
        write_json(packer.catalog_path, packer.catalog)

    if a.Id:
        if a.Kind not in KINDS:
            raise _cli.UsageError('-Kind is one of %s' % ', '.join(KINDS))
        if a.Stage not in ('', 'pilot', 'drawn', 'final'):
            raise _cli.UsageError('-Stage is pilot, drawn or final')
        evidence = _evidence(a)
        if a.Kind in fin.GENERATED_KINDS and (a.Stage in fin.UNFINISHED or evidence):
            raise ToolError('a PixelLab %s is generated art: -Stage pilot/drawn and -DetailJob/-SourceJob/-Accept are for '
                            'hand-made entries (-Kind file or url)' % a.Kind)
        if a.Kind not in fin.GENERATED_KINDS:
            if evidence and a.Stage in fin.UNFINISHED:
                raise ToolError('-%s makes an entry final: leave out -Stage %s' % (list(evidence)[0].title().replace('_', ''), a.Stage))
            if not evidence and a.Stage in ('', 'final'):
                raise ToolError('a hand-made entry (-Kind %s) needs its finish: -Stage pilot (awaiting approval), '
                                '-Stage drawn (approved programmer art), or a final image with -DetailJob <id>, '
                                '-SourceJob <id> (PixelLab made it) or -Accept "<reason>" (docs/art-finish.spec.md)' % a.Kind)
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
            if a.Kind not in fin.GENERATED_KINDS:
                e['stage'] = 'final' if evidence else a.Stage
                e.update(evidence)
            if a.Style:
                e['style'] = a.Style
            if a.Recipe:
                e['recipe'] = a.Recipe.replace('\\', '/')
            tag = _project.tag_of(ROOT)     # the game this asset belongs to (docs/pixellab-project.spec.md)
            if tag:
                e['project'] = tag
            lst.append(e)
        man[a.Key] = lst
        man = sorted_dict(man)
        write_json(manifest, man)
    if not man:
        say('Nothing in %s' % manifest)
        return

    problems = fin.manifest_problems(man)
    if problems:
        raise ToolError('%s has entries without a valid finish (docs/art-finish.spec.md):\n  %s'
                        % (manifest, '\n  '.join(problems[:10]) + ('\n  ... %d more' % (len(problems) - 10) if len(problems) > 10 else '')))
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


def _evidence(a):
    ev = {}
    if a.DetailJob:
        ev['detail_job'] = a.DetailJob[0] if len(a.DetailJob) == 1 else list(a.DetailJob)
    if a.SourceJob:
        ev['source_job'] = a.SourceJob
    if a.Accept:
        ev['accepted'] = a.Accept
    if len(ev) > 1:
        raise _cli.UsageError('give one of -DetailJob, -SourceJob, -Accept')
    return ev


def finish(a, man, manifest):
    """Record how a drawn entry was finished (stage final + its evidence); -Url points it at the finished image."""
    if a.Finish not in man:
        raise ToolError('no group %s in %s' % (a.Finish, manifest))
    ev = _evidence(a)
    if not ev:
        raise _cli.UsageError('-Finish needs -DetailJob <PixelLab job id(s)>, -SourceJob <id> or -Accept "<reason>"')
    es = man[a.Finish]
    idx = [a.Frame] if a.Frame is not None else list(range(len(es)))
    if any(i < 0 or i >= len(es) for i in idx):
        raise ToolError('%s has frames 0..%d' % (a.Finish, len(es) - 1))
    if a.Url and len(idx) != 1:
        raise ToolError('-Url replaces one frame\'s image: give -Frame N')
    for i in idx:
        e = es[i]
        if e.get('kind') in fin.GENERATED_KINDS:
            if a.Frame is not None:
                raise ToolError('%s [%d] is a PixelLab %s: already generated' % (a.Finish, i, e.get('kind')))
            continue
        if e.get('stage') == 'pilot':
            raise ToolError('%s [%d] is a pilot: get the user\'s approval and -Promote it first' % (a.Finish, i))
        for k in fin.EVIDENCE:
            e.pop(k, None)
        e.update(ev)
        e['stage'] = 'final'
        if a.Url:
            e['url'] = a.Url.replace('\\', '/')
            if a.Kind in ('url', 'file'):
                e['kind'] = a.Kind
            elif not re.match(r'^https?://', a.Url):
                e['kind'] = 'file'
        say('  %s [%d] %s: final (%s)' % (a.Finish, i, e.get('id'), ', '.join('%s %s' % kv for kv in ev.items())))
    write_json(manifest, man)


def main(argv):
    a = _cli.parse(argv, {
        'Key': (_cli.STR, None), 'Id': (_cli.STR, None), 'Kind': (_cli.STR, 'map_object'), 'Url': (_cli.STR, None),
        'Prompt': (_cli.STR, ''), 'View': (_cli.STR, 'low top-down'), 'NoTrim': (_cli.FLAG, False),
        'Remove': (_cli.STR, None), 'Stage': (_cli.STR, ''), 'Recipe': (_cli.STR, None), 'Style': (_cli.STR, ''),
        'Promote': (_cli.STR, None), 'Rebuild': (_cli.STR, None),
        'Finish': (_cli.STR, None), 'Frame': (_cli.INT, None), 'DetailJob': (_cli.LIST, None), 'SourceJob': (_cli.STR, None),
        'Accept': (_cli.STR, None),
        'Manifest': (_cli.STR, 'props/pixellab.json'), 'Cache': (_cli.STR, '.cache/pixellab')}, doc=__doc__)
    # paths the user typed are relative to where they ran the tool; the tool works from the project root
    for opt in ('Recipe', 'Manifest', 'Cache', 'Url'):
        v = getattr(a, opt)
        if v and not os.path.isabs(v) and os.path.exists(v) and os.path.abspath(v).startswith(ROOT):
            setattr(a, opt, os.path.relpath(os.path.abspath(v), ROOT))
    fetch(a)


if __name__ == '__main__':
    run(main)
