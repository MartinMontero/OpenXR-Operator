#!/bin/sh
# Start the demo, local model, and token-gated UI without installing system packages.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
STATE="$ROOT/.magic-lantern"
LOGS="$STATE/logs"
mkdir -p "$LOGS"
chmod 700 "$STATE" "$LOGS" 2>/dev/null || true
NO_BROWSER=0
GODOT=${MAGIC_LANTERN_GODOT:-}
while [ "$#" -gt 0 ]; do
    case "$1" in
        --godot) [ "$#" -ge 2 ] || { echo "ERROR: --godot needs a path" >&2; exit 1; }; GODOT=$2; shift 2 ;;
        --no-browser) NO_BROWSER=1; shift ;;
        -h|--help) echo "Usage: $0 [--godot /path/to/godot] [--no-browser]"; exit 0 ;;
        *) echo "ERROR: unknown option '$1'" >&2; exit 1 ;;
    esac
done
fail() { echo "ERROR: $*" >&2; exit 1; }
command -v uv >/dev/null 2>&1 || fail "uv is not installed. Install it from https://docs.astral.sh/uv/getting-started/installation/ and rerun."
command -v ollama >/dev/null 2>&1 || fail "Ollama is not installed. Install it from https://ollama.com/download and rerun."
command -v curl >/dev/null 2>&1 || fail "curl is needed for local readiness checks. Install it from https://curl.se/download.html and rerun."
if [ -z "$GODOT" ]; then
    GODOT=$(command -v godot 2>/dev/null || command -v godot4 2>/dev/null || true)
fi
if [ -z "$GODOT" ] && [ "$(uname -s)" = Darwin ] && [ -x /Applications/Godot.app/Contents/MacOS/Godot ]; then
    GODOT=/Applications/Godot.app/Contents/MacOS/Godot
fi
[ -n "$GODOT" ] && [ -x "$GODOT" ] || fail "Godot 4.7.1 was not found. Install it from https://godotengine.org/download/archive/4.7.1-stable/ or set MAGIC_LANTERN_GODOT to the executable."
VERSION=$($GODOT --version 2>/dev/null | head -n 1 || true)
printf '%s' "$VERSION" | grep -Eq '^4\.7\.1([.[:space:]]|$)' || fail "Godot 4.7.1 is required; this executable reported '$VERSION'. Install it from https://godotengine.org/download/archive/4.7.1-stable/."
export UV_CACHE_DIR="$STATE/uv-cache"
export UV_PYTHON_INSTALL_DIR="$STATE/uv-python"
cd "$ROOT"
uv sync --frozen --project operator || fail "The locked Python dependencies could not be installed. No system packages were changed; inspect the messages above."
PYTHON="$ROOT/operator/.venv/bin/python"
[ -x "$PYTHON" ] || fail "uv completed but operator/.venv/bin/python is missing."
port_open() { "$PYTHON" -c 'import socket,sys; s=socket.socket(); s.settimeout(.5); sys.exit(s.connect_ex(("127.0.0.1",int(sys.argv[1]))))' "$1" 2>/dev/null; }
status_code() { curl -sS -o /dev/null -w '%{http_code}' --max-time 2 "$1" 2>/dev/null || true; }
show_url() {
    printf '\nMagic Lantern Stage Studio is ready. Open this private URL:\n%s\n' "$1"
    echo "Describe a change, click Start task, then read and Approve or Reject each card."
    if [ "$NO_BROWSER" -eq 0 ]; then
        if [ "$(uname -s)" = Darwin ]; then open "$1" >/dev/null 2>&1 &
        else
            command -v xdg-open >/dev/null 2>&1 || fail "No browser opener was found. Install xdg-open from https://www.freedesktop.org/wiki/Software/xdg-utils/ or rerun with --no-browser and copy the printed URL."
            xdg-open "$1" >/dev/null 2>&1 &
        fi
    fi
}
if [ "${MAGIC_LANTERN_UI_TOKEN:-}" ]; then UI_TOKEN=$MAGIC_LANTERN_UI_TOKEN
elif [ -f "$STATE/ui-token" ]; then UI_TOKEN=$(cat "$STATE/ui-token")
else
    UI_TOKEN=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')
    (umask 077; printf '%s\n' "$UI_TOKEN" > "$STATE/ui-token")
fi
[ "${#UI_TOKEN}" -ge 16 ] || fail "MAGIC_LANTERN_UI_TOKEN must contain at least 16 characters."
ENCODED_TOKEN=$("$PYTHON" -c 'import sys,urllib.parse; print(urllib.parse.quote(sys.argv[1],safe=""))' "$UI_TOKEN")
UI_URL="http://127.0.0.1:5000/?token=$ENCODED_TOKEN"
STATUS_URL="http://127.0.0.1:5000/status?token=$ENCODED_TOKEN"
if [ "$(status_code "$STATUS_URL")" = 200 ]; then
    echo "Reusing the running operator UI; no duplicate processes started."
    show_url "$UI_URL"
    exit 0
fi
port_open 5000 && fail "Port 5000 is occupied but did not accept this project's UI token. Stop the other local UI/service or use its original MAGIC_LANTERN_UI_TOKEN."
OLLAMA_URL=http://127.0.0.1:11434
MODEL=${MAGIC_LANTERN_MODEL:-qwen2.5vl:7b}
PULL_MODEL=${MODEL%%@sha256:*}
TAGS=$(curl -sS --max-time 3 "$OLLAMA_URL/api/tags" 2>/dev/null || true)
if [ -z "$TAGS" ]; then
    echo "Starting Ollama with project-local model storage..."
    export OLLAMA_MODELS="$STATE/ollama-models"
    export OLLAMA_HOST=127.0.0.1:11434
    nohup ollama serve >"$LOGS/ollama.log" 2>&1 </dev/null &
    echo $! > "$STATE/ollama.pid"
    i=0
    while [ -z "$TAGS" ] && [ "$i" -lt 60 ]; do sleep 1; TAGS=$(curl -sS --max-time 2 "$OLLAMA_URL/api/tags" 2>/dev/null || true); i=$((i+1)); done
    [ -n "$TAGS" ] || fail "Ollama did not start. See .magic-lantern/logs/ollama.log. Install help: https://ollama.com/download."
fi
if ! printf '%s' "$TAGS" | "$PYTHON" -c 'import json,sys; model=sys.argv[1]; data=json.load(sys.stdin); entries=data.get("models",[]); digest=model.rsplit("@sha256:",1)[1].lower() if "@sha256:" in model else None; tag=model.split("@sha256:",1)[0]; tag=tag if ":" in tag else tag+":latest"; ok=any(str(x.get("digest","")).lower().startswith(digest) for x in entries) if digest else any(x.get("name")==tag or x.get("model")==tag for x in entries); sys.exit(0 if ok else 1)' "$MODEL"; then
    [ "${OLLAMA_MODELS:-}" ] || fail "The running Ollama does not contain $MODEL. Close Ollama and rerun for project-local storage, or install it with 'ollama pull $PULL_MODEL'."
    echo "Downloading $PULL_MODEL into this project (first run can take a while)..."
    ollama pull "$PULL_MODEL" || fail "Ollama could not download $PULL_MODEL. See https://ollama.com/library/qwen2.5vl."
fi
REL_TOKEN="Godot/app_userdata/Magic Lantern Demo Project/magic_lantern.token"
MANAGED_DATA="$STATE/godot-data"
MANAGED_TOKEN="$MANAGED_DATA/godot/app_userdata/Magic Lantern Demo Project/magic_lantern.token"
if [ "$(uname -s)" = Darwin ]; then
    MANAGED_HOME="$STATE/godot-home"
    MANAGED_TOKEN="$MANAGED_HOME/Library/Application Support/Godot/app_userdata/Magic Lantern Demo Project/magic_lantern.token"
    DEFAULT_TOKEN="$HOME/Library/Application Support/$REL_TOKEN"
else
    DEFAULT_TOKEN="${XDG_DATA_HOME:-$HOME/.local/share}/godot/app_userdata/Magic Lantern Demo Project/magic_lantern.token"
fi
ENGINE_TOKEN=
if port_open 9099; then
    for candidate in "$MANAGED_TOKEN" "$DEFAULT_TOKEN"; do
        if [ -f "$candidate" ] && grep -Eq '^[0-9a-fA-F]{64}$' "$candidate"; then
            if "$PYTHON" -c 'from pathlib import Path; import sys; from magic_lantern.godot_driver import GodotDriver,read_token; d=GodotDriver(); d.connect(token=read_token(Path(sys.argv[1]))); d.close()' "$candidate" >/dev/null 2>&1; then ENGINE_TOKEN=$candidate; break; fi
        fi
    done
    [ -n "$ENGINE_TOKEN" ] || fail "Port 9099 is occupied but the Godot demo token was not found. Close that process or start demo_project with --magic-lantern-harness."
    echo "Reusing the running Godot demo."
else
    echo "Starting the Godot demo..."
    if [ "$(uname -s)" = Darwin ]; then
        HOME="$MANAGED_HOME" nohup "$GODOT" --path "$ROOT/demo_project" --audio-driver Dummy --log-file "$LOGS/godot.log" --magic-lantern-harness >"$LOGS/godot.out.log" 2>&1 </dev/null &
    else
        XDG_DATA_HOME="$MANAGED_DATA" XDG_CACHE_HOME="$STATE/godot-cache" XDG_CONFIG_HOME="$STATE/godot-config" nohup "$GODOT" --path "$ROOT/demo_project" --audio-driver Dummy --log-file "$LOGS/godot.log" --magic-lantern-harness >"$LOGS/godot.out.log" 2>&1 </dev/null &
    fi
    GODOT_PID=$!
    echo "$GODOT_PID" > "$STATE/godot.pid"
    i=0
    while [ "$i" -lt 120 ]; do
        if [ -f "$MANAGED_TOKEN" ] && port_open 9099; then ENGINE_TOKEN=$MANAGED_TOKEN; break; fi
        kill -0 "$GODOT_PID" 2>/dev/null || break
        sleep 1
        i=$((i+1))
    done
    [ -n "$ENGINE_TOKEN" ] || fail "The Godot demo did not become ready. See .magic-lantern/logs/godot.out.log."
fi
export MAGIC_LANTERN_UI_TOKEN=$UI_TOKEN
nohup uv run --frozen --project operator magic-lantern ui --project demo_project --token-file "$ENGINE_TOKEN" --model "$MODEL" --model-host "$OLLAMA_URL" >"$LOGS/ui.out.log" 2>"$LOGS/ui.err.log" </dev/null &
UI_PID=$!
echo "$UI_PID" > "$STATE/ui.pid"
i=0
while [ "$i" -lt 90 ]; do
    if [ "$(status_code "$STATUS_URL")" = 200 ]; then show_url "$UI_URL"; exit 0; fi
    kill -0 "$UI_PID" 2>/dev/null || break
    sleep 1
    i=$((i+1))
done
[ ! -f "$LOGS/ui.err.log" ] || tail -n 12 "$LOGS/ui.err.log" >&2
fail "The UI could not connect to Godot and Ollama. Confirm the demo and $MODEL are available. Logs are inside .magic-lantern/logs."
