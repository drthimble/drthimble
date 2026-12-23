#!/bin/bash
# The demo instance of Spine and Thalamus for the README screenshots: invented chats, a demo
# user, nothing of yours. See README.md in this folder.
#
#   demo.sh setup     make the demo folder, the chats, the wiki; enrich and sync (needs the LLM)
#   demo.sh start     start the forwarders and both apps
#   demo.sh capture   take the screenshots into $DEMO_DIR/shots, cut to their content
#   demo.sh record    record the tour as $DEMO_DIR/shots/spine-tour.gif; decides an approval and a fact,
#                     so take the screenshots first
#   demo.sh stop      stop both apps and the forwarders
#   demo.sh clean     stop, then delete the demo folder
#
# DEMO_DIR (default /Users/Shared/drthimble-demo), SPINE and THALAMUS (the checkouts, default
# next to this repository), HINDSIGHT_UPSTREAM and LLM_UPSTREAM (host:port, for setup and start),
# WIDTH and HEIGHT (default 1280 and 800).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
DEMO_DIR=${DEMO_DIR:-/Users/Shared/drthimble-demo}
SPINE=${SPINE:-$HERE/../../spine}
THALAMUS=${THALAMUS:-$HERE/../../thalamus}
WIDTH=${WIDTH:-1280}; HEIGHT=${HEIGHT:-800}
CHROME=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}

spine() { (cd "$SPINE" && uv run --frozen --extra app "$@" --config "$DEMO_DIR/spine.toml"); }
thalamus_app() { (cd "$THALAMUS" && uv run --frozen thalamus app --config "$DEMO_DIR/thalamus/thalamus.toml" "$@"); }
need() { [ -n "${!1:-}" ] || { echo "demo.sh: set $1 (host:port)" >&2; exit 2; }; }

forwarders() {
  need HINDSIGHT_UPSTREAM; need LLM_UPSTREAM
  mkdir -p "$DEMO_DIR/run"
  for f in "hindsight $HINDSIGHT_UPSTREAM 47300" "llm $LLM_UPSTREAM 47301"; do
    set -- $f
    [ -f "$DEMO_DIR/run/$1.pid" ] && kill -0 "$(cat "$DEMO_DIR/run/$1.pid")" 2>/dev/null && continue
    nohup python3 "$HERE/forward.py" "${2%:*}" "${2##*:}" "$3" >"$DEMO_DIR/run/$1.log" 2>&1 &
    echo $! >"$DEMO_DIR/run/$1.pid"
  done
  sleep 1
}

case "${1:-}" in
setup)
  for s in hindsight-token llm-api-key; do
    [ -s "$DEMO_DIR/secrets/$s" ] || { echo "demo.sh: put the key into $DEMO_DIR/secrets/$s first" >&2; exit 2; }
  done
  forwarders
  rm -rf "$DEMO_DIR/knowledge" "$DEMO_DIR/wikis" "$DEMO_DIR/exports" "$DEMO_DIR/thalamus"
  cp "$HERE/spine.toml" "$HERE/tags.txt" "$DEMO_DIR/"
  mkdir -p "$DEMO_DIR/thalamus"
  printf '# Demo instance for the screenshots.\ninclude = ["%s"]\n\n[server]\nhost = "127.0.0.1"\nport = 47218\n' \
    "$DEMO_DIR/spine.toml" >"$DEMO_DIR/thalamus/thalamus.toml"
  python3 "$HERE/make_chats.py" "$DEMO_DIR/exports"
  spine spine wiki init --sink home
  spine spine wiki init --sink family --pages no
  spine spine wiki init --sink facts --accepts facts
  # Pages a person wrote: in the home wiki a source of the topic of its tag, in the facts wiki
  # one that a chat contradicts.
  for w in home facts; do
    cp -R "$HERE/pages/$w/." "$DEMO_DIR/wikis/$w/"
    git -C "$DEMO_DIR/wikis/$w" add -A
    git -C "$DEMO_DIR/wikis/$w" -c user.name="Demo User" -c user.email=demo@example.com commit -qm "My pages"
  done
  spine spine run --enrich
  # A small model names one topic in two ways at first; with the labels of the first run in
  # its vocabulary, a second enrichment brings them together, and relabel moves the chat files.
  spine spine enrich --all
  spine spine wiki relabel --sink home
  spine spine sync  # the facts of the second enrichment
  (cd "$THALAMUS" && uv run --frozen python "$HERE/demo_users.py" "$DEMO_DIR/thalamus/thalamus.db")
  ;;
start)
  forwarders
  mkdir -p "$DEMO_DIR/run"
  (cd "$SPINE" && nohup uv run --frozen --extra app spine-app --config "$DEMO_DIR/spine.toml" --no-browser \
    >"$DEMO_DIR/run/spine-app.log" 2>&1 &)
  (cd "$THALAMUS" && nohup uv run --frozen thalamus app --config "$DEMO_DIR/thalamus/thalamus.toml" --no-browser \
    >"$DEMO_DIR/run/thalamus-app.log" 2>&1 &)
  for i in $(seq 20); do spine spine-app --url >/dev/null 2>&1 && thalamus_app --url >/dev/null 2>&1 && break; sleep 1; done
  echo "demo.sh: both apps run"
  ;;
capture)
  rm -rf "$DEMO_DIR/chrome-profile"; mkdir -p "$DEMO_DIR/shots"
  su=$(spine spine-app --url); tu=$(thalamus_app --url)
  # preferredColorScheme=1 is light, also on a Mac in dark mode.
  shot() { "$CHROME" --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=2 \
    --blink-settings=preferredColorScheme=1 \
    --user-data-dir="$DEMO_DIR/chrome-profile" --window-size="$WIDTH,$HEIGHT" --virtual-time-budget=6000 \
    --screenshot="$DEMO_DIR/shots/$1.png" "$2" 2>/dev/null; }
  shot spine-overview "$su"
  shot spine-chats "${su%%/start*}/chats"
  shot thalamus-overview "$tu"
  uv run --no-project --with pillow python "$HERE/crop.py" "$DEMO_DIR"/shots/*.png
  ;;
record)
  mkdir -p "$DEMO_DIR/shots"
  uv run --no-project --with playwright --with markdown python "$HERE/record.py" "$(spine spine-app --url)" \
    "$DEMO_DIR/wikis" "$DEMO_DIR/shots/spine-tour.gif"
  ;;
stop)
  spine spine-app --quit || true
  thalamus_app --quit || true
  for p in "$DEMO_DIR"/run/*.pid; do [ -f "$p" ] && kill "$(cat "$p")" 2>/dev/null; rm -f "$p"; done
  ;;
clean)
  "$0" stop || true
  rm -rf "$DEMO_DIR"
  echo "demo.sh: $DEMO_DIR removed; the banks demo and demo_summaries stay on Hindsight"
  ;;
*) sed -n '2,17p' "$0"; exit 2 ;;
esac
