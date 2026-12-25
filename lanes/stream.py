# SPDX-License-Identifier: AGPL-3.0-only
"""One streamed chat request, timed here. Shared by the prefill, prefill_stall and pacing lanes."""
import http.client
import json
import time
import urllib.request

from lanes.controls import chat_params


def percentile(values, pct):
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((pct / 100.0) * (len(s) - 1)))))
    return s[idx]


def stream_chat(base, model, key, prompt, max_tokens, seed, effort, portable, timeout=900, on_first=None):
    """Send one prompt and note when each piece of text arrives. `on_first` is called at the first piece.

    A piece is whatever the engine sends in one event, which can be several tokens.
    """
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "stream": True,
        "stream_options": {"include_usage": True},
        **chat_params(thinking=False, effort=effort, temperature=0, top_p=1, seed=seed, portable=portable),
    }
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(body).encode("utf-8"), headers=headers)
    t0 = time.monotonic()
    times, answer_times = [], []
    usage = {}
    finish_reason = None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            for raw in resp:
                if not raw.startswith(b"data:"):
                    continue
                val = raw[5:].strip()
                if val == b"[DONE]":
                    break
                obj = json.loads(val)
                if obj.get("error"):
                    raise RuntimeError(str(obj["error"])[:200])
                if obj.get("usage"):
                    usage = obj["usage"]
                for choice in obj.get("choices", []):
                    delta = choice.get("delta") or {}
                    if delta.get("content") or delta.get("reasoning_content") or delta.get("reasoning"):
                        times.append(time.monotonic())
                        if len(times) == 1 and on_first:
                            on_first()
                        if delta.get("content"):
                            answer_times.append(times[-1])
                    if choice.get("finish_reason"):
                        finish_reason = choice["finish_reason"]
    except http.client.HTTPException as exc:  # not an OSError, so callers would miss it
        raise RuntimeError(f"the connection broke off: {exc!r}") from exc
    return {
        "ttft_s": round(times[0] - t0, 4) if times else None,
        "answer_ttft_s": round(answer_times[0] - t0, 4) if answer_times else None,
        "wall_s": round(time.monotonic() - t0, 3),
        "timestamps": times,
        "gaps_s": [b - a for a, b in zip(times, times[1:])],
        "answer_gaps_s": [b - a for a, b in zip(answer_times, answer_times[1:])],
        "finish_reason": finish_reason,
        "usage": usage,
    }
