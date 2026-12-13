"""save_ref: save reference images (screenshots pasted into the chat, files, downloads) for a brainstorm,
the moment they show up (docs/brainstorm.md, Sources). Pasted images live in a temp folder that gets
cleared, so they are saved right away, not at the end of the task.

Copies each image into the refs/ folder next to the brainstorm as s<N>_<slug>.<ext>, numbered after the
highest source id the brainstorm and its refs/ already use, creates refs/.gdignore, skips an image that is
already there (same bytes), and prints the Sources row to paste in (the embed is sized for the image: a
small pixel-art reference at a whole multiple of its width, anything else at 200 px).

With no brainstorm yet (an image pasted mid-task, the area not decided), the image goes to the inbox,
art/refs/, as <date>_<slug>.<ext>; the brainstorm skill moves it into a brainstorm's refs/ later
(-Dest <brainstorm> -Move).

Usage:
  ./tools/save_ref <image> [<image>...] -Dest levels/harbour/harbour.brainstorm.md -Slug gate,quay
  ./tools/save_ref <image> -Slug hairline                 # no brainstorm yet: into the inbox art/refs/
  ./tools/save_ref art/refs/2026-12-12_hairline.png -Dest characters/hero -Move

Options:
  -Dest <brainstorm file or its folder>   default: the inbox art/refs/
  -Slug <a,b,...>                         one short name per image (default: from the file name)
  -Move                                   move instead of copy (for images already in the inbox)
"""
import datetime
import hashlib
import os
import re
import shutil

import _cli
from _common import ROOT, ToolError, rel, run, say, walk_files

EXTS = ('.png', '.jpg', '.jpeg', '.gif', '.webp')
INBOX = os.path.join('art', 'refs')


def slugify(text):
    s = re.sub(r'[^a-z0-9]+', '_', text.lower()).strip('_')
    return s[:40] or 'ref'


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


def embed_width(path):
    try:
        from _png import Img
        w = Img.size(path)[0]
    except Exception:          # a JPEG or anything _png can't read the header of
        try:
            from PIL import Image
            with Image.open(path) as im:
                w = im.size[0]
        except Exception:
            return 200
    if w <= 200:
        return w * max(1, 200 // w)       # pixel art at a whole multiple of its size
    return 200


def next_source_id(folder, refs):
    """One past the highest S<N> the brainstorms in folder and the files in refs/ use."""
    top = 0
    for f in walk_files(folder, '.brainstorm.md') if os.path.isdir(folder) else []:
        if os.path.dirname(f) != folder:
            continue
        with open(f, encoding='utf-8-sig', errors='replace') as fh:
            for m in re.finditer(r'\bS(\d+)\b', fh.read()):
                top = max(top, int(m.group(1)))
    if os.path.isdir(refs):
        for n in os.listdir(refs):
            m = re.match(r's(\d+)_', n, re.I)
            if m:
                top = max(top, int(m.group(1)))
    return top + 1


def main(argv):
    a = _cli.parse(argv, {'Images': (_cli.LIST, []), 'Dest': (_cli.STR, None), 'Slug': (_cli.LIST, []),
                          'Move': (_cli.FLAG, False), 'Root': (_cli.STR, None)},
                   positional=('Images',), doc=__doc__)
    root = os.path.abspath(a.Root or ROOT)
    images = list(a.Images)
    if not images:
        raise ToolError('give the image(s) to save: ./tools/save_ref <image> [-Dest <brainstorm>] [-Slug name]')
    if a.Slug and len(a.Slug) != len(images):
        raise ToolError('-Slug has %d names for %d images' % (len(a.Slug), len(images)))
    for p in images:
        if not os.path.isfile(p):
            raise ToolError("%s doesn't exist (a pasted image's temp file may be gone: ask the user to paste it again)" % p)
        if os.path.splitext(p)[1].lower() not in EXTS:
            raise ToolError('%s: not an image (%s)' % (p, ', '.join(EXTS)))

    inbox = a.Dest is None
    if inbox:
        folder = os.path.join(root, INBOX)
        refs = folder
    else:
        dest = a.Dest if os.path.isabs(a.Dest) else os.path.join(root, a.Dest)
        folder = os.path.dirname(dest) if dest.endswith('.md') else dest
        refs = os.path.join(folder, 'refs')
    os.makedirs(refs, exist_ok=True)
    gdignore = os.path.join(refs, '.gdignore')
    if not os.path.exists(gdignore):
        open(gdignore, 'w').close()

    existing = {}
    for n in os.listdir(refs):
        full = os.path.join(refs, n)
        if os.path.isfile(full) and os.path.splitext(n)[1].lower() in EXTS:
            existing[digest(full)] = full

    sid = None if inbox else next_source_id(folder, refs)
    today = datetime.date.today().isoformat()
    rows = []
    for i, src in enumerate(images):
        slug = slugify(a.Slug[i] if a.Slug else re.sub(r'^(s\d+_|\d{4}-\d\d-\d\d_)', '', os.path.splitext(os.path.basename(src))[0]))
        ext = os.path.splitext(src)[1].lower().replace('.jpeg', '.jpg')
        h = digest(src)
        if h in existing and os.path.abspath(existing[h]) != os.path.abspath(src):
            say('%s is already saved as %s' % (src, rel(existing[h], root)), 'yellow')
            if a.Move:
                os.remove(src)
            continue
        if inbox:
            name = '%s_%s%s' % (today, slug, ext)
            k = 2
            while os.path.exists(os.path.join(refs, name)):
                name = '%s_%s_%d%s' % (today, slug, k, ext)
                k += 1
        else:
            name = 's%d_%s%s' % (sid, slug, ext)
        out = os.path.join(refs, name)
        (shutil.move if a.Move else shutil.copyfile)(src, out)
        existing[h] = out
        say('Saved %s' % rel(out, root), 'green')
        if not inbox:
            rows.append('| S%d | **To do:** what it is (user, %s) | <img src="refs/%s" width="%d"> | **To do:** concrete observations |'
                        % (sid, today, name, embed_width(out)))
            sid += 1
    if rows:
        say('\nSources rows for %s (fill in the To dos):' % rel(folder, root))
        for r in rows:
            say(r)
    elif inbox:
        say('In the inbox %s/ until a brainstorm takes it: ./tools/save_ref <file> -Dest <brainstorm> -Move'
            % rel(refs, root).replace('\\', '/'))
    return 0


if __name__ == '__main__':
    run(main)
