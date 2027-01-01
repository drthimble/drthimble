#!/bin/bash
# The demo instance of Spine, Thalamus and Colliculus for the tours in the READMEs: invented chats,
# a demo user, nothing of yours. See README.md in this folder.
#
#   demo.sh setup     make the demo folder, the chats, the wiki; enrich and sync (needs the LLM)
#   demo.sh start [colliculus]
#                     start the forwarders and the apps; colliculus: only Colliculus, which has
#                     chats of its own here and needs no setup; it searches them with the LLM of
#                     SPINE_TOML, so it takes some minutes
#   demo.sh record [settings|thalamus|colliculus|memory]
#                     record the tours (without a name: all) as GIFs into $DEMO_DIR/shots; memory
#                     decides an approval and a fact, so it comes last. Each comes with its
#                     scenes as still pictures and a page that shows them, step by step
#   demo.sh copy      copy what was recorded into docs/ of the checkouts
#   demo.sh stop      stop the apps and the forwarders
#   demo.sh clean     stop, then delete the demo folder
#
# DEMO_DIR (default /Users/Shared/drthimble-demo), SPINE, THALAMUS and COLLICULUS (the checkouts,
# default next to this repository), HINDSIGHT_UPSTREAM and LLM_UPSTREAM (host:port, for setup and
# start without a name), SPINE_TOML (a spine.toml whose [enrich] Colliculus' demo uses; needed for
# start colliculus, else the demo's own).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
DEMO_DIR=${DEMO_DIR:-/Users/Shared/drthimble-demo}
SPINE=${SPINE:-$HERE/../../spine}
THALAMUS=${THALAMUS:-$HERE/../../thalamus}
COLLICULUS=${COLLICULUS:-$HERE/../../colliculus}

spine() { (cd "$SPINE" && uv run --frozen --extra app "$@" --config "$DEMO_DIR/spine.toml"); }
thalamus_app() { (cd "$THALAMUS" && uv run --frozen thal app --config "$DEMO_DIR/thalamus/thalamus.toml" "$@"); }
colli_app() { (cd "$COLLICULUS" && uv run --frozen colli app --config "$DEMO_DIR/colliculus/colliculus.toml" "$@"); }
# A Spine of its own for Colliculus' card "Companion apps", on the invented home wiki.
colli_spine() { (cd "$SPINE" && uv run --frozen --extra app spine-app --config "$DEMO_DIR/colliculus/spine/spine.toml" "$@"); }
need() { [ -n "${!1:-}" ] || { echo "demo.sh: set $1 ($2)" >&2; exit 2; }; }

forwarders() {
  need HINDSIGHT_UPSTREAM host:port; need LLM_UPSTREAM host:port
  mkdir -p "$DEMO_DIR/run"
  for f in "hindsight $HINDSIGHT_UPSTREAM 47300" "llm $LLM_UPSTREAM 47301"; do
    set -- $f
    [ -f "$DEMO_DIR/run/$1.pid" ] && kill -0 "$(cat "$DEMO_DIR/run/$1.pid")" 2>/dev/null && continue
    nohup python3 "$HERE/forward.py" "${2%:*}" "${2##*:}" "$3" >"$DEMO_DIR/run/$1.log" 2>&1 &
    echo $! >"$DEMO_DIR/run/$1.pid"
  done
  sleep 1
}

# Thalamus' part, made anew on every start: the wikis as bare repositories over http on 127.0.0.1
# (it reads a wiki only from a forge), its config, and the demo user before the app makes one
# named after the account of this computer.
thalamus_setup() {
  rm -rf "$DEMO_DIR/served" "$DEMO_DIR/thalamus"
  mkdir -p "$DEMO_DIR/served/demo" "$DEMO_DIR/thalamus" "$DEMO_DIR/run"
  {
    printf 'include = ["%s"]\n\n[server]\nhost = "127.0.0.1"\nport = 47218\n' "$DEMO_DIR/spine.toml"
    for w in facts home; do
      git clone -q --bare "$DEMO_DIR/wikis/$w" "$DEMO_DIR/served/demo/$w.git"
      git -C "$DEMO_DIR/served/demo/$w.git" update-server-info
      printf '\n[wikis.%s]\nweb_url = "http://127.0.0.1:47304/demo/%s"\nforge = "forgejo"\nbranch = "%s"\n' \
        "$w" "$w" "$(git -C "$DEMO_DIR/wikis/$w" symbolic-ref --short HEAD)"
    done
    printf '\n[sources.facts_wiki]\nwiki = "facts"\ntrust = "curated"\npurpose = "%s"\n' \
      "Curated facts: check here first before stating a hard fact."
    printf '\n[sources.home_wiki]\nwiki = "home"\npurpose = "Summaries of the AI chats, by topic."\n'
  } >"$DEMO_DIR/thalamus/thalamus.toml"
  (cd "$THALAMUS" && uv run --frozen python "$HERE/demo_users.py" "$DEMO_DIR/thalamus/thalamus.db")
  nohup python3 -m http.server 47304 --bind 127.0.0.1 --directory "$DEMO_DIR/served" \
    >"$DEMO_DIR/run/wikis.log" 2>&1 &
  echo $! >"$DEMO_DIR/run/wikis.pid"
}

# Colliculus' part, made anew on every start: its chats are written, its questions found.
colliculus_start() {
  need SPINE_TOML "the path of a spine.toml with [enrich]"
  colli_app --quit >/dev/null 2>&1 || true
  colli_spine --quit >/dev/null 2>&1 || true
  rm -rf "$DEMO_DIR/colliculus"
  mkdir -p "$DEMO_DIR/colliculus" "$DEMO_DIR/run"
  (cd "$COLLICULUS" && uv run --frozen python "$HERE/demo_questions.py" "$DEMO_DIR/colliculus" "$SPINE_TOML")
  echo "demo.sh: Colliculus searches the chats, this takes some minutes"
  (cd "$COLLICULUS" && uv run --frozen colli run --config "$DEMO_DIR/colliculus/colliculus.toml")
  colli_spine --no-browser >"$DEMO_DIR/run/colliculus-spine.log" 2>&1 &
  # Colliculus finds spine-app on PATH.
  PATH="$SPINE/.venv/bin:$PATH" colli_app --no-browser >"$DEMO_DIR/run/colliculus-app.log" 2>&1 &
  for i in $(seq 40); do colli_spine --url >/dev/null 2>&1 && colli_app --url >/dev/null 2>&1 && return; sleep 0.5; done
  echo "demo.sh: Colliculus did not start, see $DEMO_DIR/run/colliculus-app.log" >&2; exit 1
}

case "${1:-}" in
setup)
  for s in hindsight-token llm-api-key; do
    [ -s "$DEMO_DIR/secrets/$s" ] || { echo "demo.sh: put the key into $DEMO_DIR/secrets/$s first" >&2; exit 2; }
  done
  forwarders
  rm -rf "$DEMO_DIR/knowledge" "$DEMO_DIR/wikis" "$DEMO_DIR/exports" "$DEMO_DIR/thalamus"
  cp "$HERE/spine.toml" "$HERE/tags.txt" "$DEMO_DIR/"
  uv run --no-project --python 3.14 python "$HERE/make_chats.py" "$DEMO_DIR/exports"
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
  spine spine run --enrich || true  # a refused topic page is a failure too, see below
  # A small model names one topic in two ways at first; with the labels of the first run in
  # its vocabulary, a second enrichment brings them together, and relabel moves the chat files.
  spine spine enrich --all
  # Now and then the model names a source a topic page does not have: Spine refuses that page and
  # reports a failure; the next sync writes it anew.
  spine spine wiki relabel --sink home || true
  spine spine sync || spine spine sync  # the facts of the second enrichment
  ;;
start)
  if [ "${2:-}" = colliculus ]; then colliculus_start; echo "demo.sh: Colliculus runs"; exit; fi
  forwarders
  thalamus_setup
  # The demo's own, whose LLM is behind the forwarder; "start colliculus" runs without one.
  SPINE_TOML=${SPINE_TOML:-$DEMO_DIR/spine.toml}
  (cd "$SPINE" && nohup uv run --frozen --extra app spine-app --config "$DEMO_DIR/spine.toml" --no-browser \
    >"$DEMO_DIR/run/spine-app.log" 2>&1 &)
  (cd "$THALAMUS" && nohup uv run --frozen thal app --config "$DEMO_DIR/thalamus/thalamus.toml" --no-browser \
    >"$DEMO_DIR/run/thalamus-app.log" 2>&1 &)
  for i in $(seq 20); do spine spine-app --url >/dev/null 2>&1 && thalamus_app --url >/dev/null 2>&1 && break; sleep 1; done
  colliculus_start
  echo "demo.sh: the apps run"
  ;;
record)
  mkdir -p "$DEMO_DIR/shots"
  record() { uv run --no-project --python 3.14 --with playwright --with markdown --with fastmcp python \
    "$HERE/record.py" "$1" "$2" "$DEMO_DIR" "$DEMO_DIR/shots/$3.gif"; }
  for tour in ${2:-settings thalamus colliculus memory}; do
    case $tour in
      thalamus) record thalamus "$(thalamus_app --url)" thalamus-tour ;;
      settings) record settings "$(spine spine-app --url)" spine-settings ;;
      colliculus) record colliculus "$(colli_app --url)" colliculus-tour ;;
      memory) record memory "$(spine spine-app --url)" spine-tour ;;
      *) echo "demo.sh: no tour $tour" >&2; exit 2 ;;
    esac
  done
  ;;
copy)
  for pair in "spine-tour $SPINE" "spine-settings $SPINE" "thalamus-tour $THALAMUS" \
    "colliculus-tour $COLLICULUS"; do
    name=${pair%% *} docs="${pair#* }/docs"
    [ -f "$DEMO_DIR/shots/$name.md" ] || { echo "demo.sh: $name is not recorded, skipped"; continue; }
    mkdir -p "$docs/images"
    rm -rf "$docs/images/$name"
    cp -R "$DEMO_DIR/shots/$name" "$DEMO_DIR/shots/$name.gif" "$docs/images/"
    cp "$DEMO_DIR/shots/$name.md" "$docs/"
    echo "demo.sh: $docs/$name.md"
  done
  ;;
stop)
  if [ -f "$DEMO_DIR/spine.toml" ]; then spine spine-app --quit || true; fi
  if [ -f "$DEMO_DIR/thalamus/thalamus.toml" ]; then thalamus_app --quit || true; fi
  if [ -f "$DEMO_DIR/colliculus/colliculus.toml" ]; then colli_app --quit || true; colli_spine --quit || true; fi
  for p in "$DEMO_DIR"/run/*.pid; do kill "$(cat "$p" 2>/dev/null)" 2>/dev/null || true; rm -f "$p"; done
  ;;
clean)
  "$0" stop || true
  rm -rf "$DEMO_DIR"
  echo "demo.sh: $DEMO_DIR removed; the banks demo and demo_summaries stay on Hindsight"
  ;;
*) sed -n '2,21p' "$0"; exit 2 ;;
esac
