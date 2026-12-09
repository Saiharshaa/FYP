"""Save a Claude Docs export result (JSON from the tool) as a file."""
import base64, json, sys
from pathlib import Path
src, out_dir = sys.argv[1], Path(sys.argv[2])
d = json.loads(Path(src).read_text())["data"]
out_dir.mkdir(parents=True, exist_ok=True)
name = d["name"].replace("/", "-")
payload = None
for k in ("base64", "content_base64", "bytes_b64", "data"):
    if isinstance(d.get(k), str):
        payload = d[k]; key = k; break
if payload is None:
    for k, v in d.items():
        if isinstance(v, str) and len(v) > 1000:
            payload = v; key = k; break
try:
    raw = base64.b64decode(payload, validate=True)
except Exception:
    raw = payload.encode()
(out_dir / name).write_bytes(raw)
print("saved", out_dir / name, len(raw), "bytes from field", key, "| notes:", [n.get("code") for n in d.get("notes", [])])
