"""PNG images for the tools, in pure Python (standard library only): the same pixels on every OS.

Img holds straight (non-premultiplied) RGBA8 pixels, row-major, in a bytearray.

    Img.load(path)                   decode a PNG (any bit depth and colour type, palette, tRNS, Adam7)
    Img.size(path)                   (width, height) from the header only
    Img(w, h)                        a transparent canvas
    img.save(path)                   encode as an RGBA8 PNG
    img.crop(x, y, w, h)             a raw copy; pixels outside the image are transparent
    img.draw(src, dx, dy)            source-over, no scaling
    img.draw(src, dx, dy, sx, sy, sw, sh, dw, dh)   source-over, nearest-neighbour scaling
    img.opaque_rect([rx, ry, rw, rh])   (x, y, w, h) of the pixels with alpha > 0, region-relative; w = 0 if none
    img.pixel_hash()                 "WxH:<16 hex>": SHA-1 of the BGRA bytes, the hash props/catalog.json keeps
    img.clear(r, g, b, a)            fill
    img.rect(x, y, w, h, rgba, thickness, dashed)   outline, blended
    img.text(x, y, text, rgba, scale)               built-in 3x5 pixel font (upper case), \\n for lines
    text_width(text, scale), text_height(text, scale)
"""
import hashlib
import struct
import sys
import zlib
from array import array

_SIG = b'\x89PNG\r\n\x1a\n'
_LITTLE = sys.byteorder == 'little'


class PngError(Exception):
    pass


def _u32(px):
    """A uint32 view of RGBA bytes: one int per pixel, r | g << 8 | b << 16 | a << 24."""
    a = array('I')
    if a.itemsize != 4:
        a = array('L')
    a.frombytes(bytes(px))
    if not _LITTLE:
        a.byteswap()
    return a


def _from_u32(a):
    if not _LITTLE:
        a = array(a.typecode, a)
        a.byteswap()
    return a.tobytes()


class Img(object):
    __slots__ = ('width', 'height', 'px')

    def __init__(self, w, h, px=None):
        if w <= 0 or h <= 0:
            raise PngError('image size must be positive: %dx%d' % (w, h))
        self.width, self.height = w, h
        self.px = bytearray(w * h * 4) if px is None else px

    # ------------------------------------------------------------------------------- decode
    @staticmethod
    def size(path):
        with open(path, 'rb') as f:
            b = f.read(24)
        if len(b) != 24 or b[:8] != _SIG:
            raise PngError(path + ': not a PNG')
        return struct.unpack('>II', b[16:24])

    @staticmethod
    def load(path):
        with open(path, 'rb') as f:
            data = f.read()
        try:
            return Img.decode(data)
        except (PngError, zlib.error, struct.error, IndexError) as e:
            raise PngError('%s: %s' % (path, e))

    @staticmethod
    def decode(d):
        if d[:8] != _SIG:
            raise PngError('not a PNG')
        w = h = depth = ctype = interlace = 0
        plte = trns = None
        idat = []
        p = 8
        while p + 8 <= len(d):
            ln, typ = struct.unpack('>I4s', d[p:p + 8])
            data = d[p + 8:p + 8 + ln]
            if len(data) != ln:
                raise PngError('truncated chunk ' + typ.decode('latin-1'))
            if typ == b'IHDR':
                w, h, depth, ctype, _, _, interlace = struct.unpack('>IIBBBBB', data)
            elif typ == b'PLTE':
                plte = data
            elif typ == b'tRNS':
                trns = data
            elif typ == b'IDAT':
                idat.append(data)
            elif typ == b'IEND':
                break
            p += 12 + ln
        if w <= 0 or h <= 0:
            raise PngError('no IHDR')
        channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
        if channels is None:
            raise PngError('unknown colour type %d' % ctype)
        if ctype == 3 and plte is None:
            raise PngError('palette image without PLTE')
        raw = zlib.decompress(b''.join(idat))
        img = Img(w, h)
        bits = channels * depth
        bpp = max(1, bits // 8)
        conv = _Converter(ctype, depth, plte, trns)
        if interlace == 0:
            _decode_pass(raw, 0, img, 0, 0, 1, 1, w, h, bits, bpp, conv)
        else:
            pos = 0
            for x0, y0, dx, dy in ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)):
                pw = (w - x0 + dx - 1) // dx
                ph = (h - y0 + dy - 1) // dy
                if pw > 0 and ph > 0:
                    pos = _decode_pass(raw, pos, img, x0, y0, dx, dy, pw, ph, bits, bpp, conv)
        return img

    # ------------------------------------------------------------------------------- encode
    def encode(self):
        """RGBA8, one filter for the whole image (none, sub or up, whichever compresses smallest)."""
        w, h = self.width, self.height
        stride = w * 4
        raw = bytes(self.px)
        n = len(raw)
        prev = bytes(stride) + raw[:n - stride]
        left = b''.join(bytes(4) + raw[r:r + stride - 4] for r in range(0, n, stride))
        best = None
        for f, data in ((0, raw), (1, _sub_bytes(raw, left)), (2, _sub_bytes(raw, prev))):
            fb = bytes((f,))
            z = zlib.compress(b''.join(fb + data[r:r + stride] for r in range(0, n, stride)), 9)
            if best is None or len(z) < len(best):
                best = z
        out = [_SIG, _chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)), _chunk(b'IDAT', best), _chunk(b'IEND', b'')]
        return b''.join(out)

    def save(self, path):
        import os
        d = os.path.dirname(os.path.abspath(path))
        os.makedirs(d, exist_ok=True)
        with open(path, 'wb') as f:
            f.write(self.encode())

    # ------------------------------------------------------------------------------- pixels
    def crop(self, x, y, w, h):
        o = Img(w, h)
        src, dst, W = self.px, o.px, self.width
        x0, x1 = max(0, -x), min(w, W - x)
        if x1 <= x0:
            return o
        for j in range(h):
            sy = y + j
            if 0 <= sy < self.height:
                s = (sy * W + x + x0) * 4
                d = (j * w + x0) * 4
                dst[d:d + (x1 - x0) * 4] = src[s:s + (x1 - x0) * 4]
        return o

    def clear(self, r, g, b, a):
        self.px[:] = bytes((r, g, b, a)) * (self.width * self.height)

    def opaque_rect(self, rx=0, ry=0, rw=None, rh=None):
        if rw is None or rw <= 0:
            rx, ry, rw, rh = 0, 0, self.width, self.height
        W = self.width
        xa, xb = max(0, rx), min(W, rx + rw)
        x0, y0, x1, y1 = 1 << 30, 1 << 30, -1, -1
        if xb > xa:
            for y in range(max(0, ry), min(self.height, ry + rh)):
                s = (y * W + xa) * 4
                alpha = self.px[s + 3:s + (xb - xa) * 4:4]
                t = alpha.lstrip(b'\x00')
                if not t:
                    continue
                first = xa + len(alpha) - len(t)
                last = xa + len(alpha.rstrip(b'\x00')) - 1
                x0, x1 = min(x0, first), max(x1, last)
                y0 = min(y0, y)
                y1 = y
        if x1 < 0:
            return (0, 0, 0, 0)
        return (x0 - rx, y0 - ry, x1 - x0 + 1, y1 - y0 + 1)

    def pixel_hash(self):
        px = self.px
        bgra = bytearray(px)
        bgra[0::4] = px[2::4]
        bgra[2::4] = px[0::4]
        return '%dx%d:%s' % (self.width, self.height, hashlib.sha1(bytes(bgra)).hexdigest()[:16].upper())

    def draw(self, src, dx, dy, sx=0, sy=0, sw=None, sh=None, dw=None, dh=None):
        """Source-over. Nearest-neighbour: destination pixel i samples source column sx + floor((i + 0.5) * sw / dw)."""
        if sw is None:
            sw, sh = src.width, src.height
        if dw is None:
            dw, dh = sw, sh
        if dw <= 0 or dh <= 0:
            return
        cols = [sx + _floor((i + 0.5) * sw / dw) for i in range(dw)]
        # destination columns that land inside this image and sample inside the source
        pairs = [(dx + i, c) for i, c in enumerate(cols) if 0 <= c < src.width and 0 <= dx + i < self.width]
        if not pairs:
            return
        d_lo, d_hi = pairs[0][0], pairs[-1][0] + 1
        straight = all(pairs[k][1] - pairs[0][1] == pairs[k][0] - d_lo for k in range(len(pairs))) and len(pairs) == d_hi - d_lo
        spx, dpx = src.px, self.px
        for j in range(dh):
            y = sy + _floor((j + 0.5) * sh / dh)
            ty = dy + j
            if y < 0 or y >= src.height or ty < 0 or ty >= self.height:
                continue
            srow = _u32(spx[y * src.width * 4:(y + 1) * src.width * 4])
            if straight:
                s = [srow[pairs[0][1] + k] for k in range(len(pairs))]
            else:
                s = [srow[c] for _, c in pairs]
            ds = (ty * self.width + d_lo) * 4
            de = (ty * self.width + d_hi) * 4
            drow = _u32(dpx[ds:de])
            changed = False
            for k in range(len(s)):
                p = s[k]
                a = p >> 24
                if a == 0:
                    continue
                q = drow[k]
                if a == 255 or (q >> 24) == 0:
                    drow[k] = p
                else:
                    drow[k] = _blend(p, q)
                changed = True
            if changed:
                dpx[ds:de] = _from_u32(drow)

    def blend_pixel(self, x, y, r, g, b, a):
        if a == 0 or x < 0 or y < 0 or x >= self.width or y >= self.height:
            return
        o = (y * self.width + x) * 4
        px = self.px
        if a == 255 or px[o + 3] == 0:
            px[o:o + 4] = bytes((r, g, b, a))
            return
        q = px[o] | px[o + 1] << 8 | px[o + 2] << 16 | px[o + 3] << 24
        v = _blend(r | g << 8 | b << 16 | a << 24, q)
        px[o:o + 4] = bytes((v & 255, v >> 8 & 255, v >> 16 & 255, v >> 24))

    def rect(self, x, y, w, h, rgba, thickness=1, dashed=False):
        if w <= 0 or h <= 0:
            return
        r, g, b, a = rgba
        for t in range(thickness):
            l, tp, rr, bt = x + t, y + t, x + w - 1 - t, y + h - 1 - t
            if rr < l or bt < tp:
                break
            for i in range(l, rr + 1):
                if not dashed or ((i - l) // 3) % 2 == 0:
                    self.blend_pixel(i, tp, r, g, b, a)
                    if bt != tp:
                        self.blend_pixel(i, bt, r, g, b, a)
            for j in range(tp + 1, bt):
                if not dashed or ((j - tp) // 3) % 2 == 0:
                    self.blend_pixel(l, j, r, g, b, a)
                    if rr != l:
                        self.blend_pixel(rr, j, r, g, b, a)

    def text(self, x, y, s, rgba, scale=1):
        r, g, b, a = rgba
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
                                self.blend_pixel(cx + i * scale + u, cy + j * scale + v, r, g, b, a)
            cx += 4 * scale


def text_width(s, scale=1):
    return max(len(line) * 4 * scale for line in s.split('\n'))


def text_height(s, scale=1):
    return len(s.split('\n')) * 7 * scale


# ------------------------------------------------------------------------------------- internals

def _floor(v):
    i = int(v)
    return i - 1 if v < i else i


def _blend(p, q):
    """Source-over of straight-alpha pixel p onto q (both uint32 RGBA), rounded half to even."""
    sa = (p >> 24) / 255.0
    da = (q >> 24) / 255.0
    oa = sa + da * (1 - sa)
    r = round(((p & 255) * sa + (q & 255) * da * (1 - sa)) / oa)
    g = round(((p >> 8 & 255) * sa + (q >> 8 & 255) * da * (1 - sa)) / oa)
    b = round(((p >> 16 & 255) * sa + (q >> 16 & 255) * da * (1 - sa)) / oa)
    return r | g << 8 | b << 16 | round(oa * 255) << 24


def _sub_bytes(x, y):
    """(x - y) mod 256 for every byte, on the whole buffer at once (SWAR on big integers)."""
    n = len(x)
    X = int.from_bytes(x, 'little')
    Y = int.from_bytes(y, 'little')
    H = int.from_bytes(b'\x80' * n, 'little')
    M = (1 << (8 * n)) - 1
    Z = ((X | H) - (Y & ~H & M)) ^ ((X ^ (Y ^ M)) & H)
    return (Z & M).to_bytes(n, 'little')


def _add_bytes(x, y):
    """(x + y) mod 256 for every byte."""
    n = len(x)
    X = int.from_bytes(x, 'little')
    Y = int.from_bytes(y, 'little')
    L = int.from_bytes(b'\x7f' * n, 'little')
    H = int.from_bytes(b'\x80' * n, 'little')
    return (((X & L) + (Y & L)) ^ ((X ^ Y) & H)).to_bytes(n, 'little')


def _chunk(typ, data):
    c = zlib.crc32(typ + data) & 0xFFFFFFFF
    return struct.pack('>I', len(data)) + typ + data + struct.pack('>I', c)


def _unfilter(f, cur, prev, bpp):
    """Undo one row's filter. cur, prev: bytes of one scanline (prev zeros for the first row)."""
    if f == 0:
        return cur
    if f == 2:
        return _add_bytes(cur, prev)
    c = bytearray(cur)
    n = len(c)
    if f == 1:
        for i in range(bpp, n):
            c[i] = (c[i] + c[i - bpp]) & 255
    elif f == 3:
        for i in range(bpp):
            c[i] = (c[i] + (prev[i] >> 1)) & 255
        for i in range(bpp, n):
            c[i] = (c[i] + ((c[i - bpp] + prev[i]) >> 1)) & 255
    elif f == 4:
        for i in range(bpp):
            c[i] = (c[i] + prev[i]) & 255     # a = c = 0: Paeth picks b
        for i in range(bpp, n):
            a = c[i - bpp]
            b = prev[i]
            cc = prev[i - bpp]
            pa = b - cc
            pb = a - cc
            pc = pa + pb
            if pa < 0:
                pa = -pa
            if pb < 0:
                pb = -pb
            if pc < 0:
                pc = -pc
            c[i] = (c[i] + (a if pa <= pb and pa <= pc else b if pb <= pc else cc)) & 255
    else:
        raise PngError('bad filter %d' % f)
    return bytes(c)


class _Converter(object):
    """One unfiltered scanline -> RGBA bytes."""

    def __init__(self, ctype, depth, plte, trns):
        self.ctype, self.depth, self.trns = ctype, depth, trns
        self.pal = None
        if ctype == 3:
            alphas = trns or b''
            self.pal = [bytes((plte[i * 3], plte[i * 3 + 1], plte[i * 3 + 2], alphas[i] if i < len(alphas) else 255))
                        for i in range(len(plte) // 3)]

    def row(self, cur, pw):
        ctype, depth, trns = self.ctype, self.depth, self.trns
        out = bytearray(pw * 4)
        if depth < 8:
            maxv = (1 << depth) - 1
            key = (trns[0] << 8 | trns[1]) if (trns and ctype == 0 and len(trns) >= 2) else None
            for x in range(pw):
                bit = x * depth
                v = (cur[bit >> 3] >> (8 - depth - (bit & 7))) & maxv
                if ctype == 3:
                    if v >= len(self.pal):
                        raise PngError('palette index out of range')
                    out[x * 4:x * 4 + 4] = self.pal[v]
                else:
                    g = v * 255 // maxv
                    out[x * 4:x * 4 + 4] = bytes((g, g, g, 0 if key == v else 255))
            return out
        ss = depth // 8
        if ctype == 6:
            if ss == 1:
                return cur[:pw * 4]
            for c in range(4):
                out[c::4] = cur[c * 2:pw * 8:8]
            return out
        if ctype == 3:
            try:
                return b''.join([self.pal[v] for v in cur[:pw]])
            except IndexError:
                raise PngError('palette index out of range')
        step = {0: 1, 2: 3, 4: 2}[ctype] * ss
        if ctype == 0:
            g = cur[0:pw * step:step]
            out[0::4] = g
            out[1::4] = g
            out[2::4] = g
            out[3::4] = b'\xff' * pw
        elif ctype == 4:
            g = cur[0:pw * step:step]
            out[0::4] = g
            out[1::4] = g
            out[2::4] = g
            out[3::4] = cur[ss:pw * step:step]
        else:
            out[0::4] = cur[0:pw * step:step]
            out[1::4] = cur[ss:pw * step:step]
            out[2::4] = cur[2 * ss:pw * step:step]
            out[3::4] = b'\xff' * pw
        if trns and ctype in (0, 2):
            def sample(i):
                return (cur[i] << 8 | cur[i + 1]) if ss == 2 else cur[i]
            if ctype == 0 and len(trns) >= 2:
                key = trns[0] << 8 | trns[1]
                for x in range(pw):
                    if sample(x * step) == key:
                        out[x * 4 + 3] = 0
            elif ctype == 2 and len(trns) >= 6:
                k = (trns[0] << 8 | trns[1], trns[2] << 8 | trns[3], trns[4] << 8 | trns[5])
                for x in range(pw):
                    i = x * step
                    if (sample(i), sample(i + ss), sample(i + 2 * ss)) == k:
                        out[x * 4 + 3] = 0
        return out


def _decode_pass(raw, pos, img, ox, oy, sx, sy, pw, ph, bits, bpp, conv):
    stride = (pw * bits + 7) // 8
    prev = bytes(stride)
    W = img.width
    px = img.px
    for y in range(ph):
        if pos + 1 + stride > len(raw):
            raise PngError('truncated image data')
        f = raw[pos]
        cur = _unfilter(f, raw[pos + 1:pos + 1 + stride], prev, bpp)
        pos += 1 + stride
        rgba = conv.row(cur, pw)
        ty = oy + y * sy
        if sx == 1:
            s = (ty * W + ox) * 4
            px[s:s + pw * 4] = rgba
        else:
            for x in range(pw):
                o = (ty * W + ox + x * sx) * 4
                px[o:o + 4] = rgba[x * 4:x * 4 + 4]
        prev = cur
    return pos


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
