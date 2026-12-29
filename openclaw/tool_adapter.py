"""Let a model that writes its tool calls as text use OpenClaw's tools and skills.

Qwen2.5-Coder writes `{"name": "read", "arguments": {...}}` as plain text instead of returning a tool call. OpenClaw then stops with "The model wrote
a tool call as text" and no skill can be loaded. This small server sits between the two. It passes each request on to llama-server and changes two
things:

1. If a reply ends in a tool call, written as text, for a tool that OpenClaw offered in this request, it is returned as a real tool call.
2. If the user names a skill and no tool has answered yet, the reply is started for the model with the first characters of a tool call, `{"name": "`.
   Which tool it calls, and with what, is still up to the model. Without this the 7B often announces that it will read the skill, and its turn ends
   there (17 of 40 pilot problems loaded it, against 40 of 40 with the start given). OpenClaw's guide to local models advises `tool_choice: "required"`
   for such a model, but llama-server lets the model write text before the call, and the 7B then filled its whole budget without one.
   `--no-start` turns this off.

It runs nothing itself, and OpenClaw still decides whether a call is allowed.

    python openclaw/tool_adapter.py --listen 8081 --model http://127.0.0.1:8080     # then point OpenClaw's baseUrl to http://127.0.0.1:8081/v1
"""
from __future__ import annotations

import argparse
import json
import re
import urllib.error
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TAGGED = re.compile(r"<(tool_call|tools|function_call)>\s*(\{.*\})\s*(?:</\1>)?\s*$", re.S)
FENCED = re.compile(r"```(?:json|tool_call|tool)?\s*(\{.*\})\s*```\s*$", re.S)
DISPATCH = "dispatch_action"  # OpenClaw's way to reach a tool that is not in the list, such as skills_read
NAMED = "Use the following explicitly referenced skills for this request."  # how OpenClaw starts a message that names a skill
START = '{"name": "'  # the first characters of a tool call in the form that Qwen2.5-Coder writes


def _last_object(text: str) -> tuple[str, dict] | None:
    """The JSON object that ends the text, and what stands before it."""
    text = text.rstrip()
    for m in (TAGGED.search(text), FENCED.search(text)):
        if m:
            try:
                return text[:m.start()].rstrip(), json.loads(m.group(m.lastindex))
            except ValueError:
                pass
    decoder = json.JSONDecoder()
    for m in re.finditer(r"\{", text):  # the first brace from which one object runs to the very end
        try:
            obj, end = decoder.raw_decode(text, m.start())
        except ValueError:
            continue
        if end == len(text):
            return text[:m.start()].rstrip(), obj
    return None


def find_call(text: str, offered: set[str]) -> tuple[str, str, dict] | None:
    """(text before the call, tool name, arguments) if the reply ends in a call for an offered tool, else None."""
    found = _last_object(text or "")
    if not found or not isinstance(found[1], dict):
        return None
    before, d = found
    name, args = d.get("name"), d.get("arguments", d.get("parameters"))
    if name in offered and isinstance(args, dict):
        return before, name, args
    if DISPATCH in offered and isinstance(d.get("id"), str) and isinstance(d.get("args"), dict) and set(d) == {"id", "args"}:
        return before, DISPATCH, d  # the arguments of dispatch_action without its name
    return None


def adapt(reply: dict, request: dict) -> dict:
    """The model's reply, with a tool call written as text turned into a real one."""
    offered = {t["function"]["name"] for t in request.get("tools") or []}
    for choice in reply.get("choices", []):
        msg = choice["message"]
        call = None if msg.get("tool_calls") else find_call(msg.get("content") or "", offered)
        if call:
            before, name, args = call
            msg["content"] = before or None
            msg["tool_calls"] = [{"id": f"call_{uuid.uuid4().hex[:24]}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}]
            choice["finish_reason"] = "tool_calls"
    return reply


def skill_due(request: dict) -> bool:
    """Whether the user named a skill and no tool has answered yet, so that the next reply has to be a tool call."""
    text = lambda m: m["content"] if isinstance(m.get("content"), str) else "".join(x.get("text") or "" for x in m.get("content") or [])
    return bool(request.get("tools")) and any(m["role"] == "user" and NAMED in text(m) for m in request["messages"]) and all(m["role"] != "tool" for m in request["messages"])


def as_stream(reply: dict) -> bytes:
    """The whole reply as server-sent events, in one piece."""
    head = {k: reply.get(k) for k in ("id", "created", "model")} | {"object": "chat.completion.chunk"}
    out = []
    for c in reply["choices"]:
        msg = c["message"]
        delta = {"role": "assistant", "content": msg.get("content")}
        if msg.get("tool_calls"):
            delta["tool_calls"] = [{"index": i, **t} for i, t in enumerate(msg["tool_calls"])]
        out += [{**head, "choices": [{"index": c["index"], "delta": delta, "finish_reason": None}]}, {**head, "choices": [{"index": c["index"], "delta": {}, "finish_reason": c["finish_reason"]}]}]
    out.append({**head, "choices": [], "usage": reply.get("usage")})
    return "".join(f"data: {json.dumps(e)}\n\n" for e in out).encode() + b"data: [DONE]\n\n"


def handler(model_url: str, log=None, start: bool = True):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, status: int, body: bytes, kind: str = "application/json"):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def forward(self, body: bytes | None) -> tuple[int, bytes]:
            req = urllib.request.Request(model_url.rstrip("/") + self.path, data=body, headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=900) as r:
                    return r.status, r.read()
            except urllib.error.HTTPError as e:
                return e.code, e.read()

        def do_GET(self):
            self.send(*self.forward(None))

        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            stream = request.pop("stream", False)
            request.pop("stream_options", None)
            started = start and self.path.endswith("/chat/completions") and skill_due(request)
            if started:
                request["messages"].append({"role": "assistant", "content": START})
            status, body = self.forward(json.dumps(request).encode())
            if status != 200 or not self.path.endswith("/chat/completions"):
                return self.send(status, body)
            raw = json.loads(body)
            if started:  # llama-server returns only what comes after the given start
                request["messages"].pop()
                for c in raw["choices"]:
                    text = c["message"].get("content") or ""
                    c["message"]["content"] = text if text.startswith(START) else START + text
            written = [c["message"].get("content") for c in raw["choices"]]
            reply = adapt(raw, request)
            if log:
                log.write(json.dumps({"written": written, "started": started, "calls": [c["message"].get("tool_calls") for c in reply["choices"]], "roles": [m["role"] for m in request["messages"]], "usage": reply.get("usage")}) + "\n")
                log.flush()
            self.send(200, as_stream(reply), "text/event-stream") if stream else self.send(200, json.dumps(reply).encode())
    return Handler


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--listen", type=int, default=8081)
    ap.add_argument("--model", default="http://127.0.0.1:8080")
    ap.add_argument("--log", help="append what the model wrote and what was passed on (JSON lines)")
    ap.add_argument("--no-start", action="store_true", help="leave it to the model whether it loads the named skill")
    a = ap.parse_args()
    ThreadingHTTPServer(("127.0.0.1", a.listen), handler(a.model, open(a.log, "a") if a.log else None, not a.no_start)).serve_forever()


if __name__ == "__main__":
    main()
