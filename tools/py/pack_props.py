"""pack_props: INTERNAL STEP. tools/fetch_pixellab does the packing; add assets to props/pixellab.json with
fetch_pixellab, never by packing hand-made folders.

Packs images into one horizontal sprite sheet per group, props/<category>/<name>.png, and keeps
props/catalog.json and the contact sheet (props/_preview/contact_sheet.png) up to date. The contact sheet tags
every unfinished frame (docs/art-finish.spec.md): an orange "D" (drawn, programmer art) or magenta "P" (pilot). Incremental:
existing frames keep their index, identical images (pixel hash) are skipped, new variants are appended.
In Godot: Sprite2D.texture = the sheet, hframes = catalog frames, frame = variant index.

Usage:
  ./tools/pack_props -ContactSheetOnly        # just re-render props/_preview/contact_sheet.png
  ./tools/pack_props -Source <folder>         # a folder staged as PL_<category>__<name>/rotations/*.png + metadata.json
"""
import os
import re

import _cli
from _common import ROOT, ToolError, from_res, project_root_above, read_json, run, say, sort_culture, sorted_dict, to_res, write_json, write_text
from _png import Img, text_width
import _finish as fin

TAGS = {'drawn': ('D', (230, 120, 20, 255)), 'pilot': ('P', (200, 40, 160, 255))}


class Packer(object):
    def __init__(self, dest='props'):
        self.dest = os.path.abspath(dest)
        os.makedirs(self.dest, exist_ok=True)
        self.root = project_root_above(self.dest)
        self.catalog_path = os.path.join(self.dest, 'catalog.json')
        self.catalog = read_json(self.catalog_path, {}) or {}

    def pack_group(self, key, frames_in, meta=None, raw=None):
        """frames_in: [(source name, Img)], in frame order. Existing frames first (stable indices), then new
        unique ones. meta: {'prompt', 'view'} of the first new frame."""
        raw = raw or 'PL_' + key.replace('/', '__')
        entry = self.catalog.get(key)
        hashes = list(entry['hashes']) if entry else []
        new = []
        for name, img in frames_in:
            h = img.pixel_hash()
            if h in hashes or any(h == x[1] for x in new):
                continue
            new.append((name, h, img))
        if not new and entry:
            say('  %-34s %3d frames (no change)' % (key, entry['frames']))
            return
        frames, sources = [], []
        if entry:
            sheet_img = Img.load(from_res(entry['sheet'], self.root))
            fw0, fh0 = int(entry['frame_width']), int(entry['frame_height'])
            for i in range(int(entry['frames'])):
                frames.append(sheet_img.crop(i * fw0, 0, fw0, fh0))
            sources = list(entry['sources'])
        for name, h, img in new:
            frames.append(img)
            hashes.append(h)
            sources.append(name)
        # frame size = max over variants; smaller ones are bottom-centred
        fw = max(f.width for f in frames)
        fh = max(f.height for f in frames)
        sheet = Img(fw * len(frames), fh)
        for i, f in enumerate(frames):
            sheet.draw(f, i * fw + round((fw - f.width) / 2), fh - f.height)
        out = os.path.join(self.dest, key + '.png')
        sheet.save(out)
        m = meta or {}
        self.catalog[key] = {
            'sheet': to_res(out, self.root),
            'frames': len(frames),
            'frame_width': fw,
            'frame_height': fh,
            'prompt': m['prompt'] if meta else entry['prompt'] if entry else raw.replace('_', ' '),
            'view': m.get('view') if meta else entry.get('view') if entry else None,
            'raw_name': raw,
            'sources': sources,
            'hashes': hashes,
        }
        say('  %-34s %3d frames (+%d)  %dx%d' % (key, len(frames), len(new), fw, fh))

    def save(self):
        self.catalog = sorted_dict(self.catalog)
        write_json(self.catalog_path, self.catalog)
        self.contact_sheet()

    def frame_finishes(self, key):
        """frame index -> finish (props/pixellab.json entry i is source PL_<key> / PL_<key>_<i+1>)."""
        man = read_json(os.path.join(self.root, 'props', 'pixellab.json'), {}) or {}
        es = man.get(key) or []
        es = es if isinstance(es, list) else [es]
        out = {}
        for i, src in enumerate(self.catalog.get(key, {}).get('sources') or []):
            m = re.search(r'_(\d+)$', src) if src != self.catalog[key].get('raw_name') else None
            n = int(m.group(1)) - 1 if m else 0
            if 0 <= n < len(es):
                out[i] = fin.entry_finish(es[n])[0]
        return out

    def contact_sheet(self):
        preview = os.path.join(self.dest, '_preview')
        os.makedirs(preview, exist_ok=True)
        write_text(os.path.join(preview, '.gdignore'), '')       # keeps Godot from importing previews
        cat = self.catalog
        keys = sort_culture(cat.keys())
        finishes = {k: self.frame_finishes(k) for k in keys}

        def label(k):
            fs = list(finishes[k].values())
            debt = ' '.join('%d %s' % (fs.count(f), f) for f in fin.UNFINISHED if f in fs)
            return '%s\n[%s] %sx%s%s' % (k, cat[k]['frames'], cat[k]['frame_width'], cat[k]['frame_height'],
                                          '\n' + debt if debt else '')
        labels = {k: label(k) for k in keys}
        cell, pad = 80, 16
        label_w = max(200, max([0] + [text_width(labels[k], 2) for k in keys]) + 12)
        max_frames = max([0] + [int(cat[k]['frames']) for k in keys])
        W = label_w + max(1, max_frames) * cell
        H = max(1, len(keys)) * (cell + pad) + 8
        sheet = Img(W, H)
        sheet.clear(222, 204, 160, 255)
        y = 4
        for k in keys:
            e = cat[k]
            sheet.text(4, y + 24, labels[k], (0, 0, 0, 255), 2)
            img = Img.load(from_res(e['sheet'], self.root))
            fw, fh = int(e['frame_width']), int(e['frame_height'])
            s = min((cell - 6) / float(fw), (cell - 6) / float(fh))
            for i in range(int(e['frames'])):
                x = label_w + i * cell
                sheet.draw(img, x + 3, y + 3, i * fw, 0, fw, fh, max(1, round(fw * s)), max(1, round(fh * s)))
                sheet.text(x + 2, y + cell, str(i), (0, 0, 0, 255), 1)
                tag = TAGS.get(finishes[k].get(i))
                if tag:                     # unfinished: a corner tag over the frame's top-left
                    letter, rgba = tag
                    sheet.rect(x + 1, y + 1, cell - 2, cell - 2, rgba, 1, dashed=True)
                    for ty in range(9):
                        for tx in range(9):
                            sheet.blend_pixel(x + 1 + tx, y + 1 + ty, *rgba)
                    sheet.text(x + 4, y + 3, letter, (255, 255, 255, 255), 1)
            y += cell + pad
        out = os.path.join(preview, 'contact_sheet.png')
        sheet.save(out)
        say('Contact sheet: ' + out.replace('\\', '/'))


def pack_staged(src, dest='props'):
    """A folder staged as PL_<category>__<name>/rotations/PL_<category>__<name>[_N].png (+ metadata.json)."""
    src = os.path.abspath(src)
    meta = {}
    pngs = []
    for d, dirs, files in os.walk(src):
        dirs.sort()
        for f in files:
            if f == 'metadata.json':
                for o in (read_json(os.path.join(d, f)) or {}).get('objects') or []:
                    for v in (o.get('rotations') or {}).values():
                        meta[os.path.splitext(v)[0]] = o
            elif f.lower().endswith('.png') and os.path.basename(d) == 'rotations':
                pngs.append(os.path.join(d, f))
    groups = {}
    for p in pngs:
        base = os.path.splitext(os.path.basename(p))[0]
        groups.setdefault(re.sub(r'_\d+$', '', base), []).append(p)
    packer = Packer(dest)
    for raw in sort_culture(groups.keys()):
        m = re.match(r'^PL_([a-z0-9_]+?)__([a-z0-9_]+)$', raw)
        if not m:
            raise ToolError("Unexpected group '%s': stage with tools/fetch_pixellab (PL_<category>__<name>)" % raw)
        key = '%s/%s' % (m.group(1), m.group(2))

        def order(p):
            n = re.search(r'_(\d+)$', os.path.splitext(os.path.basename(p))[0])
            return int(n.group(1)) if n else 1
        files = sorted(groups[raw], key=order)
        first = os.path.splitext(os.path.basename(files[0]))[0]
        packer.pack_group(key, [(os.path.splitext(os.path.basename(f))[0], Img.load(f)) for f in files], meta.get(first), raw)
    packer.save()


def main(argv):
    a = _cli.parse(argv, {'Source': (_cli.STR, None), 'Dest': (_cli.STR, 'props'), 'ContactSheetOnly': (_cli.FLAG, False)},
                   doc=__doc__)
    dest = os.path.abspath(a.Dest) if os.path.isabs(a.Dest) or os.path.exists(a.Dest) else os.path.join(ROOT, a.Dest)
    if a.ContactSheetOnly:
        Packer(dest).contact_sheet()
        return
    if not a.Source:
        raise _cli.UsageError('-Source is required (a folder staged like tools/fetch_pixellab stages them), or -ContactSheetOnly')
    pack_staged(a.Source, dest)


if __name__ == '__main__':
    run(main)
