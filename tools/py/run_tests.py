"""run_tests: run the Godot test suite headless (tests/run_tests.gd).

--fixed-fps 60 makes every frame exactly 1/60 s of game time with no real-time sync, so `await wait(2.0)`
simulates 2 s as fast as the CPU allows. See docs/testing.md.

Usage:
  ./tests/run_tests               # everything
  ./tests/run_tests player        # only tests whose file/name/tag contains "player"
  ./tests/run_tests TC-XXXX       # one spec test case
  ./tests/run_tests -NoImport     # skip the import pass (no new art or class_name since the last run)
  TEST_TIMES=1 ./tests/run_tests  # print every test's time (PowerShell: $env:TEST_TIMES=1)
"""
import _cli
from _common import ROOT, find_godot, godot_lines, godot_quiet, run


def run_tests(filter_='', godot=None, no_import=False):
    g = find_godot(godot)
    if not no_import:
        godot_quiet([g, '--headless', '--path', ROOT, '--import'])      # register new classes and assets first
    cmd = [g, '--headless', '--fixed-fps', '60', '--path', ROOT, '--script', 'res://tests/run_tests.gd']
    if filter_:
        cmd += ['--', filter_]
    return godot_lines(cmd, lambda l: not l.startswith('Godot Engine v'))


def main(argv):
    a = _cli.parse(argv, {'Filter': (_cli.STR, ''), 'Godot': (_cli.STR, None), 'NoImport': (_cli.FLAG, False)},
                   positional=['Filter'], doc=__doc__)
    return run_tests(a.Filter, a.Godot, a.NoImport)


if __name__ == '__main__':
    run(main)
