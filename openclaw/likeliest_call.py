"""The second version of tool_adapter.py: the reply that loads the skill is not sampled. The model gives its likeliest words (temperature 0).

The first version samples the tool call at the run's temperature of 0.7. The 7B then picks `skills_read` with a probability of about 97%, but a seed gives
every request the same random numbers, and with one of three seeds nearly every turn asked for a file that does not exist (notebook, 2026-12-30). The start
of the reply is the same as before, and the model still chooses the tool and its arguments. Every later reply is sampled as before.
tool_adapter.py itself is unchanged, because the registered test (O3, O4) depends on it.

    python openclaw/likeliest_call.py --listen 8081 --model http://127.0.0.1:8080
"""
import tool_adapter

due = tool_adapter.skill_due


def skill_due(request: dict) -> bool:
    """Whether the next reply has to load the skill, as in the first version. If so, it is asked for without sampling."""
    first = due(request)
    if first:
        request["temperature"] = 0
    return first


tool_adapter.skill_due = skill_due  # looked up by the adapter for every request

if __name__ == "__main__":
    tool_adapter.main()
