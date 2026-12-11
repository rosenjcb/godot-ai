"""deploy_web: build the game for the browser and publish it to itch.io.

Only the web build is published, never the source. butler pushes build/web to the "html5" channel of
-ItchGame (<user>/<game> on itch.io; default $ITCH_GAME, else the one line in .itch-game).

Steps: refuse a build with art debt (programmer art or motion pilots in game files, ./tools/art_debt;
-AllowArtDebt ships it anyway, e.g. a playtest), run the tests (skip with -SkipTests), export the "Web" preset (export_presets.cfg) to build/web,
push it with butler.

Needs:
- the Godot 4.7 export templates (Editor > Manage Export Templates), which land in
  Windows %APPDATA%\\Godot\\export_templates, macOS ~/Library/Application Support/Godot/export_templates,
  Linux ~/.local/share/godot/export_templates
- butler on PATH (on Windows also %LOCALAPPDATA%\\butler\\butler.exe), logged in once with `butler login`
  (or BUTLER_API_KEY set).

Usage:
  ./tools/deploy_web
  ./tools/deploy_web -SkipTests
  ./tools/deploy_web -NoPush      # build and run butler --dry-run, upload nothing
  ./tools/deploy_web -AllowArtDebt   # a playtest build with unfinished art, on purpose
"""
import os
import shutil
import subprocess

import _cli
from _common import ROOT, ToolError, find_godot, godot_lines, godot_quiet, run, say, warn
import _finish as fin
import run_tests


def main(argv):
    a = _cli.parse(argv, {'SkipTests': (_cli.FLAG, False), 'NoPush': (_cli.FLAG, False),
                          'ItchGame': (_cli.STR, os.environ.get('ITCH_GAME')), 'Godot': (_cli.STR, None),
                          'AllowArtDebt': (_cli.FLAG, False)}, doc=__doc__)
    st = fin.State(ROOT)
    debt = st.game_debt()
    if debt or st.problems:
        lines = ['%s (%s)' % (d, ', '.join(f[:2])) for d, f in sorted(debt.items())] + st.problems[:5]
        if not a.AllowArtDebt:
            raise ToolError('The build would ship unfinished art (./tools/art_debt for the details and cost):\n  %s\n'
                            'Finish it, or ship a playtest on purpose with -AllowArtDebt.' % '\n  '.join(lines))
        warn('Shipping with art debt (-AllowArtDebt): %d items' % len(lines))

    g = find_godot(a.Godot)
    build = os.path.join(ROOT, 'build', 'web')
    game = a.ItchGame
    itch_file = os.path.join(ROOT, '.itch-game')
    if not game and os.path.isfile(itch_file):
        with open(itch_file, encoding='utf-8-sig') as f:
            game = f.read().strip()
    if not game:
        raise ToolError('No itch.io target: set $ITCH_GAME or write <user>/<game> to .itch-game')

    butler = shutil.which('butler')
    if not butler and os.environ.get('LOCALAPPDATA'):
        butler = os.path.join(os.environ['LOCALAPPDATA'], 'butler', 'butler.exe')     # Windows default install
    if not butler or not os.path.exists(butler):
        raise ToolError('butler not found: install it from https://itch.io/docs/butler/ and put it on PATH '
                        '(on Windows, %LOCALAPPDATA%\\butler also works)')

    if not a.SkipTests:
        if run_tests.run_tests(godot=g):
            raise ToolError('Tests failed')

    say('Exporting the web build...')
    if os.path.isdir(build):
        shutil.rmtree(build)
    os.makedirs(build)
    godot_quiet([g, '--headless', '--path', ROOT, '--import'])
    def show_errors(line):
        if 'ERROR' in line:
            warn(line)
        return False
    code = godot_lines([g, '--headless', '--path', ROOT, '--export-release', 'Web', os.path.join(build, 'index.html')], show_errors)
    if code:
        raise ToolError('Web export failed (exit %d)' % code)
    if not os.path.isfile(os.path.join(build, 'index.wasm')):
        raise ToolError('Web export produced no index.wasm')

    rev = subprocess.run(['git', '-C', ROOT, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(['git', '-C', ROOT, 'status', '--porcelain'], capture_output=True, text=True).stdout.strip()
    version = rev + ('-dirty' if dirty else '')
    cmd = [butler, 'push', build, '%s:html5' % game, '--userversion', version]
    if a.NoPush:
        cmd.append('--dry-run')
    code = godot_lines(cmd, lambda l: not l.lstrip().startswith('▐'))
    if code:
        raise ToolError('butler push failed (exit %d)' % code)
    if not a.NoPush:
        user, _, name = game.partition('/')
        say('Pushed %s. Live once itch finishes processing: https://%s.itch.io/%s' % (version, user, name))


if __name__ == '__main__':
    run(main)
