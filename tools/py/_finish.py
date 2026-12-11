"""Art finish: which prop frames are PixelLab work and which are still programmer art (docs/art-finish.spec.md).
Used by art_debt, check_spec_assets, fetch_pixellab, pack_props and deploy_web.

Every entry of props/pixellab.json has a finish, worked out from its fields:
    generated  kind map_object/object (PixelLab made it), or "stage": "final" with "source_job" (a PixelLab
               job that made the whole image, e.g. a get_tiles_pro tile recorded as a url)
    detailed   "stage": "final" with "detail_job" (a PixelLab detail pass on an approved drawing)
    accepted   "stage": "final" with "accepted": "<reason>" (a drawing the user decided to keep as final art)
    drawn      "stage": "drawn": an approved hand drawing, still programmer art -> ART DEBT
    pilot      "stage": "pilot": a hand drawing awaiting approval (mock-ups only) -> ART DEBT
A file/url entry must say its stage; "final" without detail_job/source_job/accepted is a problem.

Specs admit the unfinished art their sources use in frontmatter:  art_debt: [props:<cat/name>, motion:<anim>]
A motion pilot (an animation faked in code, docs/pilot.spec.md) is tagged in its .gd file: "# @motion_pilot jump".
"""
import json
import math
import os
import re
import struct

from _common import SKIP_DIRS, read_json, rel
import _spec_assets as sa

GENERATED_KINDS = ('map_object', 'object')
STAGES = ('pilot', 'drawn', 'final')
FINISHES = ('generated', 'detailed', 'accepted', 'drawn', 'pilot')
UNFINISHED = ('drawn', 'pilot')
EVIDENCE = ('detail_job', 'source_job', 'accepted')
PRICES = 'art/pixellab_prices.json'
SHEET_RE = re.compile(r'res://props/([a-z0-9_]+/[a-z0-9_]+)\.png')
MOTION_RE = re.compile(r'@motion_pilot\s+([A-Za-z0-9_]+)')
UNTAGGED_RE = re.compile(r'#.*\bmotion pilot\b', re.I)
# folders whose files never ship as game content
NOT_GAME = ('tests', 'tools', 'mockups', 'build', 'addons')


def entry_finish(e):
    """(finish, problem or None) of one manifest entry."""
    stage, kind = e.get('stage'), e.get('kind')
    if stage is not None and stage not in STAGES:
        return 'drawn', "stage '%s' is not pilot, drawn or final" % stage
    if kind in GENERATED_KINDS:
        if stage in UNFINISHED:
            return stage, 'a PixelLab %s is generated art: stage %s is only for hand drawings (kind file/url)' % (kind, stage)
        return 'generated', None
    if stage is None:
        return 'drawn', ('a %s entry needs a stage: pilot, drawn, or final with detail_job/source_job/accepted '
                         '(legacy manifest? run ./tools/art_debt -Migrate)' % kind)
    if stage in UNFINISHED:
        return stage, None
    if e.get('detail_job'):
        return 'detailed', None
    if e.get('source_job'):
        return 'generated', None
    if str(e.get('accepted') or '').strip():
        return 'accepted', None
    return 'drawn', ('stage final without detail_job, source_job or accepted: say what finished it '
                     '(./tools/fetch_pixellab -Finish <key> -DetailJob <id> | -SourceJob <id> | -Accept "<reason>"), '
                     'or set it back to drawn (./tools/art_debt -Migrate)')


def group_finish(entries):
    """The least finished of a group's entries (a sheet is only as done as its worst frame)."""
    fs = [entry_finish(e)[0] for e in entries]
    for f in ('pilot', 'drawn', 'accepted', 'detailed', 'generated'):
        if f in fs:
            return f
    return 'generated'


def manifest_problems(props):
    out = []
    for k, es in props.items():
        for i, e in enumerate(es):
            p = entry_finish(e)[1]
            if p:
                out.append('props/pixellab.json %s [%d] (%s): %s' % (k, i, e.get('id'), p))
    return out


# ---- prices -----------------------------------------------------------------------------------------------

def load_prices(root):
    return read_json(os.path.join(root, PRICES), None)


def _round_up(v, step):
    return int(math.ceil(v / float(step)) * step)


def price(w, h, prices, op='edit'):
    """Generations for one detail pass (Pro Flash edit) on a w x h image. Bigger than max_side is done in pieces."""
    p = (prices or {}).get(op)
    if not p:
        return None, 1
    mx, mn, step = int(p.get('max_side', 256)), int(p.get('min_side', 32)), int(p.get('step', 4))
    nx, ny = max(1, int(math.ceil(w / float(mx)))), max(1, int(math.ceil(h / float(mx))))
    pw = max(mn, _round_up(int(math.ceil(w / float(nx))), step))
    ph = max(mn, _round_up(int(math.ceil(h / float(ny))), step))
    area = pw * ph
    each = None
    for t in p.get('tiers', []):
        if area <= int(t['max_area']):
            each = int(t['cost'])
            break
    if each is None:
        return None, nx * ny
    return each * nx * ny, nx * ny


def png_size(path):
    try:
        with open(path, 'rb') as f:
            head = f.read(24)
        if head[:8] == b'\x89PNG\r\n\x1a\n':
            return struct.unpack('>II', head[16:24])
    except OSError:
        pass
    return None


def entry_size(root, e, cat_entry, cache='.cache/pixellab'):
    path = e.get('url') if e.get('kind') == 'file' else os.path.join(cache, '%s.png' % e.get('id'))
    if path:
        s = png_size(os.path.join(root, path))
        if s:
            return s
    if cat_entry:
        return int(cat_entry['frame_width']), int(cat_entry['frame_height'])
    return None


# ---- the project's state ----------------------------------------------------------------------------------

def _game_files(root):
    out = []
    for d, dirs, files in os.walk(root):
        r = rel(d, root)
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not (r == '.' and x in NOT_GAME))
        out.extend(os.path.join(d, f) for f in sorted(files) if re.search(r'\.(tscn|tres|gd)$', f))
    return out


def sheets_in(path, props):
    try:
        with open(path, encoding='utf-8-sig', errors='replace') as f:
            text = f.read()
    except OSError:
        return []
    seen = []
    for m in SHEET_RE.finditer(text):
        if m.group(1) in props and m.group(1) not in seen:
            seen.append(m.group(1))
    return seen


def motions_in(path):
    """[(line number, anim)] tagged motion pilots, and [line numbers] of untagged 'motion pilot' comments."""
    tagged, untagged = [], []
    if not path.endswith('.gd'):
        return tagged, untagged
    try:
        with open(path, encoding='utf-8-sig', errors='replace') as f:
            lines = f.read().splitlines()
    except OSError:
        return tagged, untagged
    for i, line in enumerate(lines, 1):
        m = MOTION_RE.search(line)
        if m:
            tagged.append((i, m.group(1)))
        elif UNTAGGED_RE.search(line):
            untagged.append(i)
    return tagged, untagged


class State(object):
    """Everything about the project's art finish, read once."""

    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.man = sa.Manifests(self.root)
        self.props = self.man.props
        self.catalog = read_json(os.path.join(self.root, 'props/catalog.json'), {}) or {}
        self.prices = load_prices(self.root)
        self.problems = manifest_problems(self.props)
        self.finish = {k: group_finish(es) for k, es in self.props.items()}
        # game files: which sheets and motion pilots each uses
        self.uses = {}          # sheet -> [rel file]
        self.motions = {}       # anim -> [(rel file, line)]
        self.untagged = []      # [(rel file, line)]
        for f in _game_files(self.root):
            r = rel(f, self.root)
            for s in sheets_in(f, self.props):
                self.uses.setdefault(s, []).append(r)
            tagged, untagged = motions_in(f)
            for line, anim in tagged:
                self.motions.setdefault(anim, []).append((r, line))
            self.untagged.extend((r, line) for line in untagged)
        self.specs = []         # [(rel spec, frontmatter)]
        for spec in sorted(_walk_specs(self.root)):
            self.specs.append((rel(spec, self.root), sa.read_frontmatter(spec)))

    def unfinished(self, key):
        return self.finish.get(key) in UNFINISHED

    def frames(self, key):
        """[(index, entry, finish, (w, h) or None)] of a group."""
        out = []
        for i, e in enumerate(self.props.get(key, [])):
            out.append((i, e, entry_finish(e)[0], entry_size(self.root, e, self.catalog.get(key))))
        return out

    def cost(self, key):
        """(generations to finish a sheet's unfinished frames, unpriced frame count)."""
        total, unpriced = 0, 0
        for i, e, f, size in self.frames(key):
            if f not in UNFINISHED:
                continue
            c = price(size[0], size[1], self.prices)[0] if size else None
            if c is None:
                unpriced += 1
            else:
                total += c
        return total, unpriced

    def debt_of_sources(self, spec_rel, fm):
        """The art debt a spec's sources carry: {'props:<key>': [src], 'motion:<anim>': [src]}."""
        out = {}
        base = os.path.dirname(os.path.join(self.root, spec_rel))
        for src in sa.ids_of(fm, 'sources'):
            path = os.path.normpath(os.path.join(base, src))
            if not os.path.isfile(path) or not re.search(r'\.(tscn|tres|gd)$', path):
                continue
            for s in sheets_in(path, self.props):
                if self.unfinished(s):
                    out.setdefault('props:' + s, []).append(src)
            for line, anim in motions_in(path)[0]:
                out.setdefault('motion:' + anim, []).append(src)
        return out

    def spec_problems(self, spec_rel, fm):
        """What's wrong with one spec's art_debt (missing or stale entries)."""
        listed = sa.ids_of(fm, 'art_debt')
        carried = self.debt_of_sources(spec_rel, fm)
        out = []
        for d in listed:
            m = re.match(r'^(props|motion):(.+)$', d)
            if not m:
                out.append("%s: art_debt: '%s' is not props:<category/name> or motion:<anim>" % (spec_rel, d))
                continue
            if m.group(1) == 'props' and m.group(2) not in self.props:
                out.append('%s: art_debt: prop sheet %s is not in props/pixellab.json' % (spec_rel, m.group(2)))
            elif m.group(1) == 'props' and not self.unfinished(m.group(2)):
                out.append('%s: art_debt: %s is %s now: remove it from art_debt (paid off)' % (spec_rel, d, self.finish[m.group(2)]))
            elif d not in carried:
                out.append("%s: art_debt: %s isn't used by this spec's sources: remove it" % (spec_rel, d))
        for d, srcs in sorted(carried.items()):
            if d not in listed:
                what = 'is %s art' % self.finish[d[6:]] if d.startswith('props:') else 'is a motion pilot (animation faked in code)'
                out.append('%s: %s uses %s, which %s; add %s to art_debt (or finish it)' % (spec_rel, srcs[0], d, what, d))
        return out

    def game_debt(self):
        """{'props:<key>' / 'motion:<anim>': [files]} across all game files (what a build would ship)."""
        out = {}
        for s, files in self.uses.items():
            if self.unfinished(s):
                out['props:' + s] = files
        for anim, where in self.motions.items():
            out['motion:' + anim] = ['%s:%d' % w for w in where]
        return out


def _walk_specs(root):
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS)
        for f in files:
            if f.endswith('.spec.md'):
                yield os.path.join(d, f)


def set_frontmatter_list(path, key, values):
    """Write `key: [a, b]` into a spec's frontmatter (replacing it, or adding it before the closing ---);
    an empty list removes the key."""
    with open(path, encoding='utf-8-sig') as f:
        text = f.read()
    nl = '\r\n' if '\r\n' in text else '\n'
    lines = text.split(nl)
    if not lines or lines[0].strip() != '---':
        return False
    line = '%s: [%s]' % (key, ', '.join(values))
    for i in range(1, len(lines)):
        if lines[i].strip() == '---':
            if values:
                lines.insert(i, line)
            break
        if re.match(r'^%s:' % re.escape(key), lines[i]):
            if values:
                lines[i] = line
            else:
                del lines[i]        # nothing left: drop the key
            break
    else:
        return False
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(nl.join(lines))
    return True


def dumps(o):
    return json.dumps(o, indent=2, ensure_ascii=False)
