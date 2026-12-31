#!/usr/bin/env bash
# Native macOS (Apple Silicon, Metal) model server: Homebrew llama.cpp's
# OpenAI-compatible llama-server. Same serving flags as serve_local_llm.sh
# (--parallel 1, --jinja, -c 4096; client sends cache_prompt=false), no Docker.
# One flag more since 2026-12-29: --cache-ram 0. Without it the server keeps up to
# 8 GB of finished prompts, which these runs never need again. CACHE_RAM sets another size in MiB.
# SLOTS (default 1) is how many requests are answered at once. They share the CTX tokens. The OpenClaw runs use several since 2026-12-31:
# with four, the 7B writes twice as many tokens per second. A repeat is then not always the same word for word, so all other runs keep one.
#
#   brew install llama.cpp
#   scripts/serve_mac.sh download   # fetch GGUF, verify sha256 against HF
#   scripts/serve_mac.sh start      # llama-server on 127.0.0.1:$PORT (background)
#   scripts/serve_mac.sh ensure     # start only if not already healthy
#   scripts/serve_mac.sh smoke      # determinism + usage + throughput check
#   scripts/serve_mac.sh stop
#
# Model defaults to Qwen2.5-Coder-7B-Instruct q4_k_m (cross-verifier for the
# 1.5B pilot corpus). Override with REPO / FILE / ALIAS.
# Then:  . scripts/mac7b_env.sh
set -euo pipefail
cd "$(dirname "$0")/.."

REPO="${REPO:-Qwen/Qwen2.5-Coder-7B-Instruct-GGUF}"
FILE="${FILE:-qwen2.5-coder-7b-instruct-q4_k_m.gguf}"
ALIAS="${ALIAS:-qwen2.5-coder-7b-instruct-q4km}"
# sha256 on 2026-11-29 (re-verified against the HF API at download time):
# 509287f78cb4d4cf6b3843734733b914b2c158e43e22a7f4bf5e963800894d3c
MODELS="${MODELS_DIR:-$HOME/models}"
PORT="${PORT:-8080}"
LOGDIR="${LOGDIR:-results/server-logs}"
PIDFILE="$LOGDIR/llama-server-$PORT.pid"

expected_sha() {
  curl -fsSL "https://huggingface.co/api/models/$REPO/tree/main" | python3 -c '
import json, sys
f = sys.argv[1]
for e in json.load(sys.stdin):
    if e.get("path") == f:
        print(e["lfs"]["oid"]); break
else:
    sys.exit("file not listed by HF API")' "$FILE"
}
healthy() { curl -fs "http://127.0.0.1:$PORT/health" >/dev/null 2>&1; }

case "${1:-}" in
  download)
    mkdir -p "$MODELS"
    want=$(expected_sha)
    if [ ! -f "$MODELS/$FILE" ]; then
      curl -fL --retry 3 -o "$MODELS/$FILE.part" \
        "https://huggingface.co/$REPO/resolve/main/$FILE"
      mv "$MODELS/$FILE.part" "$MODELS/$FILE"
    fi
    got=$(shasum -a 256 "$MODELS/$FILE" | cut -d' ' -f1)
    [ "$got" = "$want" ] || { echo "sha256 mismatch: got $got, HF says $want" >&2; exit 1; }
    echo "ok $FILE sha256=$got"
    ;;
  start)
    command -v llama-server >/dev/null || { echo "llama-server not found: brew install llama.cpp" >&2; exit 1; }
    mkdir -p "$LOGDIR"
    [ -f "$PIDFILE" ] && kill "$(cat "$PIDFILE")" 2>/dev/null || true
    nohup llama-server -m "$MODELS/$FILE" --alias "$ALIAS" \
      --host 127.0.0.1 --port "$PORT" --parallel "${SLOTS:-1}" --jinja -c "${CTX:-4096}" --n-gpu-layers 999 --cache-ram "${CACHE_RAM:-0}" \
      >"$LOGDIR/llama-server-$PORT.log" 2>&1 &
    echo $! >"$PIDFILE"
    for _ in $(seq 90); do
      healthy && { echo "up on :$PORT (pid $(cat "$PIDFILE"), $ALIAS)"; exit 0; }
      sleep 2
    done
    echo "server did not become healthy; see $LOGDIR/llama-server-$PORT.log" >&2; exit 1
    ;;
  ensure)
    healthy && { echo "already up"; exit 0; }
    exec bash "$0" start
    ;;
  smoke)
    BASE="http://127.0.0.1:$PORT/v1"
    req() {
      curl -fs "$BASE/chat/completions" -H 'Content-Type: application/json' -d "{
        \"model\": \"$ALIAS\", \"seed\": 7, \"temperature\": 0.8, \"max_tokens\": 128,
        \"cache_prompt\": false,
        \"messages\": [{\"role\": \"user\", \"content\": \"Write a Python function that reverses a string.\"}]}"
    }
    a=$(req); b=$(req)
    python3 - "$a" "$b" <<'EOF'
import json, sys
a, b = (json.loads(x) for x in sys.argv[1:3])
ta, tb = a["choices"][0]["message"]["content"], b["choices"][0]["message"]["content"]
u, t = a["usage"], a.get("timings", {})
print("deterministic (same seed twice):", ta == tb)
print("usage:", u)
if t:
    print(f"prompt {t.get('prompt_per_second', 0):.0f} tok/s, generation {t.get('predicted_per_second', 0):.1f} tok/s")
sys.exit(0 if ta == tb and u.get("completion_tokens") else 1)
EOF
    ;;
  stop)
    [ -f "$PIDFILE" ] && kill "$(cat "$PIDFILE")" 2>/dev/null && rm -f "$PIDFILE" && echo stopped || echo "not running"
    ;;
  *)
    sed -n '2,17p' "$0"; exit 2
    ;;
esac
