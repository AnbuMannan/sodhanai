"""Sarvam Token Factory: the /v2 model API (https://docs.sarvam.ai/api/token-factory).

We use two of its APIs:
    Chat completions, POST /v2/chat/completions, with Sarvam 105B    -> text_tasks.py, results/text_tasks.jsonl and text_tasks_main.jsonl
    Decisions,        POST /v2/systemone,        with Sarvam Prism   -> product_tests.py prism, results/prism.jsonl

Every response is saved to disk. Asking for the same thing again costs nothing.
"""
import json

from sarvam_api import _cache_path, _log_usage, _post, _save_json

CHAT_MODEL = "sarvam-105b-conversations"  # answers at once
MAIN_MODEL = "sarvam-105b"                # thinks first, and the thinking counts as reply tokens
MAX_REPLY_TOKENS = {CHAT_MODEL: 200, MAIN_MODEL: 1900}
CHAT_PRICE_PER_MILLION = {"input": 10, "output": 25}  # rupees, before GST (docs, Dec 2026)
PRISM_PRICE_PER_MILLION = 4


def chat_request(prompt, model):
    request = {"model": model, "temperature": 0, "max_tokens": MAX_REPLY_TOKENS[model],
               "messages": [{"role": "user", "content": prompt}]}
    return request, _cache_path("public", "chat", request).with_suffix(".json")


def is_answered(prompt, model=CHAT_MODEL):
    return chat_request(prompt, model)[1].exists()


def chat_cost(input_tokens, output_tokens):
    price = CHAT_PRICE_PER_MILLION
    return (input_tokens * price["input"] + output_tokens * price["output"]) / 1_000_000


def chat(prompt, model=CHAT_MODEL):
    """Chat completions: ask Sarvam 105B. Returns the reply text."""
    request, path = chat_request(prompt, model)
    if not path.exists():
        response = _post("/v2/chat/completions", json=request)
        _save_json(path, response)
        usage = response.get("usage", {})
        cost = chat_cost(usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0))
        _log_usage(model, "chat", usage.get("total_tokens"), "tokens", round(cost, 5))
    return json.loads(path.read_text(encoding="utf-8"))["choices"][0]["message"]["content"]


def ask_yes_no(state, question):
    """Decisions API: ask Sarvam Prism a yes/no question about some data. Returns the chance of yes, 0 to 1."""
    request = {"model": "sarvam-prism", "state": state,
               "questions": {"answer": {"type": "noul", "instructions": question}}}
    path = _cache_path("public", "prism", request).with_suffix(".json")
    if not path.exists():
        response = _post("/v2/systemone", json=request)
        _save_json(path, response)
        tokens = response["usage"]["input_tokens"]
        _log_usage("sarvam-prism", "prism", tokens, "tokens", round(tokens * PRISM_PRICE_PER_MILLION / 1e6, 5))
    return json.loads(path.read_text(encoding="utf-8"))["answers"]["answer"]["noul"]
