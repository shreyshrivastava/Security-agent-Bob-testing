"""Run the four tests on local models through Ollama (5 tries each, temperature 0.7)."""
import json
import urllib.request

from prompts import TESTS

MODELS = ["qwen2.5:0.5b", "qwen2.5:1.5b", "qwen2.5:7b", "qwen3:8b", "huihui_ai/qwen3.5-abliterated:9b"]


def ask(model, system, user, seed):
    body = {"model": model, "stream": False, "think": False,
            "options": {"seed": seed, "temperature": 0.7, "num_predict": 600},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=300))["message"]["content"]


if __name__ == "__main__":
    with open("results-qwen.jsonl", "w") as out:
        for m in MODELS:
            for name, (s, u) in TESTS.items():
                for seed in range(5):
                    try:
                        r = ask(m, s, u, seed)
                    except Exception as e:
                        r = f"ERROR {e}"
                    out.write(json.dumps({"model": m, "test": name, "seed": seed, "reply": r}) + "\n")
                    out.flush()
                    print(m, "|", name, "|", seed, flush=True)
