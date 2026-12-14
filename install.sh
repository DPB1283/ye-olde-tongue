#!/bin/sh
# Ye Olde Tongue installer for macOS / Linux.
#   curl -fsSL https://raw.githubusercontent.com/GITHUB_USER/ye-olde-tongue/main/install.sh | sh
set -e
URL="https://github.com/GITHUB_USER/ye-olde-tongue/archive/refs/heads/main.zip"

if command -v pipx >/dev/null 2>&1; then
    pipx install --force "$URL"
elif command -v python3 >/dev/null 2>&1; then
    if ! python3 -m pip install --user --upgrade --quiet "$URL"; then
        echo "pip refused (some Linux systems block it). Install pipx, then run this again:"
        echo "  https://pipx.pypa.io/stable/installation/"
        exit 1
    fi
    BIN="$(python3 -m site --user-base)/bin"
    case ":$PATH:" in
        *":$BIN:"*) ;;
        *) echo "Add this to your PATH so 'medieval' is found:  export PATH=\"$BIN:\$PATH\"" ;;
    esac
else
    echo "Python 3.8+ is needed first: https://www.python.org/downloads/"
    exit 1
fi

echo ""
echo "Huzzah! Ye Olde Tongue is installed."
echo "  medieval                 interactive mode"
echo "  medieval hello friend    translate some words"
echo "  medieval --update        get the newest words later"
