"""godot: print the Godot 4 executable the tools use.

Looks at $GODOT, then .godot-path in the project root (one line: the full path; git-ignored, per machine),
then godot / godot4 on PATH, then the macOS app bundle. The setup skill writes .godot-path on a new machine.

Usage:
  ./tools/godot
"""
import _cli
from _common import find_godot, run


def main(argv):
    _cli.parse(argv, {}, doc=__doc__)
    print(find_godot())


if __name__ == '__main__':
    run(main)
