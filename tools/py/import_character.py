"""import_character: INTERNAL STEP. tools/fetch_character calls this with the PixelLab ZIP and the manifest's
renames. Unzips a character ZIP (or extracted folder) into anims/<folder>/, builds its SpriteFrames and
reports the sprite anchor and any direction gaps.

Usage:
  ./tools/import_character -Source .cache/pixellab/characters/<id>.zip -Rename walk8=Walk -Force
  options: -AnimsDir anims, -Fps 10, -Name <folder> (instead of PixelLab's), -Force (overwrite)
"""
import os
import shutil
import tempfile
import zipfile

import _cli
from _common import ROOT, ToolError, listdir, read_json, run, say, warn
from _png import Img
import build_spriteframes
import measure_anchor

DIRECTIONS = ['south', 'south-east', 'east', 'north-east', 'north', 'north-west', 'west', 'south-west']


def _frames(folder):
    return [os.path.join(folder, n) for n in listdir(folder, dirs=False, suffix='.png') if n.startswith('frame_')]


def opaque_box(path):
    """Bottom row and column span of the opaque pixels of a PNG, or None if it is empty."""
    img = Img.load(path)
    x, y, w, h = img.opaque_rect()
    if w == 0:
        return None
    return {'Bottom': y + h - 1, 'Left': x, 'Right': x + w - 1, 'W': img.width, 'H': img.height}


def resize_odd_canvases(dest, cw, ch):
    """Animations drawn from a custom start frame (animate_character v3 with custom_start_frame_url) come back
    on a bigger canvas than the character's (the start frame padded evenly on every side). Crop or pad each such
    direction back to the character canvas: keep the even-padding centre horizontally, and move it vertically so
    its lowest feet row matches the same direction's idle (else its rotation), so walk and idle stand on the
    same ground. The idle is fitted first (to its rotation), so the others measure against the fitted idle.
    Deterministic, so it reruns on every fetch; the PixelLab master is never patched."""
    anims = os.path.join(dest, 'animations')
    for anim in sorted(listdir(anims, dirs=True), key=lambda a: (a != 'idle', a)):
        for d in listdir(os.path.join(anims, anim), dirs=True):
            frames = _frames(os.path.join(anims, anim, d))
            if not frames:
                continue
            boxes = [b for b in (opaque_box(f) for f in frames) if b]
            if not boxes or (boxes[0]['W'] == cw and boxes[0]['H'] == ch):
                continue
            ref = _frames(os.path.join(dest, 'animations', 'idle', d)) if anim != 'idle' else []
            if not ref and os.path.isfile(os.path.join(dest, 'rotations', d + '.png')):
                ref = [os.path.join(dest, 'rotations', d + '.png')]
            dx = (boxes[0]['W'] - cw) // 2
            dy = (boxes[0]['H'] - ch) // 2
            if ref:
                ref_feet = max(b['Bottom'] for b in (opaque_box(f) for f in ref) if b)
                dy = max(b['Bottom'] for b in boxes) - ref_feet
            for f in frames:       # a raw copy of the shifted window; whatever falls outside stays transparent
                Img.load(f).crop(dx, dy, cw, ch).save(f)
            say('Fitted %s/%s from %dx%d to %dx%d (shift %d,%d)' % (anim, d, boxes[0]['W'], boxes[0]['H'], cw, ch, dx, dy))


def _extract(zip_path, to):
    with zipfile.ZipFile(zip_path) as z:
        for m in z.infolist():
            target = os.path.normpath(os.path.join(to, m.filename))
            if not target.startswith(os.path.normpath(to) + os.sep) and target != os.path.normpath(to):
                raise ToolError('%s: unsafe path in the ZIP: %s' % (zip_path, m.filename))
        z.extractall(to)


def _same_name(a, b):
    return a.lower() == b.lower()


def import_character(source, anims_dir='anims', fps=10.0, rename=None, name=None, force=False):
    rename = rename or {}
    src = os.path.abspath(source)
    if not os.path.exists(src):
        raise ToolError('no %s' % source)
    tmp = None
    if src.lower().endswith('.zip'):
        tmp = tempfile.mkdtemp(prefix='charimport_')
        _extract(src, tmp)
        src = tmp
    try:
        meta_file = None
        for d, dirs, files in os.walk(src):
            dirs.sort()
            if 'metadata.json' in files:
                meta_file = os.path.join(d, 'metadata.json')
                break
        if not meta_file:
            raise ToolError('No metadata.json in %s' % source)
        meta = read_json(meta_file)
        states = meta.get('states') or []
        if not states:
            raise ToolError('metadata.json has no states[]')
        for state in states:
            folder = state.get('folder')
            meta_dir = os.path.dirname(meta_file)
            char_src = None
            for cand in (os.path.join(meta_dir, folder or ''), meta_dir):
                if os.path.isdir(os.path.join(cand, 'rotations')) or os.path.isdir(os.path.join(cand, 'animations')):
                    char_src = cand
                    break
            if not char_src:
                raise ToolError("Can't find rotations/ or animations/ for '%s' in %s" % (folder, source))
            dest = os.path.join(anims_dir, name or folder)
            if os.path.exists(dest) and not force:
                raise ToolError('%s already exists. Use -Force to overwrite (or pull it with tools/fetch_character).' % dest)
            os.makedirs(dest, exist_ok=True)
            for sub in ('rotations', 'animations'):
                p = os.path.join(char_src, sub)
                if os.path.isdir(p):
                    shutil.copytree(p, os.path.join(dest, sub), dirs_exist_ok=True)
            shutil.copyfile(meta_file, os.path.join(dest, 'metadata.json'))

            # Generator anim names are the prompt, truncated; -Rename gives them short names (the Godot name).
            for old, new in rename.items():
                frm = os.path.join(dest, 'animations', old)
                to = os.path.join(dest, 'animations', new)
                if not os.path.isdir(frm):
                    warn("Rename: no animation folder '%s'" % old)
                    continue
                if _same_name(old, new):
                    # case-only rename (run -> Run): case-insensitive file systems need a temp name
                    os.rename(frm, frm + '.__rename')
                    os.rename(frm + '.__rename', to)
                elif os.path.isdir(to):
                    # Replaces an older animation of that name, direction by direction: only the directions the
                    # new one has are replaced, so a redone east/west keeps the old north/south. File by file,
                    # so Godot's .import files for frames that come back keep their uids.
                    replaced = listdir(frm, dirs=True)
                    for d in replaced:
                        old_dir = os.path.join(to, d)
                        for dp, _, fs in os.walk(old_dir):
                            for f in fs:
                                if not f.endswith('.import'):
                                    os.remove(os.path.join(dp, f))
                    for dp, _, fs in os.walk(frm):
                        for f in fs:
                            target = os.path.join(to, os.path.relpath(os.path.join(dp, f), frm))
                            os.makedirs(os.path.dirname(target), exist_ok=True)
                            os.replace(os.path.join(dp, f), target)
                    shutil.rmtree(frm)
                    # Orphaned .import files only in the directions just replaced: another direction may still come
                    # from a later rename onto the same name (pee_a -> pee brings east, pee_b -> pee east and west),
                    # and fetch_character clears whatever is still orphaned once every rename is done.
                    for d in replaced:
                        for dp, _, fs in os.walk(os.path.join(to, d)):
                            for f in fs:
                                if f.endswith('.png.import') and not os.path.exists(os.path.join(dp, f[:-len('.import')])):
                                    os.remove(os.path.join(dp, f))
                else:
                    os.rename(frm, to)
                say('Renamed animation %s -> %s' % (old, new))
            for l in listdir(os.path.join(dest, 'animations'), dirs=True):
                if len(l) > 20:
                    warn("Long animation name '%s'. Consider re-running with -Rename %s=Short -Force" % (l, l))

            c = state.get('character') or {}
            size = c.get('size') or {}
            say('\n== %s -> %s  (%sx%s, %s dirs, view: %s)' % (c.get('name'), dest.replace('\\', '/'), size.get('width'),
                                                             size.get('height'), c.get('directions'), c.get('view')))
            resize_odd_canvases(dest, int(size.get('width')), int(size.get('height')))
            build_spriteframes.build(dest, fps)
            anchor = measure_anchor.measure(dest)

            missing = []
            # from the folders on disk, not metadata.json: the manifest still lists anims that -Rename replaced
            for anim in listdir(os.path.join(dest, 'animations'), dirs=True):
                have = [d for d in listdir(os.path.join(dest, 'animations', anim), dirs=True)
                        if _frames(os.path.join(dest, 'animations', anim, d))]
                lack = [d for d in DIRECTIONS if d not in have]
                if lack:
                    missing.append('  %s: missing %s' % (anim, ', '.join(lack)))
            if missing:
                say('Direction gaps (the code falls back; fill them with animate_character + animation_group_id):')
                for m in missing:
                    say(m)
            say('Use: sprite_frames = %s, AnimatedSprite2D offset = Vector2(0, %d)'
                % (os.path.join(dest, 'sprite_frames.tres').replace('\\', '/'), anchor['OffsetY']))
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    a = _cli.parse(argv, {'Source': (_cli.STR, None), 'AnimsDir': (_cli.STR, 'anims'), 'Fps': (_cli.FLOAT, 10.0),
                          'Rename': (_cli.MAP, {}), 'Name': (_cli.STR, None), 'Force': (_cli.FLAG, False)},
                   positional=['Source'], doc=__doc__)
    if not a.Source:
        raise _cli.UsageError('-Source <zip or folder> is required')
    src = os.path.abspath(a.Source)
    os.chdir(ROOT)
    import_character(src, a.AnimsDir, a.Fps, a.Rename, a.Name, a.Force)


if __name__ == '__main__':
    run(main)
