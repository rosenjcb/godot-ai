"""check_brainstorms: every reference image of a brainstorm must show up when the brainstorm is opened
(docs/brainstorm.md). Run by the pre-commit hook (.githooks/).

Fails when, in a *.brainstorm.md:
  - an image in the refs/ folder next to it isn't embedded in it (![..](refs/x.png) or <img src="refs/x.png">);
  - an embedded image doesn't exist (a broken picture: write a missing one as `refs/x.png` in code, with a To do);
  - an embedded image is a web URL (bundle it in refs/ instead: the web copy can vanish);
  - it only links to an image ([x](../../mockups/a.png)) without embedding it;
  - its refs/ folder has images but no .gdignore (Godot would import them).
Code spans and fenced code blocks are ignored, so `refs/s9_gate.png` in backticks is a plain mention.

Usage:
  ./tools/check_brainstorms [-Root <project>]
"""
import os
import re
import urllib.parse

import _cli
from _common import ROOT, rel, run, say, walk_files

IMAGE = re.compile(r'\.(png|jpe?g|gif|webp|svg)$', re.I)
FENCE = re.compile(r'^\s*(```|~~~).*?^\s*\1', re.M | re.S)
SPAN = re.compile(r'`[^`\r\n]*`')
EMBED_MD = re.compile(r'!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+"[^"]*")?\s*\)')
EMBED_HTML = re.compile(r'<img\b[^>]*?\bsrc\s*=\s*["\']([^"\']+)["\']', re.I)
LINK = re.compile(r'(?<![!\]])\[[^\]]*\]\(\s*<?([^)\s>]+)>?\s*\)')


def resolve(folder, target):
    """A markdown/HTML target as a full path (lower-cased for comparing), None for web URLs."""
    t = urllib.parse.unquote(re.split(r'[?#]', target, 1)[0])
    if re.match(r'^[a-z]+://', t, re.I):
        return None
    return os.path.normpath(os.path.join(folder, t))


def key(path):
    return os.path.normcase(path).lower()


def main(argv):
    a = _cli.parse(argv, {'Root': (_cli.STR, None)}, doc=__doc__)
    root = os.path.abspath(a.Root or ROOT)
    errors = []
    files = walk_files(root, '.brainstorm.md')
    embedded = {}           # folder -> embedded paths (by any brainstorm in that folder)
    for f in files:
        r = rel(f, root)
        folder = os.path.dirname(f)
        with open(f, encoding='utf-8-sig', errors='replace') as fh:
            text = fh.read()
        text = FENCE.sub('', text)
        text = SPAN.sub('', text)
        embeds = [m.group(1) for m in EMBED_MD.finditer(text)] + [m.group(1) for m in EMBED_HTML.finditer(text)]
        seen = embedded.setdefault(folder, set())
        for e in embeds:
            full = resolve(folder, e)
            if not full:
                errors.append('%s: embeds the web image %s; save it in refs/ and embed that' % (r, e))
                continue
            seen.add(key(full))
            if not os.path.isfile(full):
                errors.append("%s: embeds %s, which doesn't exist; save it there, or write it as `%s` (code) "
                              "with a To do until it is saved" % (r, e, e))
        # plain links to images: the picture has to be visible, not one click away
        for m in LINK.finditer(text):
            t = m.group(1)
            if not IMAGE.search(t):
                continue
            full = resolve(folder, t)
            if full and key(full) not in seen:
                errors.append('%s: links to the image %s without showing it; embed it (<img src="%s" width="200">)' % (r, t, t))

    # every image in a brainstorm's refs/ folder is shown by a brainstorm in that folder
    refs_dirs = 0
    for folder in sorted(set(os.path.dirname(f) for f in files)):
        refs = os.path.join(folder, 'refs')
        if not os.path.isdir(refs):
            continue
        images = [os.path.join(d, n) for d, _, ns in os.walk(refs) for n in sorted(ns) if IMAGE.search(n)]
        if not images:
            continue
        refs_dirs += 1
        if not os.path.exists(os.path.join(refs, '.gdignore')):
            errors.append("%s/: add an empty .gdignore so Godot doesn't import the reference images" % rel(refs, root))
        for img in images:
            if key(img) not in embedded.get(folder, set()):
                errors.append("%s isn't shown in any brainstorm in %s/; embed it in its Sources row (<img src=\"%s\" width=\"200\">)"
                              % (rel(img, root), rel(folder, root), rel(img, folder)))
    if errors:
        say('Brainstorm image check failed (%d):' % len(errors), 'red')
        for e in errors:
            say('  ' + e)
        say('Format: docs/brainstorm.md (Sources).')
        return 1
    say('Brainstorm image check OK (%d brainstorms, %d refs folders)' % (len(files), refs_dirs))
    return 0


if __name__ == '__main__':
    run(main)
