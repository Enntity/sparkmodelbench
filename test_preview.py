# SPDX-License-Identifier: AGPL-3.0-only
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
from unittest import mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from preview_card import render
from lanes import ALL_LANES, GROUP_IDS, GROUPS, WORKLOAD_FILES, resolve_lanes
from lanes.context import grade_answer, run_needles
from lanes.concurrency.rewrite import make_file, repeated_share, run_rewrite
from lanes.correctness import measure_fidelity, run_bos_sink
from lanes.correctness.bos_sink import applies, is_document_start, visible_damage
from lanes.energy import SCRIPT, PowerWatch, output_tokens, reading
from lanes.smoothness import capture


class _MockProtocol5Server:
    """Shared lightweight HTTP mock for capability-group unit tests."""

    def __init__(self, ground_centers=None, disable_cache=False, reasoning_only=False,
                 corrupt_partial_prefix=False, corrupt_long_batch=False):
        self.ground_centers = ground_centers or {}
        self.disable_cache = disable_cache
        self.reasoning_only = reasoning_only
        self.corrupt_partial_prefix = corrupt_partial_prefix
        self.corrupt_long_batch = corrupt_long_batch
        self.seen_prefixes = set()
        self.seen_full = set()
        self.seen_lock = threading.Lock()
        self.sample_counter = [0]
        self.captured_requests = []
        self._server = None
        self._thread = None
        self.base = None

    def __enter__(self):
        from leaderboard import capabilities as cap
        import random
        import re

        outer = self

        class MockEndpoint(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                with outer.seen_lock:
                    outer.captured_requests.append((self.path, body))
                if self.path == "/v1/completions":
                    prompt = body.get("prompt")
                    n = len(prompt) if isinstance(prompt, list) else max(8, len(str(prompt)) // 4)
                    self._json({"choices": [{"text": "ok"}], "usage": {"prompt_tokens": n, "completion_tokens": 1}})
                    return

                messages = body.get("messages") or []
                first_content = messages[0].get("content")
                if body.get("stream"):
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    if "tools" in body and any(t["function"]["name"] == "lookup_tags" for t in body["tools"]):
                        code = re.search(r'key "([^"]+)"', first_content).group(1)
                        part1 = {"choices": [{"delta": {"tool_calls": [{"index": 0, "id": "st1", "type": "function",
                                                                        "function": {"name": "lookup_tags", "arguments": '{"key":"' + code + '",'}}]}}]}
                        part2 = {"choices": [{"delta": {"tool_calls": [{"index": 0, "function": {"arguments": '"tags":["alpha","beta"]}'}}]},
                                             "finish_reason": "tool_calls"}]}
                        self.wfile.write(b"data: " + json.dumps(part1).encode() + b"\n\n")
                        self.wfile.flush()
                        self.wfile.write(b"data: " + json.dumps(part2).encode() + b"\n\ndata: [DONE]\n\n")
                        return
                    text = first_content if isinstance(first_content, str) else "ok"
                    temp = body.get("temperature", 0)
                    if temp and temp > 0:
                        with outer.seen_lock:
                            outer.sample_counter[0] += 1
                            out = f"unique proverb variant {outer.sample_counter[0]}"
                    else:
                        out = f"deterministic reply {len(text) % 97}"
                    key_prefix = text[:60]
                    with outer.seen_lock:
                        hit = key_prefix in outer.seen_prefixes
                        outer.seen_prefixes.add(key_prefix)
                    pt = max(64, len(text) // 4)
                    ct = 0 if outer.disable_cache else (pt - 16 if hit else 0)
                    for tok in (out[:10], out[10:]):
                        self.wfile.write(b"data: " + json.dumps({"choices": [{"delta": {"content": tok}}]}).encode() + b"\n\n")
                        self.wfile.flush()
                        time.sleep(0.002)
                    footer = {
                        "choices": [{"delta": {}, "finish_reason": "stop"}],
                        "usage": {"prompt_tokens": pt, "completion_tokens": 32,
                                  "prompt_tokens_details": {"cached_tokens": ct}},
                    }
                    self.wfile.write(b"data: " + json.dumps(footer).encode() + b"\n\ndata: [DONE]\n\n")
                    return

                if "tools" in body and any(t["function"]["name"] == "click" for t in body["tools"]):
                    turn = sum(1 for m in messages if m.get("role") == "assistant")
                    user_txt = messages[0]["content"][0]["text"]
                    tok = re.search(r"exact token (TK\d+)", user_txt).group(1)
                    arng = random.Random(20261224 + 900)
                    _ = f"TK{arng.randint(1000, 9999)}"
                    ccode = f"OK-{arng.randint(1000, 9999)}"
                    ix0, iy0 = arng.randint(140, 320), arng.randint(200, 340)
                    sx0, sy0 = arng.randint(760, 1140), arng.randint(460, 660)
                    extras = []
                    for s_i in range(4):
                        ex0 = 160 + (s_i % 2) * 520 + arng.randint(0, 60)
                        ey0 = 240 + (s_i // 2) * 180 + arng.randint(0, 40)
                        extras.append((ex0, ey0))
                    if turn == 0:
                        call = {"id": "c1", "type": "function", "function": {"name": "click", "arguments": json.dumps({"x": ix0 + 10, "y": iy0 + 10})}}
                    elif turn == 1:
                        call = {"id": "c2", "type": "function", "function": {"name": "type_text", "arguments": json.dumps({"text": tok})}}
                    elif 2 <= turn <= 5:
                        ex0, ey0 = extras[turn - 2]
                        call = {"id": f"ce{turn}", "type": "function", "function": {"name": "click", "arguments": json.dumps({"x": ex0 + 10, "y": ey0 + 10})}}
                    elif turn == 6:
                        call = {"id": "c3", "type": "function", "function": {"name": "click", "arguments": json.dumps({"x": sx0 + 10, "y": sy0 + 10})}}
                    else:
                        call = {"id": "c4", "type": "function", "function": {"name": "finish", "arguments": json.dumps({"code": ccode})}}
                    self._json({"choices": [{"finish_reason": "tool_calls", "message": {"role": "assistant", "content": "", "tool_calls": [call]}}]})
                    return

                if isinstance(first_content, list):
                    txt = first_content[0]["text"]
                    img = first_content[1]["image_url"]["url"]
                    m = re.search(r'labeled "([^"]+)"', txt)
                    if m and (img, m.group(1)) in outer.ground_centers:
                        x, y = outer.ground_centers[(img, m.group(1))]
                        self._json({"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": json.dumps({"x": x, "y": y})}}]})
                        return
                    color = next(c for c in cap.COLORS if cap.image_url(c) == img)
                    self._json({"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": color}}]})
                    return

                msg = {"role": "assistant"}
                if "tools" in body:
                    if len(messages) == 1:
                        key = first_content.split()[4].strip(".")
                        msg["tool_calls"] = [{"id": "t1", "type": "function", "function": {"name": "lookup", "arguments": json.dumps({"key": key})}}]
                    else:
                        msg["content"] = messages[-1]["content"]
                elif "response_format" in body:
                    msg["content"] = json.dumps({"code": first_content.split()[-1]})
                elif "chat_template_kwargs" in body and body["chat_template_kwargs"].get("thinking") is False and first_content.startswith("Reply with exactly "):
                    msg["content"] = first_content.split()[-1].strip(".")
                elif "29 times 17" in first_content:
                    msg.update(content="493", reasoning_content="29*17=493")
                elif "reasoning_effort" in body and "times 13" in first_content:
                    msg.update(content=str(int(first_content.split()[1]) * 13), reasoning_content="ok")
                elif first_content.startswith("Remember"):
                    msg["content"] = "OK" if len(messages) == 1 else first_content.split()[1][:-1]
                elif first_content.startswith("Reply with exactly "):
                    msg["content"] = first_content.split()[-1]
                else:
                    sig = hashlib.sha256(first_content.encode()).hexdigest()[:12]
                    if outer.reasoning_only:
                        msg["content"] = ""
                        msg["reasoning_content"] = f"thought-{sig}"
                    else:
                        msg["content"] = f"exact-{sig}"

                key_prefix = first_content[:60]
                with outer.seen_lock:
                    full_hit = first_content in outer.seen_full
                    prefix_hit = key_prefix in outer.seen_prefixes
                    outer.seen_prefixes.add(key_prefix)
                    outer.seen_full.add(first_content)
                cached = 0 if outer.disable_cache else (119 if full_hit else (100 if prefix_hit else 0))
                if outer.corrupt_partial_prefix and prefix_hit and not full_hit and "Continuation addendum" in first_content:
                    msg["content"] = msg.get("content", "") + "-partial-drift"
                if outer.corrupt_long_batch and not full_hit and "Batch prefill task" in first_content:
                    msg["content"] = msg.get("content", "") + "-batch-drift"
                self._json({
                    "choices": [{"finish_reason": "stop", "message": msg}],
                    "usage": {"prompt_tokens": 120, "completion_tokens": 12,
                              "prompt_tokens_details": {"cached_tokens": cached}},
                })

            def _json(self, obj):
                raw = json.dumps(obj).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        class Server(ThreadingHTTPServer):
            request_queue_size = 128

        self._server = Server(("127.0.0.1", 0), MockEndpoint)
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        self.base = f"http://127.0.0.1:{self._server.server_port}"
        return self

    def __exit__(self, *args):
        self._server.shutdown()
        self._server.server_close()
        self._thread.join()


class _StallServer:
    """An engine that streams slowly enough to be interrupted, and misbehaves on request."""

    long_chars, piece_s = 9000, 0.02  # what counts as the long prompt, and the time per piece of a decode stream

    def __init__(self, first_text_s=0.0, long_s=0.0, long_blocks=False, refuse_long=False, refuse_after=0,
                 refuse_decode=False, refuse_probes=False, refuse_one_probe=False, hang_probes=False, seats=None, count_long=None,
                 cached_long=0, reasoning=0, freeze_s=0.0):
        self.first_text_s, self.freeze_s, self.reasoning = first_text_s, freeze_s, reasoning
        self.long_s, self.long_blocks, self.count_long, self.cached_long = long_s, long_blocks, count_long, cached_long
        self.refuse_long, self.refuse_after = refuse_long, refuse_after
        self.refuse = {"decode": refuse_decode, "probe": refuse_probes}
        self.refuse_one_probe, self.hang_probes = refuse_one_probe, hang_probes
        self.seats = threading.Semaphore(seats) if seats else None
        self.free = threading.Event()
        self.free.set()
        self.closing = threading.Event()
        self.lock = threading.Lock()
        self.now = self.most_at_once = self.long_seen = 0

    def __enter__(self):
        outer = self

        class Endpoint(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                prompt = body["messages"][0]["content"]
                kind = ("long" if len(prompt) > outer.long_chars else "decode" if prompt.startswith("Background decode")
                        else "probe" if prompt.startswith("probe-") else "other")
                with outer.lock:
                    outer.now += 1
                    outer.most_at_once = max(outer.most_at_once, outer.now)
                    outer.long_seen += kind == "long"
                    refuse = outer.refuse.get(kind) or (kind == "long" and outer.refuse_long
                                                        and outer.long_seen > outer.refuse_after)
                    if kind == "probe" and outer.refuse_one_probe:
                        refuse, outer.refuse_one_probe = True, False
                try:
                    if refuse:
                        raw = b'{"error": "prompt is too long"}'
                        self.send_response(400)
                        self.send_header("Content-Length", str(len(raw)))
                        self.end_headers()
                        self.wfile.write(raw)
                        return
                    if kind == "probe" and outer.hang_probes:
                        outer.closing.wait(5)
                        return
                    self.stream(kind, prompt, body["max_tokens"])
                except OSError:
                    pass
                finally:
                    with outer.lock:
                        outer.now -= 1

            def stream(self, kind, prompt, max_tokens):
                seat = outer.seats if kind == "decode" else None
                if seat:
                    seat.acquire()
                try:
                    self.send_response(200)
                    self.end_headers()
                    if kind == "long":
                        if outer.long_blocks:
                            outer.free.clear()
                        time.sleep(outer.long_s)
                        outer.free.set()
                    time.sleep(outer.first_text_s)
                    for i in range(max_tokens if kind == "decode" else min(max_tokens, 4)):
                        if kind == "decode":
                            outer.free.wait(5)
                            time.sleep(outer.piece_s)
                        elif i == outer.reasoning:
                            time.sleep(outer.freeze_s)
                        field = "reasoning_content" if i < outer.reasoning else "content"
                        self.event({"choices": [{"delta": {field: "x "}}]})
                    tokens = len(prompt.split())
                    if kind == "long" and outer.count_long:
                        tokens = outer.count_long
                    self.event({"choices": [{"delta": {}, "finish_reason": "length"}], "usage": {
                        "prompt_tokens": tokens, "completion_tokens": 4,
                        "prompt_tokens_details": {"cached_tokens": outer.cached_long if kind == "long" else 0}}})
                    self.wfile.write(b"data: [DONE]\n\n")
                finally:
                    if seat:
                        seat.release()

            def event(self, obj):
                self.wfile.write(b"data: " + json.dumps(obj).encode() + b"\n\n")
                self.wfile.flush()

            def log_message(self, *args):
                pass

        class Server(ThreadingHTTPServer):
            request_queue_size = 512
            daemon_threads = True
            block_on_close = False

        self._server = Server(("127.0.0.1", 0), Endpoint)
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self._server.server_port}"
        return self

    def __exit__(self, *args):
        self.closing.set()
        self._server.shutdown()
        self._server.server_close()


def _assert_explicit_controls(tc, captured_requests):
    chat_reqs = [b for p, b in captured_requests if p == "/v1/chat/completions"]
    tc.assertTrue(len(chat_reqs) > 0)
    for req in chat_reqs:
        for field in ("temperature", "top_p", "presence_penalty", "frequency_penalty", "seed"):
            tc.assertIn(field, req)
        ctk = req.get("chat_template_kwargs") or {}
        tc.assertIn("thinking", ctk)
        tc.assertIn("enable_thinking", ctk)
        tc.assertEqual(ctk["thinking"], ctk["enable_thinking"])
        if ctk["thinking"] is False:
            tc.assertNotIn("reasoning_effort", req)
        else:
            tc.assertIn("reasoning_effort", req)


class RequestControlsTest(unittest.TestCase):
    def test_explicit_chat_params_and_rigmark_extra_body_invariants(self):
        from lanes.controls import chat_params, rigmark_extra_body

        portable = chat_params(thinking=False, portable=True, temperature=1)
        self.assertNotIn("presence_penalty", portable)
        self.assertNotIn("seed", portable)
        self.assertIn("seed", chat_params(thinking=True, portable=True))
        thinking_on = chat_params(effort="low", thinking=True, temperature=0.0, seed=7)
        self.assertEqual(thinking_on["reasoning_effort"], "low")
        self.assertEqual(thinking_on["chat_template_kwargs"], {"thinking": True, "enable_thinking": True})
        self.assertEqual(thinking_on["top_p"], 1.0)
        self.assertEqual(thinking_on["presence_penalty"], 0.0)
        self.assertEqual(thinking_on["frequency_penalty"], 0.0)

        thinking_off = chat_params(effort="high", thinking=False, temperature=0.0, seed=7)
        self.assertNotIn("reasoning_effort", thinking_off)
        self.assertEqual(thinking_off["chat_template_kwargs"], {"thinking": False, "enable_thinking": False})

        extra = rigmark_extra_body("low", portable=False)
        self.assertNotIn("top_p", extra)
        self.assertNotIn("temperature", extra)
        self.assertEqual(extra["reasoning_effort"], "low")
        self.assertEqual(extra["chat_template_kwargs"], {"thinking": True, "enable_thinking": True})


class CorrectnessGroupTest(unittest.TestCase):
    """Group 1: Correctness & Fidelity (determinism, stock sampling, temp=0 contract)."""

    def test_determinism_batch_and_prefix_invariance(self):
        from lanes.correctness import run_determinism

        cfg = {
            "prompts": 2, "long_batch_prompts": 2, "long_batch_tokens": 512,
            "batch_size": 6, "prefix_tokens": 512, "partial_tail_tokens": 256, "max_tokens": 64,
        }
        with _MockProtocol5Server() as srv:
            det_sum, det_raw = run_determinism(srv.base, "test", "", "low", cfg)
            _assert_explicit_controls(self, srv.captured_requests)
        self.assertTrue(det_sum["batch_invariant"])
        self.assertTrue(det_sum["prefix_cache_verified"])
        self.assertEqual(det_sum["repeat_exact_rate"], 1.0)
        self.assertEqual(det_sum["batch_invariant_passed"], 4)
        self.assertEqual(det_sum["batch_invariant_total"], 4)
        self.assertEqual(det_sum["long_batch_invariant_passed"], 2)
        self.assertEqual(det_sum["long_batch_invariant_total"], 2)
        self.assertEqual(det_sum["prefix_invariant_passed"], 4)
        self.assertEqual(det_sum["prefix_invariant_total"], 4)
        self.assertEqual(det_sum["partial_prefix_invariant_passed"], 2)
        self.assertEqual(det_sum["partial_prefix_invariant_total"], 2)
        self.assertEqual(det_sum["prefix_invariant_rate"], 1.0)
        self.assertTrue(all(c["cold_in_batch"] for c in det_raw["long_batch_cases"]))
        self.assertTrue(all(c["partial_hit_verified"] and c["full_hit_verified"] for c in det_raw["partial_prefix_cases"]))

        self.assertEqual(det_sum["outcomes"]["prefix"]["same"], 4)

        # An engine reporting cached_tokens=0 cannot pass prefix invariance, but nothing it sent was a mismatch either.
        with _MockProtocol5Server(disable_cache=True) as srv:
            no_cache_sum, _ = run_determinism(srv.base, "test", "", "low", cfg)
        self.assertFalse(no_cache_sum["prefix_cache_verified"])
        self.assertIsNone(no_cache_sum["prefix_invariant_rate"])
        self.assertEqual(no_cache_sum["prefix_invariant_passed"], 0)
        self.assertEqual(no_cache_sum["outcomes"]["prefix"]["unverified"], 4)
        self.assertEqual(no_cache_sum["outcomes"]["prefix"]["answer changed"], 0)
        self.assertIsNone(no_cache_sum["batch_invariant"])
        self.assertEqual(no_cache_sum["batch_invariant_rate"], 1.0)

        # Partial-prefix + uncached-tail drift must be caught even when full-prefix replay passes.
        with _MockProtocol5Server(corrupt_partial_prefix=True) as srv:
            pp_drift_sum, pp_drift_raw = run_determinism(srv.base, "test", "", "low", cfg)
        self.assertEqual(pp_drift_sum["outcomes"]["prefix"]["answer changed"], 2)
        case = pp_drift_raw["partial_prefix_cases"][0]
        self.assertEqual((case["reasoning_same"], case["answer_same"]), (True, False))
        self.assertEqual(case["differs_at"], {"part": "answer", "character": len("exact-") + 12})
        self.assertEqual(pp_drift_sum["full_prefix_invariant_passed"], 2)
        self.assertEqual(pp_drift_sum["partial_prefix_invariant_passed"], 0)
        self.assertEqual(pp_drift_sum["prefix_invariant_rate"], 0.5)
        self.assertFalse(pp_drift_sum["batch_invariant"])

        # Cold long-prefill drift inside a busy mixed batch must be caught even when short decode probes match.
        with _MockProtocol5Server(corrupt_long_batch=True) as srv:
            lb_drift_sum, _ = run_determinism(srv.base, "test", "", "low", cfg)
        self.assertEqual(lb_drift_sum["short_batch_invariant_passed"], 2)
        self.assertEqual(lb_drift_sum["long_batch_invariant_passed"], 0)
        self.assertEqual(lb_drift_sum["batch_invariant_rate"], 0.5)
        self.assertFalse(lb_drift_sum["batch_invariant"])

        # Reasoning-only output (thinking past max_tokens) still counts as valid deterministic output.
        with _MockProtocol5Server(reasoning_only=True) as srv:
            ro_sum, _ = run_determinism(srv.base, "test", "", "low", cfg)
        self.assertTrue(ro_sum["batch_invariant"])
        self.assertEqual(ro_sum["repeat_exact_rate"], 1.0)

    def test_a_changed_reasoning_trace_is_not_called_a_changed_answer(self):
        from lanes.correctness.determinism import _compare, _rate, _tally

        def reply(reasoning, content):
            return {"reasoning": reasoning, "content": content}

        first = reply("think it over", "42")
        for second, verified, outcome, differs_at in (
                (reply("think it over", "42"), True, "same", None),
                (reply("think again", "42"), True, "reasoning changed", {"part": "reasoning", "character": 6}),
                (reply("think it over", "421"), True, "answer changed", {"part": "answer", "character": 2}),
                (reply("think again", "7"), True, "answer changed", {"part": "reasoning", "character": 6}),
                (reply("think it over", "42"), False, "unverified", None),
                (None, True, "failed", None)):
            row = _compare(first, second, verified)
            self.assertEqual((row["outcome"], row["differs_at"]), (outcome, differs_at))
        self.assertEqual(_compare(reply("", ""), reply("", ""))["outcome"], "failed")
        cases = [{"outcome": o} for o in ("same", "same", "answer changed", "unverified")]
        self.assertEqual(_rate(_tally(cases)), 0.6667)
        self.assertIsNone(_rate(_tally(cases[3:])))

    def test_stock_sampling_temp0_repeat_and_gaps(self):
        from lanes.correctness import run_sampling

        with _MockProtocol5Server() as srv:
            smp_sum, _ = run_sampling(srv.base, "test", "", "low", {
                "temperature": 1.0, "top_p": 1.0, "seed": 20261224, "decode_runs": 1, "decode_cap": 32,
                "concurrency_levels": [1, 4], "concurrency_output": 32, "rounds": 1,
            })
            _assert_explicit_controls(self, srv.captured_requests)
        self.assertTrue(smp_sum["temp0_repeats"])
        self.assertTrue(smp_sum["sampled_diverse"])
        self.assertIsNotNone(smp_sum["gap_p99_ms"])
        self.assertIn("4", smp_sum["concurrency"])


class AgentsGroupTest(unittest.TestCase):
    """Group 2: Agents & Computer Use (1080p/1440p UI grounding, 8-screen GUI wizard, concurrent vision)."""

    def test_computer_use_grounding_wizard_and_concurrent_vision(self):
        from lanes.agents.computer_use import _make_grounding_case, _parse_coords, run_computer_use
        import random

        self.assertEqual(_parse_coords('{"x": 500, "y": 300}', 1920, 1080), (500, 300))
        self.assertEqual(_parse_coords("(0.5, 0.5)", 1920, 1080), (960, 540))

        ground_centers = {}
        rng_g = random.Random(20261224)
        for idx in range(2):
            w, h = (800, 450) if (idx % 2 == 1) else (640, 360)
            c = _make_grounding_case(rng_g, w, h, idx)
            x0, y0, x1, y1 = c["bbox"]
            ground_centers[(c["image_url"], c["target_label"])] = ((x0 + x1) // 2, (y0 + y1) // 2)
        rng_c = random.Random(20261224 + 1800)
        for idx in range(2):
            c = _make_grounding_case(rng_c, 640, 360, idx)
            x0, y0, x1, y1 = c["bbox"]
            ground_centers[(c["image_url"], c["target_label"])] = ((x0 + x1) // 2, (y0 + y1) // 2)

        with _MockProtocol5Server(ground_centers) as srv:
            cu_sum, cu_raw = run_computer_use(srv.base, "test", "", "low", {
                "resolution": [640, 360], "high_res": [800, 450], "grounding_tasks": 2,
                "agent_tasks": 1, "agent_steps": 8, "concurrent_images": 2,
                "max_tokens": 128, "max_turns": 12, "seed": 20261224,
            })
            _assert_explicit_controls(self, srv.captured_requests)
        self.assertEqual(cu_sum["grounding_passed"], 2)
        self.assertEqual(cu_sum["agent_passed"], 1)
        self.assertEqual(cu_raw["agent"]["cases"][0]["screenshots"], 8)
        self.assertEqual(cu_sum["concurrent_passed"], 2)
        self.assertEqual(cu_sum["pass_rate"], 1.0)


class SmoothnessGroupTest(unittest.TestCase):
    """Group 3: Pacing & Smoothness (Poisson stream gaps/goodput/fairness and 131K prefill tail stalls)."""

    def test_poisson_pacing(self):
        from lanes.smoothness import run_pacing

        with _MockProtocol5Server() as srv:
            pc_sum, _ = run_pacing(srv.base, "test", "", "low", {
                "rate_rps": 25.0, "warmup_s": 0.02, "duration_s": 0.15, "long_share": 0.3,
                "long_tokens": 256, "output": 32, "slo_ttft_s": 2.0, "slo_gap_p99_ms": 100.0, "seed": 20261224,
            })
            _assert_explicit_controls(self, srv.captured_requests)
        self.assertGreater(pc_sum["measured_requests"], 0)
        self.assertEqual(pc_sum["goodput_rate"], 1.0)
        self.assertIsNotNone(pc_sum["gap_p99_ms"])
        self.assertGreater(pc_sum["fairness"], 0.0)

    def test_a_slow_engine_gets_every_request_on_schedule(self):
        """With a cap on client threads, requests waited here and the engine was never charged for it."""
        from lanes.smoothness import run_pacing

        with _StallServer(first_text_s=0.8) as srv:
            summary, raw = run_pacing(srv.base, "m", "", "low", {
                "rate_rps": 400.0, "warmup_s": 0.0, "duration_s": 0.3, "long_share": 0.0, "output": 8, "seed": 1})
        self.assertGreater(len(raw["requests"]), 64)
        self.assertGreater(srv.most_at_once, 64)
        self.assertLess(summary["max_send_delay_s"], 0.6)
        self.assertTrue(all(r["sent_s"] >= r["scheduled_s"] for r in raw["requests"]))
        self.assertEqual(summary["goodput_rate"], 1.0)

    def test_pauses_are_counted_per_request_and_answers_apart_from_reasoning(self):
        from lanes.smoothness import run_pacing

        plan = {"rate_rps": 40.0, "warmup_s": 0.0, "duration_s": 0.2, "long_share": 0.0, "output": 8, "seed": 1,
                "long_pause_s": 0.3}
        with _StallServer(reasoning=2, freeze_s=0.6) as srv:
            frozen, _ = run_pacing(srv.base, "m", "", "low", plan)
        with _StallServer(reasoning=2) as srv:
            smooth, _ = run_pacing(srv.base, "m", "", "low", plan)
        self.assertEqual((frozen["long_pause_share"], smooth["long_pause_share"]), (1.0, 0.0))
        self.assertGreater(frozen["answer_ttft_p95_s"], frozen["ttft_p95_s"] + 0.3)  # the freeze ends the reasoning
        self.assertGreater(frozen["gap_p99_ms"], 590)
        self.assertLess(frozen["answer_gap_p99_ms"], 300)

    UNIT = "word " * 24

    def stall(self, repeats=1, **server):
        from lanes.smoothness import run_prefill_stall

        plan = {"decode_streams": 4, "prefill_depth": 4096, "probe_offsets_s": [0.05, 0.1, 5.0], "probe_tokens": 64,
                "probe_max_tokens": 4, "decode_max_tokens": 60, "warmup_s": 0.05, "start_timeout_s": 0.5,
                "repeats": repeats, "timeout_s": 2}
        with _StallServer(**server) as srv:
            summary, raw = run_prefill_stall(srv.base, "m", "", 131072, "low", plan, self.UNIT)
        return summary, raw

    def test_control_sends_probes_without_sizing_or_injecting_a_prompt(self):
        from lanes.smoothness import run_prefill_stall
        with _StallServer(refuse_long=True) as srv:
            summary, _ = run_prefill_stall(srv.base, "m", "", 1024, "low", {
                "control": True, "decode_streams": 2, "probe_offsets_s": [0.05],
                "warmup_s": 0.05, "start_timeout_s": 0.5, "decode_max_tokens": 60,
                "repeats": 1, "timeout_s": 2}, self.UNIT)
        self.assertEqual(summary["probes_answered"], 1)
        self.assertTrue(summary["control"])
        self.assertIsNone(summary["cold_prefill_ttft_s"])
        self.assertFalse(summary["cold_verified"])

    def test_a_long_prompt_beside_running_streams_is_measured(self):
        summary, raw = self.stall(long_s=0.4)
        self.assertEqual((summary["valid_repeats"], summary["decode_overlap_rate"]), (1, 1.0), raw)
        self.assertTrue(0.98 * 4096 <= summary["cold_prompt_tokens"] <= 4096)
        self.assertTrue(summary["cold_verified"])
        self.assertEqual((summary["probes_sent"], summary["probes_answered"]), (2, 2))  # the third comes too late
        self.assertIsNone(raw["repeats"][0]["probes"][2]["sent_s"])

    def test_streams_that_freeze_while_the_long_prompt_is_read_are_measured(self):
        summary, _ = self.stall(long_s=0.6, long_blocks=True)
        self.assertGreater(summary["decode_p99_stall_s"], 0.5)

    def test_a_refused_long_prompt_earns_nothing(self):
        summary, raw = self.stall(refuse_long=True)
        self.assertEqual(summary["valid_repeats"], 0)
        self.assertIn("400", summary["why_not"])
        self.assertIn("too long", summary["why_not"])
        self.assertIsNone(summary["decode_p99_stall_s"])
        self.assertEqual(summary["probes_sent"], 0)
        self.assertEqual(self.stall(refuse_long=True, long_s=0.4, refuse_after=1, repeats=2)[0]["valid_repeats"], 1)

    def test_a_shortened_or_reused_long_prompt_earns_nothing(self):
        for server, reason in (({"count_long": 1000}, "1000 tokens"), ({"cached_long": 3000}, "3000 reused")):
            summary, _ = self.stall(long_s=0.3, **server)
            self.assertEqual(summary["valid_repeats"], 0)
            self.assertIn(reason, summary["why_not"])

    def test_no_running_stream_means_no_result(self):
        summary, _ = self.stall(long_s=0.3, refuse_decode=True)
        self.assertEqual((summary["valid_repeats"], summary["decode_overlap_rate"]), (0, 0.0))
        self.assertIn("no stream was writing", summary["why_not"])

    def test_streams_the_engine_queued_and_probes_it_failed_remain_visible(self):
        summary, _ = self.stall(long_s=0.6, seats=2)
        self.assertEqual(summary["decode_overlap_rate"], 0.5)
        summary, _ = self.stall(long_s=0.6, refuse_one_probe=True)
        self.assertEqual((summary["probes_answered"], summary["probe_answer_rate"]), (1, 0.5))
        self.assertIsNotNone(summary["probe_ttft_p50_s"])  # a fast answer to the other one must not hide the failure
        for server in ({"refuse_probes": True}, {"hang_probes": True}):
            summary, raw = self.stall(long_s=0.6, **server)
            self.assertEqual((summary["probes_sent"], summary["probes_answered"]), (2, 0), raw)
            self.assertIsNone(summary["probe_ttft_p50_s"])


class ConcurrencyGroupTest(unittest.TestCase):
    """Group 4: Concurrency & Throughput (multi-turn long-context sessions + stream gaps/fairness)."""

    def test_multi_turn_sessions_and_fairness(self):
        from lanes.concurrency import run_sessions

        with _MockProtocol5Server() as srv:
            sess_sum, _ = run_sessions(srv.base, "test", "", "low", {
                "levels": [4, 8], "prompt_tokens_target": 256, "turns": 2, "output": 32, "rounds": 1, "seed": 20261224,
            })
            _assert_explicit_controls(self, srv.captured_requests)
        self.assertEqual(sess_sum["4"]["completion_rate"], 1.0)
        self.assertEqual(sess_sum["8"]["completion_rate"], 1.0)
        self.assertIsNotNone(sess_sum["8"]["gap_p99_ms"])
        self.assertGreater(sess_sum["8"]["fairness"], 0.0)


class PrefillTest(unittest.TestCase):
    """Group 5: prefill needs only the chat route, and is timed here."""

    UNIT = json.loads((Path(__file__).resolve().parent / "upstream/rigmark/prompts.json").read_text())["prefill_unit"]

    def lane(self, *replies, depth=8192, sizing=(25.0, 40)):
        """Run one pair against canned replies: (prompt tokens, cached tokens, seconds to first text)."""
        from lanes.context import prefill
        rows = [dict(ttft_s=t, wall_s=1.0, usage={"prompt_tokens": n, "prompt_tokens_details": {"cached_tokens": c}})
                for n, c, t in replies]
        with mock.patch.object(prefill, "stream_chat", side_effect=rows) as sent:
            summary, raw = prefill.run_prefill("http://x", "m", "", self.UNIT, depth, 1, sizing)
        return summary, raw, [call.args[3] for call in sent.call_args_list]

    def test_uses_only_the_chat_route_and_our_clock(self):
        from lanes.context import run_prefill, size_text
        for portable in (False, True):
            with _MockProtocol5Server() as srv:
                sizing = size_text(srv.base, "test", "", self.UNIT, portable=portable)
                summary, raw = run_prefill(srv.base, "test", "", self.UNIT, 8192, 3, sizing, portable=portable)
            self.assertEqual({path for path, _ in srv.captured_requests}, {"/v1/chat/completions"})
            self.assertEqual(len(srv.captured_requests), 8)
            for _, body in srv.captured_requests:
                self.assertFalse({"cache_salt", "ignore_eos", "add_special_tokens", "prompt"} & set(body))
            sent = [body["messages"][0]["content"] for _, body in srv.captured_requests[2:]]
            self.assertEqual((sent[0::2], len(set(sent))), (sent[1::2], 3))  # each prompt twice in a row, never again
            self.assertEqual(len({text[:16] for text in sent}), 3)
            self.assertTrue(8028 <= summary["prompt_tokens"] <= 8192, summary)
            self.assertEqual(summary["cold"]["cached_tokens"], [0, 0, 0])
            self.assertGreater(min(summary["warm_replay"]["cached_tokens"]), 8000)
            self.assertGreater(summary["cold"]["ttft_s"], 0)
            self.assertEqual(len(raw["cold"]), 3)

    def test_speed_uses_our_time_and_the_same_text_for_the_same_tokenizer(self):
        summary, raw, sent = self.lane((8140, 0, 2.0), (8140, 8128, 0.1))
        self.assertEqual((summary["cold"]["tokens_s"], summary["warm_replay"]["tokens_s"]), (4070.0, 81400.0))
        again = self.lane((8140, 0, 1.0), (8140, 8128, 0.1))[2]
        self.assertEqual(sent[0][32:], again[0][32:])
        self.assertNotEqual(sent[0][:32], again[0][:32])

    def test_prompts_fit_every_depth_whatever_the_random_line_costs(self):
        from lanes.context import prefill
        unit, seen = self.UNIT, []

        def engine(base, model, key, prompt, *args, **options):
            opening = prompt.split("\n", 1)[0]
            tokens = 12 + len(re.findall(r"[a-f]{1,2}|[0-9]{1,3}", opening)) + 25 * prompt.count(unit) + 9
            seen.append(prompt)
            return dict(ttft_s=1.0, wall_s=1.0, usage={"prompt_tokens": tokens})

        with mock.patch.object(prefill, "stream_chat", side_effect=engine):
            for _ in range(20):
                sizing = prefill.size_text("http://x", "m", "", unit)
                self.assertEqual(sizing[0], 25)
                for depth in (8192, 32768, 1048576):
                    summary, _ = prefill.run_prefill("http://x", "m", "", unit, depth, 1, sizing)
                    self.assertTrue(0.99 * depth <= summary["prompt_tokens"] <= depth, summary)
        self.assertEqual(seen[0][:32], seen[1][:32])

    def test_refuses_reused_shortened_or_uncounted_prompts(self):
        self.lane((8140, 40, 2.0), (8140, 8128, 0.1))  # the chat template alone may be reused
        for reply, why in (((8140, 41, 2.0), "reported 41 reused tokens"), ((4096, 0, 2.0), "counted 4096 tokens"),
                           ((8193, 0, 2.0), "counted 8193 tokens"), ((None, 0, 2.0), "did not report prompt_tokens"),
                           ((8140, 0, None), "no text came back")):
            with self.assertRaisesRegex(RuntimeError, why):
                self.lane(reply)

    def test_an_http_error_says_what_the_engine_answered(self):
        from lanes.context import size_text
        class Refuse(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(400); self.end_headers()
                self.wfile.write(b'{"error": "stream_options is not supported"}')
            def log_message(self, *args):
                pass
        server = ThreadingHTTPServer(("127.0.0.1", 0), Refuse)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        try:
            with self.assertRaisesRegex(RuntimeError, "/v1/chat/completions: HTTP Error 400.*stream_options is not supported"):
                size_text(f"http://127.0.0.1:{server.server_port}", "m", "", self.UNIT)
        finally:
            server.shutdown(); server.server_close(); thread.join()


class ContextGroupTest(unittest.TestCase):
    """Group 5: Long Context & KV Cache (multi-session KV retention & exact cold-vs-replay parity)."""

    def test_kv_retention_and_exact_replay_parity(self):
        from lanes.context import run_kv_retention

        with _MockProtocol5Server() as srv:
            kv_sum, kv_raw = run_kv_retention(srv.base, "test", "", 131072, "low", {
                "sessions": 6, "session_tokens": 256, "replay_sessions": 2, "warm_concurrency": 2,
                "output": 16, "verify_exact_replay": True, "seed": 20261224,
            })
            _assert_explicit_controls(self, srv.captured_requests)
            filler_reqs = [b for p, b in srv.captured_requests if p == "/v1/chat/completions" and b["max_tokens"] == 1]
        self.assertEqual(len(filler_reqs), 4)
        self.assertGreater(kv_sum["cache_hit_rate"], 0.5)
        self.assertEqual(kv_sum["exact_replay_rate"], 1.0)

        # Loophole closed: 0% cache retention cannot claim exact replay parity.
        with _MockProtocol5Server(disable_cache=True) as srv:
            miss_sum, _ = run_kv_retention(srv.base, "test", "", 131072, "low", {
                "sessions": 4, "session_tokens": 256, "replay_sessions": 2, "warm_concurrency": 2,
                "output": 16, "verify_exact_replay": True, "seed": 20261224,
            })
        self.assertEqual(miss_sum["cache_hit_rate"], 0.0)
        self.assertEqual(miss_sum["exact_replay_rate"], 0.0)


class ComplianceGroupTest(unittest.TestCase):
    """Group 6: API & Feature Compliance (all 11 live capability probes incl. streaming_tools)."""

    def test_all_eleven_live_compliance_checks(self):
        from lanes.compliance import run_compliance

        sys.path.insert(0, str(Path(__file__).resolve().parent / "upstream/rigmark"))
        import bench

        with _MockProtocol5Server() as srv:
            client = bench.Client(srv.base, "", 60)
            cmp_sum, _ = run_compliance(client, "test", 128, [
                "text", "chat", "tools", "streaming_tools", "reasoning", "thinking_toggle",
                "vision", "context", "structured", "completions", "cached_tokens",
            ], base=srv.base, effort="low")
            _assert_explicit_controls(self, srv.captured_requests)
        self.assertEqual(cmp_sum["passed"], 11)
        self.assertEqual(cmp_sum["total"], 11)
        self.assertTrue(cmp_sum["checks"]["streaming_tools"])


class GroupingTest(unittest.TestCase):
    """Cross-cutting: 6-group registry, --group CLI selection, and grouped CARD.md."""

    def test_groups_match_protocol_and_resolve_lanes(self):
        root = Path(__file__).resolve().parent
        plan = json.loads((root / "preview.json").read_text())
        self.assertEqual(tuple(plan["groups"].keys()), GROUP_IDS)
        for g in GROUPS:
            pg = plan["groups"][g["id"]]
            self.assertEqual(tuple(pg["lanes"]), g["lanes"])
            self.assertEqual(pg["label"], g["label"])
        for rel in WORKLOAD_FILES:
            self.assertTrue((root / rel).is_file(), rel)

        self.assertEqual(resolve_lanes(), ALL_LANES)
        self.assertEqual(resolve_lanes(groups=["smoothness"]), ["pacing", "prefill_stall", "c4"])
        self.assertEqual(
            resolve_lanes(groups=["agents", "compliance"], lanes=["determinism"]),
            ["quality", "computer_use", "compliance", "determinism"],
        )
        with self.assertRaises(ValueError):
            resolve_lanes(lanes=["decode", "decode"])
        with self.assertRaises(ValueError):
            resolve_lanes(groups=["agents", "agents"])

        help_text = subprocess.run([sys.executable, root / "run_preview.py", "--help"], capture_output=True, text=True).stdout
        self.assertIn("--group", help_text)
        for gid in GROUP_IDS:
            self.assertIn(gid, help_text)

class BosSinkTest(unittest.TestCase):
    """DeepSeek-V4.1's BOS sink. Distributions and replies are recorded ones (christopherowen/spark-ds41f#1420)."""

    def top(self, *pairs):
        return [{"token": token, "logprob": logprob} for token, logprob in pairs]

    def test_the_document_start_distribution_is_recognised(self):
        for sunk in ((("\n", -2.51), ("<", -3.20), ("#", -3.32), ("\n\n", -3.89), ("##", -3.94)),
                     (("\n", -2.69), ("<", -3.59), ("#", -3.60), (" ", -4.02), ("\n\n", -4.07)),
                     (("\u010a", -2.37), ("#", -2.77), ("<", -2.97)),
                     (("#", -1.59), ("\n", -2.33), ("##", -2.95), ("<", -3.38), ("The", -3.80))):
            self.assertTrue(is_document_start(self.top(*sunk)), sunk)
        for clean in ((("\n", -0.02), ("<", -5.0), ("#", -6.0)), ((" help", -1.9), (" assist", -2.0), ("\n", -4.0)),
                      (("```", -0.03), ("#", -4.03), ("Here", -4.90)), ()):
            self.assertFalse(is_document_start(self.top(*clean)), clean)

    def test_visible_damage_marks_recorded_breaks_and_no_clean_reply(self):
        for answer, reasoning, mark in (
                ("You're welcome! Let me know if there\n there's anything else.", "", "broken line"),
                ("Hello! How may I\nI assist you today?", "", "broken line"),
                ("Hey!", "this is the\n first message. I should", "broken line"),
                ("Hi! \U0001f44b How can\n", "", "cut off"),
                ("Hello! How may I\u6a21\u5757\u5316", "", "other script"),
                ("How may I <ds_safety>[", "", "control text")):
            self.assertEqual(visible_damage(answer, reasoning, "stop"), [mark], answer)
        for answer in ("Hello! How's your day going?", "Hi! \U0001f44b How can I help?", "Good night! Sleep well. \U0001f319",
                       "Sure:\n\n- one\n- two\n", "You\u2019re very welcome!\n"):
            self.assertEqual(visible_damage(answer, "The user said hi.\nI should reply.", "stop"), [], answer)
        self.assertEqual(visible_damage("How can\n", "", "length"), [])

    def test_only_deepseek_v41_runs_the_lane(self):
        for name in ("deepseek-v4.1-flash", "deepseek-ai/DeepSeek-V4.1-Flash-1214", "v41"):
            self.assertEqual(applies(name, {}), name != "v41")
        self.assertTrue(applies("v41", {"model": "DeepSeek-V4.1-Flash"}))
        self.assertFalse(applies("deepseek-v4-flash", {"model": "deepseek-ai/DeepSeek-V4-Flash"}))
        plan = json.loads((Path(__file__).resolve().parent / "preview.json").read_text())["bos_sink"]
        with mock.patch("lanes.correctness.bos_sink._post", side_effect=AssertionError):
            summary, _ = run_bos_sink("", "Qwen4-35B-A3B", "", {}, "low", plan)
        self.assertIn("skip", summary)
        self.assertIn("Skipped: DeepSeek-V4.1 models only.", self.card(summary))

    def card(self, summary):
        return render(dict(model="m", appliance=dict(hardware="cpu", serving_engine="fixture"), suite="abc",
                           comparison_id="one", portable=False, errors={}, lanes={"bos_sink": summary}))

    def test_broken_replies_are_counted_and_failures_are_not_called_clean(self):
        plan = json.loads((Path(__file__).resolve().parent / "preview.json").read_text())["bos_sink"]
        fine = {"token": "Hello", "top_logprobs": self.top(("Hello", -0.1), ("Hi", -2.4))}
        sunk = {"token": "\u6a21", "top_logprobs": self.top(("\n", -2.45), ("#", -3.21), ("<", -3.30))}
        bodies, lock = [], threading.Lock()

        def post(base, key, body, timeout, logprobs=True):
            with lock:
                bodies.append(body)
            user, system = body["messages"][-1]["content"], len(body["messages"]) == 2
            if user == "Good night!":
                raise OSError("connection reset")
            text = "Hi! How can\n" if user == "Say hi." and body["temperature"] == 0 else "Hello! How can I help?"
            choice = {"message": {"content": text}, "finish_reason": "stop"}
            if logprobs:
                choice["logprobs"] = {"content": [fine, sunk if system and user == "Hello" else fine]}
            return choice

        with mock.patch("lanes.correctness.bos_sink._post", side_effect=post):
            summary, raw = run_bos_sink("", "deepseek-v4.1-flash", "", {}, "low", plan)
        self.assertEqual({k: summary[k] for k in ("replies", "broken", "errors", "evidence")},
                         {"replies": 70, "broken": 12, "errors": 10, "evidence": "logprobs"})
        self.assertEqual((summary["greedy"], summary["thinking_off"], summary["thinking_on"]),
                         ({"replies": 14, "broken": 4}, {"replies": 42, "broken": 7}, {"replies": 28, "broken": 5}))
        self.assertEqual(len(raw["replies"]), 80)
        _assert_explicit_controls(self, [("/v1/chat/completions", b) for b in bodies])
        self.assertIn("**12/70** (temperature 0: **4/14** · thinking off: **7/42** · thinking on: **5/28**). 10 requests failed.",
                      self.card(summary))

        def no_logprobs(base, key, body, timeout):
            if "logprobs" in body:
                raise urllib.error.HTTPError("", 400, "logprobs unsupported", {}, None)
            return post(base, key, body, timeout, logprobs=False)

        with mock.patch("lanes.correctness.bos_sink._post", side_effect=no_logprobs):
            summary, _ = run_bos_sink("", "deepseek-v4.1-flash", "", {}, "low", plan)
        self.assertEqual((summary["broken"], summary["evidence"]), (2, "text"))
        self.assertIn("only visible damage was counted", self.card(summary))
        with mock.patch("lanes.correctness.bos_sink._post", side_effect=OSError("down")):
            with self.assertRaisesRegex(RuntimeError, "no reply completed: down"):
                run_bos_sink("", "deepseek-v4.1-flash", "", {}, "low", plan)

class RewriteTest(unittest.TestCase):
    """Cold and warm rewrites: the same file in both prompts, repeated only by the warm reply."""

    PLAN = json.loads((Path(__file__).resolve().parent / "preview.json").read_text())["rewrite"]
    NEW = "```python\ndef parse(text):\n    return [float(part) for part in text.split()]\n```"

    def test_the_edits_change_only_the_lines_they_name(self):
        for seed in range(40):
            source, edits, wanted = make_file(seed)
            self.assertEqual((source, edits, wanted), make_file(seed))
            ast.parse(source), ast.parse(wanted)
            before, after = source.splitlines(), wanted.splitlines()
            self.assertEqual(len(after), len(before) + 1)
            old, new = re.search(r"constant (\w+) to (\w+)", edits).groups()
            self.assertNotIn(old, wanted)
            self.assertEqual(source.count(old), wanted.count(new))
            changed = [line for line in after if line not in before and new not in line]
            self.assertEqual([line.split()[0] for line in changed], ["RETRY_SECONDS", "found.notes"])
        self.assertNotEqual(make_file(1)[0], make_file(2)[0])

    def test_a_copying_drafter_hits_on_warm_and_not_on_cold(self):
        source, edits, wanted = make_file(7)
        prompt = f"```python\n{source}```\n{edits}"
        self.assertGreater(repeated_share(prompt, f"```python\n{wanted}```"), 0.9)
        self.assertEqual(repeated_share(prompt, self.NEW), 0)
        self.assertEqual(repeated_share("", "a b c d e f g h a b c d e f g h"), 1 / 16)
        self.assertEqual(repeated_share(prompt, ""), 0)

    def run_lane(self, reply, gap=0.01):
        sent = []

        def stream(base, model, key, body, timeout):
            sent.append(body)
            prompt = body["messages"][0]["content"]
            warm = "Make exactly these edits" in prompt
            return {"content": reply(prompt) if warm else self.NEW, "ttft_s": 0.5, "wall_s": 9.0, "finish_reason": "stop",
                    "prompt_tokens": 1100, "completion_tokens": 1001, "decode_tokens_s": 1.0, "cached_tokens": 0,
                    "gaps_s": [gap] * (500 if warm else 2000)}

        with mock.patch("lanes.concurrency.rewrite._stream_chat", side_effect=stream):
            summary, raw = run_rewrite("", "m", "", "low", self.PLAN)
        return summary, raw, sent

    def test_pairs_are_timed_from_the_first_token_and_edits_are_checked(self):
        files = {make_file(self.PLAN["seed"] + i)[0]: make_file(self.PLAN["seed"] + i)[2] for i in range(self.PLAN["rounds"])}
        right = lambda prompt: "Done:\n```python\n" + next(w for f, w in files.items() if f in prompt) + "```"
        summary, raw, sent = self.run_lane(right)
        self.assertEqual((summary["cold"]["tokens_s"], summary["warm"]["tokens_s"], summary["speedup"]), (50.0, 200.0, 4.0))
        self.assertEqual((summary["exact"], summary["rounds"], len(raw["rounds"])), (3, 3, 6))
        self.assertGreater(summary["warm"]["repeated_share"], 0.9)
        self.assertEqual(summary["cold"]["repeated_share"], 0)
        _assert_explicit_controls(self, [("/v1/chat/completions", body) for body in sent])
        for cold, warm in zip(sent[::2], sent[1::2]):
            shared = [body["messages"][0]["content"].split("```\n\n")[0] for body in (cold, warm)]
            self.assertEqual(shared[0], shared[1])
        self.assertEqual(len({body["messages"][0]["content"] for body in sent}), 6)
        self.assertEqual(output_tokens("rewrite", summary, Path()), 6006)

        summary, _, _ = self.run_lane(lambda prompt: right(prompt).replace("RETRY_SECONDS = ", "RETRY_SECONDS = 1"))
        self.assertEqual(summary["exact"], 0)
        card = render(dict(model="m", appliance=dict(hardware="cpu", serving_engine="fixture"), suite="abc",
                           comparison_id="one", portable=False, errors={}, lanes={"rewrite": summary}))
        self.assertIn("| Cold: new file | 50.00 | 0.0% | 1001 |\n| Warm: edited file | 200.00 |", card)
        self.assertIn("Warm against cold: **4.00×** · Edited files exactly right: **0/3**.", card)
        with self.assertRaisesRegex(RuntimeError, "cold reply 1 gave no streamed tokens"):
            self.run_lane(right, gap=0)

class EnergyTest(unittest.TestCase):
    """Cross-cutting: energy and heat per lane, read on every Spark."""

    def watch(self, *nodes):
        watch = PowerWatch.__new__(PowerWatch)
        watch.epoch, watch.lock, watch.lanes = 100.0, threading.Lock(), {}
        watch.scopes, watch.samples = ["gpu"] * len(nodes), [list(node) for node in nodes]
        watch.heat, watch.meters = [[] for _ in nodes], []
        return watch

    def test_a_lane_sums_the_sparks_and_counts_only_its_own_window(self):
        before = [(t, 900.0) for t in range(10)]
        watch = self.watch(before + [(t, 80.0) for t in range(10, 31)], before + [(t, 120.0) for t in range(10, 31)])
        row = {"code": {"output_tokens": [1000, 1000]}, "prose": {"output_tokens": [2000]}}
        entry = watch.record("decode", 110.0, 130.0, row, None)
        self.assertEqual((entry["watts"], entry["joules"], entry["output_tokens"], entry["joules_per_1k_output_tokens"]),
                         (200.0, 4000.0, 4000, 1000.0))
        self.assertEqual(watch.receipt()["lanes"], {"decode": [10.0, 30.0]})

    def test_heat_reports_the_hottest_and_the_longest_slowed_spark(self):
        power = [(t, 80.0) for t in range(30)]
        watch = self.watch(power, power)
        watch.heat = [[(1, 95, 7.0), (12, 61, 7.0), (20, 64, 7.5), (28, 63, 9.0)], [(12, 71, 0.0), (28, 70, 0.25)]]
        entry = watch.record("needles", 110.0, 129.0, {}, None)
        self.assertEqual((entry["max_gpu_c"], entry["thermal_slowdown_s"]), (71, 2.0))
        watch.heat[1] = []
        self.assertNotIn("max_gpu_c", watch.record("needles", 110.0, 129.0, {}, None))
        self.assertEqual([reading(line) for line in ("61, 1500000, 500000", "61, [N/A], 0")], [("heat", 61.0, 2.0), None])

    def test_wall_meters_replace_the_sparks_own_readings(self):
        gpu = [(t, 50.0) for t in range(30)]
        watch = self.watch(gpu, gpu)
        watch.meters = [[(t, 130.0) for t in range(30)], [(t, 110.0) for t in range(30)]]
        entry = watch.record("decode", 100.0, 125.0, {"code": {"output_tokens": [2000]}}, None)
        self.assertEqual((entry["watts"], entry["joules"], entry["joules_per_1k_output_tokens"]), (240.0, 6000.0, 3000.0))
        receipt = watch.receipt()
        self.assertEqual((receipt["scope"], receipt["nodes"], len(receipt["meters"])), ("wall", 2, 2))
        # A meter in the wrong unit or missing a Spark reads less than the GPUs alone.
        watch.meters = [[(t, 0.24) for t in range(30)]]
        self.assertIn("read less than the Sparks' own sensors", watch.record("decode", 100.0, 125.0, {}, None)["skip"])
        watch.meters = [watch.meters[0][:8]]
        self.assertIn("a meter's power readings stopped", watch.record("decode", 100.0, 125.0, {}, None)["skip"])
        self.assertNotIn("meters", self.watch(gpu).receipt())

    def test_a_meter_command_prints_watts_or_stops_the_run(self):
        def ready(*meters, timeout=5):
            with mock.patch("lanes.energy.subprocess.Popen", side_effect=self.popen):
                watch = PowerWatch(["a", "b"], meters)
                try:
                    watch.wait_ready(timeout=timeout)
                finally:
                    watch.close()
            return watch

        watch = ready("echo 131.5", "printf '%s\\n' 98")
        self.assertEqual((watch.scope, [meter[0][1] for meter in watch.meters]), ("wall", [131.5, 98.0]))
        for bad in ("echo off", "echo 90; exit 3", "echo '61, 0, 0'"):
            with self.assertRaisesRegex(RuntimeError, "no reading from power meter 2 of 2"):
                ready("echo 131.5", bad, timeout=0.3)

    REAL_POPEN = subprocess.Popen

    def popen(self, command, **options):
        """The Sparks' own readers answer once, one with a driver and one without. Meter commands really run."""
        if options.get("shell"):
            return self.REAL_POPEN(command, **options)
        return mock.Mock(stdout=["system 60000000\n" if "a" in command else "40.0\n"])

    def test_missing_readings_and_token_counts_give_no_figure(self):
        full = [(t, 80.0) for t in range(30)]
        for partial, why in (([(1, 80.0)], "fewer than 5"), (full[:12], "stopped for over 10 seconds"),
                             (full[:8] + full[20:], "stopped for over 10 seconds")):
            self.assertIn(why, self.watch(full, partial).record("needles", 100.0, 129.0, {}, None)["skip"])
        for lane, row in (("needles", {}), ("quality", {"a": {"tokens": 5}, "b": {"tokens": None}}),
                          ("c4", {"1": {"streams": [{"usage": {}}]}})):
            entry = self.watch(full).record(lane, 100.0, 129.0, row, None)
            self.assertEqual(entry["watts"], 80.0)
            self.assertNotIn("joules_per_1k_output_tokens", entry)
        self.assertEqual([reading(line) for line in ("system 151250000", "84.97", "[N/A]", "system ", "nan", "-1")],
                         [("system", 151.25), ("gpu", 84.97), None, None, None, None])

    def test_sessions_and_pacing_count_tokens_from_their_own_receipts(self):
        from lanes.concurrency import run_sessions
        from lanes.smoothness import run_pacing

        with _MockProtocol5Server() as srv, tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            _, sessions = run_sessions(srv.base, "test", "", "low", {
                "levels": [2, 4], "prompt_tokens_target": 256, "turns": 2, "output": 32, "rounds": 2, "seed": 1})
            _, pacing = run_pacing(srv.base, "test", "", "low", {
                "rate_rps": 25.0, "warmup_s": 0.05, "duration_s": 0.15, "long_tokens": 256, "output": 32, "seed": 20261224})
            expected = {"sessions": sum(r["completion_tokens"] for rounds in sessions["levels"].values() for r in rounds),
                        "pacing": sum(r["completion_tokens"] for r in pacing["requests"])}
            for lane, raw in (("sessions", sessions), ("pacing", pacing)):
                (out / f"{lane}.json").write_text(json.dumps(raw))
                self.assertGreater(expected[lane], 0)
                self.assertEqual(output_tokens(lane, {}, out), expected[lane])
            sessions["levels"]["4"][1]["sessions"][0]["complete"] = False
            pacing["requests"][0]["complete"] = False
            for lane, raw in (("sessions", sessions), ("pacing", pacing)):
                (out / f"{lane}.json").write_text(json.dumps(raw))
                self.assertIsNone(output_tokens(lane, {}, out))

    def test_the_driver_reading_is_found_by_label(self):
        with tempfile.TemporaryDirectory() as tmp:
            device = Path(tmp) / "hwmon3"
            device.mkdir()
            for number, label in ((1, "gpu"), (2, "sys_total")):
                (device / f"power{number}_label").write_text(label + "\n")
                (device / f"power{number}_input").write_text(f"{number}000000\n")
            script = SCRIPT.replace("/sys/class/hwmon", tmp).replace("sleep 1", "exit").replace("nvidia-smi", "true")
            self.assertEqual(subprocess.run(["sh", "-c", script], capture_output=True, text=True).stdout, "system 2000000\n")

    def test_a_run_records_energy_beside_untouched_lanes(self):
        root = Path(__file__).resolve().parent
        with _MockProtocol5Server() as srv, tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            tool = tmp / "bin/nvidia-smi"
            tool.parent.mkdir()
            tool.write_text('#!/bin/sh\ncase "$1" in *temperature*) n=0; while :; do echo "6$((n % 5)), $((n * 100000)), 0"; '
                            'n=$((n + 1)); sleep 0.02; done;; esac\nwhile :; do echo 80.00; sleep 0.02; done\n')
            tool.chmod(0o755)
            (tmp / "meta.json").write_text(json.dumps(dict(
                hardware="cpu", topology="none", model="test", model_revision="1", quantisation="none",
                kv_cache_dtype="none", serving_engine="fixture", context_limit=4096, competing_traffic="none")))
            run = subprocess.run(
                [sys.executable, root / "run_preview.py", "--allow-dirty", "--base-url", srv.base, "--model", "test",
                 "--metadata", tmp / "meta.json", "--out", tmp / "out", "--lanes", "concurrency", "kv_retention",
                 "--power-node", "local"],
                capture_output=True, text=True, env={**os.environ, "PATH": f"{tool.parent}:{os.environ['PATH']}"})
            self.assertEqual(run.returncode, 0, run.stderr)
            result, raw = (json.loads((tmp / "out" / name).read_text()) for name in ("result.json", "power.json"))
            card, sums = ((tmp / "out" / name).read_text() for name in ("CARD.md", "SHA256SUMS"))
        entry, skipped = result["energy"]["lanes"]
        tokens = sum(sum(level["output_tokens"]) for level in result["lanes"]["concurrency"].values())
        self.assertEqual((result["energy"]["scope"], result["energy"]["nodes"], raw["nodes"]), ("gpu", 1, 1))
        self.assertEqual((entry["lane"], entry["watts"], entry["output_tokens"]), ("concurrency", 80.0, tokens))
        self.assertAlmostEqual(entry["joules_per_1k_output_tokens"], 1000 * entry["joules"] / tokens, places=1)
        self.assertEqual(skipped["lane"], "kv_retention")
        self.assertNotIn("joules_per_1k_output_tokens", skipped)
        self.assertEqual(entry["max_gpu_c"], 64)
        self.assertGreater(entry["thermal_slowdown_s"], 0)
        self.assertIn("### Energy and heat\n\nGPU power of 1 Spark, read every second. "
                      "This leaves out the CPU, memory, network and power supply, so it is GPU-only.", card)
        self.assertIn("  power.json\n", sums)
        for scope, name in (("wall", "Wall"), ("system", "Whole-system")):
            card = render({**result, "energy": {**result["energy"], "scope": scope}})
            self.assertIn(f"{name} power of 1 Spark, read every second. Each lane", card)
        alone = subprocess.run([sys.executable, root / "run_preview.py", "--base-url", "http://127.0.0.1:1", "--model", "m", "--metadata", "x",
                                "--out", "x", "--power-meter", "echo 200"], capture_output=True, text=True)
        self.assertEqual(alone.returncode, 2)
        self.assertIn("--power-meter needs --power-node", alone.stderr)

    def test_a_run_outlives_the_console_that_started_it(self):
        root = Path(__file__).resolve().parent
        with _MockProtocol5Server() as srv, tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "meta.json").write_text(json.dumps(dict(
                hardware="cpu", topology="none", model="test", model_revision="1", quantisation="none",
                kv_cache_dtype="none", serving_engine="fixture", context_limit=4096, competing_traffic="none")))
            run = subprocess.Popen(
                [sys.executable, root / "run_preview.py", "--allow-dirty", "--base-url", srv.base, "--model", "test",
                 "--metadata", tmp / "meta.json", "--out", tmp / "out", "--lanes", "kv_retention", "compliance"],
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            self.assertEqual(run.stdout.readline(), b"Starting kv_retention\n")
            run.stdout.close()  # what a dropped ssh connection does, without and then with a terminal
            run.send_signal(signal.SIGHUP)
            code = run.wait(timeout=60)
            log = (tmp / "out.log").read_text()
            self.assertEqual(code, 0, log)
            result = json.loads((tmp / "out/result.json").read_text())
            sums = (tmp / "out/SHA256SUMS").read_text()
        self.assertEqual((list(result["lanes"]), result["errors"]), (["kv_retention", "compliance"], {}))
        self.assertIn("Starting compliance\n", log)
        self.assertIn("  compliance.json\n", sums)

    def test_a_run_without_a_reading_stops_before_the_first_lane(self):
        for nodes in (("local", "local"), ("-oProxyCommand=x",)):
            with self.assertRaisesRegex(ValueError, "name each Spark once"):
                PowerWatch(nodes)
        with mock.patch("lanes.energy.subprocess.Popen", side_effect=lambda *a, **k: mock.Mock(stdout=["[N/A]\n"])):
            with self.assertRaisesRegex(RuntimeError, "no power reading from Spark 1 of 1"):
                PowerWatch(["local"]).wait_ready(timeout=0.3)


class UnscoredTest(unittest.TestCase):
    def test_ranked_builder_rejects_preview(self):
        from leaderboard.build import load_and_validate_run
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "entry.json").write_text("{}")
            (root / "result.json").write_text('{"protocol":{"version":6},"experimental":true}')
            run, errors = load_and_validate_run(root)
            self.assertIsNone(run)
            self.assertIn("preview or modified plan", errors[0])

    def test_preview_export_excludes_raw_text_and_errors(self):
        from preview_report import summaries
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            row = {"profile":"screen-v1", "settings":{}, "portable":True, "model":"test", "context":256,
                   "error":"private hostname", "raw":{"content":"private answer"}}
            (path / "pace-1.5.json").write_text(json.dumps(row))
            exported = list(summaries(path))
            self.assertEqual(exported[0]["error"], "Measurement failed")
            self.assertNotIn("private", json.dumps(exported))

    def test_full_report_exports_other_lanes_without_private_fields(self):
        from preview_report import summaries
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            result = {"experimental": True, "protocol": {"version": 5, "task_seconds": 90},
                      "model": "test", "portable": True, "appliance": {},
                      "requested": ["quality", "compliance", "sessions"],
                      "lanes": {"quality": {"one": {"passed": True, "failure": "private"}},
                                "compliance": {"checks": {"stream": False}, "total": 1, "passed": 0}},
                      "errors": {"sessions": "private"}}
            (path / "result.json").write_text(json.dumps(result))
            exported = list(summaries(path))
            self.assertEqual(exported[0]["summary"]["values"]["Tasks passed"], 1)
            self.assertFalse(exported[1]["summary"]["values"]["stream"])
            self.assertEqual(exported[2]["error"], "Measurement failed")
            self.assertNotIn("private", json.dumps(exported))
