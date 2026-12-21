#!/bin/sh
cd "$(dirname "$0")" || exit 1
command -v claude >/dev/null || PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
command -v claude >/dev/null || { echo "No se encontró Claude Code. Instálalo y vuelve a intentar."; exit 1; }
command -v python3 >/dev/null || { echo "No se encontró Python 3. Instálalo desde python.org."; exit 1; }
python3 configurar.py || exit 1
exec claude "/empezar"
