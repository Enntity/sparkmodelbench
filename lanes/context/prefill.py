# SPDX-License-Identifier: AGPL-3.0-only
"""Cold and immediate-replay prefill, sent as ordinary chat text and timed here.

RigMark's own prefill test needs the engine's /tokenize route, token-ID completions and the
non-standard cache_salt field. An engine missing any one of them failed the lane, however fast it
reads. This lane sends RigMark's text through /v1/chat/completions, the route every other lane uses:

- Time to first token is our clock, from sending the request to the first text that comes back.
- The prompt is sized from two short requests: how many tokens the text grows by, and how many the
  chat template adds. The same tokenizer therefore always gets the same amount of text.
- Every cold prompt opens with a new random line, so no engine can have read it before.
"""
import secrets
from statistics import median
import urllib.error

from lanes import PLAN
from lanes.stream import stream_chat

OUTPUT_TOKENS = 8
SHORT, LONG = 8, 72  # units of text in the two sizing requests
SEED = 20261224


def _prompt(unit, units, opening):
    return f"{opening}\n{unit * units}\n\nReply with the single word READY."


def new_prompt(unit, units):
    """A prompt no engine has read before: its first line is random."""
    return _prompt(unit, units, secrets.token_hex(16))


def read_prompt(base, model, key, prompt, effort, portable, timeout, on_first=None):
    """Send one prompt and return its row, or say what the engine answered."""
    try:
        got = stream_chat(base, model, key, prompt, OUTPUT_TOKENS, SEED, effort, portable, timeout, on_first)
    except urllib.error.HTTPError as exc:
        said = " ".join(exc.read(2000).decode("utf-8", "replace").split())[:200]
        raise RuntimeError(f"/v1/chat/completions: {exc}" + (f": {said}" if said else "")) from exc
    usage = got["usage"]
    tokens = usage.get("prompt_tokens")
    if type(tokens) is not int or tokens <= 0:
        raise RuntimeError("the engine did not report prompt_tokens in its streamed usage")
    if got["ttft_s"] is None:
        raise RuntimeError(f"no text came back for a prompt of {tokens} tokens")
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens")
    if cached is None:
        cached = usage.get("cached_tokens")
    return {"ttft_s": got["ttft_s"], "wall_s": got["wall_s"], "prompt_tokens": tokens, "cached_tokens": cached,
            "tokens_s": round(tokens / max(got["ttft_s"], 1e-4), 3), "prompt_characters": len(prompt)}


def size_text(base, model, key, unit, effort="low", portable=False, timeout=3600):
    """Return (tokens in one unit of text, tokens in everything around it)."""
    opening = secrets.token_hex(16)  # the same in both: random text varies by a few tokens, which would skew the size
    short, long = (read_prompt(base, model, key, _prompt(unit, n, opening), effort, portable, timeout)["prompt_tokens"]
                   for n in (SHORT, LONG))
    per_unit = (long - short) / (LONG - SHORT)
    if per_unit < 1:
        raise RuntimeError(f"the engine counted {short} tokens for a short prompt and {long} for one nine times as long")
    return per_unit, max(0, round(short - per_unit * SHORT))


def fit(depth, sizing):
    """Return (units of text for a prompt of just under `depth` tokens, tokens an engine may rightly reuse)."""
    per_unit, around = sizing
    # Aim half a percent short, so that no prompt runs over a context limit of exactly this depth.
    units = int((depth - depth // 200 - around) / per_unit)
    if units < 1:
        raise RuntimeError(f"{depth} tokens is too short for this chat template")
    # The chat template comes before the random line, so an engine may rightly reuse those few tokens.
    return units, min(around, depth // 100)


def check_size(row, depth):
    if not 0.98 * depth <= row["prompt_tokens"] <= depth:
        raise RuntimeError(f"the engine counted {row['prompt_tokens']} tokens for a prompt sized to {depth}")


def check_cold(row, depth, template):
    check_size(row, depth)
    if (row["cached_tokens"] or 0) > template:
        raise RuntimeError(f"the engine reported {row['cached_tokens']} reused tokens for a new prompt of {depth}")


def run_prefill(base, model, key, unit, depth, pairs, sizing, effort="low", portable=False, timeout=3600):
    """Read `pairs` new prompts of just under `depth` tokens, each sent twice in a row."""
    units, template = fit(depth, sizing)
    cold, replay = [], []
    for index in range(pairs):
        prompt = new_prompt(unit, units)
        cold.append(read_prompt(base, model, key, prompt, effort, portable, timeout))
        check_cold(cold[-1], depth, template)
        replay.append(read_prompt(base, model, key, prompt, effort, portable, timeout))
        check_size(replay[-1], depth)
        print(f"prefill/{depth} {index + 1}: cold {cold[-1]['ttft_s']:.3f}s, replay {replay[-1]['ttft_s']:.3f}s", flush=True)
    summary = {name: {"ttft_s": median(r["ttft_s"] for r in rows), "tokens_s": median(r["tokens_s"] for r in rows),
                      "cached_tokens": [r["cached_tokens"] for r in rows]}
               for name, rows in (("cold", cold), ("warm_replay", replay))}
    summary.update(prompt_tokens=int(median(r["prompt_tokens"] for r in cold)), template_tokens=template)
    return summary, {"request": "/v1/chat/completions", "units": units, "cold": cold, "warm_replay": replay}


def verified_cold(row, depth):
    """Every cold read reported no reused input beyond the chat template, which is under 1% of the prompt."""
    counts, template = (row.get("cold") or {}).get("cached_tokens"), row.get("template_tokens", 0)
    if type(template) is not int or not 0 <= template <= int(depth) // 100:
        template = 0
    return (isinstance(counts, list) and len(counts) == PLAN["prefill_pairs"]
            and all(type(count) is int and 0 <= count <= template for count in counts))
