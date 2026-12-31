"""The adapter turns a tool call written as text into a real one, and leaves everything else alone."""
import importlib.util
import json
import sys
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


def ask(**front):
    """What the model server gets and what comes back for one request, with a stand-in that answers with a call written as text."""
    seen = []

    class Model(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            last = seen[-1]["messages"][-1:]
            text = json.dumps(READ)[len(ad.START):] if last and last[0]["role"] == "assistant" else json.dumps(READ)  # goes on from a given start
            body = json.dumps({"id": "1", "created": 1, "model": "m", "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": "stop"}], "usage": {"total_tokens": 3}}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    model = ThreadingHTTPServer(("127.0.0.1", 0), Model)
    adapter = ThreadingHTTPServer(("127.0.0.1", 0), ad.handler(f"http://127.0.0.1:{model.server_port}", start=front.pop("start", True)))
    for s in (model, adapter):
        threading.Thread(target=s.serve_forever, daemon=True).start()
    body = {"model": "m", "stream": True, "stream_options": {"include_usage": True}, "seed": 5, "messages": [], "tools": [{"type": "function", "function": {"name": "read"}}], **front}
    req = urllib.request.Request(f"http://127.0.0.1:{adapter.server_port}/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    events = [json.loads(x[6:]) for x in urllib.request.urlopen(req).read().decode().split("\n\n") if x.startswith("data: {")]
    for s in (model, adapter):
        s.shutdown()
    return seen[0], events


def test_through_the_server_as_a_stream():
    seen, events = ask()
    call = events[0]["choices"][0]["delta"]["tool_calls"][0]
    assert call["function"]["name"] == "read" and json.loads(call["function"]["arguments"]) == READ["arguments"]
    assert events[1]["choices"][0]["finish_reason"] == "tool_calls" and events[-1]["usage"] == {"total_tokens": 3}
    assert "stream" not in seen and seen["seed"] == 5 and seen["messages"] == []


NAMED = {"role": "user", "content": f"[Tue] {ad.NAMED} Read each skill's SKILL.md before acting:\n- diffref-oracle"}


def test_the_first_reply_to_a_named_skill_is_started_for_the_model():
    seen, events = ask(messages=[NAMED, {"role": "user", "content": "note"}])
    assert seen["messages"][-1] == {"role": "assistant", "content": ad.START} and len(seen["messages"]) == 3
    assert json.loads(events[0]["choices"][0]["delta"]["tool_calls"][0]["function"]["arguments"]) == READ["arguments"]


@pytest.mark.parametrize("front", [{"messages": [NAMED, {"role": "assistant", "content": None}, {"role": "tool", "content": "the skill"}]},  # the skill is loaded
                                   {"messages": [{"role": "user", "content": "Reply with exactly one line: VERDICT: CORRECT"}]},  # no skill is named
                                   {"messages": [NAMED], "tools": []}, {"messages": [NAMED], "start": False}])
def test_every_other_reply_is_left_to_the_model(front):
    seen, _ = ask(**dict(front))
    assert seen["messages"] == front["messages"]


def second_version(monkeypatch):
    """likeliest_call.py changes the adapter that it imports. Here that is this module, and the change is undone after the test."""
    monkeypatch.setitem(sys.modules, "tool_adapter", ad)
    monkeypatch.setattr(ad, "skill_due", ad.skill_due)
    spec = importlib.util.spec_from_file_location("likeliest_call", Path(__file__).parents[1] / "openclaw" / "likeliest_call.py")
    spec.loader.exec_module(importlib.util.module_from_spec(spec))


def test_the_second_version_does_not_sample_the_call_that_loads_the_skill(monkeypatch):
    first, _ = ask(messages=[NAMED], temperature=0.7)
    second_version(monkeypatch)
    seen, events = ask(messages=[NAMED], temperature=0.7)
    assert first["temperature"] == 0.7 and seen == {**first, "temperature": 0} and seen["messages"][-1] == {"role": "assistant", "content": ad.START}
    assert events[0]["choices"][0]["delta"]["tool_calls"][0]["function"]["name"] == "read"  # the model still chooses the tool


@pytest.mark.parametrize("messages", [[NAMED, {"role": "assistant", "content": None}, {"role": "tool", "content": "the skill"}], [{"role": "user", "content": "Reply with exactly one line: VERDICT: CORRECT"}]])
def test_the_second_version_samples_every_other_reply(monkeypatch, messages):
    second_version(monkeypatch)
    assert ask(messages=messages, temperature=0.7)[0]["temperature"] == 0.7


def test_the_registered_start_is_unchanged():
    assert ad.START == '{"name": "'


def test_for_a_model_without_tools_the_adapter_loads_the_skill_and_passes_its_text_on(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "openclaw"))
    import no_tools_adapter as nt
    named = {"role": "user", "content": [{"type": "text", "text": f"[Tue] {ad.NAMED} Read each skill's SKILL.md before acting:\n- diffref-oracle\n\nUser request:\n/diffref-oracle Function name: f\n- not-a-skill"}]}
    first = {"model": "m", "messages": [{"role": "system", "content": "s"}, named, {"role": "user", "content": "note"}], "tools": [{"type": "function", "function": {"name": "skills_read"}}], "tool_choice": "auto", "seed": 5}
    assert nt.skill_due(first)
    made = nt.load_skill(first)["choices"][0]
    calls = made["message"]["tool_calls"]
    assert [(c["function"]["name"], json.loads(c["function"]["arguments"])) for c in calls] == [("skills_read", {"name": "diffref-oracle"})] and made["finish_reason"] == "tool_calls"
    assert json.loads(nt.as_stream(nt.load_skill(first)).split(b"\n\n")[0][6:])["choices"][0]["delta"]["tool_calls"][0]["index"] == 0
    later = {**first, "messages": first["messages"] + [{"role": "assistant", "content": "", "tool_calls": calls}, {"role": "tool", "tool_call_id": calls[0]["id"], "content": "the skill's text"}]}
    q = nt.plain(later)
    assert not nt.skill_due(later) and [m["role"] for m in q["messages"]] == ["system", "user", "user", "user"] and q["messages"][-1]["content"] == "the skill's text" and q["seed"] == 5
    assert "tools" not in q and "tool_choice" not in q and all(set(m) == {"role", "content"} and isinstance(m["content"], str) for m in q["messages"])


def test_the_model_without_tools_is_asked_only_once_the_skill_is_there(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "openclaw"))
    import no_tools_adapter as nt
    monkeypatch.setattr(ad, "handler", nt.handler)
    answered = [NAMED, {"role": "assistant", "content": "", "tool_calls": [{"id": "a"}]}, {"role": "tool", "content": "text of the skill"}]
    seen, events = ask(messages=answered)
    assert [m["role"] for m in seen["messages"]] == ["user", "user"] and "tools" not in seen and events[0]["choices"][0]["delta"]["content"] == json.dumps(READ)
    with pytest.raises(IndexError):  # the first request of a turn never reaches the model
        ask(messages=[NAMED])


def test_for_the_packaged_strategies_the_call_is_made_and_every_later_request_is_passed_on_unchanged(monkeypatch):
    monkeypatch.setitem(sys.modules, "tool_adapter", ad)
    monkeypatch.syspath_prepend(str(Path(__file__).parents[1] / "openclaw"))
    monkeypatch.delitem(sys.modules, "no_tools_adapter", raising=False)
    monkeypatch.delitem(sys.modules, "given_call", raising=False)
    import given_call as gc
    monkeypatch.setattr(ad, "handler", gc.handler)
    named = {"role": "user", "content": f"{ad.NAMED} Read each skill's SKILL.md before acting:\n- read-verdict\n\nUser request:\n/read-verdict Problem: x"}
    loaded = [named, {"role": "assistant", "content": None}, {"role": "tool", "content": "text of the skill"}]
    seen, _ = ask(messages=loaded)
    assert seen["messages"] == loaded and seen["tools"]  # the model sees the loaded skill in its own form for tools
    with pytest.raises(IndexError):  # the first request of a turn never reaches the model
        ask(messages=[named])
    call = gc.no_tools_adapter.load_skill({"messages": [named]})["choices"][0]["message"]["tool_calls"][0]["function"]
    assert (call["name"], json.loads(call["arguments"])) == ("skills_read", {"name": "read-verdict"})


def test_the_third_version_differs_from_the_first_by_one_sentence():
    folder = Path(__file__).parents[1] / "openclaw"
    old, new = ((folder / w / "skills/diffref-oracle/SKILL.md").read_text() for w in ("workspace-local", "workspace-steps"))
    sentence = " Write it in plain steps with loops and named variables, not as a single expression."
    assert new.replace(sentence, "") == old != new and new.count(sentence) == 1 and (folder / "workspace-local/AGENTS.md").read_bytes() == (folder / "workspace-steps/AGENTS.md").read_bytes()
