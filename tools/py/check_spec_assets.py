"""check_spec_assets: every spec that describes something with art must say which PixelLab assets it is,
in its frontmatter `resource_ids` (format: tools/py/_spec_assets.py). Run by the pre-commit hook (.githooks/).

Fails when:
  - a spec's sources (.tscn/.tres/.gd) use a character (res://anims/<folder>/) or a prop sheet
    (res://props/<cat>/<name>.png) that its resource_ids don't list;
  - a resource_ids entry is malformed or isn't in anims/pixellab.json / props/pixellab.json;
  - a character in anims/pixellab.json isn't listed by any spec (a new character needs a spec);
  - art finish (docs/art-finish.spec.md): a props/pixellab.json entry has no valid finish (a hand-made entry
    without a stage, or "final" without detail_job/source_job/accepted), a spec's sources use unfinished art
    (drawn/pilot sheets, "@motion_pilot" fakes) that its `art_debt` doesn't list, or art_debt lists something
    that is finished now or no longer used.

Usage:
  ./tools/check_spec_assets [-Root <project>]
"""
import os

import _cli
from _common import ROOT, rel, run, say, walk_files
import _finish as fin
import _spec_assets as sa


def main(argv):
    a = _cli.parse(argv, {'Root': (_cli.STR, None)}, doc=__doc__)
    root = os.path.abspath(a.Root or ROOT)
    man = sa.Manifests(root)
    errors = []
    listed = set()
    specs = walk_files(root, '.spec.md')
    for spec in specs:
        r = rel(spec, root)
        fm = sa.read_frontmatter(spec)
        ids = sa.ids_of(fm)
        for i in ids:
            problem = sa.check_id(i, man)
            if problem:
                errors.append('%s: resource_ids: %s' % (r, problem))
            else:
                listed.add(i)
        for src in sa.ids_of(fm, 'sources'):
            path = os.path.join(os.path.dirname(spec), src)
            for asset in sa.source_assets(path, man):
                if not sa.covered(asset, ids, man):
                    errors.append('%s: %s uses %s; add %s to resource_ids' % (r, src, asset, sa.wanted_id(asset, man)))
    for f, c in man.characters.items():
        if 'character:%s' % c.get('id') not in listed:
            errors.append("anims/pixellab.json: character %s (%s, used by %s) is in no spec's resource_ids; "
                          "give its scene a spec listing character:%s" % (f, c.get('id'), c.get('used_by'), c.get('id')))
    st = fin.State(root)
    errors.extend(st.problems)
    for spec, fm in st.specs:
        errors.extend(st.spec_problems(spec, fm))
    if errors:
        say('Spec asset check failed (%d):' % len(errors), 'red')
        for e in errors:
            say('  ' + e)
        say('resource_ids format: tools/py/_spec_assets.py. Fetch a spec\'s assets: ./tools/fetch_spec_assets -Spec <file>')
        say('Art debt: ./tools/art_debt (report), ./tools/art_debt -Migrate (an older manifest), docs/art-finish.spec.md')
        return 1
    say('Spec asset check OK (%d specs)' % len(specs))
    return 0


if __name__ == '__main__':
    run(main)
