"""art_debt: what art is still programmer art, where it is used, and what finishing it costs (docs/art-finish.spec.md).

Every prop frame has a finish (tools/py/_finish.py): generated or detailed (PixelLab), accepted (a drawing the
user kept as final), drawn (approved programmer art) or pilot (awaiting approval). drawn and pilot frames are
art debt, and so are motion pilots (animations faked in code, tagged "# @motion_pilot <anim>").

Run it at the start and end of every art task, and show the user the debt.

Usage:
  ./tools/art_debt                 # inventory, the debt per spec and in game files, priced in generations
  ./tools/art_debt -All            # also list every sheet with its finish
  ./tools/art_debt -Strict         # exit 1 if any game file uses unfinished art (deploy_web runs this)
  ./tools/art_debt -Price 288x200  # what a detail pass on one image of that size costs
  ./tools/art_debt -Migrate -WhatIf   # an older manifest: give every hand-made entry its stage, and write the
  ./tools/art_debt -Migrate           # art_debt of every spec whose sources use unfinished art
  ./tools/art_debt -Json           # the report as JSON
Options: -Root <project> (default: this project)
"""
import datetime
import json
import os
import re

import _cli
from _common import ROOT, ToolError, read_json, run, say, sorted_dict, warn, write_json
import _finish as fin
import _spec_assets as sa

STALE_DAYS = 30


def _size_str(size):
    return '%dx%d' % size if size else '?'


def inventory(st):
    counts = dict((f, 0) for f in fin.FINISHES)
    for k in st.props:
        for i, e, f, size in st.frames(k):
            counts[f] += 1
    return counts


def report(st, a):
    counts = inventory(st)
    total = sum(counts.values())
    pl = counts['generated'] + counts['detailed']
    say('Art finish: %d prop frames: %d PixelLab (%d generated, %d detailed), %d accepted as drawn, %d drawn, %d pilot'
        % (total, pl, counts['generated'], counts['detailed'], counts['accepted'], counts['drawn'], counts['pilot']))
    if st.characters_count:
        say('Characters: %d, all PixelLab (anims/pixellab.json)' % st.characters_count)

    if a.All:
        say('')
        say('Every sheet:')
        for k in sorted(st.props):
            fs = [f for i, e, f, s in st.frames(k)]
            detail = ', '.join('%d %s' % (fs.count(f), f) for f in fin.FINISHES if f in fs)
            say('  %-36s %-9s %s' % (k, st.finish[k], detail))

    debt = st.game_debt()
    by_spec = {}
    for spec, fm in st.specs:
        listed = sa.ids_of(fm, 'art_debt')
        if listed:
            by_spec[spec] = listed
    in_specs = set(d for v in by_spec.values() for d in v)

    say('')
    if not debt and not by_spec:
        say('No art debt: every prop the game uses is finished, and no motion pilots.', 'green')
    else:
        grand, unpriced = 0, 0
        say('Art debt (unfinished art in game files):', 'yellow')
        for spec in sorted(by_spec):
            say('  %s' % spec)
            for d in by_spec[spec]:
                g, u = _line(st, d, debt)
                grand += g
                unpriced += u
        loose = sorted(d for d in debt if d not in in_specs)
        if loose:
            say('  not listed by any spec (no spec covers these files):')
            for d in loose:
                g, u = _line(st, d, debt)
                grand += g
                unpriced += u
        p = st.prices or {}
        say('  To finish: %d generations%s (Pro Flash edit prices from %s, %s, checked %s)'
            % (grand, ' + %d unpriced (motion pilots: price them with the animation tools)' % unpriced if unpriced else '',
               fin.PRICES, p.get('revision', '?'), p.get('checked', '?')), 'yellow')
    if st.untagged:
        say('')
        warn('Motion pilot comments without a tag (write "# @motion_pilot <anim>" on the line that fakes it):')
        for f, line in st.untagged:
            say('  %s:%d' % (f, line))
    _check_prices(st)
    if st.problems:
        say('')
        warn('Manifest problems (%d):' % len(st.problems))
        for line in group_problems(st.problems):
            say('  ' + line)
    return debt


def group_problems(problems, show=6):
    """Problems that say the same thing are listed once, with the entries they apply to."""
    groups = {}
    for p in problems:
        where, _, msg = p.partition(': ')
        groups.setdefault(msg, []).append(where.replace('props/pixellab.json ', ''))
    out = []
    for msg, where in groups.items():
        more = ' and %d more' % (len(where) - show) if len(where) > show else ''
        out.append('%s\n      %s%s' % (msg, '; '.join(where[:show]), more))
    return out


def _line(st, d, debt):
    """Print one debt item; returns (generations, unpriced count)."""
    kind, name = d.split(':', 1)
    where = debt.get(d, [])
    used = ' used by %s' % ', '.join(where[:3]) + (' +%d' % (len(where) - 3) if len(where) > 3 else '') if where else ' (not used by game files)'
    if kind == 'props' and name in st.props and not st.unfinished(name):
        say('    %-40s %s now: paid off, remove it from art_debt' % (d, st.finish[name]), 'green')
        return 0, 0
    if kind == 'props' and name in st.props:
        frames = [(i, f, s) for i, e, f, s in st.frames(name) if f in fin.UNFINISHED]
        g, u = st.cost(name)
        sizes = sorted(set(_size_str(s) for i, f, s in frames))
        say('    %-40s %d/%d frames %s (%s)  ~%d gen%s;%s'
            % (d, len(frames), len(st.props[name]), st.finish[name], ', '.join(sizes), g, ' +%d unpriced' % u if u else '', used))
        return g, u
    say('    %-40s animation faked in code;%s' % (d, used))
    return 0, 1


def _check_prices(st):
    p = st.prices
    if not p:
        warn('No %s: debt is unpriced. Record prices from get_pro_flash_capabilities (docs/art-finish.spec.md).' % fin.PRICES)
        return
    try:
        age = (datetime.date.today() - datetime.date.fromisoformat(p.get('checked', ''))).days
    except ValueError:
        age = STALE_DAYS + 1
    if age > STALE_DAYS:
        warn('%s was checked %s days ago: refresh it from get_pro_flash_capabilities (free) before quoting costs.'
             % (fin.PRICES, age))


def migrate(st, what_if):
    """Older manifests: hand-made entries get a stage; specs get the art_debt their sources carry."""
    path = os.path.join(st.root, 'props/pixellab.json')
    raw = read_json(path, {}) or {}
    changes, unsure = [], []
    for k, es in raw.items():
        for i, e in enumerate(es if isinstance(es, list) else [es]):
            if e.get('kind') in fin.GENERATED_KINDS:
                continue
            stage = e.get('stage')
            has_evidence = any(e.get(x) for x in fin.EVIDENCE)
            if stage in ('pilot', 'drawn'):
                continue
            if has_evidence:
                if stage != 'final':
                    e['stage'] = 'final'
                    changes.append('%s [%d]: final (%s)' % (k, i, ', '.join(x for x in fin.EVIDENCE if e.get(x))))
                continue
            if e.get('kind') == 'url' and not e.get('recipe'):
                unsure.append('%s [%d] (%s): a url without a recipe: PixelLab output (-Finish %s -Frame %d -SourceJob <id>) '
                              'or a drawing (it is marked drawn)' % (k, i, e.get('url'), k, i))
            e['stage'] = 'drawn'
            changes.append('%s [%d]: drawn (no detail_job/source_job/accepted: programmer art)' % (k, i))
    say('Manifest: %d entries change' % len(changes))
    for c in changes:
        say('  ' + c)
    for u in unsure:
        warn('  check: ' + u)
    if changes and not what_if:
        write_json(path, raw)       # keep the order: only stages change
    # re-read with the new stages, then write each spec's art_debt
    st2 = fin.State(st.root) if not what_if else _with_props(st, raw)
    spec_changes = 0
    for spec, fm in st2.specs:
        carried = st2.debt_of_sources(spec, fm)
        listed = sa.ids_of(fm, 'art_debt')
        keep = [d for d in listed if d in carried]
        want = keep + sorted(d for d in carried if d not in keep)
        if want != listed:
            spec_changes += 1
            say('  %s: art_debt: [%s]' % (spec, ', '.join(want)))
            if not what_if:
                fin.set_frontmatter_list(os.path.join(st.root, spec), 'art_debt', want)
    say('Specs: %d change%s' % (spec_changes, '' if spec_changes == 1 else 's'))
    if what_if:
        say('What if: nothing written.')


def _with_props(st, raw):
    st.props = {k: (v if isinstance(v, list) else [v]) for k, v in raw.items()}
    st.man.props = st.props
    st.finish = {k: fin.group_finish(es) for k, es in st.props.items()}
    return st


def main(argv):
    a = _cli.parse(argv, {'Root': (_cli.STR, None), 'All': (_cli.FLAG, False), 'Strict': (_cli.FLAG, False),
                          'Price': (_cli.STR, None), 'Migrate': (_cli.FLAG, False), 'WhatIf': (_cli.FLAG, False),
                          'Json': (_cli.FLAG, False)}, doc=__doc__)
    root = os.path.abspath(os.path.expanduser(a.Root)) if a.Root else ROOT
    if not os.path.isfile(os.path.join(root, 'project.godot')):
        raise ToolError('%s is not a Godot project' % root)
    if a.Price:
        m = re.match(r'^(\d+)x(\d+)$', a.Price)
        if not m:
            raise _cli.UsageError('-Price WxH, e.g. -Price 288x200')
        prices = fin.load_prices(root)
        cost, pieces = fin.price(int(m.group(1)), int(m.group(2)), prices)
        if cost is None:
            raise ToolError('No price: %s is missing or has no tier for that size' % fin.PRICES)
        say('A detail pass on %s: %d generations%s (%s, checked %s)' % (a.Price, cost, ' in %d pieces' % pieces if pieces > 1 else '',
                                                                       prices.get('revision'), prices.get('checked')))
        return 0
    st = fin.State(root)
    st.characters_count = len(st.man.characters)
    if a.Migrate:
        migrate(st, a.WhatIf)
        return 0
    if a.Json:
        debt = st.game_debt()
        out = {'inventory': inventory(st), 'sheets': st.finish, 'debt': {},
               'problems': st.problems, 'untagged_motion_pilots': ['%s:%d' % x for x in st.untagged],
               'prices': {k: (st.prices or {}).get(k) for k in ('revision', 'checked')}}
        for d, files in sorted(debt.items()):
            g, u = st.cost(d[6:]) if d.startswith('props:') else (0, 1)
            out['debt'][d] = {'used_by': files, 'generations': g, 'unpriced': u,
                              'specs': [s for s, fm in st.specs if d in sa.ids_of(fm, 'art_debt')]}
        print(json.dumps(out, indent=2))
        return 1 if a.Strict and (debt or st.problems) else 0
    debt = report(st, a)
    if a.Strict and (debt or st.problems):
        return 1
    return 0


if __name__ == '__main__':
    run(main)
