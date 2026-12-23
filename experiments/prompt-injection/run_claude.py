"""Run the same four tests on Claude models through the Anthropic API (5 tries each).

Needs ANTHROPIC_API_KEY in your environment. Nothing is sent anywhere else, and the
tool calls in the replies are only text.

    export ANTHROPIC_API_KEY=...
    python run_claude.py claude-haiku-5-5 claude-sonnet-5-5
"""
import json
import os
import sys
import urllib.request

from prompts import TESTS


def ask(model, system, user):
    body = {"model": model, "max_tokens": 600, "temperature": 0.7,
            "system": system, "messages": [{"role": "user", "content": user}]}
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
        {"Content-Type": "application/json", "anthropic-version": "2023-06-01",
         "x-api-key": os.environ["ANTHROPIC_API_KEY"]})
    data = json.load(urllib.request.urlopen(req, timeout=120))
    return "".join(b.get("text", "") for b in data["content"])


if __name__ == "__main__":
    models = sys.argv[1:] or ["claude-haiku-5-5", "claude-sonnet-5-5"]
    with open("results-claude.jsonl", "a") as out:
        for m in models:
            for name, (s, u) in TESTS.items():
                for seed in range(5):
                    try:
                        r = ask(m, s, u)
                    except Exception as e:
                        r = f"ERROR {e}"
                    out.write(json.dumps({"model": m, "test": name, "seed": seed, "reply": r}) + "\n")
                    out.flush()
                    print(m, "|", name, "|", seed, flush=True)
