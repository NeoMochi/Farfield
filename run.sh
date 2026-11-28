#!/usr/bin/env bash
# Farfield: start everything with one command.
#
#   ./run.sh              build the UI and start the app (opens your browser)
#   ./run.sh --fake       same, but force the fake sim on
#   ./run.sh --xplane     same, but force the fake sim off (connect to X-Plane)
#   ./run.sh dev          development mode: UI reloads as you edit code
#   ./run.sh test         run the backend tests
#   ./run.sh fake-xplane  run a pretend X-Plane web API on port 8086 (for testing)
#
# Settings you can put in front of the command:
#   FARFIELD_PORT=8420     port for the app (default 8420)
#   XPLANE_HOST=localhost  where X-Plane is
#   XPLANE_PORT=8086       X-Plane's web API port
#   FARFIELD_NO_BROWSER=1  don't open the browser automatically
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(pwd)
PORT=${FARFIELD_PORT:-8420}
export FARFIELD_PORT=$PORT

say()  { printf '\033[1;36m▸ %s\033[0m\n' "$*"; }
fail() { printf '\033[1;31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

command -v uv >/dev/null 2>&1 || fail "uv isn't installed. Run: sudo pacman -S uv"
if command -v npm >/dev/null 2>&1; then NPM=npm
elif command -v bun >/dev/null 2>&1; then NPM=bun
else fail "npm isn't installed. Run: sudo pacman -S nodejs npm"; fi

backend_deps() {
  say "Checking Python packages"
  (cd "$ROOT/app/backend" && uv sync --quiet)
}

frontend_deps() {
  local fe="$ROOT/app/frontend"
  if [ ! -d "$fe/node_modules" ] || [ "$fe/package.json" -nt "$fe/node_modules" ]; then
    say "Installing UI packages (first run takes a minute)"
    (cd "$fe" && $NPM install && touch node_modules)
  fi
}

open_browser() {
  [ -n "${FARFIELD_NO_BROWSER:-}" ] && return
  command -v xdg-open >/dev/null 2>&1 || return
  ( for _ in $(seq 1 40); do
      if curl -fs "http://localhost:$1/" >/dev/null 2>&1; then xdg-open "http://localhost:$1/" >/dev/null 2>&1; exit; fi
      sleep 0.25
    done ) &
}

MODE=${1:-run}
case "$MODE" in
  --fake)   export FARFIELD_FAKE_SIM=1; MODE=run ;;
  --xplane) export FARFIELD_FAKE_SIM=0; MODE=run ;;
esac

case "$MODE" in
  run)
    backend_deps
    frontend_deps
    say "Building the UI"
    (cd "$ROOT/app/frontend" && $NPM run build >/dev/null)
    say "Farfield is running at http://localhost:$PORT  (press Ctrl+C to stop)"
    open_browser "$PORT"
    cd "$ROOT/app/backend"
    exec uv run uvicorn farfield.main:app --host 127.0.0.1 --port "$PORT" --log-level warning
    ;;
  dev)
    backend_deps
    frontend_deps
    say "Dev mode: open http://localhost:5173  (press Ctrl+C to stop)"
    (cd "$ROOT/app/backend" && uv run uvicorn farfield.main:app --host 127.0.0.1 --port "$PORT" --reload --log-level warning) &
    BACK=$!
    trap 'kill $BACK 2>/dev/null' EXIT
    open_browser 5173
    cd "$ROOT/app/frontend" && $NPM run dev
    ;;
  test)
    backend_deps
    cd "$ROOT/app/backend" && exec uv run pytest -q
    ;;
  fake-xplane)
    backend_deps
    cd "$ROOT/app/backend" && exec uv run python -m farfield.fake_xplane --port "${XPLANE_PORT:-8086}"
    ;;
  *)
    fail "Unknown option '$MODE'. Try: ./run.sh, ./run.sh dev, ./run.sh test"
    ;;
esac
