# SPDX-License-Identifier: AGPL-3.0-only
"""Matched generation, disclosure and observational telemetry for Protocol 6."""
import concurrent.futures
import hashlib
import http.client
import json
import math
from pathlib import Path
import re
import subprocess
import threading
import time
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
PLAN = json.loads((ROOT / "protocol.json").read_text())["generation"]
REVIEWS = json.loads(Path(__file__).with_name("generation_reviews.json").read_text())
FIELDS = ("weights", "kv", "experts", "activation_pruning", "attention", "lm_head",
          "draft_verification", "prefill_vs_decode", "batching")


def disclosure(info):
    if not isinstance(info, dict) or set(info) != set(FIELDS):
        raise ValueError("execution profile must contain " + ", ".join(FIELDS))
    for key, value in info.items():
        if not isinstance(value, str) or not value.strip() or len(value) > 500 or "CHANGE ME" in value:
            raise ValueError(f"describe {key} in the execution profile")
    return info


class Monitor:
    """Observe the runner only. Never infer the remote topology or change clocks."""
    def __init__(self, base):
        self.local = urlsplit(base).hostname in ("localhost", "127.0.0.1", "::1")
        self.stop = threading.Event()
        self.samples = []
        self.worker = threading.Thread(target=self.poll, daemon=True)

    def start(self):
        if self.local:
            self.worker.start()

    def poll(self):
        start = time.monotonic()
        while True:
            try:
                raw = subprocess.check_output([
                    "nvidia-smi", "--query-gpu=index,name,driver_version,clocks.sm,clocks.gr",
                    "--format=csv,noheader,nounits"], text=True, timeout=2, stderr=subprocess.DEVNULL)
            except (OSError, subprocess.SubprocessError, UnicodeError):
                return
            for line in raw.splitlines():
                fields = line.split(", ")
                if len(fields) == 5:
                    index, name, driver, sm, graphics = fields
                    self.samples.append(dict(s=round(time.monotonic() - start, 3), index=index,
                                             name=name, driver=driver, sm=sm, graphics=graphics))
            if self.stop.wait(2):
                return

    def finish(self):
        self.stop.set()
        if self.local:
            self.worker.join(timeout=3)
        return dict(scope="runner" if self.local else "remote", samples=list(self.samples))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def prompts(nonce):
    # Same four domains as Christopher Owen's determinism lane. Vary the
    # actual problem, not just a suffix. Keep challenges independent of timings.
    for rows, limit in zip(PLAN["prompt_rows"], PLAN["outputs"]):
        for i in range(4):
            seed = digest([nonce, rows, i])
            n = 31 + int(seed[:5], 16) % 400
            problem = (f"Implement a bounded cache of {n} keys in Python, with example tests.",
                       f"Explain a replicated journal with {n} clients. Include detailed failure examples.",
                       f"Write a JSON array of records with consecutive ids starting at {n} and squared values.",
                       f"Write a C ring buffer of capacity {n}, with comments and a usage example.")[i]
            context = "".join(f"record {j} {digest([seed, j])[:12]}\n" for j in range(rows))
            yield dict(messages=[{"role": "user", "content": f"Session {seed[:16]}\n{context}{problem} "
                                  "Give a long, detailed answer. Start immediately."}],
                       temperature=0, top_p=1, max_tokens=limit, stream=False)


def capture(client, model, nonce):
    requests = list(prompts(nonce))
    rows = []
    for width in PLAN["groups"]:
        for mode in ["plain"] * PLAN["repeats"] + ["trace"]:
            def one(payload):
                body = dict(payload, model=model)
                if mode == "trace":
                    body.update(logprobs=True, top_logprobs=PLAN["top_logprobs"])
                barrier.wait(timeout=30)
                start = time.monotonic()
                item = dict(request=digest(body), start_s=start - epoch)
                try:
                    result = client.json("/v1/chat/completions", body)
                    choice = result["choices"][0]
                    message = choice["message"]
                    item.update(text=message.get("content") or "",
                                reasoning=message.get("reasoning_content") or message.get("reasoning") or "",
                                finish=choice["finish_reason"], usage=result.get("usage"))
                    if mode == "trace":
                        item["tokens"] = (choice.get("logprobs") or {}).get("content")
                except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
                    item["error"] = type(exc).__name__
                item["end_s"] = time.monotonic() - epoch
                return item

            batch = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=width) as pool:
                for pos in range(0, len(requests), width):
                    epoch = time.monotonic()
                    barrier = threading.Barrier(width)
                    batch.extend(pool.map(one, requests[pos:pos + width]))
            rows.append(dict(width=width, mode=mode, responses=batch))
    return dict(plan=PLAN, nonce=nonce, model=model, rows=rows)


def challenge(result, raw):
    # Matched --trial values produce identical challenges independent of model aliases.
    return digest(["protocol6", result.get("trial") or hashlib.sha256(raw).hexdigest()])[:32]


def candidate(client, result_bytes, revision, settings):
    result = json.loads(result_bytes)
    return dict(result_sha256=hashlib.sha256(result_bytes).hexdigest(), build_revision=revision,
                execution=disclosure(settings), generation=capture(client, result["model"], challenge(result, result_bytes)))


def validate(record, nonce, model):
    if (not re.fullmatch("[a-f0-9]{32}", nonce) or record["nonce"] != nonce
            or record["model"] != model or record["plan"] != PLAN):
        raise ValueError("generation identity or workload differs")
    rows = iter(record["rows"])
    for width in PLAN["groups"]:
        for mode in ["plain"] * PLAN["repeats"] + ["trace"]:
            row = next(rows, None)
            if not row or row["width"] != width or row["mode"] != mode:
                raise ValueError("missing generation batch")
            for prompt, item in zip(prompts(nonce), row["responses"], strict=True):
                body = dict(prompt, model=model)
                if mode == "trace":
                    body.update(logprobs=True, top_logprobs=PLAN["top_logprobs"])
                if not item.get("error") and not {"text", "finish", "reasoning"} <= item.keys():
                    raise ValueError("missing generation response or error")
                if item["request"] != digest(body) or not 0 <= item["start_s"] <= item["end_s"] < math.inf:
                    raise ValueError("invalid generation exchange")
    if list(rows):
        raise ValueError("unexpected generation batch")


def plain(row):
    if (row.get("error") or row.get("finish") not in ("stop", "length")
            or not isinstance(row.get("text"), str) or not row["text"].strip()
            or row.get("reasoning")):
        return None
    return row["text"].encode()


def trace(row):
    """Use exact token bytes. Never compare distributions after paths diverge."""
    if not plain(row):
        return []
    result = []
    try:
        for token in row["tokens"]:
            prob = {}
            for t in [*token["top_logprobs"], token]:
                if not isinstance(t["bytes"], list) or not -math.inf < t["logprob"] <= 0:
                    return []
                prob[bytes(t["bytes"])] = t["logprob"]
            choice = bytes(token["bytes"])
            if not choice or sum(math.exp(v) for v in prob.values()) > 1.001:
                return []
            result.append((choice, prob))
        if b"".join(t for t, _ in result) != plain(row):
            return []
    except (KeyError, ValueError, TypeError, OverflowError):
        return []
    return result


def agreement(a, b, tokens):
    """Count complete, matching reference tokens up to the first difference."""
    offset = 0
    for i, (token, _) in enumerate(tokens):
        if not a.startswith(token, offset) or not b.startswith(token, offset):
            return i
        offset += len(token)
    return len(tokens)


def compare(candidate, reference):
    """The two ordinary generations determine credit. Traces are diagnostic."""
    profiles = {}
    for width in PLAN["groups"]:
        def batches(record):
            return [r["responses"] for r in record["rows"] if r["width"] == width]
        a, b, logged = batches(candidate)
        x, y, baseline = batches(reference)
        matches, stable, tv, deltas, repeat, parity = [], [], [], [], [], []
        for i, prompt in enumerate(prompts(candidate["nonce"])):
            tokens = trace(baseline[i])
            cap = prompt["max_tokens"]
            if not tokens or len(tokens) > cap or not plain(x[i]) or not plain(y[i]):
                continue
            n = agreement(plain(x[i]), plain(y[i]), tokens)
            if n < max(cap // 2, 0.9 * len(tokens)):
                continue
            stable.append(n)
            first, second = plain(a[i]), plain(b[i])
            if first is None or second is None:
                continue
            repeat.append(first == second)
            matches.append(agreement(first, second, tokens[:n]) / n)
            other = trace(logged[i])
            if not other:
                continue
            parity.append(first == plain(logged[i]))
            for (t, p), (u, q) in zip(tokens[:n], other):
                # Coarsen both distributions to shared observed tokens + residual.
                common = p.keys() & q.keys()
                if common:
                    diff = [math.exp(p[k]) - math.exp(q[k]) for k in common]
                    tv.append((sum(map(abs, diff)) + abs(sum(diff))) / 2)
                if t in q:
                    deltas.append(p[t] - q[t])
                if t != u:
                    break
        def mean(values):
            return round(sum(values) / len(values), 6) if values else None
        expected = len(baseline)
        # A serial fallback or an admission failure cannot establish C4 parity.
        def overlap(batch):
            return all(max(i["start_s"] for i in batch[j:j+width]) <
                       min(i["end_s"] for i in batch[j:j+width])
                       for j in range(0, expected, width))
        concurrent = width == 1 or all(overlap(batch) for batch in (a, b, x, y))
        profiles[str(width)] = dict(stable=len(stable), compared=len(matches), expected=expected,
                                    overlap=concurrent, agreement=mean(matches) if concurrent and len(matches) == expected else None,
                                    repeat=mean(repeat), trace_parity=mean(parity),
                                    shared_tv=mean(tv), delta_nll=mean(deltas), paired_tokens=len(deltas))
    return profiles


def assess(folder, raw, entry, result, reviews=None):
    """Bind supplemental evidence to the exact submission. No self-awarded points."""
    reviews = REVIEWS if reviews is None else reviews
    approved = reviews.get(entry["id"])
    p6 = result.get("protocol", {}).get("version") == 6
    source = folder / "generation.json"
    ref = folder / "generation_reference.json"
    if not source.exists():
        if p6 or approved or ref.exists():
            raise ValueError("missing generation.json")
        return None
    receipt = json.loads(source.read_text())
    if (receipt["result_sha256"] != hashlib.sha256(raw).hexdigest()
            or not re.fullmatch(r"[0-9a-fA-F]{40}|sha256:[0-9a-fA-F]{64}", receipt["build_revision"])
            or (entry.get("build_revision") and receipt["build_revision"] != entry["build_revision"])):
        raise ValueError("generation supplement must match result and build")
    execution = disclosure(receipt["execution"])
    if p6 and execution != result["execution"]:
        raise ValueError("execution profile changed")
    data = receipt["generation"]
    validate(data, challenge(result, raw), result["model"])
    summary = dict(execution=execution, status="awaiting reference",
                   errors=sum(bool(i.get("error")) for r in data["rows"] for i in r["responses"]))
    if not ref.exists():
        if approved:
            raise ValueError("missing reviewed reference")
        return summary
    reference = json.loads(ref.read_text())
    if (reference["candidate"] != digest(receipt) or not reference["revision"].strip()
            or not reference["generation"]["model"].strip()):
        raise ValueError("reference identity mismatch")
    validate(reference["generation"], data["nonce"], reference["generation"]["model"])
    key = digest([entry, receipt, reference])
    if approved and key != approved:
        raise ValueError("generation evidence changed since review")
    profiles = compare(data, reference["generation"])
    summary.update(review_key=key, reference=reference["revision"], profiles=profiles,
                   status="reviewed" if approved else "awaiting review")
    return summary


def evidence(folder, raw, entry, result):
    version = result.get("protocol", {}).get("version")
    data = {"protocol": version}
    generation = assess(folder, raw, entry, result)
    if generation:
        data["generation"] = generation
    if version == 6:
        data["telemetry"] = telemetry_summary(result["telemetry"])
    has_events = all((folder / f"c4-{i}.json").exists() for i in range(1, 4))
    if (version == 6 or has_events) and result["lanes"].get("c4") and not result["errors"].get("c4"):
        data["timeline"] = timeline(folder, result)
    return data


def telemetry_summary(telemetry):
    samples = telemetry["samples"]
    if telemetry["scope"] not in ("runner", "remote") or (telemetry["scope"] == "remote" and samples):
        raise ValueError("invalid observation scope")
    return dict(scope=telemetry["scope"], count=len(samples),
                devices=sorted({s["name"] for s in samples}),
                drivers=sorted({s["driver"] for s in samples}),
                peak_mhz=max((int(s["sm"]) for s in samples if s["sm"].isdigit()), default=None))


def timeline(folder, result):
    # Verify latency summaries against the event stream and expose the
    # distinction between first reasoning, first visible text and stalls.
    timeline = []
    for i in range(1, 4):
        raw_round = json.loads((folder / f"c4-{i}.json").read_text())
        summary = result["lanes"]["c4"][str(i)]
        rows = raw_round["requests"]
        if (len(rows) != 4 or raw_round["wall_s"] != summary["wall_s"]
                or raw_round["complete"] != summary["complete"]):
            raise ValueError("C4 round mismatch")
        if (max(r["end_s"] for r in rows) - min(r["start_s"] for r in rows) != summary["wall_s"]
                or all(r["complete"] for r in rows) != summary["complete"]):
            raise ValueError("C4 wall or completion mismatch")
        starts, visible_starts, tails = [], [], []
        for j, (r, stream) in enumerate(zip(rows, summary["streams"], strict=True)):
            times = [e["s"] for e in r["events"]]
            visible = [e["s"] for e in r["events"] if e["visible"]]
            gaps = [b - a for a, b in zip(visible, visible[1:])]
            if (r["stream"] != j or times != sorted(times)
                    or not j <= r["start_s"] <= r["end_s"]
                    or (times and (times[0] < r["start_s"] or times[-1] > r["end_s"]))
                    or stream["ttft_s"] != (times[0] - r["start_s"] if times else None)
                    or stream["max_visible_gap_s"] != max(gaps, default=None)):
                raise ValueError("C4 timing mismatch")
            starts.append(round(times[0], 3) if times else None)
            visible_starts.append(round(visible[0], 3) if visible else None)
            tails.append(round(max(gaps), 3) if gaps else None)
        timeline.append(dict(first=starts, visible=visible_starts, gaps=tails))
    return timeline


if __name__ == "__main__":
    import argparse
    import os
    import sys
    sys.path.insert(0, str(ROOT / "upstream/rigmark"))
    import bench

    parser = argparse.ArgumentParser(description="Collect a separate trusted reference or print a review digest")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--base-url")
    parser.add_argument("--model")
    parser.add_argument("--revision", help="immutable reference engine and checkpoint revisions")
    parser.add_argument("--review", action="store_true")
    args = parser.parse_args()
    if args.review:
        raw = (args.folder / "result.json").read_bytes()
        entry = json.loads((args.folder / "entry.json").read_text())
        summary = assess(args.folder, raw, entry, json.loads(raw), {})
        if not summary or "review_key" not in summary:
            parser.error("need a candidate and matched reference before review")
        print(json.dumps(summary, indent=2))
        print(json.dumps({entry["id"]: summary["review_key"]}))
    else:
        if not all((args.base_url, args.model, args.revision)):
            parser.error("supply reference --base-url, --model and --revision")
        receipt = json.loads((args.folder / "generation.json").read_text())
        data = receipt["generation"]
        validate(data, data["nonce"], data["model"])
        client = bench.Client(bench.validate_base_url(args.base_url), os.getenv("OPENAI_API_KEY", ""), 300)
        baseline = capture(client, args.model, data["nonce"])
        with (args.folder / "generation_reference.json").open("x") as output:
            json.dump(dict(candidate=digest(receipt), revision=args.revision, generation=baseline),
                      output, allow_nan=False)
