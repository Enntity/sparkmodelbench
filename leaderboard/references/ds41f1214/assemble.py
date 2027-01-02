# SPDX-License-Identifier: AGPL-3.0-only
"""Assemble and audit fresh serial reference captures. Run with SparkModelBench on PYTHONPATH."""

import hashlib
import json
import re
from pathlib import Path
from leaderboard import responses as r

IMAGE = "vllm/vllm-openai@sha256:24541db891c590e3a4022c7206c3ebb00e4be35442f54c20f2edf12eddfef4bf"
REVISION = "1589ebaad349c28fa53ee02584ff0b48c1728522"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def assemble():
    if not __debug__:
        raise RuntimeError("validation requires Python assertions")
    starts = []
    files = json.loads(Path("verified.json").read_text())
    assert len(files) == 65 and len({x["path"] for x in files if "sha256" in x}) == 48
    assert digest("verified.json") == "5586f4cdea5bf0d02165da9e8fb65c660392762be57b176d22cc7de8b38525f7"
    for i in (1, 2, 3):
        cid = Path(f"p{i}.cid").read_text().strip()
        assert re.fullmatch("[a-f0-9]{64}", cid)
        answers = [json.loads(line) for line in Path(f"p{i}.jsonl").read_text().splitlines()]
        for j, (row, (_, key)) in enumerate(zip(answers, r.cases(r.DS1214), strict=True)):
            assert row["text"] == key and row["finish"] == "stop" and row["stop_id"] == 1, (i, j)
            assert re.fullmatch("[a-f0-9]{64}", row["prompt_sha256"])
            assert row["usage"]["completion_tokens"] == len(row["output_ids"]) + 1
            assert (
                row["usage"]["total_tokens"]
                == row["usage"]["completion_tokens"] + row["usage"]["prompt_tokens"]
            )
            assert all(0 <= t < 129280 and t != 1 for t in row["output_ids"])
            if i == 1:
                assert len(row["tokens"]) == len(row["output_ids"])
            else:
                assert not row["tokens"]
                for field in ("usage", "output_ids", "prompt_sha256"):
                    assert row[field] == starts[0]["answers"][j][field], (i, j, field)
        starts.append(
            dict(launch=hashlib.sha256(cid.encode()).hexdigest(), trace=i == 1, answers=answers)
        )
    bank = dict(
        probe=r.PROBE,
        family=r.DS1214,
        checkpoint="deepseek-ai/DeepSeek-V4.1-Flash-1214",
        revision=REVISION,
        runtime="DeepSeek inference/model.py, PyTorch 2.16.0.dev20261009+cu134, TileLang 0.1.12",
        image=IMAGE,
        command=["python3", "-u", "reference.py", "p{start}.jsonl", "{trace_or_plain}"],
        hardware="1x NVIDIA GB10 per launch, driver 580.196.07",
        recipe_sha256={f: digest(f) for f in ("reference.py", "kernel.py", "requests.json")},
        files=files,
        requests=json.loads(Path("requests.json").read_text()),
        starts=starts,
    )
    r.check_bank(r.DS1214, bank)
    return bank


if __name__ == "__main__":
    bank = assemble()
    path = Path("DeepSeek-V4.1-Flash-1214-answers-v3.json")
    with path.open("x") as f:
        json.dump(bank, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")
    print("24/24 verified", digest(path), path)
