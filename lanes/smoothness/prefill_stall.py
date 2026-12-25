# SPDX-License-Identifier: AGPL-3.0-only
"""Long-prefill interference: what a cold 131K prompt does to running streams and to short new requests.

Only what happened while the long prompt was being read counts:

- The long prompt is the prefill lane's own text, sized to the depth and opened with a new random line.
  If the engine refuses it, counts a different length or reports reused input, the repeat is not valid.
- The clock runs from sending that prompt to its first text. Pauses are taken from the streams that were
  already writing when it was sent, and short requests count only if they were sent before it ended.
- Streams that were not running and short requests that failed stay in the counts, as shares.
"""
import concurrent.futures
import secrets
from statistics import mean, median
import threading
import time

from lanes.context.prefill import check_cold, fit, new_prompt, read_prompt, size_text
from lanes.stream import percentile, stream_chat

SEED = 20261224


def _one_repeat(send, read_long, streams, warmup_s, start_timeout_s, probe_offsets, probe_tokens,
                probe_max_tokens, decode_max_tokens, seed):
    tag = secrets.token_hex(4)  # no request may reuse text that an earlier repeat or run left in a cache
    writing = threading.Semaphore(0)
    prefill_sent, prefill_over = threading.Event(), threading.Event()
    window = {}

    def end_window():
        window.setdefault("end", time.monotonic())
        prefill_over.set()

    def decode_worker(i):
        prompt = (f"Background decode stream {tag}-{i}: write a long numbered technical glossary of networking and "
                  f"GPU systems concepts starting at 1 and continuing without stopping.")
        try:
            return {"stream": i, "error": None, **send(prompt, decode_max_tokens, seed + i, on_first=writing.release)}
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            writing.release()
            return {"stream": i, "error": str(exc)[:200], "timestamps": []}

    def long_worker():
        deadline = time.monotonic() + start_timeout_s
        for _ in range(streams):  # an engine that cannot run them all at once would keep us here
            if not writing.acquire(timeout=max(0.0, deadline - time.monotonic())):
                break
        time.sleep(warmup_s)
        window["start"] = time.monotonic()
        prefill_sent.set()
        try:
            return {**read_long(on_first=end_window), "error": None}
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            return {"ttft_s": None, "prompt_tokens": None, "cached_tokens": None, "error": str(exc)[:300]}
        finally:
            end_window()

    def probe_worker(idx, offset_s):
        prefill_sent.wait()
        prefill_over.wait(timeout=max(0.0, window["start"] + offset_s - time.monotonic()))
        row = {"probe": idx, "offset_s": offset_s, "sent_s": None, "ttft_s": None, "error": None}
        if prefill_over.is_set():
            return row  # the long prompt was already read, so there is nothing left to measure
        pad = " ".join(f"probe-{tag}-{idx}-{j}" for j in range(max(16, probe_tokens // 4)))
        row["sent_s"] = round(time.monotonic() - window["start"], 3)
        try:
            got = send(f"{pad}\nReply with the single word READY.", probe_max_tokens, seed + 50 + idx)
            row.update(ttft_s=got["ttft_s"], error=None if got["ttft_s"] is not None else "no text came back")
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            row["error"] = str(exc)[:200]
        return row

    with concurrent.futures.ThreadPoolExecutor(max_workers=streams + len(probe_offsets) + 1) as pool:
        decode = [pool.submit(decode_worker, i) for i in range(streams)]
        long = pool.submit(long_worker)
        probes = [pool.submit(probe_worker, idx, off) for idx, off in enumerate(probe_offsets)]
        long, decode, probes = long.result(), [f.result() for f in decode], [f.result() for f in probes]

    running = [d["timestamps"] for d in decode
               if d["timestamps"] and d["timestamps"][0] <= window["start"] < d["timestamps"][-1]]
    pauses = [b - a for times in running for a, b in zip(times, times[1:])
              if b >= window["start"] and a <= window["end"]]
    sent = [p for p in probes if p["sent_s"] is not None and p["sent_s"] < window["end"] - window["start"]]
    answered = [p["ttft_s"] for p in sent if p["error"] is None]
    valid = long["error"] is None and bool(running)
    return {
        "valid": valid,
        "why_not": None if valid else long["error"] or "no stream was writing when the long prompt was sent",
        "cold_prefill_ttft_s": long["ttft_s"],
        "cold_prompt_tokens": long["prompt_tokens"],
        "cold_cached_tokens": long["cached_tokens"],
        "decode_streams_running": len(running),
        "decode_errors": [d["error"] for d in decode if d["error"]],
        "decode_p99_stall_s": round(percentile(pauses, 99), 4) if valid else None,
        "decode_max_stall_s": round(max(pauses), 4) if valid else None,
        "decode_overlap_rate": round(len(running) / streams, 4) if valid else 0.0,
        "probes_sent": len(sent),
        "probes_answered": len(answered),
        "probe_answer_rate": round(len(answered) / len(sent), 4) if valid and sent else 0.0,
        "probe_ttfts_s": answered if valid else [],
        "probes": probes,
    }


def run_prefill_stall(base, model, key, context_limit, effort, settings, unit, portable=False):
    """Hold active decode streams while injecting a cold long prompt and short interactive TTFT probes."""
    depth = int(settings.get("prefill_depth", 131072))
    control = settings.get("control", False)
    if not control and context_limit and depth + 64 > context_limit:
        summary = {"skip": f"prefill depth {depth} exceeds context limit {context_limit}"}
        return summary, {"summary": summary, "repeats": []}

    streams = int(settings.get("decode_streams", 16))
    repeats = int(settings.get("repeats", 2))
    timeout = int(settings.get("timeout_s", 900))
    if not control:
        units, template = fit(depth, size_text(base, model, key, unit, effort, portable, timeout))

    def send(prompt, max_tokens, seed, on_first=None):
        return stream_chat(base, model, key, prompt, max_tokens, seed, effort, portable, timeout, on_first)

    def read_long(on_first):
        if control:
            time.sleep(max(settings.get("probe_offsets_s", [7])) + 0.25)
            return {"ttft_s": None, "prompt_tokens": None, "cached_tokens": None}
        row = read_prompt(base, model, key, new_prompt(unit, units), effort, portable, timeout, on_first)
        check_cold(row, depth, template)
        return row

    rows = [{"repeat": rep + 1, **_one_repeat(
        send, read_long, streams, float(settings.get("warmup_s", 3.0)), float(settings.get("start_timeout_s", 30.0)),
        [float(x) for x in settings.get("probe_offsets_s", [1.0, 2.5, 4.0, 5.5, 7.0])],
        int(settings.get("probe_tokens", 500)), int(settings.get("probe_max_tokens", 16)),
        int(settings.get("decode_max_tokens", 2048)), SEED + rep * 100)} for rep in range(repeats)]

    valid = [r for r in rows if r["valid"]]
    probe_ttfts = [t for r in valid for t in r["probe_ttfts_s"]]

    def middle(field, digits=4):
        return round(median(r[field] for r in valid), digits) if valid and valid[0][field] is not None else None

    summary = {
        "decode_streams": streams,
        "prefill_depth": 0 if control else depth,
        "control": control,
        "repeats": repeats,
        "valid_repeats": len(valid),
        "why_not": next((r["why_not"] for r in rows if not r["valid"]), None),
        "decode_p99_stall_s": middle("decode_p99_stall_s"),
        "decode_max_stall_s": middle("decode_max_stall_s"),
        "decode_overlap_rate": round(mean(r["decode_overlap_rate"] for r in rows), 4),
        "probes_sent": sum(r["probes_sent"] for r in rows),
        "probes_answered": sum(r["probes_answered"] for r in rows),
        "probe_answer_rate": round(mean(r["probe_answer_rate"] for r in rows), 4),
        "probe_ttft_p50_s": round(percentile(probe_ttfts, 50), 4) if probe_ttfts else None,
        "probe_ttft_p95_s": round(percentile(probe_ttfts, 95), 4) if probe_ttfts else None,
        "cold_prefill_ttft_s": middle("cold_prefill_ttft_s", 3),
        "cold_prompt_tokens": middle("cold_prompt_tokens", None),
        "cold_verified": bool(valid) and all(type(r["cold_cached_tokens"]) is int for r in valid),
    }
    return summary, {"summary": summary, "repeats": rows}
