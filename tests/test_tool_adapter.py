"""The adapter turns a tool call written as text into a real one, and leaves everything else alone."""
import importlib.util
import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("tool_adapter", Path(__file__).parents[1] / "openclaw" / "tool_adapter.py")
ad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ad)

OFFERED = {"read", "dispatch_action"}
READ = {"name": "read", "arguments": {"path": "skills/diffref-oracle/SKILL.md"}}
SKILL = {"id": "skills_read", "args": {"name": "diffref-oracle"}}


@pytest.mark.parametrize("text", [json.dumps(READ), f"```json\n{json.dumps(READ, indent=2)}\n```", f"<tool_call>\n{json.dumps(READ)}\n</tool_call>", f"Loading the skill.\n{json.dumps(READ)}",
                                  f"Loading {{it}}.\n\n```\n{json.dumps(READ)}\n```\n", json.dumps({"name": "read", "parameters": READ["arguments"]}), f"<tools>{json.dumps(READ)}"])
def test_a_call_written_as_text_is_found(text):
    before, name, args = ad.find_call(text, OFFERED)
    assert (name, args) == ("read", READ["arguments"]) and "name" not in before


def test_the_dispatch_form_with_and_without_its_name():
    assert ad.find_call(json.dumps({"name": "dispatch_action", "arguments": SKILL}), OFFERED)[1:] == ("dispatch_action", SKILL)
    assert ad.find_call(json.dumps(SKILL), OFFERED)[1:] == ("dispatch_action", SKILL)
    assert ad.find_call(json.dumps(SKILL), {"read"}) is None


@pytest.mark.parametrize("text", ["", None, "VERDICT: CORRECT", "```python\ndef reference(x):\n    return {'name': 'read'}\n```", json.dumps({"name": "exec", "arguments": {"cmd": "ls"}}), json.dumps({"name": "read"}),
                                  f"{json.dumps(READ)}\nand then some more text", "[1, 2, 3]", '{"name": "read", "arguments": {"path": '])
def test_everything_else_is_left_alone(text):
    assert ad.find_call(text, OFFERED) is None


def test_a_real_tool_call_is_not_touched():
    real = {"choices": [{"index": 0, "message": {"content": json.dumps(READ), "tool_calls": [{"id": "x"}]}, "finish_reason": "tool_calls"}]}
    assert ad.adapt(json.loads(json.dumps(real)), {"tools": [{"function": {"name": "read"}}]}) == real


def test_through_the_server_as_a_stream():
    seen = []

    class Model(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            body = json.dumps({"id": "1", "created": 1, "model": "m", "choices": [{"index": 0, "message": {"role": "assistant", "content": json.dumps(READ)}, "finish_reason": "stop"}], "usage": {"total_tokens": 3}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    model = ThreadingHTTPServer(("127.0.0.1", 0), Model)
    front = ThreadingHTTPServer(("127.0.0.1", 0), ad.handler(f"http://127.0.0.1:{model.server_port}"))
    for s in (model, front):
        threading.Thread(target=s.serve_forever, daemon=True).start()
    ask = {"model": "m", "stream": True, "stream_options": {"include_usage": True}, "seed": 5, "messages": [], "tools": [{"type": "function", "function": {"name": "read"}}]}
    req = urllib.request.Request(f"http://127.0.0.1:{front.server_port}/v1/chat/completions", json.dumps(ask).encode(), {"Content-Type": "application/json"})
    events = [json.loads(x[6:]) for x in urllib.request.urlopen(req).read().decode().split("\n\n") if x.startswith("data: {")]
    call = events[0]["choices"][0]["delta"]["tool_calls"][0]
    assert call["function"]["name"] == "read" and json.loads(call["function"]["arguments"]) == READ["arguments"]
    assert events[1]["choices"][0]["finish_reason"] == "tool_calls" and events[-1]["usage"] == {"total_tokens": 3}
    assert "stream" not in seen[0] and seen[0]["seed"] == 5
    for s in (model, front):
        s.shutdown()
