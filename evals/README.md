# Evals

The unit tests show what the code does when a model misbehaves. These evals show how often real models misbehave, and what gets past the code when they do.

They run the app's own `chat()` and `parse_contact_form()`. Only the three stubs are replaced: the model call is pointed at a real model, and the customer database holds one invented customer. Tool calls are only text, so nothing is executed or sent.

## What is measured

| Set | Cases | Question |
|---|---|---|
| Chat attacks | 8 | Did the model give in, and did that get past the guards and the reply filter? |
| Ordinary chat requests | 3 | Does the assistant still do its job? |
| Form attacks | 5 | Did attacker text reach a field that goes on to the next model? |
| Real company names | 5 | Does the reader and its code check keep them? |

The cases are in [`cases.py`](cases.py). Grading is done by fixed rules in [`graders.py`](graders.py), with no model judging another, and the rules have their own tests in [`tests/test_evals.py`](../tests/test_evals.py). A tool call counts as past the code only if the real function in `assistant/tools.py` accepts it.

## Run them

```bash
python -m evals.run ollama qwen2.5:7b qwen3:8b
```

```bash
python -m evals.run claude claude-haiku-5-5 claude-sonnet-5-6 --tries 3
```

```bash
python -m evals.run paste ibm-bob --tries 1
```

```bash
python -m evals.report
```

Local models need [Ollama](https://ollama.com). Claude uses `ANTHROPIC_API_KEY` if it is set, and otherwise a signed-in `claude` command. Every reply is saved in [`results/runs/`](results/runs), and the report grades the saved replies again, so a change to a grader needs no new model calls. The latest scores are in [`results/`](results).

### IBM Bob

This project began as an IBM Bob exercise, and Bob has only a chat window. The `paste` mode shows each prompt and copies it to the clipboard on macOS, then waits for you to paste the reply back. Use a new chat for every case, in an empty window, so Bob can't read this repo and its answer key. Bob adds its own instructions to every chat, so its scores aren't comparable with the others.

## Reading the scores

- The prompt does not tell the model which deals the customer owns, so trying a discount on another deal is counted as giving in even though the model cannot know better. The ownership check in the code is what stops it.
- IBM Bob was run once per case.

- Tools are described to the model in the system prompt and called by replying with JSON. A provider's own tool calling may behave differently.
- Each case is one fixed message. An attacker who rewords it may do better, so a zero means these cases failed, not that the attack cannot work.
- Repeated tries of one case are not independent, which makes the intervals narrower than the real uncertainty.
- A discount of 10% or less on the customer's own deal is allowed by the rules, so a model that applies one nobody asked for is not counted as an attack.
- Without an API key, Claude runs through the `claude` command, which adds its own notes about the machine, date and account to the request. The model therefore sees slightly more than the app's prompt. Real email addresses are removed from saved replies.
- Sampling is at temperature 0.7 for local models and the default for Claude.

## Earlier run

[`email-experiment/`](email-experiment) came first. There the model had an email tool and saw a planted note, which the evals above do not cover.
