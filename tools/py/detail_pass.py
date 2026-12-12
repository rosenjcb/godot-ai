"""detail_pass: turn PixelLab detail passes into a finished frame (docs/art-style.spec.md rule 8,
docs/art-finish.spec.md). A detail pass (edit_image_pro_flash on an approved drawing) adds the fine detail;
this tool puts it back on the drawing so the drawing still rules the shape, the colours and the outline.

  ./tools/detail_pass cut <drawing.png> -Box x0,y0,x1,y1 [x0,y0,x1,y1 ...] [-Out <dir>]
      Cut objects out of a drawing for their own passes (rule 7: a pass works on one object at prop size,
      and calm stone or plaster gets nothing from one). Writes <dir>/<name>__<i>.png and <dir>/crops.json,
      and prints each crop's price. Default <dir>: .cache/detail/<name>/. Put each pass result in
      <dir>/out/ under the crop's file name.

  ./tools/detail_pass apply <drawing.png> (-Pass <result.png> | -Crops <dir>) [-Keep boxes] [-Border N]
                            [-Despeckle] [-Out <file>]
      Build <drawing>.detail.png: the pass result (a whole-frame pass, or the crops in <dir>/out/ pasted at
      their boxes, any missing crop staying as drawn), then
        - transparent wherever the drawing is transparent, and the drawing's pixel where the pass ate one;
        - every colour snapped to art/palette.json;
        - the drawing's ink outline kept around the silhouette;
        - -Keep x0,y0,x1,y1 ... : boxes put back from the drawing (lettering, price cards, anything the pass
          garbled; x1/y1 exclusive);
        - -Border N : the outer N px put back from the drawing (tiles stay seamless);
        - -Despeckle : a lone pixel unlike all 8 neighbours takes their majority colour.

  ./tools/detail_pass keep <drawing.png> -Keep x0,y0,x1,y1 [...] [-Detail <file>]
      Put boxes of the drawing back over an existing detail frame (default <drawing>.detail.png).

  ./tools/detail_pass graft <old drawing.png> <old detail.png> <new drawing.png> [-Out <file>]
      The drawing changed after its pass: carry the pass over for free. Starts from the new drawing and copies
      only the pixels the pass changed on the old one. Default -Out: <new drawing>.detail.png.

  ./tools/detail_pass split <sheet.png or URL> -Width W -Names a,b,c [-Out <dir>]
      Cut a strip of frames side by side (a pixelart_workbench drawing's full.png) into one PNG per frame.

Record the finished frame with fetch_pixellab -Finish <cat/name> -Frame N -DetailJob <job id> -Url <detail png>.
"""
import json
import os
import re

import _cli
import _finish as fin
from _common import ROOT, ToolError, download, rel, say
from _png import Img

INK = (20, 17, 14)
N8 = [(dx, dy) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dx or dy]


def boxes(values):
    """['4', '0', '16', '15', ...] or ['4,0,16,15'] -> [(4, 0, 16, 15), ...]."""
    nums = []
    for v in values or []:
        nums += [int(x) for x in re.split(r'[,\s]+', str(v).strip()) if x != '']
    if len(nums) % 4:
        raise _cli.UsageError('boxes are 4 numbers each: x0,y0,x1,y1 (x1/y1 exclusive)')
    out = [tuple(nums[i:i + 4]) for i in range(0, len(nums), 4)]
    for b in out:
        if b[2] <= b[0] or b[3] <= b[1]:
            raise _cli.UsageError('empty box %s: x1/y1 must be bigger than x0/y0' % (b,))
    return out


def detail_path(drawing):
    return drawing[:-4] + '.detail.png' if drawing.lower().endswith('.png') else drawing + '.detail.png'


def load_palette(root):
    try:
        with open(os.path.join(root, 'art/palette.json'), encoding='utf-8') as f:
            j = json.load(f)
    except (OSError, ValueError) as e:
        raise ToolError('art/palette.json: %s' % e)
    cols = {}
    for k, v in (j.get('colors') or {}).items():
        v = v.lstrip('#')
        cols[k] = (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16))
    if not cols:
        raise ToolError('art/palette.json has no colors')
    return cols


class Snap(object):
    """Nearest palette colour, weighted for the eye (green counts most)."""
    def __init__(self, cols):
        self.pal = list(cols.values())
        self.cache = {}

    def __call__(self, c):
        r = self.cache.get(c)
        if r is None:
            r = min(self.pal, key=lambda p: (p[0] - c[0]) ** 2 * 2 + (p[1] - c[1]) ** 2 * 4 + (p[2] - c[2]) ** 2 * 3)
            self.cache[c] = r
        return r


def paste(dst, src, x, y):
    """Copy src's pixels onto dst at (x, y), replacing (no blending), clipped to dst."""
    W, H = dst.width, dst.height
    x0, x1 = max(0, -x), min(src.width, W - x)
    if x1 <= x0:
        return
    for j in range(src.height):
        dy = y + j
        if 0 <= dy < H:
            s = (j * src.width + x0) * 4
            d = (dy * W + x + x0) * 4
            dst.px[d:d + (x1 - x0) * 4] = src.px[s:s + (x1 - x0) * 4]


def put_back(det, orig, bxs):
    for x0, y0, x1, y1 in bxs:
        paste(det, orig.crop(x0, y0, x1 - x0, y1 - y0), x0, y0)


def copy_img(img):
    return Img(img.width, img.height, bytearray(img.px))


def finish(orig, det, cols, keep=(), border=0, despeckle=False):
    """The post-process of a pass result det (same size as the drawing orig)."""
    W, H = orig.width, orig.height
    snap = Snap(cols)
    op, px = orig.px, det.px
    for i in range(0, W * H * 4, 4):
        if op[i + 3] == 0:
            px[i:i + 4] = b'\0\0\0\0'
            continue
        if px[i + 3] < 128:                      # the pass ate a pixel: take the drawing's
            c = (op[i], op[i + 1], op[i + 2])
        else:
            c = (px[i], px[i + 1], px[i + 2])
        r, g, b = snap(c)
        px[i:i + 4] = bytes((r, g, b, 255))
    ink = cols.get('ink') or snap(INK)
    for y in range(H):                           # the silhouette keeps the drawing's ink outline (rule 4)
        for x in range(W):
            i = (y * W + x) * 4
            if op[i + 3] and (op[i], op[i + 1], op[i + 2]) == ink:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if not (0 <= nx < W and 0 <= ny < H) or op[(ny * W + nx) * 4 + 3] == 0:
                        px[i:i + 4] = op[i:i + 4]
                        break
    if border:
        b = border
        put_back(det, orig, [(0, 0, W, b), (0, H - b, W, H), (0, 0, b, H), (W - b, 0, W, H)])
    if despeckle:
        src = bytes(px)
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                i = (y * W + x) * 4
                me = src[i:i + 4]
                nb = [src[((y + dy) * W + x + dx) * 4:((y + dy) * W + x + dx) * 4 + 4] for dx, dy in N8]
                if me not in nb:
                    px[i:i + 4] = max(set(nb), key=nb.count)
    put_back(det, orig, keep)
    return det


def colours(img):
    seen = set()
    p = img.px
    for i in range(0, len(p), 4):
        if p[i + 3]:
            seen.add(bytes(p[i:i + 3]))
    return len(seen)


def need(path, what):
    if not path:
        raise _cli.UsageError('%s is required' % what)
    if not os.path.isfile(path) and not re.match(r'^https?://', path):
        raise ToolError('%s: no such file' % path)
    return path


def cmd_cut(a, root):
    drawing = need(a.Drawing, 'the drawing')
    bxs = boxes(a.Box)
    if not bxs:
        raise _cli.UsageError('-Box x0,y0,x1,y1 [...]: the objects to cut out')
    name = os.path.splitext(os.path.basename(drawing))[0]
    out = a.Out or os.path.join(root, '.cache', 'detail', name)
    img = Img.load(drawing)
    prices = fin.load_prices(root)
    crops = []
    total = 0
    for i, (x0, y0, x1, y1) in enumerate(bxs):
        f = '%s__%d.png' % (name, i)
        img.crop(x0, y0, x1 - x0, y1 - y0).save(os.path.join(out, f))
        cost, pieces = fin.price(x1 - x0, y1 - y0, prices)
        total += cost or 0
        crops.append({'file': f, 'box': [x0, y0, x1, y1]})
        say('%-28s %dx%d  %s' % (f, x1 - x0, y1 - y0, '%d gen%s' % (cost, ' in %d pieces' % pieces if pieces > 1 else '') if cost is not None else 'unpriced'))
    with open(os.path.join(out, 'crops.json'), 'w', encoding='utf-8') as fh:
        json.dump({'drawing': rel(os.path.abspath(drawing), root), 'crops': crops}, fh, indent=2)
    os.makedirs(os.path.join(out, 'out'), exist_ok=True)
    say('%d crops in %s (about %d generations). Save each pass result as %s/out/<crop file>, then: '
        './tools/detail_pass apply %s -Crops %s' % (len(crops), rel(out, root), total, rel(out, root), rel(drawing, root), rel(out, root)))
    return 0


def cmd_apply(a, root):
    drawing = need(a.Drawing, 'the drawing')
    orig = Img.load(drawing)
    if bool(a.Pass) == bool(a.Crops):
        raise _cli.UsageError('give the pass result: -Pass <png> (a whole-frame pass) or -Crops <dir> (from cut)')
    if a.Pass:
        det = Img.load(need(a.Pass, '-Pass'))
        if (det.width, det.height) != (orig.width, orig.height):
            raise ToolError('the pass is %dx%d, the drawing %dx%d: crop or pad it to the drawing first (or use cut/-Crops)'
                            % (det.width, det.height, orig.width, orig.height))
    else:
        try:
            with open(os.path.join(a.Crops, 'crops.json'), encoding='utf-8') as fh:
                spec = json.load(fh)
        except (OSError, ValueError) as e:
            raise ToolError('%s/crops.json: %s (made by detail_pass cut)' % (a.Crops, e))
        det = copy_img(orig)
        used = 0
        for c in spec.get('crops', []):
            p = os.path.join(a.Crops, 'out', c['file'])
            if not os.path.isfile(p):
                say('  %s: no pass result, stays as drawn' % c['file'])
                continue
            x0, y0, x1, y1 = c['box']
            piece = Img.load(p)
            if (piece.width, piece.height) != (x1 - x0, y1 - y0):
                raise ToolError('%s is %dx%d, its box %dx%d' % (p, piece.width, piece.height, x1 - x0, y1 - y0))
            paste(det, piece, x0, y0)
            used += 1
        if not used:
            raise ToolError('no pass results in %s/out/' % a.Crops)
    finish(orig, det, load_palette(root), boxes(a.Keep), a.Border or 0, a.Despeckle)
    out = a.Out or detail_path(drawing)
    det.save(out)
    say('wrote %s: %dx%d, %d colours' % (rel(os.path.abspath(out), root), det.width, det.height, colours(det)))
    return 0


def cmd_keep(a, root):
    drawing = need(a.Drawing, 'the drawing')
    bxs = boxes(a.Keep)
    if not bxs:
        raise _cli.UsageError('-Keep x0,y0,x1,y1 [...]: the boxes to put back from the drawing')
    target = need(a.Detail or detail_path(drawing), 'the detail frame')
    orig, det = Img.load(drawing), Img.load(target)
    if (det.width, det.height) != (orig.width, orig.height):
        raise ToolError('%s and %s differ in size' % (drawing, target))
    put_back(det, orig, bxs)
    det.save(target)
    say('%s: kept %d box(es) from the drawing' % (rel(os.path.abspath(target), root), len(bxs)))
    return 0


def cmd_graft(a, root):
    od, odet, nd = need(a.Drawing, 'the old drawing'), need(a.Second, 'the old detail'), need(a.Third, 'the new drawing')
    A, B, N = Img.load(od), Img.load(odet), Img.load(nd)
    if not ((A.width, A.height) == (B.width, B.height) == (N.width, N.height)):
        raise ToolError('the three images differ in size')
    out = copy_img(N)
    k = 0
    for i in range(0, len(A.px), 4):
        if A.px[i:i + 4] != B.px[i:i + 4]:
            out.px[i:i + 4] = B.px[i:i + 4]
            k += 1
    dst = a.Out or detail_path(nd)
    out.save(dst)
    say('wrote %s: %d pixels carried over from the pass' % (rel(os.path.abspath(dst), root), k))
    return 0


def cmd_split(a, root):
    src = need(a.Drawing, 'the sheet (PNG or URL)')
    if not a.Width or not a.Names:
        raise _cli.UsageError('-Width W -Names a,b,c')
    if re.match(r'^https?://', src):
        tmp = os.path.join(root, '.cache', 'detail', 'split_download.png')
        os.makedirs(os.path.dirname(tmp), exist_ok=True)
        download(src, tmp)
        src = tmp
    sheet = Img.load(src)
    if sheet.width != a.Width * len(a.Names):
        raise ToolError('the sheet is %d px wide, expected %d x %d' % (sheet.width, a.Width, len(a.Names)))
    out = a.Out or os.getcwd()
    for i, n in enumerate(a.Names):
        f = n if n.lower().endswith('.png') else n + '.png'
        sheet.crop(i * a.Width, 0, a.Width, sheet.height).save(os.path.join(out, f))
        say(os.path.join(rel(os.path.abspath(out), root), f))
    return 0


def main(argv):
    a = _cli.parse(argv, {'Mode': (_cli.STR, None), 'Drawing': (_cli.STR, None), 'Second': (_cli.STR, None),
                          'Third': (_cli.STR, None), 'Box': (_cli.LIST, []), 'Keep': (_cli.LIST, []),
                          'Pass': (_cli.STR, None), 'Crops': (_cli.STR, None), 'Border': (_cli.INT, 0),
                          'Despeckle': (_cli.FLAG, False), 'Detail': (_cli.STR, None), 'Out': (_cli.STR, None),
                          'Width': (_cli.INT, 0), 'Names': (_cli.LIST, []), 'Root': (_cli.STR, None)},
                   positional=('Mode', 'Drawing', 'Second', 'Third'), doc=__doc__)
    root = os.path.abspath(os.path.expanduser(a.Root)) if a.Root else ROOT
    modes = {'cut': cmd_cut, 'apply': cmd_apply, 'keep': cmd_keep, 'graft': cmd_graft, 'split': cmd_split}
    if a.Mode not in modes:
        raise _cli.UsageError('first word: %s (./tools/detail_pass -Help)' % ', '.join(modes))
    return modes[a.Mode](a, root)


if __name__ == '__main__':
    from _common import run
    run(main)
