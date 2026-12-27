"""deploy_web: build the game for the browser and publish it to itch.io.

Only the web build is published, never the source. butler pushes build/web to the "html5" channel of
-ItchGame (<user>/<game> on itch.io; default $ITCH_GAME, else the one line in .itch-game).

Steps: refuse a build with debt (-AllowDebt ships it anyway, e.g. a playtest), run the tests (skip with -SkipTests),
export the "Web" preset (export_presets.cfg) to build/web, push it with butler.

Debt is unfinished work a release must not carry: art debt (programmer art or motion pilots in game files,
./tools/art_debt), and every kind of debt of the game's own. A game adds a kind with a tool of its own,
tools/py/<kind>_debt.py (and its launchers), that defines deploy_debt() -> [str], one line per item ("who (where)"):
deploy_web runs each and lists what they return (e.g. tools/py/dialog_debt.py: people with nothing to say).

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
  ./tools/deploy_web -AllowDebt   # a playtest build with unfinished work (art, the game's own debt), on purpose
  (-AllowArtDebt, the flag's old name, still works)
"""
import glob
import importlib.util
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
                          'AllowDebt': (_cli.FLAG, False), 'AllowArtDebt': (_cli.FLAG, False)}, doc=__doc__)
    debts = all_debt(ROOT)
    if debts:
        if not (a.AllowDebt or a.AllowArtDebt):
            raise ToolError('The build would ship unfinished work:\n%s\n'
                            'Finish it, or ship a playtest on purpose with -AllowDebt.' % debt_text(debts))
        warn('Shipping with debt (-AllowDebt): %s' % ', '.join('%d %s' % (len(l), k) for k, l, t in debts))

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


SHOWN = 12    # lines of one kind of debt in the refusal; the tool that reports it has the rest


def all_debt(root):
    """Every debt that stops a build, as [(kind, [lines], tool)]: art debt (./tools/art_debt), then each kind of the
    game's own (tools/py/<kind>_debt.py defining deploy_debt() -> [str]), by name. Kinds with nothing owed are left out."""
    out = []
    st = fin.State(root)
    art = ['%s (%s)' % (d, ', '.join(f[:2])) for d, f in sorted(st.game_debt().items())] + st.problems[:5]
    if art:
        out.append(('art', art, './tools/art_debt'))
    for path in sorted(glob.glob(os.path.join(root, 'tools', 'py', '*_debt.py'))):
        name = os.path.splitext(os.path.basename(path))[0]
        if name == 'art_debt':
            continue
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        fn = getattr(mod, 'deploy_debt', None)
        if fn is None:
            warn('%s has no deploy_debt(): not checked' % os.path.relpath(path, root))
            continue
        lines = [str(l) for l in fn()]
        if lines:
            out.append((name[:-len('_debt')], lines, './tools/' + name))
    return out


def debt_text(debts):
    """The refusal's list: each kind with the tool that has the details, then its first SHOWN lines."""
    out = []
    for kind, lines, tool in debts:
        out.append('  %s debt, %d (%s for the details):' % (kind, len(lines), tool))
        out += ['    ' + l for l in lines[:SHOWN]]
        if len(lines) > SHOWN:
            out.append('    ... and %d more' % (len(lines) - SHOWN))
    return '\n'.join(out)


if __name__ == '__main__':
    run(main)
