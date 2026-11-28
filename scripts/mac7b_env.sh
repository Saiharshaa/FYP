# Source me: 7B cross-verifier on the Mac (scripts/serve_mac.sh). Same
# pilot config as the 1.5B run, so only the verifier model changes.
export VERIFIER_CONFIG=configs/pilot_local.toml
export VERIFIER_BASE_URL=http://127.0.0.1:8080/v1
export VERIFIER_MODEL=qwen2.5-coder-7b-instruct-q4km
