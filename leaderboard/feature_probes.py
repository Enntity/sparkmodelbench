# SPDX-License-Identifier: AGPL-3.0-only
"""Profile-specific Protocol 6 challenges. Replay reconstructs inputs without a server."""
import base64
import io
import json
import math
import struct
import wave

# Keep these separate from the historical profile objects used in review digests.
# Modes are independent requests so an unsupported effort cannot hide later evidence.
MODES = {
    "DaisyRose-27B": "low medium xhigh off preserve discard",
    "DeepSeek-V4.1-Flash": "off low high max numeric budget",
    "ERNIE-5.5-Flash": "default low medium high off",
    "GLM-5.3-Flash": "low high max off",
    "Inkling-2-Mini": "minimum low medium high xhigh maximum",
    "Ling-3.2-air": "on off",
    "LingSante-3.1-air-VL": "on off",
    "MiniCPM-o-5.5": "on off",
    "MiniCPM5-15B-A2.5B": "on off",
    "Muse-Glimmer-1.5-30B": "low medium high xhigh",
    "NemoChonk-Flash-422B-A24B-Preview": "low high max off",
    "NemoChonk-Nano-95B-A7B-Preview": "low high max off",
    "Nemotron 3.5 Bolt 74B-A9B": "on native-medium off",
    "Nemotron Super VL": "on native-medium off",
    "Qwen3.8-27B": "low medium xhigh off preserve discard",
    "Qwen3.8-Flash-Next": "low medium xhigh off preserve discard",
    "Qwen4-35B-A3B": "low high xhigh off preserve discard",
    "Ternary Bonsai 2.5 27B": "medium xhigh off",
}
PATH = "/v1/chat/completions"


def video(colors):
    """Three one-second solid frames. GIF89a with a fixed four-color palette."""
    palette = ("red", "green", "blue", "yellow")
    data = bytearray(b"GIF89a\x80\x00\x80\x00\x81\x00\x00"
                     b"\xff\x00\x00\x00\xdc\x00\x00\x00\xff\xff\xff\x00")
    for color in colors:
        data.extend(b"!\xf9\x04\x00\x64\x00\x00\x00,\x00\x00\x00\x00\x80\x00\x80\x00\x00\x02")
        # Clear before each pair of pixels to keep GIF LZW code width at three bits.
        pixel = palette.index(color)
        group = 4 | (pixel << 3) | (pixel << 6)
        block = sum(group << (9 * i) for i in range(8)).to_bytes(9, "little")
        packed = block * 1024 + b"\x05"
        for start in range(0, len(packed), 255):
            part = packed[start:start + 255]
            data.append(len(part))
            data.extend(part)
        data.append(0)
    return "data:image/gif;base64," + base64.b64encode(data + b";").decode()


def audio(rising):
    """Two tones, separated by silence. Integer samples keep replay byte-stable."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        for period in ((64, 16) if rising else (16, 64)):
            cycle = b"".join(struct.pack("<h", round(12000 * math.sin(2 * math.pi * i / period)))
                             for i in range(period))
            out.writeframes(cycle * (12800 // period) + bytes(6400))
    return base64.b64encode(buf.getvalue()).decode()


def challenges(feature, profile, model, nonce, image_url):
    """Yield (label, request, expected final text, expected reasoning or None)."""
    def request(content, history=(), **controls):
        return dict(model=model, messages=[*history, dict(role="user", content=content)],
                    temperature=0, max_tokens=2048, **controls)

    if feature == "reasoning":
        value = int(nonce[:6], 16) % 80 + 12
        prompt = f"Calculate {value} times 13 plus 17. Return only the number."
        for mode in MODES[profile].split():
            history = []
            expected = True
            if mode in ("preserve", "discard"):
                # Same synthetic prior turn in both requests. Only the template switch changes.
                history = [dict(role="user", content="Say OK."),
                           dict(role="assistant", content="OK", reasoning_content="I should reply OK. " * 16)]
                controls = dict(chat_template_kwargs=dict(preserve_thinking=mode == "preserve"))
                expected = None
            elif mode in ("on", "off"):
                expected = mode == "on"
                controls = (dict(reasoning_effort="off") if profile == "Qwen4-35B-A3B"
                            else dict(chat_template_kwargs=dict(enable_thinking=expected)))
            elif mode == "native-medium":
                controls = dict(chat_template_kwargs=dict(enable_thinking=True, medium_effort=True))
            elif mode in ("minimum", "maximum"):
                controls = dict(chat_template_kwargs=dict(reasoning_effort=float(mode == "maximum")))
                expected = None if mode == "minimum" else True
            elif mode == "numeric":
                controls = dict(reasoning_effort=37)
            elif mode == "budget":
                controls = dict(thinking_budget=128)
            else:
                controls = {} if mode == "default" else dict(reasoning_effort=mode)
            yield mode, request(prompt, history, **controls), str(value * 13 + 17), expected
            if mode == "off":
                # Always collect both. A wrong calculation alone cannot identify an ignored toggle.
                code = nonce[16:24]
                yield "off-echo", request("Reply only with the code " + code, **controls), code, False
    elif feature == "video":
        colors = ["red", "green", "blue"]
        offset = int(nonce[:2], 16) % 3
        colors = colors[offset:] + colors[:offset]
        for name, seq in (("forward", colors), ("reverse", colors[::-1])):
            text = dict(type="text", text="Name the three colors in this video in chronological order. "
                        "Return only the three lowercase names separated by commas.")
            # Try both widely used transports. Neither a single image nor HTTP 200 proves video.
            for fmt, media in (("frames", dict(type="video", video=[image_url(c) for c in seq])),
                               ("gif", dict(type="video_url", video_url=dict(url=video(seq))))):
                yield f"{fmt}-{name}", request([media, text]), ",".join(seq), None
    elif feature == "audio":
        for rising in (True, False):
            content = [dict(type="input_audio", input_audio=dict(data=audio(rising), format="wav")),
                       dict(type="text", text="Is the second tone higher or lower in pitch than the first? "
                            "Reply only higher or lower.")]
            answer = "higher" if rising else "lower"
            yield answer, request(content), answer, None


def check(response, expected, thinking):
    """A sanity check only. A reviewer must verify that the controls actually took effect."""
    try:
        choice = response["choices"][0]
        msg = choice["message"]
        text = msg["content"].strip().lower().replace(", ", ",")
        usage = response.get("usage") or {}
        tokens = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
        trace = bool(msg.get("reasoning_content") or msg.get("reasoning") or tokens)
        if choice["finish_reason"] != "stop" or not text or "<think" in text or "</think>" in text:
            return "missing or incomplete final answer"
        if thinking is not None and trace != thinking:
            return "check reasoning control"
        return "ok" if text == expected else "wrong final answer"
    except (AttributeError, TypeError, KeyError, IndexError):
        return "missing response"


def exchanges(feature, receipt, model, image_url):
    """Return only a complete, matching attempt sequence, including failed requests."""
    if receipt.get("profile") not in MODES:
        return []
    rows = []
    calls = receipt["checks"].get(feature, [])
    cases = list(challenges(feature, receipt["profile"], model, receipt["nonce"], image_url))
    if not cases or not isinstance(calls, list) or len(calls) != len(cases):
        return []
    for call, (name, query, answer, thinking) in zip(calls, cases):
        if (not isinstance(call, dict) or call.get("path") != PATH
                or json.dumps(call.get("request"), sort_keys=True) != json.dumps(query, sort_keys=True)
                or call.get("mode") != name or call.get("expected") != answer
                or not (isinstance(call.get("response"), dict) or
                        (isinstance(call.get("error"), str) and call["error"]))):
            return []
        rows.append((name, call, answer, thinking))
    return rows


def inspect(feature, receipt, model, image_url):
    rows = exchanges(feature, receipt, model, image_url)
    if not rows:
        return False, ["missing, extra or mismatched exchanges"]
    checks = {name: ("request failed" if "error" in call else check(call["response"], answer, thinking))
              for name, call, answer, thinking in rows}
    if "preserve" in checks:
        usage = {c["mode"]: ((c.get("response") or {}).get("usage") or {}).get("prompt_tokens")
                 for _, c, _, _ in rows if isinstance(c.get("response"), dict)
                 and isinstance(c["response"].get("usage", {}), dict)}
        if not (type(usage.get("preserve")) is int and type(usage.get("discard")) is int
                and usage["preserve"] > usage["discard"]):
            checks["preserve"] = "verify history retention (no prompt token increase)"
    issues = [f"{k} {v}" for k, v in checks.items() if v != "ok"]
    if feature == "video":
        return any(all(checks[f"{fmt}-{order}"] == "ok" for order in ("forward", "reverse"))
                   for fmt in ("gif", "frames")), issues
    # Keep the mismatch visible. Only an intact off-mode exchange with no reasoning
    # and an independently correct echo can distinguish it from a failed control.
    if checks.get("off") == "wrong final answer" and checks.get("off-echo") == "ok":
        return len(issues) == 1, issues
    return not issues, issues
