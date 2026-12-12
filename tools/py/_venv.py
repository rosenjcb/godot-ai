"""The tools' Python environment: .venv in the project root, with tools/requirements.txt installed.

The launchers (tools/lib.sh, tools/lib.ps1) use .venv's Python when it is there and its copy of
requirements.txt matches tools/requirements.txt. Otherwise they run this script with any Python 3.8+,
which creates or updates .venv and prints the path of its Python. Standard library only: it runs before
the packages exist. Set GODOT_AI_NO_VENV=1 to skip .venv and use your own Python (with the packages
installed yourself).

    python tools/py/_venv.py            set up .venv if needed, print its python
"""
import filecmp
import os
import shutil
import subprocess
import sys
import venv

TOOLS_PY = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(TOOLS_PY))
VENV = os.path.join(ROOT, '.venv')
REQ = os.path.join(ROOT, 'tools', 'requirements.txt')
STAMP = os.path.join(VENV, 'requirements.txt')


def venv_python(root=ROOT):
    d = os.path.join(root, '.venv')
    for p in (os.path.join(d, 'Scripts', 'python.exe'), os.path.join(d, 'bin', 'python')):
        if os.path.isfile(p):
            return p
    return None


def say(msg):
    print(msg, file=sys.stderr)
    sys.stderr.flush()


def ensure():
    """The path of .venv's Python, with tools/requirements.txt installed."""
    py = venv_python()
    if py and os.path.isfile(STAMP) and filecmp.cmp(REQ, STAMP, shallow=False):
        return py
    if not py:
        say('Setting up the tools\' Python environment in .venv (once; needs the network)...')
        try:
            venv.EnvBuilder(with_pip=True, clear=os.path.isdir(VENV)).create(VENV)
        except Exception as e:                         # noqa: BLE001 (any failure gets the same advice)
            raise SystemExit('ERROR: could not create .venv (%s). Debian/Ubuntu: sudo apt install python3-venv. '
                             'Or set GODOT_AI_NO_VENV=1 and: python -m pip install -r tools/requirements.txt' % e)
        py = venv_python()
        if not py:
            raise SystemExit('ERROR: .venv has no Python after creating it')
    else:
        say('Updating the tools\' Python packages in .venv (tools/requirements.txt changed)...')
    r = subprocess.run([py, '-m', 'pip', 'install', '--disable-pip-version-check', '-q', '-r', REQ],
                       stdout=sys.stderr)
    if r.returncode:
        raise SystemExit('ERROR: pip could not install tools/requirements.txt into .venv (see above)')
    shutil.copyfile(REQ, STAMP)
    return py


if __name__ == '__main__':
    print(ensure())
