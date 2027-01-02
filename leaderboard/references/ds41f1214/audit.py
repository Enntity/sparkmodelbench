# SPDX-License-Identifier: AGPL-3.0-only
"""Replay input digests and visible token bytes through the original tokenizer."""

import hashlib
import json
import sys
from pathlib import Path
from encoding import encode_messages, tokenize_prompt
from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("/weights", local_files_only=True)
qs = json.loads(Path("requests.json").read_text())
for file in sys.argv[1:]:
    rows = list(map(json.loads, Path(file).read_text().splitlines()))
    for row, req in zip(rows, qs, strict=True):
        prompt = encode_messages(req["messages"], thinking_mode="chat")
        ids = tokenize_prompt(prompt, tokenizer)
        assert hashlib.sha256(json.dumps(ids).encode()).hexdigest() == row["prompt_sha256"]
        assert len(ids) == row["usage"]["prompt_tokens"]
        assert row["stop_id"] == tokenizer.eos_token_id == 1
        assert tokenizer.decode(row["output_ids"], clean_up_tokenization_spaces=False) == row["text"]
        if row["tokens"]:
            for t, proof in zip(row["output_ids"], row["tokens"], strict=True):
                assert tokenizer.decode([t], clean_up_tokenization_spaces=False).encode() == bytes(
                    proof["bytes"]
                )
    print(file, len(rows), "prompt digests, output IDs and stops confirmed")
