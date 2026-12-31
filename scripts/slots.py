"""How many requests at once pay on this machine? Every reply has the same length, the widths take turns, and the best one is printed last.

    python scripts/slots.py ALIAS TOKENS WIDTH WIDTH ...     (the server must have as many SLOTS as the largest width)

A larger width is taken only if it is at least 10% faster than the smaller one. The replies are thrown away.
"""
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

URL = "http://127.0.0.1:8080/v1/chat/completions"
TASKS = ["merges two sorted lists", "checks whether a string is a palindrome", "finds the longest common prefix of some words", "counts the vowels in a text",
         "sorts numbers by the sum of their digits", "finds all prime factors of a number", "rotates a matrix by 90 degrees", "turns a Roman numeral into a number"]


def ask(alias: str, i: int, tokens: int) -> int:
    text = f"Write a Python function that {TASKS[i % len(TASKS)]}. Then write a second version that works differently, and explain both."
    body = {"model": alias, "messages": [{"role": "user", "content": text}], "temperature": 0.7, "seed": i, "max_tokens": tokens, "ignore_eos": True, "cache_prompt": False}
    q = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(q, timeout=600) as r:
        return json.load(r)["usage"]["completion_tokens"]


def best(rates: dict[int, float]) -> int:
    pick, *others = sorted(rates)
    for w in others:
        if rates[w] >= 1.1 * rates[pick]:
            pick = w
    return pick


def main() -> None:
    alias, tokens, widths = sys.argv[1], int(sys.argv[2]), [int(w) for w in sys.argv[3:]]
    ask(alias, 0, 8)
    total = {w: [0, 0.0] for w in widths}
    for _ in range(2):
        for w in widths:
            t = time.perf_counter()
            with ThreadPoolExecutor(w) as pool:
                n = sum(pool.map(lambda i: ask(alias, i, tokens), range(w)))
            total[w][0] += n
            total[w][1] += time.perf_counter() - t
    rates = {w: n / s for w, (n, s) in total.items()}
    print("; ".join(f"{w} at once: {r:.1f} tokens/s" for w, r in rates.items()), file=sys.stderr)
    print(best(rates))


if __name__ == "__main__":
    main()
