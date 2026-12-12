# Shared helpers for pixelart_workbench draw recipes (docs/pilot.spec.md, docs/art-style.spec.md).
# Every recipe script in props/_source/<category>/ imports these instead of copying them (docs/asset-pipeline.md rule 6).
#   import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
#   from recipe_kit import *
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PAL = {k: v for k, v in json.load(open(os.path.join(ROOT, 'art', 'palette.json')))['colors'].items()}

def R(x0, y0, x1, y1, c, o=None):
    d = {"op": "rect", "box": [x0, y0, x1, y1], "color": c}
    if o:
        d["outline"] = o
    return d


def frame_outline(w, h):
    return {"op": "rect", "box": [0, 0, w - 1, h - 1], "color": "ink", "fill": False}


def wall(x0, y0, x1, y1, course=30, seed=0, tones=('stone', 'stone_l', 'stone_d'), widths=None, detail=True):
    """A stone or brick wall: courses of uneven blocks, 1 px joints, a few lighter blocks.
    tones = (face, light block, joint); widths = the block widths to cycle through.
    detail = hand detail per block (art-style rule 3, kept sparse so the wall stays calm): chisel tooling dashes,
    chipped corners, a hairline crack, all in the joint tone. Deterministic from seed."""
    face, light, joint = tones
    ops = [R(x0, y0, x1, y1, face)]
    marks = []
    widths = widths or [56, 44, 64, 48, 52, 40, 60]
    k = 0
    for y in range(y0, y1 + 1, course):
        ya, yb = y, min(y + course - 1, y1)
        if y > y0:
            ops.append(R(x0, y, x1, y, joint))
        x = x0 + ((k + seed) % 3) * 17
        if x > x0:
            marks += _stone_marks(x0, ya, x - 1, yb, joint, seed * 7919 + k * 131)
        i = k + seed
        while True:
            w = widths[i % len(widths)]
            i += 1
            if (i + k) % 6 == 0 and x + w - 2 <= x1:
                ops.append(R(x + 1, ya + 1, min(x + w - 2, x1), yb - 1, light))
            marks += _stone_marks(x, ya, min(x + w - 1, x1), yb, joint, seed * 7919 + k * 131 + i * 17)
            x += w
            if x >= x1:
                break
            ops.append(R(x, ya + 1, x, yb, joint))
        k += 1
    return ops + (marks if detail else [])


def _stone_marks(bx0, by0, bx1, by1, joint, h):
    """Detail inside one stone block (bx0..bx1 x by0..by1, joints included on the left/top edge)."""
    h = (h * 2654435761) & 0xFFFFFFFF

    def rnd(n):
        nonlocal h
        h = (h * 1103515245 + 12345) & 0x7FFFFFFF
        return (h >> 8) % n
    w, ht = bx1 - bx0, by1 - by0
    if w < 14 or ht < 12:
        return []
    out = []
    kind = rnd(8)
    if kind < 3:                                   # chisel tooling: a short row of 2 px dashes near one edge
        n = 2 + rnd(3)
        yy = by0 + 3 + rnd(max(1, ht - 8))
        xx = bx0 + 4 + rnd(max(1, w - 6 * n - 6))
        for j in range(n):
            out.append(R(xx + j * 5, yy, xx + j * 5, yy + 1, joint))
    elif kind < 5:                                 # chipped corner: a small step notch against the joints
        if rnd(2):
            out += [R(bx0 + 1, by0 + 1, bx0 + 4, by0 + 1, joint), R(bx0 + 1, by0 + 2, bx0 + 2, by0 + 2, joint),
                    R(bx0 + 1, by0 + 3, bx0 + 1, by0 + 3, joint)]
        else:
            out += [R(bx1 - 4, by1, bx1 - 1, by1, joint), R(bx1 - 2, by1 - 1, bx1 - 1, by1 - 1, joint),
                    R(bx1 - 1, by1 - 2, bx1 - 1, by1 - 2, joint)]
    elif kind == 5:                                # hairline crack: three stepped 1 px pieces
        cx = bx0 + 5 + rnd(max(1, w - 12))
        cy = by0 + 2 + rnd(max(1, ht - 9))
        out += [R(cx, cy, cx, cy + 1, joint), R(cx + 1, cy + 2, cx + 1, cy + 3, joint), R(cx + 1, cy + 4, cx + 2, cy + 4, joint)]
    return out                                     # kinds 6-7: a plain block (calm areas between the marks)


def recipe(w, h, nodes, variants):
    """nodes: list of (name, ops, shared). variants: list of node names, one per frame (None = shared only)."""
    pal = {}
    for _, ops, _ in nodes:
        for op in ops:
            for key in ('color', 'outline'):
                if key in op:
                    pal[op[key]] = PAL[op[key]]
            for c in op.get('legend', {}).values():
                pal[c] = PAL[c]
    nd = {}
    for name, ops, shared in nodes:
        nd[name] = {"layer": "body", "at": [0, 0], "draw": ops}
        if not shared:
            nd[name]["visible"] = False
    n = len(variants)
    poses = {f"v{i}": ({v: {"visible": True}} if v else {}) for i, v in enumerate(variants)}
    return {
        "job": {"canvas": [w, h], "frame_count": n, "durations_ms": [100] * n, "columns": n,
                "views": [{"id": "south", "offset": [0, 0]}], "source_bookends_exact": False},
        "scene": {"palette": pal, "layers": [{"id": "body", "name": "Body - base"}],
                  "views": {"south": {"nodes": nd, "poses": poses, "frames": list(poses)}}},
    }


def line(x0, y0, x1, y1, c):
    """1 px line as rects (Bresenham), horizontal runs merged."""
    pts, dx, dy = [], abs(x1 - x0), -abs(y1 - y0)
    sx, sy, err = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1), abs(x1 - x0) - abs(y1 - y0)
    while True:
        pts.append((x0, y0))
        if (x0, y0) == (x1, y1):
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy
    ops, run = [], None
    for x, y in pts:
        if run and y == run[1] and x == run[2] + sx:
            run[2] = x
        else:
            if run:
                ops.append(R(min(run[0], run[2]), run[1], max(run[0], run[2]), run[1], c))
            run = [x, y, x]
    ops.append(R(min(run[0], run[2]), run[1], max(run[0], run[2]), run[1], c))
    return ops


def glyphs(x, y, rows_list, c, scale=2, gap=2):
    """Pixel letters (lists of '#.' rows), drawn left to right at the given scale."""
    ops = []
    for rows in rows_list:
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch == '#':
                    ops.append(R(x + i * scale, y + j * scale, x + i * scale + scale - 1, y + j * scale + scale - 1, c))
        x += (len(rows[0]) + gap) * scale
    return ops


def clip(ops, y0, y1):
    out = []
    for op in ops:
        a, b, c, d = op['box']
        if d < y0 or b > y1:
            continue
        o = dict(op, box=[a, max(b, y0) - y0, c, min(d, y1) - y0])
        if 'outline' in o and (b < y0 or d > y1):   # a rect cut by the seam keeps its sides; its cut edge stays open
            del o['outline']
            out.append(o)
            out += [R(a, o['box'][1], a, o['box'][3], 'ink'), R(c, o['box'][1], c, o['box'][3], 'ink')]
            if b >= y0: out.append(R(a, b - y0, c, b - y0, 'ink'))
            if d <= y1: out.append(R(a, d - y0, c, d - y0, 'ink'))
            continue
        out.append(o)
    return out


# Pixel font for signs: 3 x 5 digits and a few symbols ('#' = ink). Latin capitals are below (LATIN, latin()).
# Add another script's letters here as lists of '#.' rows; right-to-left scripts pass their letters to glyphs() reversed.
D0, D1, D2, D3, D4 = ["###", "#.#", "#.#", "#.#", "###"], [".#.", "##.", ".#.", ".#.", "###"], ["###", "..#", "###", "#..", "###"], ["###", "..#", ".##", "..#", "###"], ["#.#", "#.#", "###", "..#", "..#"]
D5, D6, D7, D8, D9 = ["###", "#..", "###", "..#", "###"], ["###", "#..", "###", "#.#", "###"], ["###", "..#", ".#.", ".#.", ".#."], ["###", "#.#", "###", "#.#", "###"], ["###", "#.#", "###", "..#", "###"]
DIGITS = {'0': D0, '1': D1, '2': D2, '3': D3, '4': D4, '5': D5, '6': D6, '7': D7, '8': D8, '9': D9}
PLUS, PCT = ["...", ".#.", "###", ".#.", "..."], ["#.#", "..#", ".#.", "#..", "#.#"]


def render(rec, frame=0):
    """Render one frame of a recipe locally (PIL RGBA), for the ops these recipes use: rect (fill, outline, fill: false)
    and grid (stamp). Pixel-identical to pixelart_workbench draw for them (checked against its renders)."""
    from PIL import Image
    w, h = rec['job']['canvas']
    pal = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) + (255,) for k, v in rec['scene']['palette'].items()}
    view = rec['scene']['views']['south']
    pose = list(view['poses'].values())[frame]
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    px = im.load()

    def put(x, y, c):
        if 0 <= x < w and 0 <= y < h:
            px[x, y] = pal[c]
    for k, node in view['nodes'].items():
        if not (node.get('visible', True) or k in pose):
            continue
        ox, oy = node.get('at', [0, 0])
        for op in node['draw']:
            if op['op'] == 'rect':
                x0, y0, x1, y1 = op['box']
                edge = op.get('outline') or (op['color'] if op.get('fill') is False else None)
                for y in range(y0, y1 + 1):
                    for x in range(x0, x1 + 1):
                        border = x in (x0, x1) or y in (y0, y1)
                        if edge and border:
                            put(ox + x, oy + y, edge)
                        elif op.get('fill', True):
                            put(ox + x, oy + y, op['color'])
            elif op['op'] == 'grid':
                gx, gy = op['at']
                for j, row in enumerate(op['rows']):
                    for i, ch in enumerate(row):
                        if ch != '.':
                            put(ox + gx + i, oy + gy + j, op['legend'][ch])
            else:
                raise ValueError(f"render: no op {op['op']}")
    return im


# Latin capitals, 3 x 5 (M, N and W are wider). English signs: pass the letters in reading order, e.g.
# glyphs(x, y, latin('FOR ME'), 'ink', scale=1, gap=1). A space is 1 px plus the two gaps around it.
LATIN = {
    'A': ["###", "#.#", "###", "#.#", "#.#"], 'B': ["##.", "#.#", "##.", "#.#", "##."], 'C': ["###", "#..", "#..", "#..", "###"],
    'D': ["##.", "#.#", "#.#", "#.#", "##."], 'E': ["###", "#..", "##.", "#..", "###"], 'F': ["###", "#..", "##.", "#..", "#.."],
    'G': ["###", "#..", "#.#", "#.#", "###"], 'H': ["#.#", "#.#", "###", "#.#", "#.#"], 'I': ["###", ".#.", ".#.", ".#.", "###"],
    'J': ["..#", "..#", "..#", "#.#", "###"], 'K': ["#.#", "#.#", "##.", "#.#", "#.#"], 'L': ["#..", "#..", "#..", "#..", "###"],
    'M': ["#...#", "##.##", "#.#.#", "#...#", "#...#"], 'N': ["#..#", "##.#", "#.##", "#..#", "#..#"],
    'O': ["###", "#.#", "#.#", "#.#", "###"], 'P': ["###", "#.#", "###", "#..", "#.."], 'Q': ["###", "#.#", "#.#", "###", "..#"],
    'R': ["##.", "#.#", "##.", "#.#", "#.#"], 'S': ["###", "#..", "###", "..#", "###"], 'T': ["###", ".#.", ".#.", ".#.", ".#."],
    'U': ["#.#", "#.#", "#.#", "#.#", "###"], 'V': ["#.#", "#.#", "#.#", "#.#", ".#."], 'W': ["#...#", "#...#", "#.#.#", "##.##", "#...#"],
    'X': ["#.#", "#.#", ".#.", "#.#", "#.#"], 'Y': ["#.#", "#.#", ".#.", ".#.", ".#."], 'Z': ["###", "..#", ".#.", "#..", "###"],
    ' ': [".", ".", ".", ".", "."], '!': ["#", "#", "#", ".", "#"], '?': ["###", "..#", ".#.", "...", ".#."],
    "'": ["#", "#", ".", ".", "."], '(': [".#", "#.", "#.", "#.", ".#"], ')': ["#.", ".#", ".#", ".#", "#."],
}


def latin(text):
    """The LATIN glyphs for a string (upper-cased), for glyphs()."""
    return [LATIN[ch] for ch in text.upper()]


def text_width(rows_list, scale=1, gap=1):
    return (sum(len(g[0]) for g in rows_list) + gap * (len(rows_list) - 1)) * scale
