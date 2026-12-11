# Shared by the bash launchers in tools/ (macOS and Linux). Every tool is a Python script in tools/py/;
# tools/<name> (bash) and tools/<name>.ps1 (Windows) only start it, with the same options.
# A launcher:   . "$(dirname "$0")/lib.sh"; run_py <name> "$@"
# Portable on purpose: bash 3.2 (macOS), POSIX utilities only.

TOOLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Python 3.8 or newer: $PYTHON, else python3, else python, else the Windows py launcher (Git Bash).
find_python() {
    local c
    for c in "${PYTHON:-}" python3 python; do
        [ -n "$c" ] || continue
        if command -v "$c" >/dev/null 2>&1 &&
            "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then
            PY=("$c"); return 0
        fi
    done
    if command -v py >/dev/null 2>&1 && py -3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)' >/dev/null 2>&1; then
        PY=(py -3); return 0
    fi
    echo "ERROR: the tools need Python 3.8 or newer (python3 on PATH, or set \$PYTHON). macOS: xcode-select --install or brew install python; Linux: your package manager's python3." >&2
    return 1
}

run_py() {
    local tool="$1"; shift
    find_python || exit 1
    exec "${PY[@]}" "$TOOLS_DIR/py/$tool.py" "$@"
}
