"""tool_adapter.py for a model whose chat format has no place for tools, such as DeepSeek-Coder-V2-Lite.

Its chat template knows system, user and assistant messages only. llama-server leaves out the rest without a warning: the model does not see the list of
tools, and the answer of a tool, here the text of the skill, never reaches it (seen with llama-server's /apply-template, notebook 2026-12-31). So this
adapter does two things for the model:

1. If the user names a skill and no tool has answered yet, the adapter itself returns the call that reads the skill. The model is not asked.
2. A tool's answer is passed on as a message of the user, and the call before it is left out. For the 7B it made no difference who brings the skill's text
   (packaging_probe.py, I against A).

OpenClaw still runs the call, with its own rules, and the model still writes the whole answer.

    python openclaw/no_tools_adapter.py --listen 8081 --model http://127.0.0.1:8080
"""
import json
import re
import time
import uuid

import tool_adapter
from tool_adapter import NAMED, as_stream, handler as with_tools, skill_due


def text(m: dict) -> str:
    c = m.get("content")
    return c if isinstance(c, str) else "".join(x.get("text") or "" for x in c or [])


def load_skill(request: dict) -> dict:
    """The reply that reads the skills which the user named, in the form of llama-server's replies."""
    asked = next(text(m) for m in request["messages"] if m["role"] == "user" and NAMED in text(m)).split(NAMED, 1)[1].split("\n\n", 1)[0]
    calls = [{"id": f"call_{uuid.uuid4().hex[:24]}", "type": "function", "function": {"name": "skills_read", "arguments": json.dumps({"name": n})}} for n in re.findall(r"^- (\S+)$", asked, re.M)]
    return {"id": f"chatcmpl-{uuid.uuid4().hex}", "object": "chat.completion", "created": int(time.time()), "model": request.get("model"), "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            "choices": [{"index": 0, "finish_reason": "tool_calls", "message": {"role": "assistant", "content": None, "tool_calls": calls}}]}


def plain(request: dict) -> dict:
    """The same request without anything that the model's chat template would leave out."""
    messages = [{"role": "user", "content": text(m)} if m["role"] == "tool" else {"role": m["role"], "content": text(m)} for m in request["messages"] if not m.get("tool_calls")]
    return {**{k: v for k, v in request.items() if k not in ("tools", "tool_choice", "parallel_tool_calls")}, "messages": messages}


def handler(model_url: str, log=None, start: bool = True):
    class Handler(with_tools(model_url)):
        def do_POST(self):
            request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            stream = request.pop("stream", False)
            request.pop("stream_options", None)
            if made := skill_due(request):
                reply = load_skill(request)
            else:
                status, body = self.forward(json.dumps(plain(request)).encode())
                if status != 200:
                    return self.send(status, body)
                reply = json.loads(body)
            if log:
                m = reply["choices"][0]["message"]
                log.write(json.dumps({"written": [m.get("content")], "made_for_the_model": made, "calls": [m.get("tool_calls")], "roles": [x["role"] for x in request["messages"]]}) + "\n")
                log.flush()
            self.send(200, as_stream(reply), "text/event-stream") if stream else self.send(200, json.dumps(reply).encode())
    return Handler


if __name__ == "__main__":
    tool_adapter.handler = handler  # looked up by main() when it starts the server
    tool_adapter.main()
