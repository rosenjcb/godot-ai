"""Images for the tools, on Pillow (tools/requirements.txt). The same pixels on every OS.

Img wraps a Pillow RGBA image (img.im) with the few operations the tools share:

    Img.load(path)                   any PNG, as straight RGBA8
    Img.size(path)                   (width, height), from the header only
    Img(w, h)                        a transparent canvas
    img.save(path)                   an RGBA8 PNG
    img.crop(x, y, w, h)             a copy; pixels outside the image are transparent
    img.draw(src, dx, dy)            source-over, no scaling
    img.draw(src, dx, dy, sx, sy, sw, sh, dw, dh)   source-over, nearest-neighbour scaling
    img.opaque_rect([rx, ry, rw, rh])   (x, y, w, h) of the pixels with alpha > 0, region-relative; w = 0 if none
    img.pixel_hash()                 "WxH:<16 hex>": SHA-1 of the BGRA bytes, the hash props/catalog.json keeps
    img.clear(r, g, b, a)            fill
    img.rect(x, y, w, h, rgba, thickness, dashed)   outline, blended
    img.fill(x, y, w, h, rgba)       filled rectangle, blended
    img.text(x, y, text, rgba, scale)               built-in 3x5 pixel font (upper case), \\n for lines
    text_width(text, scale), text_height(text, scale)

Source-over keeps a source pixel exactly where it is opaque or lands on a transparent pixel, and the destination
where the source is transparent, so packing frames onto a sheet never changes a pixel.
"""
import hashlib

try:
    from PIL import Image, ImageChops
except ImportError:                       # the launchers install tools/requirements.txt into .venv
    raise SystemExit('ERROR: Pillow is missing. Run the tool through its launcher (./tools/<name>), which sets up '
                     '.venv from tools/requirements.txt, or: python -m pip install -r tools/requirements.txt')


class PngError(Exception):
    pass


class Img(object):
    __slots__ = ('im',)

    def __init__(self, w, h, im=None):
        if im is None:
            if w <= 0 or h <= 0:
                raise PngError('image size must be positive: %dx%d' % (w, h))
            im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        self.im = im

    @property
    def width(self):
        return self.im.width

    @property
    def height(self):
        return self.im.height

    @staticmethod
    def wrap(im):
        return Img(0, 0, im if im.mode == 'RGBA' else im.convert('RGBA'))

    @staticmethod
    def size(path):
        try:
            with Image.open(path) as im:
                return im.size
        except (OSError, ValueError) as e:
            raise PngError('%s: %s' % (path, e))

    @staticmethod
    def load(path):
        try:
            with Image.open(path) as im:
                im.load()
                return Img.wrap(im)
        except (OSError, ValueError) as e:
            raise PngError('%s: %s' % (path, e))

    def save(self, path):
        import os
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.im.save(path, 'PNG')

    def copy(self):
        return Img.wrap(self.im.copy())

    def crop(self, x, y, w, h):
        return Img.wrap(self.im.crop((x, y, x + w, y + h)))   # Pillow fills outside with transparent

    def clear(self, r, g, b, a):
        self.im.paste((r, g, b, a), (0, 0, self.width, self.height))

    def opaque_rect(self, rx=0, ry=0, rw=None, rh=None):
        if rw is None or rw <= 0:
            rx, ry, rw, rh = 0, 0, self.width, self.height
        box = self.im.getchannel('A').crop((rx, ry, rx + rw, ry + rh)).getbbox()
        if not box:
            return (0, 0, 0, 0)
        return (box[0], box[1], box[2] - box[0], box[3] - box[1])

    def pixel_hash(self):
        r, g, b, a = self.im.split()
        bgra = Image.merge('RGBA', (b, g, r, a)).tobytes()
        return '%dx%d:%s' % (self.width, self.height, hashlib.sha1(bgra).hexdigest()[:16].upper())

    def draw(self, src, dx, dy, sx=0, sy=0, sw=None, sh=None, dw=None, dh=None):
        """Source-over. Nearest-neighbour: destination pixel i samples source column sx + floor((i + 0.5) * sw / dw)."""
        if sw is None:
            sw, sh = src.width, src.height
        if dw is None:
            dw, dh = sw, sh
        if dw <= 0 or dh <= 0 or sw <= 0 or sh <= 0:
            return
        piece = src.im.crop((sx, sy, sx + sw, sy + sh))
        if (dw, dh) != (sw, sh):
            piece = piece.resize((dw, dh), Image.NEAREST)
        # clip to this image
        x0, y0 = max(0, -dx), max(0, -dy)
        x1, y1 = min(dw, self.width - dx), min(dh, self.height - dy)
        if x1 <= x0 or y1 <= y0:
            return
        piece = piece.crop((x0, y0, x1, y1))
        box = (dx + x0, dy + y0, dx + x1, dy + y1)
        under = self.im.crop(box)
        out = Image.alpha_composite(under, piece)
        sa, da = piece.getchannel('A'), under.getchannel('A')
        exact = ImageChops.lighter(sa.point(lambda v: 255 if v == 255 else 0), da.point(lambda v: 255 if v == 0 else 0))
        out.paste(piece, (0, 0), exact)                       # opaque source, or nothing under it: the source pixel
        out.paste(under, (0, 0), sa.point(lambda v: 255 if v == 0 else 0))   # transparent source: unchanged
        self.im.paste(out, box[:2])

    def _overlay(self, plot):
        """Draw points (x, y, rgba) on a transparent layer, then blend it on."""
        W, H = self.im.size
        pts = [(x, y, c) for x, y, c in plot if 0 <= x < W and 0 <= y < H and c[3]]
        if not pts:
            return
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
        x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
        layer = Image.new('RGBA', (x1 - x0 + 1, y1 - y0 + 1), (0, 0, 0, 0))
        put = layer.putpixel
        for x, y, c in pts:
            put((x - x0, y - y0), c)
        self.draw(Img.wrap(layer), x0, y0)

    def blend_pixel(self, x, y, r, g, b, a):
        self._overlay([(x, y, (r, g, b, a))])

    def fill(self, x, y, w, h, rgba):
        """A filled rectangle, blended."""
        if w > 0 and h > 0:
            self.draw(Img.wrap(Image.new('RGBA', (w, h), tuple(rgba))), x, y)

    def rect(self, x, y, w, h, rgba, thickness=1, dashed=False):
        if w <= 0 or h <= 0:
            return
        pts = {}
        for t in range(thickness):
            l, tp, rr, bt = x + t, y + t, x + w - 1 - t, y + h - 1 - t
            if rr < l or bt < tp:
                break
            for i in range(l, rr + 1):
                if not dashed or ((i - l) // 3) % 2 == 0:
                    pts[(i, tp)] = pts[(i, bt)] = 1
            for j in range(tp + 1, bt):
                if not dashed or ((j - tp) // 3) % 2 == 0:
                    pts[(l, j)] = pts[(rr, j)] = 1
        self._overlay((px, py, tuple(rgba)) for px, py in pts)

    def text(self, x, y, s, rgba, scale=1):
        pts = []
        cx, cy = x, y
        for ch in s:
            if ch == '\n':
                cx = x
                cy += 7 * scale
                continue
            bits = _FONT.get(ch.upper(), _FONT['?'])
            for j in range(5):
                for i in range(3):
                    if bits[j * 3 + i] == '#':
                        for v in range(scale):
                            for u in range(scale):
                                pts.append((cx + i * scale + u, cy + j * scale + v, tuple(rgba)))
            cx += 4 * scale
        self._overlay(pts)


def text_width(s, scale=1):
    return max(len(line) * 4 * scale for line in s.split('\n'))


def text_height(s, scale=1):
    return len(s.split('\n')) * 7 * scale


# 3x5 glyphs, row by row ('#' = ink)
_FONT = {}
for _g in (
        "A.#.#.#####.##.#", "B##.#.###.#.###.", "C.###..#..#...##", "D##.#.##.##.###.", "E####..##.#..###", "F####..##.#..#..", "G.###..#.##.#.##",
        "H#.##.#####.##.#", "I###.#..#..#.###", "J..#..#..##.#.#.", "K#.##.###.#.##.#", "L#..#..#..#..###", "M#.########.##.#", "N##.#.##.##.##.#",
        "O.#.#.##.##.#.#.", "P##.#.###.#..#..", "Q.#.#.##.###..##", "R##.#.###.#.##.#", "S.###...#...###.", "T###.#..#..#..#.", "U#.##.##.##.####",
        "V#.##.##.##.#.#.", "W#.##.########.#", "X#.##.#.#.#.##.#", "Y#.##.#.#..#..#.", "Z###..#.#.#..###",
        "0####.##.##.####", "1.#.##..#..#.###", "2##...#.#.#..###", "3##...#.#...###.", "4#.##.####..#..#", "5####..##...###.",
        "6.###..####.####", "7###..#.#..#..#.", "8####.#####.####", "9####.####..###.",
        " ...............", "/..#..#.#.#..#..", "##.#####.#####.#", "[##.#..#..#..##.", "].##..#..#..#.##", "_............###",
        "-......###......", "..............#.", ":....#.....#....", "(.#.#..#..#...#.", ").#...#..#..#.#.", ",..........#.#..",
        "+....#.###.#....", "=...###...###...", "?##...#.#.....#.", "'.#..#..........", "%#.#..#.#.#..#.#"):
    _FONT[_g[0]] = _g[1:]
