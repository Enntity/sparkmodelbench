#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Capture one cold start on an independently provisioned reference server."""
import argparse
import json
from pathlib import Path

from leaderboard import responses
from verify_answers import Client


def final_choice(choice, family):
    """Split the raw MiniCPM reasoning frame at the pinned template delimiter."""
    if family not in (responses.MINICPM, responses.MINI5):
        return choice
    message = choice["message"]
    raw = message.get("content") or ""
    # OpenBMB chat_template.jinja opens <think> in the generation prompt.
    # Require exactly one close. Never strip or normalize the answer itself.
    if raw.count("</think>") != 1 or "</think>\n\n" not in raw:
        return dict(choice, message=dict(message, content=None))
    return dict(choice, message=dict(message, content=raw.partition("</think>\n\n")[2]))


def visible_tokens(choice):
    """Keep only complete generated tokens for final content, never the reasoning prefix."""
    text = choice["message"]["content"].encode()
    terminators = {b"<|content_model_end_sampling|>", b"<|end_message|>", b"<|im_end|>", b"</s>"}
    # The Muse Glimmer generation config specifies both turn and text end IDs.
    terminators.update({b"<|end_of_text|>", b"<|eot|>"})
    tokens = []
    remaining = len(text)
    for token in reversed(choice["logprobs"]["content"]):
        piece = bytes(token["bytes"])
        if not tokens and piece in terminators:
            continue
        if not piece or remaining < len(piece) or text[remaining-len(piece):remaining] != piece:
            raise ValueError("visible answer differs from generated token bytes")
        tokens.append(dict(bytes=list(piece), logprob=token["logprob"]))
        remaining -= len(piece)
        if remaining == 0:
            return tokens[::-1]
    raise ValueError("no complete visible trace")


def capture(client, family, model, trace, path):
    valid = True
    with path.open("x") as out:
        for i, (request, expected) in enumerate(responses.cases(family), 1):
            body = dict(request, model=model)
            if trace:
                body.update(logprobs=True, top_logprobs=0)
            reply = client.json("/v1/chat/completions", body)
            choice = final_choice(reply["choices"][0], family)
            text = choice["message"].get("content")
            ok = choice["finish_reason"] == "stop" and text == expected
            valid &= ok
            # A failed pass is retained locally and cannot become a bank.
            row = dict(text=text if ok else None, finish=choice["finish_reason"],
                       tokens=visible_tokens(choice) if trace and ok else [], usage=reply.get("usage"))
            print(json.dumps(row, allow_nan=False), file=out, flush=True)
            print(f"{i}/8 · {'matched' if ok else 'failed'}", flush=True)
    return valid


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("family")
    p.add_argument("--base-url", required=True)
    p.add_argument("--model", default="baseline")
    p.add_argument("--trace", action="store_true")
    p.add_argument("--out", required=True, type=Path)
    args = p.parse_args()
    if not capture(Client(args.base_url), args.family, args.model, args.trace, args.out):
        p.exit(1, "Reference failed the independent answer key. Keep the failed pass for review.\n")
