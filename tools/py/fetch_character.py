"""fetch_character: THE way characters get into the game. Pulls the PixelLab characters listed in
anims/pixellab.json.

anims/pixellab.json (committed) records every PixelLab character the game uses:
    { "<folder>": { "id": "<character uuid>", "used_by": "<scene>", "offset_y": -57,
                    "rename": { "<PixelLab anim folder>": "<Godot anim name>" }, "project": "<game tag>" } }
<folder> is anims/<folder>/ (PixelLab's folder name for the character: its name, truncated).
"rename" maps PixelLab animation folders (custom animations are named after the prompt) to the short
names the code plays: Walk, Run, Attack, Attack2, Fall, ... (lowercased in Godot: walk_east, ...).
A rename onto a name the ZIP already has replaces that animation (used to swap in a redone animation).
"project" is the game's tag from art/pixellab_project.json, written when a character is recorded with -Id
(docs/pixellab-project.spec.md): file it in the game's PixelLab folder and tag it "in-game" too.

For each character it downloads the ZIP (/mcp/characters/<id>/download, no auth; cache:
.cache/pixellab/characters/<id>.zip), wipes anims/<folder>/rotations + animations (a clean copy of what
PixelLab has now), and runs import_character, which builds sprite_frames.tres.

Usage:
  ./tools/fetch_character                      # re-pull every character in the manifest
  ./tools/fetch_character -Folder Hero         # just one
  ./tools/fetch_character -Id <uuid> [-Folder Name] -Rename Long_prompt_name=Fall -UsedBy characters/enemies/x.tscn
                                               # add a new character to the manifest, then pull it
  ./tools/fetch_character -Folder X -Cached    # reuse the cached ZIP (no download)
"""
import os
import zipfile
import json

import _cli
from _common import ROOT, ToolError, download, read_json, run, say, sorted_dict, write_json
import import_character
import _project


def character_zip(cid, cache, cached):
    z = os.path.join(cache, cid + '.zip')
    if not (cached and os.path.isfile(z)):
        say('  download character %s' % cid)
        download('https://api.pixellab.ai/mcp/characters/%s/download' % cid, z, retries=3, wait=10)
    with open(z, 'rb') as f:
        sig = f.read(2)
    if sig != b'PK':
        raise ToolError('Character %s download is not a ZIP (still generating? a 423 means wait and retry)' % cid)
    return z


def fetch(folder=None, cid=None, rename=None, used_by='', cached=False, manifest='anims/pixellab.json',
          cache='.cache/pixellab/characters'):
    rename = rename or {}
    os.chdir(ROOT)
    man = read_json(manifest, {}) or {}
    os.makedirs(cache, exist_ok=True)
    if cid:
        z = character_zip(cid, cache, cached)
        with zipfile.ZipFile(z) as zf:
            meta = json.loads(zf.read('metadata.json').decode('utf-8-sig'))
        # -Folder names it; otherwise PixelLab's folder name. v3 characters all come as "Idle", so a name
        # already taken by another character is an error rather than a silent overwrite.
        new_folder = folder or (meta.get('states') or [{}])[0].get('folder')
        if new_folder in man and man[new_folder].get('id') != cid:
            raise ToolError('anims/%s already belongs to character %s. Pass -Folder <Name> for this one.' % (new_folder, man[new_folder].get('id')))
        e = man.get(new_folder) or {'id': cid, 'used_by': used_by, 'offset_y': None, 'rename': {}}
        e.setdefault('rename', {})
        if not isinstance(e['rename'], dict):
            e['rename'] = {}
        e['rename'].update(rename)
        if used_by:
            e['used_by'] = used_by
        tag = _project.tag_of(ROOT)         # the game this character belongs to (docs/pixellab-project.spec.md)
        if tag:
            e['project'] = tag
        man[new_folder] = e
        man = sorted_dict(man)
        write_json(manifest, man)
        folder = new_folder
        cached = True                       # just downloaded it
        say('Recorded %s (%s) in %s' % (new_folder, cid, manifest))

    todo = [folder] if folder else list(man.keys())
    for f in todo:
        if f not in man:
            raise ToolError("'%s' is not in %s (add it with -Id)" % (f, manifest))
        e = man[f]
        say('\n### %s  (%s)' % (f, e.get('id')))
        z = character_zip(e['id'], cache, cached)
        dest = os.path.join('anims', f)
        # Clean copy of what PixelLab has now: drop the old PNGs, but keep Godot's .import files for the PNGs
        # that come back (same path -> same uid, no churn). Orphaned .import files go afterwards.
        subs = [os.path.join(dest, s) for s in ('rotations', 'animations') if os.path.isdir(os.path.join(dest, s))]
        for s in subs:
            for dp, _, fs in os.walk(s):
                for n in fs:
                    if n.lower().endswith('.png'):
                        os.remove(os.path.join(dp, n))
        import_character.import_character(z, 'anims', 10.0, dict(e.get('rename') or {}), f, True)
        for s in subs:
            for dp, _, fs in os.walk(s):
                for n in fs:
                    if n.endswith('.png.import') and not os.path.exists(os.path.join(dp, n[:-len('.import')])):
                        os.remove(os.path.join(dp, n))
            for dp, ds, fs in sorted(os.walk(s), key=lambda t: len(t[0]), reverse=True):
                if not os.listdir(dp):
                    os.rmdir(dp)
        if e.get('offset_y') is not None:
            say('Scene offset in %s : Vector2(0, %s)  (used by %s). Keep it unless the walk/idle feet moved.'
                % (manifest, e['offset_y'], e.get('used_by')))


def main(argv):
    a = _cli.parse(argv, {'Folder': (_cli.STR, None), 'Id': (_cli.STR, None), 'Rename': (_cli.MAP, {}),
                          'UsedBy': (_cli.STR, ''), 'Cached': (_cli.FLAG, False),
                          'Manifest': (_cli.STR, 'anims/pixellab.json'), 'Cache': (_cli.STR, '.cache/pixellab/characters')},
                   doc=__doc__)
    fetch(a.Folder, a.Id, a.Rename, a.UsedBy, a.Cached, a.Manifest, a.Cache)


if __name__ == '__main__':
    run(main)
