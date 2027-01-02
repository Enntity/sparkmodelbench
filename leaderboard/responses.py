# SPDX-License-Identifier: AGPL-3.0-only
"""Shared, serial answer banks and response-only comparisons."""
import hashlib
import json
import math
from pathlib import Path
import re

PROBE = "answers-v3"
INK = "Inkling-2-Mini"
QWEN = "Qwen4-35B-A3B"
NEMO = "NemoChonk-Nano-95B-A7B-Preview"
DS1214 = "DeepSeek-V4.1-Flash"
MINICPM = "MiniCPM-o-5.5"
GLIMMER = "Muse-Glimmer-1.5-30B"
MINI5 = "MiniCPM5-15B-A2.5B"


def cases(family):
    """Keep expected answers out of requests. No model-generated answer key."""
    if family not in (INK, QWEN, NEMO, MINICPM, DS1214, GLIMMER, MINI5):
        raise ValueError("unsupported response model")
    mode = {INK: {"chat_template_kwargs": {"reasoning_effort": 0.0}},
            DS1214: {"chat_template_kwargs": {"enable_thinking": False}},
            MINICPM: {"chat_template_kwargs": {"enable_thinking": True}},
            MINI5: {"chat_template_kwargs": {"enable_thinking": True}},
            GLIMMER: {"reasoning_effort": "low"},
            QWEN: {"reasoning_effort": "low"},
            NEMO: {"reasoning_effort": "low"}}[family]
    for size in (0, 768):
        for task in range(4):
            def code(i):
                return hashlib.sha256(f"{PROBE}/{size}/{task}/{i}".encode()).hexdigest()[:6].upper()
            keys = (105, 382, 641)
            rows = range(size) if size else keys
            table = "".join(f"{i}: {code(i)}\n" for i in rows)
            if task == 2 or (family == MINI5 and task == 0):
                # Label pairs for the stack operation and the MiniCPM5 lookup.
                table = "".join(f"[key={i}, value={code(i)}]\n" for i in rows)
            if family == NEMO and size and task == 3:
                table = "".join(f'{code(i)} is the value for key {i}.\n' for i in rows)
            a, b, c = map(code, keys)
            question, answer = [
                ("Return the values for keys 641, 105 and 382 in that order, separated by commas.",
                 f"{c},{a},{b}"),
                ('Write a JSON object mapping "east" to the value for 382 and "west" to the value for 641. '
                 'Use that order and compact JSON without spaces.', f'{{"east":"{b}","west":"{c}"}}'),
                ("A stack starts empty. Push the value for 105, push the value for 641, pop once, "
                 "then push the value for 382. List its values from top to bottom separated by a slash.",
                 f"{b}/{a}"),
                ("Write one SQL statement using the value for 641 as the first string and the value for 382 "
                 "as the second. Follow this exact format INSERT INTO jobs VALUES ('first','second');",
                 f"INSERT INTO jobs VALUES ('{c}','{b}');"),
            ][task]
            prompt = ("Each row maps an integer key to a case-sensitive string.\n" + table + question +
                      " Output only the answer. No Markdown, extra spaces or explanation.")
            if not size:
                question, answer = [
                    ("What does Python print?\nxs = [3, 7, 2, 4]\nprint([x*x - 1 for x in xs[::-1]])",
                     "[15, 3, 48, 8]"),
                    ("A journal commits entries 101 to 107 inclusive. A follower has committed through 104. "
                     "List missing committed IDs in ascending order as a compact JSON array.", "[105,106,107]"),
                    ('Encode an object with keys "label" and "active" in that order as compact JSON. '
                     'The label is a string containing north, a double quote, then pier. Active is false.',
                     '{"label":"north\\"pier","active":false}'),
                    ("A C ring buffer of capacity 8 has its next write at index 6. Write five items. "
                     "List indices written in order, separated by commas.", "6,7,0,1,2"),
                ][task]
                prompt = question + " Output only the answer. No Markdown, extra spaces or explanation."
            if family == NEMO and not size and task == 2:
                prompt += ' Escape the embedded quote with a backslash. Do not use Unicode escapes.'
            if family == QWEN and size and task == 2:
                prompt = prompt.replace("from top to bottom", "from top (newest) to bottom (oldest)")
            yield dict(messages=[dict(role="user", content=prompt)], temperature=0, top_p=1,
                       max_tokens=3072, stream=False, **mode), answer


BASE = Path(__file__).parent
FILE = "answers.json"
REVIEWS = json.loads((BASE / "answer_reviews.json").read_text())
BANKS = {
    MINI5: ('MiniCPM5-15B-A2.5B-answers-v3.json', 'f487f9aa8b764af7fdb369a355b8bca46b63b0bd84489f9bff06795a7ec34042'),
    GLIMMER: ('Muse-Glimmer-1.5-30B-answers-v3.json', '63618c49373e618eb76c1616a6e76011cafeccfa618d19ce27e383c4e1165b73'),
    DS1214: ('DeepSeek-V4.1-Flash-1214-answers-v3.json', '2b769e0669f23eec6a6d351335f815c5d5bf7b8ae43a1d23ea2ae7601cb8984f'),
    MINICPM: ('MiniCPM-o-5.5-answers-v3.json', '8a89ef866ee068c11f4007e59bdf00bc9703416e4ddd12a390ae840382ad699d'),
    INK: ('Inkling-2-Mini-answers-v3.json', '283f4782e776a41c0d7c6500abe080466939d7a268ff686dc72d6ecae20b61b9'),
    QWEN: ('Qwen4-35B-A3B-answers-v3.json', 'f34b677d8d259b028e598f2527a7e0a06ef83aed055aeb8096d31e85c2dfc01b'),
    NEMO: ('NemoChonk-Nano-95B-A7B-Preview-answers-v3.json', 'dd4fdfb81b74e21d755f1c7c136ad7f48ffe9082e5f776df8aac9183486181d5'),
}


def has_bank(entry):
    # This historical submission predates 1214 and shares its board family.
    return (entry.get("model_family") in BANKS
            and entry.get("id") != "deepseek-v41-flash-beastllama-p17-tp2")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def reference(family):
    if family not in BANKS:
        raise ValueError(f"No qualified answer bank for {family}")
    name, pin = BANKS[family]
    raw = (BASE / "references" / name).read_bytes()
    if sha(raw) != pin:
        raise ValueError("answer bank hash mismatch")
    bank = json.loads(raw)
    check_bank(family, bank)
    return bank


def check_bank(family, bank):
    if bank["requests"] != [q for q, _ in cases(family)]:
        raise ValueError("reference requests differ from the frozen challenge")
    starts = bank["starts"]
    if (bank["probe"] != PROBE or bank["family"] != family or len(starts) != 3
            or len({r["launch"] for r in starts}) != 3
            or not re.fullmatch(r"[0-9a-f]{40}", bank["revision"])
            or not re.fullmatch(r".+@sha256:[0-9a-f]{64}", bank["image"])
            or not bank["command"] or not bank["files"]):
        raise ValueError("incomplete reference provenance")
    for index, start in enumerate(starts):
        if start["trace"] is not (index == 0):
            raise ValueError("expected one traced and two ordinary cold starts")
        for row, (_, expected) in zip(start["answers"], cases(family), strict=True):
            if row["finish"] != "stop" or row["text"] != expected:
                raise ValueError("wrong or unstable reference answer")
            if index == 0:
                pieces = []
                for token in row["tokens"]:
                    if (not isinstance(token["bytes"], list) or not token["bytes"]
                            or not -math.inf < token["logprob"] <= 0):
                        raise ValueError("invalid reference token")
                    pieces.append(bytes(token["bytes"]))
                if b"".join(pieces) != expected.encode():
                    raise ValueError("reference tokens do not reconstruct answer")


def visible(item):
    text = item.get("text")
    return (not item.get("error") and item.get("finish") == "stop" and isinstance(text, str)
            and bool(text.strip()) and not re.search(r"<(?:/?think>|\|content_thinking\|>)", text))


def requests_for_candidate(family):
    for request, _ in cases(family):
        if family == INK:
            # The pinned template maps the named level to 0.0 and renders both
            # as "Thinking effort level: 0". String-only APIs reject a float.
            request["chat_template_kwargs"] = {"reasoning_effort": "none"}
        yield request


TASKS = ("Python list", "journal", "JSON escape", "ring buffer", "ordered lookup",
         "JSON lookup", "stack", "SQL")


def incomplete(first, second):
    """Give users the failed task, not private reasoning or server error text."""
    problems = []
    for label, a, b in zip(TASKS, first, second, strict=True):
        reasons = []
        for item in (a, b):
            if visible(item):
                continue
            if item.get("error"):
                reasons.append("request failed")
            elif item.get("finish") == "length":
                reasons.append("token limit")
            elif item.get("finish") != "stop":
                reasons.append("abnormal stop")
            else:
                reasons.append("no clean final answer")
        if reasons:
            cause = " and ".join(dict.fromkeys(reasons))
            problems.append(f"{label} ({cause}" + (", both passes" if len(reasons) == 2 else "") + ")")
    return problems
