"""gen: run a level generator, tools/gen_<level>.py, which writes its level scene with level_kit
(docs/props-pipeline.md, "Generating a level"). Arguments after the level name go to the generator.

Usage:
  ./tools/gen market              # runs tools/gen_market.py
  ./tools/gen                     # lists the generators
"""
import os
import runpy
import sys

from _common import ROOT, ToolError, run, say, TOOLS_PY

TOOLS = os.path.join(ROOT, 'tools')


def main(argv):
    gens = sorted(n[4:-3] for n in os.listdir(TOOLS) if n.startswith('gen_') and n.endswith('.py'))
    if not argv or argv[0] in ('-h', '--help', '-Help', '-?'):
        say(__doc__.strip())
        say('\nGenerators: ' + (', '.join(gens) if gens else '(none yet)'))
        return 0
    name = argv[0]
    script = os.path.join(TOOLS, 'gen_%s.py' % name)
    if not os.path.isfile(script):
        raise ToolError('no generator tools/gen_%s.py (have: %s)' % (name, ', '.join(gens) or 'none'))
    sys.argv = [script] + argv[1:]
    if TOOLS_PY not in sys.path:
        sys.path.insert(0, TOOLS_PY)
    runpy.run_path(script, run_name='__main__')
    return 0


if __name__ == '__main__':
    run(main)
