# SPDX-License-Identifier: AGPL-3.0-only
"""Scored API and full-feature compliance lane covering model modalities, streaming tools, and OpenAI/agent endpoints."""
import json
import secrets
import time
import urllib.request

from leaderboard import capabilities as cap
from lanes.controls import chat_params


def _stream_tool_call(base, key, payload, timeout=180):
    """Consume an SSE /v1/chat/completions stream and reassemble incremental tool_call deltas."""
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(payload).encode("utf-8"), headers=headers)
    calls = {}
    content_parts = []
    finish_reason = None
    delta_chunks = 0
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
            for choice in obj.get("choices", []):
                delta = choice.get("delta") or {}
                if delta.get("content"):
                    content_parts.append(delta["content"])
                for tc in delta.get("tool_calls") or []:
                    delta_chunks += 1
                    idx = tc.get("index", 0)
                    slot = calls.setdefault(idx, {"id": "", "type": "function", "function": {"name": "", "arguments": ""}})
                    if tc.get("id"):
                        slot["id"] = tc["id"]
                    if tc.get("type"):
                        slot["type"] = tc["type"]
                    fn = tc.get("function") or {}
                    if fn.get("name"):
                        slot["function"]["name"] += fn["name"]
                    if fn.get("arguments"):
                        slot["function"]["arguments"] += fn["arguments"]
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
    ordered = [calls[k] for k in sorted(calls)]
    return {
        "finish_reason": finish_reason,
        "delta_chunks": delta_chunks,
        "message": {"role": "assistant", "content": "".join(content_parts), "tool_calls": ordered},
    }


def _probe_feature(feature, model, nonce, context, send, base, key, effort, portable):
    """Run an individual compliance check with explicit sampling and reasoning controls."""
    code = nonce[:8]
    ctrl = lambda thinking=True, eff=effort, s=20261224: chat_params(
        thinking=thinking, effort=eff, temperature=0, top_p=1, seed=s, portable=portable
    )

    def chat(messages, thinking=True, eff=effort, **extra):
        payload = {"model": model, "messages": messages, "max_tokens": 2048, **ctrl(thinking, eff), **extra}
        choice = send("/v1/chat/completions", payload)["choices"][0]
        if choice["finish_reason"] not in ("stop", "tool_calls"):
            raise ValueError("incomplete response")
        return choice["message"]

    def user(content):
        return {"role": "user", "content": content}

    def ans(msg):
        return (msg.get("content") or "").strip().lower()

    if feature == "text":
        return ans(chat([user("Reply with exactly " + code)])) == code

    if feature == "chat":
        messages = [user("Remember " + code + ". Reply only OK.")]
        first = chat(messages)
        return ans(first) == "ok" and ans(chat(messages + [first, user("Repeat only the code.")])) == code

    if feature == "tools":
        schema = {"type": "object", "properties": {"key": {"type": "string"}}, "required": ["key"]}
        tools = [{"type": "function", "function": {"name": "lookup", "parameters": schema}}]
        messages = [user(f"Use lookup with key {code}. Reply only with the returned value.")]
        first = chat(messages, tools=tools)
        call, = first["tool_calls"]
        fn = call["function"]
        if not call["id"] or call["type"] != "function" or fn["name"] != "lookup" or json.loads(fn["arguments"]) != {"key": code}:
            return False
        value = nonce[8:16]
        reply = {"role": "tool", "tool_call_id": call["id"], "content": value}
        return ans(chat(messages + [first, reply], tools=tools)) == value

    if feature == "streaming_tools":
        schema = {
            "type": "object",
            "properties": {"key": {"type": "string"}, "tags": {"type": "array", "items": {"type": "string"}}},
            "required": ["key", "tags"],
        }
        tools = [{"type": "function", "function": {"name": "lookup_tags", "parameters": schema}}]
        messages = [user(f'Call lookup_tags with key "{code}" and tags ["alpha", "beta"]. Reply only with the returned value.')]
        payload = {
            "model": model,
            "messages": messages,
            "tools": tools,
            "max_tokens": 2048,
            "stream": True,
            **ctrl(True, effort),
        }
        streamed = _stream_tool_call(base, key, payload)
        first = streamed["message"]
        if not first["tool_calls"] or streamed["delta_chunks"] < 1:
            return False
        call = first["tool_calls"][0]
        fn = call["function"]
        parsed = json.loads(fn["arguments"])
        if not call["id"] or fn["name"] != "lookup_tags" or parsed.get("key") != code or parsed.get("tags") != ["alpha", "beta"]:
            return False
        value = nonce[16:24]
        reply = {"role": "tool", "tool_call_id": call["id"], "content": value}
        return ans(chat(messages + [first, reply], tools=tools)) == value

    if feature == "reasoning":
        for eff in ("low", "high"):
            a = int(code, 16) % 1000 + 23
            msg = chat([user(f"Calculate {a} times 13. Return only the number.")], thinking=True, eff=eff)
            if ans(msg) != str(a * 13) or not (msg.get("reasoning_content") or msg.get("reasoning")):
                return False
        return True

    if feature == "thinking_toggle":
        off_msg = chat([user(f"Reply with exactly {code}.")], thinking=False)
        off_ok = (
            ans(off_msg) == code
            and not (off_msg.get("reasoning_content") or off_msg.get("reasoning"))
            and "<think>" not in (off_msg.get("content") or "")
        )
        on_msg = chat([user("Compute 29 times 17 and reply with only the number.")], thinking=True, eff="low")
        on_ok = "493" in (on_msg.get("content") or "") and bool(
            on_msg.get("reasoning_content") or on_msg.get("reasoning") or "<think>" in (on_msg.get("content") or "")
        )
        return off_ok and on_ok

    if feature == "vision":
        colors = list(cap.COLORS)
        for i in (0, 1):
            color = colors.pop(int(nonce[i], 16) % len(colors))
            content = [{"type": "text", "text": "Which color fills the image? Reply only red, green, blue or yellow."},
                       {"type": "image_url", "image_url": {"url": cap.image_url(color)}}]
            if ans(chat([user(content)])) != color:
                return False
        return True

    if feature == "structured":
        schema = {"type": "object", "properties": {"code": {"type": "string"}},
                  "additionalProperties": False, "required": ["code"]}
        fmt = {"type": "json_schema", "json_schema": {"name": "echo", "strict": True, "schema": schema}}
        return json.loads(chat([user("Return JSON with code " + code)], response_format=fmt)["content"]) == {"code": code}

    if feature == "context" and 16 <= context <= 2**21:
        res = send("/v1/completions", dict(model=model, repeat_token=42, count=context - 1,
                                           add_special_tokens=False, max_tokens=1, temperature=0, top_p=1, seed=20261224))
        return (res["usage"]["prompt_tokens"] == context - 1 and res["usage"]["completion_tokens"] == 1
                and bool(res["choices"]))

    if feature == "completions":
        res = send("/v1/completions", {
            "model": model,
            "prompt": f"Repeat this token once: {code}\nAnswer:",
            "temperature": 0,
            "top_p": 1,
            "seed": 20261224,
            "max_tokens": 16,
        })
        usage = res.get("usage") or {}
        return bool(res.get("choices")) and (usage.get("prompt_tokens") or 0) > 0

    if feature == "cached_tokens":
        shared = "\n".join(f"compliance-cache-{code}-line-{i:03d}: alpha beta gamma delta" for i in range(180))
        first = send("/v1/chat/completions", {
            "model": model,
            "messages": [user(shared + "\nReply OK.")],
            "max_tokens": 16,
            **ctrl(False),
        })
        second = send("/v1/chat/completions", {
            "model": model,
            "messages": [user(shared + "\nReply DONE.")],
            "max_tokens": 16,
            **ctrl(False),
        })
        u1 = first.get("usage") or {}
        u2 = second.get("usage") or {}
        d1 = u1.get("prompt_tokens_details") or {}
        d2 = u2.get("prompt_tokens_details") or {}
        c1 = d1.get("cached_tokens", u1.get("cached_tokens"))
        c2 = d2.get("cached_tokens", u2.get("cached_tokens"))
        return isinstance(c1, int) and isinstance(c2, int) and c2 > 0

    return False


def run_compliance(client, model, context_limit, features, base="", key="", effort="low", portable=False):
    """Run all scored API & model-feature compliance checks with explicit request controls."""
    nonce = secrets.token_hex(16)
    checks = {}
    records = {}
    t0 = time.monotonic()
    base_url = base or getattr(client, "base_url", "")
    api_key = key or getattr(client, "api_key", "")

    for feature in features:
        calls = records[feature] = []

        def send(path, request):
            rec = {"path": path, "request": request}
            calls.append(rec)
            payload = dict(request)
            if "repeat_token" in payload:
                payload["prompt"] = [payload.pop("repeat_token")] * payload.pop("count")
            rec["response"] = client.json(path, payload)
            return rec["response"]

        try:
            ok = bool(_probe_feature(feature, model, nonce, context_limit or 0, send, base_url, api_key, effort, portable))
        except (OSError, KeyError, TypeError, ValueError, IndexError, AttributeError, RuntimeError) as exc:
            if calls:
                calls[-1]["error"] = type(exc).__name__
            ok = False
        checks[feature] = ok

    passed = sum(1 for v in checks.values() if v)
    total = len(checks)
    summary = {
        "passed": passed,
        "total": total,
        "pass_rate": round(passed / total, 4) if total else 0.0,
        "checks": checks,
        "context_tested": context_limit,
        "wall_s": round(time.monotonic() - t0, 2),
    }
    return summary, {"summary": summary, "nonce": nonce, "records": records}
