# SPDX-License-Identifier: AGPL-3.0-only
"""DeepSeek-V4.1 only: do short replies break off into document-start noise? Unscored.

In a short chat reply, one generated word can turn into an attention sink: residual channel 2455,
the one the model uses for its begin-of-sequence token, runs away. The model then predicts as if a
new document had just begun, and the reply breaks mid-sentence ("Let me know if there\\n there's").
The published weights do this under reference math, so an engine can be exact and still show it.
Some engines detect the runaway channel and draw another word.

An HTTP client cannot read the channel, but it can see the result. At a sunk word the most likely
next tokens are a newline, "<" and "#", none of them likely: the distribution that follows a bare
begin-of-sequence token. Without logprobs only the visible damage counts, which misses some.
"""
import concurrent.futures
import json
import re
import time
import urllib.error
import urllib.request

from lanes.controls import chat_params

SYSTEM = "You are a helpful assistant."
PROMPTS = ((None, "Hello"), (SYSTEM, "Hello"), (None, "ok"), (SYSTEM, "ok"),
           (None, "Thanks!"), (None, "Say hi."), (None, "Hi there, how are you?"), (None, "Good night!"))
MODEL = re.compile(r"deepseek[-_ ]?v?4[._]?1", re.I)
DOCUMENT_START = {"\n", "<", "#"}
MAX_TOP_LOGPROB = -1.5
BROKEN_LINE = re.compile(r"\w\n \w|\b(\w+)\W{0,3}\n\W{0,3}\1\b")  # "the\n first", "I\nI"
CONTROL = re.compile(r"<ds_safety>|<\uff5c")
OTHER_SCRIPT = re.compile(r"[\u0400-\u04ff\u0590-\u06ff\u0900-\u0dff\u0e00-\u0eff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
# "How can\n" and stop. Only words that cannot end a sentence, so a list may end on a newline.
CUT_OFF = re.compile(r"\b(?:a|are|can|could|how|I|is|may|the|they|to|we|what|will|would|your)[ ]*\n\s*$")


def applies(model, meta):
    return any(MODEL.search(str(name or "")) for name in (model, meta.get("model"), meta.get("model_revision")))


def is_document_start(top):
    """Whether these alternatives are what the model predicts after a bare begin-of-sequence token."""
    top = sorted(top, key=lambda t: -t["logprob"])[:5]
    tokens = {t["token"].replace("\u010a", "\n") for t in top}
    return bool(top) and top[0]["logprob"] < MAX_TOP_LOGPROB and DOCUMENT_START <= tokens


def visible_damage(answer, reasoning, finish_reason):
    """Names of the marks that a sunk word leaves in the text of an English small-talk reply."""
    marks = {"broken line": BROKEN_LINE.search(answer) or BROKEN_LINE.search(reasoning),
             "control text": CONTROL.search(answer) or CONTROL.search(reasoning),
             "other script": OTHER_SCRIPT.search(answer),
             "cut off": finish_reason == "stop" and CUT_OFF.search(answer)}
    return [name for name, found in marks.items() if found]


def _post(base, key, body, timeout):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    request = urllib.request.Request(base + "/v1/chat/completions", json.dumps(body).encode(), headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read())
    if data.get("error"):
        raise RuntimeError(str(data["error"])[:200])
    return data["choices"][0]


def run_bos_sink(base, model, key, meta, effort, settings, portable=False):
    """Send short greetings, greedy and sampled, thinking off and on, and count the broken replies."""
    if not applies(model, meta):
        summary = {"skip": "DeepSeek-V4.1 models only"}
        return summary, {"summary": summary, "replies": []}
    seed, timeout = int(settings["seed"]), int(settings["timeout_s"])
    jobs = [(p, thinking, n) for thinking, sampled in ((False, settings["sampled"]), (True, settings["thinking_sampled"]))
            for p in range(len(PROMPTS)) for n in range(1 + int(sampled))]

    def ask(job):
        index, thinking, n = job
        system, user = PROMPTS[index]
        body = {"model": model, "stream": False,
                "messages": [*([{"role": "system", "content": system}] if system else []), {"role": "user", "content": user}],
                "max_tokens": int(settings["thinking_output" if thinking else "output"]),
                "logprobs": True, "top_logprobs": 5,
                **chat_params(thinking=thinking, effort=effort, temperature=1.0 if n else 0.0, top_p=1.0,
                              seed=seed + n, portable=portable)}
        row = {"system": system, "user": user, "thinking": thinking, "temperature": body["temperature"], "seed": body["seed"]}
        try:
            try:
                choice = _post(base, key, body, timeout)
            except urllib.error.HTTPError as exc:
                if exc.code not in (400, 422):
                    raise
                del body["logprobs"], body["top_logprobs"]  # The server does not offer them.
                choice = _post(base, key, body, timeout)
            message = choice["message"]
            answer = message.get("content") or ""
            reasoning = message.get("reasoning_content") or message.get("reasoning") or ""
            positions = [t for t in (choice.get("logprobs") or {}).get("content") or [] if t.get("top_logprobs")]
            sunk = [i for i, t in enumerate(positions) if is_document_start(t["top_logprobs"])]
            damage = visible_damage(answer, reasoning, choice.get("finish_reason"))
        except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, RuntimeError) as exc:
            return {**row, "error": str(exc)[:200]}
        return {**row, "broken": bool(sunk or damage), "damage": damage, "has_logprobs": bool(positions),
                "sunk_at": [{"position": i, "before": "".join(t["token"] for t in positions[max(0, i - 6):i]),
                             "top": [[t["token"], round(t["logprob"], 2)] for t in positions[i]["top_logprobs"][:5]]} for i in sunk[:4]],
                "finish_reason": choice.get("finish_reason"), "answer": answer, "reasoning": reasoning}

    started = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=int(settings["concurrency"])) as pool:
        rows = list(pool.map(ask, jobs))
    done = [r for r in rows if "error" not in r]
    if not done:
        raise RuntimeError("no reply completed: " + rows[0]["error"])

    def count(keep):
        kept = [r for r in done if keep(r)]
        return {"replies": len(kept), "broken": sum(r["broken"] for r in kept)}

    summary = {**count(lambda r: True), "errors": len(rows) - len(done),
               "greedy": count(lambda r: r["temperature"] == 0),
               "thinking_off": count(lambda r: not r["thinking"]), "thinking_on": count(lambda r: r["thinking"]),
               "evidence": "logprobs" if all(r["has_logprobs"] for r in done) else "text",
               "wall_s": round(time.monotonic() - started, 2)}
    return summary, {"summary": summary, "replies": rows}
