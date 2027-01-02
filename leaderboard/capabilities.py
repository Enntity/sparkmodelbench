# SPDX-License-Identifier: AGPL-3.0-only
"""Capability evidence checks. Keep submission claims separate from reviewed receipts."""
import base64
import hashlib
import http.client
import json
from pathlib import Path
import re
import secrets
import struct
import zlib

if __package__:
    from . import feature_probes
else:
    import feature_probes

EXTENDED = {"reasoning", "video", "audio"}
PROBE_ERRORS = (OSError, http.client.HTTPException, KeyError, TypeError, ValueError,
                IndexError, AttributeError, RuntimeError)

HERE = Path(__file__).resolve().parent
PROFILES = json.loads((HERE / "capability_profiles.json").read_text())
HISTORY = json.loads((HERE / "historical_features.json").read_text())
REVIEWS = json.loads((HERE / "capability_reviews.json").read_text())
LIMITS = {"limited", "disabled", "unsupported"}
CLAIMS = LIMITS | {"reported", "unverified"}
EXTERNAL = {"video", "audio"}
COLORS = {"red": (255, 0, 0), "blue": (0, 0, 255), "green": (0, 220, 0), "yellow": (255, 255, 0)}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def profile_name(entry, result):
    family = entry["model_family"]
    if family == "Ling-3.2-air" and "lingsante" in result["appliance"]["model"].lower():
        return "LingSante-3.1-air-VL"
    return family


def official_weights(run):
    """The model maker's own release, run unmodified. Somebody else's quant is not official, however good."""
    maker = re.match(r"https://huggingface\.co/([^/]+/)", PROFILES[run["capabilities"]["profile"]]["source"])
    return bool(maker) and run["badges"]["native"] and (
        run["precision"]["target"] == "native" or run["appliance"]["model"].startswith(maker[1]))


def image_url(color):
    """Small deterministic PNG fixture, sent inline without any remote URLs."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    size = 224
    pixels = (b"\0" + bytes(COLORS[color]) * size) * size
    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode()


def probe(feature, model, nonce, context, send):
    """Generate challenges, also used offline to reconstruct requests and grade responses."""
    def chat(messages, **extra):
        payload = dict(model=model, messages=messages, temperature=0, max_tokens=2048, **extra)
        choice = send("/v1/chat/completions", payload)["choices"][0]
        if choice["finish_reason"] not in ("stop", "tool_calls"):
            raise ValueError("incomplete response")
        return choice["message"]

    def user(content):
        return {"role": "user", "content": content}

    def answer(msg):
        return msg["content"].strip().lower()

    code = nonce[:8]
    if feature == "text":
        return answer(chat([user("Reply with exactly " + code)])) == code
    if feature == "chat":
        messages = [user("Remember " + code + ". Reply only OK.")]
        first = chat(messages)
        return answer(first) == "ok" and answer(chat(messages + [first, user("Repeat only the code.")])) == code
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
        return answer(chat(messages + [first, reply], tools=tools)) == value
    if feature == "reasoning":
        # Standard effort controls. Model-specific modes also require reviewer evidence.
        for effort in ("low", "high"):
            a = int(code, 16) % 1000 + 23
            msg = chat([user(f"Calculate {a} times 13. Return only the number.")], reasoning_effort=effort)
            if answer(msg) != str(a * 13) or not (msg.get("reasoning_content") or msg.get("reasoning")):
                return False
        return True
    if feature == "vision":
        colors = list(COLORS)
        for i in (0, 1):
            color = colors.pop(int(nonce[i], 16) % len(colors))
            content = [{"type": "text", "text": "Which color fills the image? Reply only red, green, blue or yellow."},
                       {"type": "image_url", "image_url": {"url": image_url(color)}}]
            if answer(chat([user(content)])) != color:
                return False
        return True
    if feature == "structured":
        schema = {"type": "object", "properties": {"code": {"type": "string"}},
                  "additionalProperties": False, "required": ["code"]}
        fmt = {"type": "json_schema", "json_schema": {"name": "echo", "strict": True, "schema": schema}}
        return json.loads(chat([user("Return JSON with code " + code)], response_format=fmt)["content"]) == {"code": code}
    if feature == "context" and 16 <= context <= 2**21:
        # Record a compact, lossless request description instead of millions of identical IDs.
        result = send("/v1/completions", dict(model=model, repeat_token=42, count=context - 1,
                                               add_special_tokens=False, max_tokens=1, temperature=0))
        return (result["usage"]["prompt_tokens"] == context - 1 and result["usage"]["completion_tokens"] == 1
                and bool(result["choices"]))
    return False


def capture(client, model, profile, result_bytes, revision, skip, *, extended=False):
    config = PROFILES[profile]
    receipt = dict(version=2 if extended else 1, profile=profile, result_sha256=digest(result_bytes),
                   build_revision=revision, nonce=secrets.token_hex(16), checks={})
    for feature in config["requires"]:
        if feature in skip or (feature in EXTERNAL and not extended):
            continue
        calls = receipt["checks"][feature] = []

        if extended and feature in EXTENDED:
            for mode, query, expected, _ in feature_probes.challenges(
                    feature, profile, model, receipt["nonce"], image_url):
                call = dict(mode=mode, path=feature_probes.PATH, request=query, expected=expected)
                calls.append(call)
                try:
                    call["response"] = client.json(feature_probes.PATH, query)
                except PROBE_ERRORS as exc:
                    status = getattr(exc, "code", None)
                    call["error"] = f"HTTP {status}" if type(status) is int else type(exc).__name__
            ok, issues = feature_probes.inspect(feature, receipt, model, image_url)
            print(feature, "captured" if ok else "needs review", *issues, flush=True)
            continue

        def send(path, request):
            record = {"path": path, "request": request}
            calls.append(record)
            payload = dict(request)
            if "repeat_token" in payload:
                payload["prompt"] = [payload.pop("repeat_token")] * payload.pop("count")
            record["response"] = client.json(path, payload)
            return record["response"]
        try:
            ok = probe(feature, model, receipt["nonce"], config["context"], send)
        except PROBE_ERRORS as exc:
            # No HTTP headers, credentials or endpoint details in the receipt.
            if calls:
                calls[-1]["error"] = type(exc).__name__
            ok = False
        print(f"{feature}: {'passed probe' if ok else 'needs review'}", flush=True)
    return receipt


def replay(feature, receipt, model, context):
    if receipt.get("version") == 2 and feature in EXTENDED:
        return feature_probes.inspect(feature, receipt, model, image_url)[0]
    calls = iter(receipt["checks"].get(feature, []))

    def send(path, payload):
        call = next(calls)
        if call != {"path": path, "request": payload, "response": call["response"]}:
            raise ValueError("unexpected exchange")
        return call["response"]
    try:
        return probe(feature, model, receipt["nonce"], context, send) and next(calls, None) is None
    except (KeyError, TypeError, ValueError, IndexError, AttributeError, StopIteration):
        return False


def read_receipt(folder, required):
    receipt = json.loads((folder / "capabilities.json").read_text())
    if "supplement" in receipt:
        raise ValueError("keep supplementary evidence separate from the probe receipt")
    extra = folder / "capability_supplement.json"
    if extra.exists():
        supplement = json.loads(extra.read_text())
        if not isinstance(supplement, dict) or not set(supplement) <= set(required):
            raise ValueError("supplement must describe features from the reference profile")
        for evidence in supplement.values():
            if not isinstance(evidence, dict) or not all(evidence.get(k) for k in ("request", "response", "check")):
                raise ValueError("supplements require request, response and check")
        receipt["supplement"] = supplement
    return receipt


def review_key(entry, profile, receipt):
    return digest(json.dumps([entry, profile, receipt], sort_keys=True, allow_nan=False).encode())


def prior_tools(folder, result):
    """Look for executed structured calls followed by a successful assistant turn."""
    for path in sorted((folder / "quality").glob("*.json")):
        try:
            task = json.loads(path.read_text())
            if not (task["model_match"] and task["requested_model"] == result["model"]
                    and task["conversation_finished"] and task["artefact_passed"]
                    and result["lanes"]["quality"][task["task"]]["passed"]):
                continue
            for event in task["events"][:-1]:
                for call in event["message"].get("tool_calls") or []:
                    fn = call["function"]
                    if (call["id"] and call["type"] == "function" and json.loads(fn["arguments"])
                            and any(c["name"] == fn["name"] and c["arguments"] == fn["arguments"]
                                    and c.get("result") is not None for c in task["calls"])):
                        return True
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    return False


def attempted(feature, receipt, model, context):
    """An inconclusive exchange counts as an attempt, never as verification."""
    if receipt.get("supplement", {}).get(feature):
        return True
    calls = receipt["checks"].get(feature)
    if not isinstance(calls, list) or not calls or not isinstance(calls[0], dict):
        return False
    first = calls[0]
    if "response" not in first and not first.get("error"):
        return False

    if receipt.get("version") == 2 and feature in EXTENDED:
        cases = list(feature_probes.challenges(feature, receipt["profile"], model, receipt["nonce"], image_url))
        return bool(cases) and len(cases) == len(calls) and all(
            isinstance(call, dict) and call.get("request") == query and call.get("path") == feature_probes.PATH
            and call.get("mode") == mode and call.get("expected") == expected
            and ("response" in call or call.get("error"))
            for call, (mode, query, expected, _) in zip(calls, cases))

    class FirstRequest(Exception):
        pass

    def capture_first(path, request):
        raise FirstRequest(path, request)

    try:
        probe(feature, model, receipt["nonce"], context, capture_first)
    except FirstRequest as expected:
        return expected.args == (first.get("path"), first.get("request"))
    return False


def assess(folder, entry, result, raw, historical, gates, require_attempts=False):
    name = profile_name(entry, result)
    profile = PROFILES.get(name)
    if not profile:
        raise ValueError(f"missing reference profile for {name}. See SUBMISSIONS.md")
    required = set(profile["requires"])
    claims = entry.get("capabilities", {} if historical else None)
    if (not isinstance(claims, dict) or not set(claims) <= required
            or (not historical and set(claims) != required) or any(v not in CLAIMS for v in claims.values())):
        raise ValueError(f"declare capabilities for {name}: {', '.join(sorted(required))}. See SUBMISSIONS.md")
    states = {key: claims.get(key, "unverified") for key in profile["requires"]}
    if historical:
        for feature, value in HISTORY.get(entry["id"], {}).items():
            if states[feature] not in LIMITS:
                states[feature] = value
        if states.get("tools") == "unverified" and prior_tools(folder, result):
            states["tools"] = "verified"
    if gates > 0 and states["text"] not in LIMITS:
        states["text"] = "verified"
    context = profile["context"]
    limit = result["appliance"].get("context_limit")
    if context and limit and int(limit) < context and states["context"] not in LIMITS:
        states["context"] = "limited"
    path = folder / "capabilities.json"
    receipt = None
    if path.exists():
        receipt = read_receipt(folder, required)
        revision = receipt.get("build_revision")
        if not isinstance(revision, str) or not re.fullmatch(r"[0-9a-fA-F]{40}|sha256:[0-9a-fA-F]{64}", revision):
            raise ValueError("capability receipt requires exact build revision or digest")
        if (receipt.get("version") not in (1, 2) or receipt.get("profile") != name
                or receipt.get("result_sha256") != digest(raw)
                or (not historical and revision != entry["build_revision"])
                or not isinstance(receipt.get("checks"), dict) or not set(receipt["checks"]) <= required
                or len(bytes.fromhex(receipt["nonce"])) != 16):
            raise ValueError("capabilities.json does not match this result, profile or build")
        key = review_key(entry, profile, receipt)
        approved = REVIEWS.get(entry["id"])
        if approved and approved != key:
            raise ValueError("capability evidence changed since review")
        for feature in required:
            if states[feature] in LIMITS:
                continue
            passed = replay(feature, receipt, result["model"], context)
            # Reviewed raw exchanges for video/audio or nonstandard implementations.
            manual = receipt.get("supplement", {}).get(feature)
            if passed or manual:
                states[feature] = "verified" if approved else "reported"
    elif entry["id"] in REVIEWS or (folder / "capability_supplement.json").exists():
        raise ValueError("missing reviewed capabilities.json")
    if require_attempts:
        if context and (type(limit) is not int or limit <= 0):
            raise ValueError("record the positive integer context_limit used for this measurement")
        missing = sorted(k for k in required & {"vision", "reasoning", "tools", "context"}
                         if states[k] not in LIMITS and not (
                             receipt and attempted(k, receipt, result["model"], context)))
        if missing:
            raise ValueError(f"record a probe or disclose a restriction for {', '.join(missing)}. See SUBMISSIONS.md")
    complete = bool(path.exists() and REVIEWS.get(entry["id"]) and context and limit
                    and int(limit) >= context and set(states.values()) == {"verified"})
    status = "complete" if complete else "limited" if LIMITS.intersection(states.values()) else "unverified"
    return {"status": status, "profile": name, "features": states, "context": context}


if __name__ == "__main__":
    import sys
    folder = Path(sys.argv[1])
    entry = json.loads((folder / "entry.json").read_text())
    result = json.loads((folder / "result.json").read_text())
    profile = PROFILES[profile_name(entry, result)]
    receipt = read_receipt(folder, profile["requires"])
    for feature in profile["requires"]:
        ok = replay(feature, receipt, result["model"], profile["context"])
        print(feature, "passed probe" if ok else "needs evidence")
        if receipt.get("version") == 2 and feature in EXTENDED:
            for issue in feature_probes.inspect(feature, receipt, result["model"], image_url)[1]:
                print(" ", issue)
    print(json.dumps({entry["id"]: review_key(entry, profile, receipt)}))
