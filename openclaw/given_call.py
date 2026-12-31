"""tool_adapter.py with one change: when a message names a skill, the call that loads it is made for the model (2026-12-31).

The packaged strategies use it (run_strategies.py --as skill). In their first test the 7B took the name of the skill `read-verdict` for a tool and never loaded
it, in 16 of 16 turns. The message names the skill, so there is nothing for the model to decide. The registered runs of the reference skill keep
likeliest_call.py, where the model writes the call itself. DeepSeek's no_tools_adapter.py makes the call in the same way.

    PYTHONPATH=src .venv/bin/python openclaw/given_call.py --log results/RUN/adapter.jsonl
"""
import io
import json

import no_tools_adapter
import tool_adapter
from tool_adapter import as_stream, skill_due

with_tools = no_tools_adapter.with_tools


def handler(model_url: str, log=None, start: bool = True):
    class Handler(with_tools(model_url, log, start)):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            request = json.loads(body)
            if not skill_due(request):
                self.rfile, connection = io.BytesIO(body), self.rfile
                super().do_POST()  # as every other request
                self.rfile = connection
                return
            reply = no_tools_adapter.load_skill(request)
            if log:
                log.write(json.dumps({"written": [None], "made_for_the_model": True, "calls": [reply["choices"][0]["message"]["tool_calls"]], "roles": [m["role"] for m in request["messages"]]}) + "\n")
                log.flush()
            self.send(200, as_stream(reply), "text/event-stream") if request.get("stream") else self.send(200, json.dumps(reply).encode())
    return Handler


if __name__ == "__main__":
    tool_adapter.handler = handler  # looked up by main() when it starts the server
    tool_adapter.main()
