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

from card import render
from lanes import ALL_LANES, GROUP_IDS, GROUPS, WORKLOAD_FILES, resolve_lanes
from lanes.context import grade_answer, run_needles
from lanes.concurrency.rewrite import make_file, repeated_share, run_rewrite
from lanes.correctness import measure_fidelity, run_bos_sink
from lanes.correctness.bos_sink import applies, is_document_start, visible_damage
from lanes.energy import SCRIPT, PowerWatch, output_tokens, reading
from lanes.smoothness import capture


class ProtocolTest(unittest.TestCase):
    def test_capability_probes_require_bound_review(self):
        from unittest.mock import patch
        from leaderboard import capabilities as cap

        class Client:
            def json(self, path, payload):
                if path == "/v1/completions":
                    return {"choices": [{}], "usage": {"prompt_tokens": len(payload["prompt"]), "completion_tokens": 1}}
                messages = payload["messages"]
                prompt = messages[0]["content"]
                msg = {"role": "assistant"}
                if isinstance(prompt, list):
                    msg["content"] = next(c for c in cap.COLORS if cap.image_url(c) == prompt[1]["image_url"]["url"])
                elif "tools" in payload:
                    if len(messages) == 1:
                        fn = {"name": "lookup", "arguments": json.dumps({"key": prompt.split()[4].strip(".")})}
                        msg["tool_calls"] = [{"type": "function", "id": "123", "function": fn}]
                    else:
                        msg["content"] = messages[-1]["content"]
                elif "reasoning_effort" in payload:
                    msg.update(content=str(int(prompt.split()[1]) * 13), reasoning_content="fixture")
                elif "response_format" in payload:
                    msg["content"] = json.dumps({"code": prompt.split()[-1]})
                elif prompt.startswith("Remember"):
                    msg["content"] = "OK" if len(messages) == 1 else prompt.split()[1][:-1]
                else:
                    msg["content"] = prompt.split()[-1]
                return {"choices": [{"finish_reason": "stop", "message": msg}]}

        profile = {"requires": ["text", "chat", "tools", "reasoning", "vision", "context", "structured"], "context": 128}
        entry = dict(id="sample", model_family="fixture", build_revision="a"*40,
                     capabilities=dict.fromkeys(profile["requires"], "reported"))
        result = dict(model="endpoint", appliance={"context_limit": 128})
        raw = json.dumps(result).encode()
        with tempfile.TemporaryDirectory() as temp, patch.dict(cap.PROFILES, fixture=profile), patch.dict(cap.REVIEWS, clear=True):
            path = Path(temp) / "capabilities.json"

            def state():
                return cap.assess(path.parent, entry, result, raw, False, 0)

            self.assertEqual(state()["status"], "unverified")
            with self.assertRaises(ValueError):
                cap.assess(path.parent, dict(entry, capabilities={"text": "verified"}), result, raw, False, 0)
            receipt = cap.capture(Client(), "endpoint", "fixture", raw, entry["build_revision"], [])
            path.write_text(json.dumps(receipt))
            self.assertEqual(state()["status"], "unverified")
            cap.REVIEWS["sample"] = cap.review_key(entry, profile, receipt)
            self.assertEqual(state()["status"], "complete")
            with self.assertRaises(ValueError):
                cap.assess(path.parent, entry, result, raw+b" ", False, 0)
            receipt["checks"]["vision"][0]["response"]["choices"][0]["message"]["content"] = "invalid"
            path.write_text(json.dumps(receipt))
            with self.assertRaises(ValueError):
                state()
            cap.REVIEWS["sample"] = cap.review_key(entry, profile, receipt)
            self.assertEqual(state()["status"], "unverified")
            supplement = path.parent / "capability_supplement.json"
            supplement.write_text(json.dumps({"vision": {"request": "test", "response": "red", "check": "fixture"}}))
            with self.assertRaises(ValueError):
                state()
            receipt = cap.read_receipt(path.parent, profile["requires"])
            cap.REVIEWS["sample"] = cap.review_key(entry, profile, receipt)
            self.assertEqual(state()["status"], "complete")
            entry["capabilities"]["vision"] = "disabled"
            cap.REVIEWS["sample"] = cap.review_key(entry, profile, receipt)
            self.assertEqual(state()["status"], "limited")

    def test_historical_feature_evidence(self):
        from leaderboard import build
        for slug, vision in [("nemotron-super-vl-vllm-dflash-k5", "disabled"),
                             ("nemotron-super-vl-vision-vllm-dflash-k5", "reported")]:
            row, errors = build.load_and_validate_run(build.RUNS_DIR / slug)
            self.assertEqual(errors, [])
            self.assertEqual(row["capabilities"]["features"]["vision"], vision)
            self.assertNotEqual(row["capabilities"]["status"], "complete")

    def test_c4_preserves_partial_stream_and_all_other_lanes(self):
        class Endpoint(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                prompt = body["messages"][0]["content"]
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                self.wfile.write(b'data: {"choices":[{"delta":{"content":"Hi"}}]}\n\n')
                footer = {"choices": [{"delta": {}, "finish_reason": "length"}],
                          "usage": {"prompt_tokens": 16, "completion_tokens": 400}}
                self.wfile.write(b"data: " + json.dumps(footer).encode() + b"\n\n")
                if "deep-ocean" not in prompt:
                    self.wfile.write(b"data: [DONE]\n\n")

            def log_message(self, *args):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), Endpoint) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                data = capture(f"http://127.0.0.1:{server.server_port}", "test", "", "salt",
                               dict(depth=16, interval_s=0.01, output=400), True)
            finally:
                server.shutdown()
                thread.join()
        self.assertFalse(data["complete"])
        self.assertEqual([r["complete"] for r in data["requests"]], [True, True, False, True])
        self.assertEqual(len({r["prompt_sha256"] for r in data["requests"]}), 4)
        self.assertTrue(all(r["start_s"] >= r["scheduled_s"] for r in data["requests"]))

    def test_chat_only_card_labels_exact_prefill_as_skipped(self):
        result = dict(model="test", appliance=dict(hardware="cpu", serving_engine="fixture"),
                      suite="abc", comparison_id="one", portable=True, errors={},
                      lanes={"prefill": {"8192": {"skip": "chat-only mode"}}})
        card = render(result)
        self.assertIn("Skipped on this chat-only endpoint", card)
        self.assertNotIn("Outside the declared context limit", card)
        self.assertIn("Alex Ellis, OpenFaaS Ltd", card)

    def test_missing_cache_evidence_stays_unverified(self):
        row = dict(ttft_s=1.2, tokens_s=123, cached_tokens=[None, None, None])
        result = dict(model="test", appliance=dict(hardware="cpu", serving_engine="fixture"),
                      suite="abc", comparison_id="one", portable=False, errors={},
                      lanes={"prefill": {"128": {"cold": row, "warm_replay": row}}})
        self.assertIn("unverified", render(result))
        self.assertNotIn("zero cached tokens reported", render(result))

    def test_optional_concurrency_lane_runs_rigmark_sweep(self):
        seen = []

        class Endpoint(BaseHTTPRequestHandler):
            def do_POST(self):
                seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for word in (b"ok", b" then"):
                    self.wfile.write(b'data: {"choices":[{"index":0,"delta":{"content":"' + word + b'"}}]}\n\n')
                    self.wfile.flush()
                    time.sleep(0.01)
                done = {"choices": [{"index": 0, "delta": {}, "finish_reason": "length"}],
                        "usage": {"prompt_tokens": 50, "completion_tokens": 256}}
                self.wfile.write(b"data: " + json.dumps(done).encode() + b"\n\ndata: [DONE]\n\n")

            def log_message(self, *args):
                pass

        class Server(ThreadingHTTPServer):
            request_queue_size = 128  # up to 64 requests open at once

        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1", 0), Endpoint) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            meta = Path(tmp) / "meta.json"
            meta.write_text(json.dumps(dict(
                hardware="cpu", topology="none", model="test", model_revision="1", quantisation="none",
                kv_cache_dtype="none", serving_engine="fixture", context_limit=4096, competing_traffic="none")))
            try:
                run = subprocess.run([sys.executable, root / "run.py", "--allow-dirty", "--base-url",
                                      f"http://127.0.0.1:{server.server_port}", "--model", "test",
                                      "--metadata", meta, "--out", Path(tmp) / "out", "--lanes", "concurrency"],
                                     capture_output=True, text=True)
            finally:
                server.shutdown()
                thread.join()
            self.assertEqual(run.returncode, 0, run.stderr)
            result = json.loads((Path(tmp) / "out/result.json").read_text())
            card = (Path(tmp) / "out/CARD.md").read_text()
        plan = json.loads((root / "protocol.json").read_text())["concurrency"]
        lane = result["lanes"]["concurrency"]
        self.assertEqual(list(lane), [str(n) for n in plan["levels"]])
        self.assertEqual(lane["32"]["output_tokens"], [32 * 256] * plan["rounds"])
        self.assertEqual(lane["64"]["output_tokens"], [64 * 256] * plan["rounds"])
        self.assertEqual(len(seen), sum(plan["levels"]) * plan["rounds"])
        self.assertTrue(all(b["max_tokens"] == plan["output"] and b["reasoning_effort"] == "low" for b in seen))
        self.assertIn("## RigMark · concurrency", card)

    def test_protocol_5_default_lanes_include_concurrency_and_new_benches(self):
        import run as runner
        help_text = subprocess.run([sys.executable, Path(__file__).resolve().parent / "run.py", "--help"],
                                   capture_output=True, text=True).stdout
        for lane in ("concurrency", "sessions", "computer_use", "determinism", "prefill_stall",
                     "pacing", "kv_retention", "sampling", "compliance"):
            self.assertIn(lane, help_text)
            self.assertIn(lane, runner.ALL_LANES)
        result = dict(model="test", appliance=dict(hardware="cpu", serving_engine="fixture"),
                      suite="abc", comparison_id="one", portable=False, errors={}, lanes={})
        self.assertNotIn("## RigMark · concurrency", render(result))

    def test_protocol_defaults_include_quality_12_fidelity_needles_1m_and_new_lanes(self):
        root = Path(__file__).resolve().parent
        plan = json.loads((root / "protocol.json").read_text())
        self.assertEqual(plan["version"], 5)
        self.assertEqual(plan["task_output_cap"], 65536)
        self.assertEqual(plan["task_seconds"], 1800)
        import run as runner
        for context, cap in ((1048576, 65536), (196608, 65536), (131072, 43690), (65536, 21845), (None, 65536)):
            self.assertEqual(runner.quality_reply_cap(context), cap)
        self.assertEqual(len(plan["quality_tasks"]), 12)
        self.assertNotIn("arkade-add", plan["quality_tasks"])
        self.assertTrue((root / plan["fidelity"]["corpus"]).is_file())
        self.assertEqual(len(plan["needles"]["depths"]), 7)
        self.assertIn(1048576, plan["prefill_depths"])
        self.assertIn(524288, plan["prefill_depths"])
        self.assertIn(32, plan["concurrency"]["levels"])
        self.assertIn(64, plan["concurrency"]["levels"])
        self.assertEqual(plan["sessions"]["levels"], [32, 64])
        for key in ("computer_use", "determinism", "prefill_stall", "pacing", "kv_retention", "sampling", "compliance"):
            self.assertIn(key, plan)

    def test_fidelity_scores_short_and_long_and_handles_unsupported(self):
        class EchoServer(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                n = max(128, len(body["prompt"]) // 4)
                lps = [None] + [-1.0] * (n - 1) + [-0.5]
                resp = {"choices": [{"logprobs": {"token_logprobs": lps}}],
                        "usage": {"prompt_tokens": n, "completion_tokens": 1}}
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(resp).encode())

            def log_message(self, *args):
                pass

        class NoCompletionsServer(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(404)
                self.end_headers()
                self.wfile.write(b"not found")

            def log_message(self, *args):
                pass

        root = Path(__file__).resolve().parent
        corpus = root / "fidelity_corpus.json"
        plan = json.loads((root / "protocol.json").read_text())["fidelity"]
        with ThreadingHTTPServer(("127.0.0.1", 0), EchoServer) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                summary, raw = measure_fidelity(
                    f"http://127.0.0.1:{server.server_port}", "test", "", corpus, 131072, False, plan)
            finally:
                server.shutdown()
                t.join()
        self.assertTrue(summary["supported"])
        self.assertAlmostEqual(summary["short"]["mean_nll"], 1.0, places=5)
        self.assertAlmostEqual(summary["long_32k"]["mean_nll"], 1.0, places=5)
        self.assertAlmostEqual(summary["overall"]["mean_nll"], 1.0, places=5)
        self.assertEqual(len(raw["chunks"]), 47)

        with ThreadingHTTPServer(("127.0.0.1", 0), NoCompletionsServer) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                unsupported, _ = measure_fidelity(
                    f"http://127.0.0.1:{server.server_port}", "test", "", corpus, 131072, False, plan)
            finally:
                server.shutdown()
                t.join()
        self.assertFalse(unsupported["supported"])
        self.assertIn("404", unsupported["reason"])

        class PromptLogprobsServer(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if body.get("echo"):
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b'{"error":"echo not supported"}')
                    return
                n = max(128, len(body["prompt"]) // 4)
                plp = [None] + [{str(i): {"logprob": -1.25, "rank": None}} for i in range(1, n)]
                resp = {"choices": [{"prompt_logprobs": plp}], "usage": {"prompt_tokens": n, "completion_tokens": 1}}
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(resp).encode())

            def log_message(self, *args):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), PromptLogprobsServer) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                plp_sum, _ = measure_fidelity(
                    f"http://127.0.0.1:{server.server_port}", "test", "", corpus, 131072, False, plan)
            finally:
                server.shutdown()
                t.join()
        self.assertTrue(plp_sum["supported"])
        self.assertEqual(plp_sum["api_mode"], "prompt_logprobs")
        self.assertAlmostEqual(plp_sum["overall"]["mean_nll"], 1.25, places=5)

        class SglangGenerateServer(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/v1/completions":
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    # Emulate SGLang OpenAI route omitting echoed prompt logprobs
                    resp = {"choices": [{"logprobs": {"token_logprobs": [-0.5]}}],
                            "usage": {"prompt_tokens": 200, "completion_tokens": 1}}
                    self.wfile.write(json.dumps(resp).encode())
                    return
                n = max(128, len(body["text"]) // 4)
                inp = [[None, 1, None]] + [[-1.5, i, "x"] for i in range(1, n)]
                resp = {"meta_info": {"prompt_tokens": n, "input_token_logprobs": inp}}
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(resp).encode())

            def log_message(self, *args):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), SglangGenerateServer) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                sg_sum, _ = measure_fidelity(
                    f"http://127.0.0.1:{server.server_port}", "test", "", corpus, 131072, False, plan)
            finally:
                server.shutdown()
                t.join()
        self.assertTrue(sg_sum["supported"])
        self.assertEqual(sg_sum["api_mode"], "sglang_generate")
        self.assertAlmostEqual(sg_sum["overall"]["mean_nll"], 1.5, places=5)

    def test_needles_grades_two_hop_and_skips_past_context_limit(self):
        import re as _re

        class OracleServer(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                prompt = body["messages"][0]["content"]
                key = _re.search(r"for key (k\d{6})", prompt).group(1)
                code = _re.search(rf"{key} -> (c\d{{6}})", prompt).group(1)
                val = _re.search(rf"{code} = (\d{{8}})", prompt).group(1)
                resp = {"choices": [{"message": {"content": f"<think>trace {code}</think>\n{val}"},
                                     "finish_reason": "stop"}],
                        "usage": {"prompt_tokens": 200, "completion_tokens": 12}}
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps(resp).encode())

            def log_message(self, *args):
                pass

        settings = {"seed": 20261202,
                    "depths": [{"depth": 16384, "rows": 20}, {"depth": 131072, "rows": 40}],
                    "tables_per_depth": 1, "queries_per_table": 2, "max_tokens": 128}
        with ThreadingHTTPServer(("127.0.0.1", 0), OracleServer) as server:
            t = threading.Thread(target=server.serve_forever, daemon=True)
            t.start()
            try:
                summary, raw = run_needles(
                    f"http://127.0.0.1:{server.server_port}", "test", "", 65536, "low", settings)
            finally:
                server.shutdown()
                t.join()
        self.assertEqual(summary["passed"], 2)
        self.assertEqual(summary["total"], 2)
        self.assertIn("skip", summary["depths"]["131072"])
        self.assertFalse(grade_answer("<think>answer is 12345678", "12345678")[0])
        self.assertTrue(grade_answer("<think>wrong 99999999</think> 12345678", "12345678")[0])

        card = render(dict(model="test", appliance=dict(hardware="cpu", serving_engine="fixture"),
                           suite="abc", comparison_id="one", portable=False, errors={},
                           lanes={"needles": summary, "fidelity": {"supported": False, "reason": "HTTP 404"}}))
        self.assertIn("## Enntity · long-context 2-hop needles", card)
        self.assertIn("## Enntity · prompt NLL", card)
        self.assertIn("Unsupported: HTTP 404", card)

    def test_sparkindex_fairness_invariants(self):
        from leaderboard import build as lb

        def _base_metrics(**overrides):
            m = {
                "quality": {"passed": 10, "total": 12},
                "gates_passed": 15,
                "gates_total": 15,
                "needles": {"passed": 24, "total": 24, "depths_run": 4, "depths_total": 4},
                "fidelity": {"supported": True, "short_nll": 1.0, "long_32k_nll": 1.0,
                             "short_non_finite": 0, "short_tokens": 1000,
                             "long_32k_non_finite": 0, "long_32k_tokens": 1000},
                "c4": {"median_wall_s": 60.0, "max_gap_s": 2.0, "all_complete": True,
                       "token_completion_rate": 1.0, "visible_completion_rate": 1.0},
                "prefill": {
                    "8192": {"cold_tokens_s": 1800.0, "cold_ttft_s": 4.5, "replay_ttft_s": 0.17},
                    "32768": {"cold_tokens_s": 1626.0, "cold_ttft_s": 20.1, "replay_ttft_s": 0.17},
                    "65536": {"cold_tokens_s": 1432.0, "cold_ttft_s": 45.8, "replay_ttft_s": 0.25},
                    "131072": {"cold_tokens_s": 1112.0, "cold_ttft_s": 117.8, "replay_ttft_s": 0.4},
                },
                "decode": {"code": {"tokens_s": 80.0}, "prose": {"tokens_s": 30.0}, "structured": {"tokens_s": 120.0}},
                "concurrency": {"4": {"aggregate_tokens_s": 100.0}, "8": {"aggregate_tokens_s": 150.0}},
            }
            m.update(overrides)
            return m

        # 1. Heavy dense model: engine beating 8K/32K cold prefill with 3.4x replay cache gets fair cold + partial replay
        r_a = {"metrics": _base_metrics()}
        r_b = {"metrics": _base_metrics(prefill={
            "8192": {"cold_tokens_s": 2000.0, "cold_ttft_s": 4.1, "replay_ttft_s": 4.1},
            "32768": {"cold_tokens_s": 1714.0, "cold_ttft_s": 19.1, "replay_ttft_s": 5.69},
            "65536": {"cold_tokens_s": 1389.0, "cold_ttft_s": 47.2, "replay_ttft_s": 14.0},
            "131072": {"cold_tokens_s": 1006.0, "cold_ttft_s": 130.0, "replay_ttft_s": 40.0},
        })}
        r_c = {"metrics": _base_metrics(prefill={
            "8192": {"cold_tokens_s": 1750.0, "cold_ttft_s": 4.7, "replay_ttft_s": 0.15},
            "32768": {"cold_tokens_s": 1600.0, "cold_ttft_s": 20.5, "replay_ttft_s": 0.15},
            "65536": {"cold_tokens_s": 1400.0, "cold_ttft_s": 46.8, "replay_ttft_s": 0.2},
            "131072": {"skip": "outside context"},
        })}
        fam_anc = lb.compute_family_anchors([r_a, r_b, r_c])
        fid_anc = {"short_nll": 1.0, "long_32k_nll": 1.0}
        sa = lb.compute_composite(r_a["metrics"], fid_anc, fam_anc)
        sb = lb.compute_composite(r_b["metrics"], fid_anc, fam_anc)
        sc = lb.compute_composite(r_c["metrics"], fid_anc, fam_anc)
        self.assertGreater(sb["subscores"]["cold_prefill"], 4.0)
        self.assertGreater(sb["subscores"]["replay"], 0.9)
        self.assertLess(sb["subscores"]["replay"], 1.5)
        # Skipping 128K must not outscore an engine faster at every depth (no Simpson's Paradox)
        self.assertGreater(sa["subscores"]["cold_prefill"], sc["subscores"]["cold_prefill"])

        # 2. Always-thinking C4 family: slower parser-less engine must not outscore faster compliant engines
        think_fast = {"metrics": _base_metrics(
            c4={"median_wall_s": 22.8, "max_gap_s": None, "all_complete": False,
                "token_completion_rate": 1.0, "visible_completion_rate": 0.0})}
        think_mid = {"metrics": _base_metrics(
            c4={"median_wall_s": 25.0, "max_gap_s": None, "all_complete": False,
                "token_completion_rate": 1.0, "visible_completion_rate": 0.0})}
        think_leak = {"metrics": _base_metrics(
            c4={"median_wall_s": 39.5, "max_gap_s": 0.6, "all_complete": True,
                "token_completion_rate": 1.0, "visible_completion_rate": 1.0})}
        t_anc = lb.compute_family_anchors([think_fast, think_mid, think_leak])
        self.assertTrue(t_anc["c4_always_thinking"])
        s_fast = lb.compute_composite(think_fast["metrics"], fid_anc, t_anc)
        s_leak = lb.compute_composite(think_leak["metrics"], fid_anc, t_anc)
        self.assertEqual(s_fast["pillars"]["c4"], 4.0)
        self.assertGreater(s_fast["pillars"]["c4"], s_leak["pillars"]["c4"])

        # 3. Replay scoring is continuous across REPLAY_INSTANT_TTFT_S (0.25s),
        # strictly monotonic in replay TTFT, and awards 0 when speedup <= 1.0 even below 0.25s.
        def _replay_score(cold_t, rep_t):
            m = _base_metrics(prefill={
                "32768": {"cold_tokens_s": 32768.0 / cold_t, "cold_ttft_s": cold_t, "replay_ttft_s": rep_t},
            })
            return lb.compute_composite(m, fid_anc, fam_anc)["subscores"]["replay"]

        # Fast cold prefill (2.17s): 0.25s -> 3.0, 0.294s -> smooth ~2.75
        self.assertEqual(_replay_score(2.17, 0.02), 3.0)
        self.assertEqual(_replay_score(2.17, 0.25), 3.0)
        r_260 = _replay_score(2.17, 0.26)
        r_294 = _replay_score(2.17, 0.294)
        r_500 = _replay_score(2.17, 0.50)
        self.assertGreater(r_260, 2.8)
        self.assertLess(r_260, 3.0)
        self.assertGreater(r_294, 2.6)
        self.assertLess(r_294, r_260)
        self.assertLess(r_500, r_294)
        self.assertEqual(_replay_score(2.17, 2.17), 0.0)
        # No free replay credit when cold_t <= 0.25s and there is no cache speedup
        self.assertEqual(_replay_score(0.20, 0.20), 0.0)
        # Slow cold prefill (>= 7.5s) still requires 30x speedup for full 3.0 credit
        self.assertEqual(_replay_score(15.0, 0.50), 3.0)
        self.assertLess(_replay_score(15.0, 0.60), 3.0)

        # 4. Unrounded total_exact preserves sub-0.1 ordering on rounded display ties.
        m_low = _base_metrics(decode={"code": {"tokens_s": 79.7}, "prose": {"tokens_s": 30.0}, "structured": {"tokens_s": 120.0}})
        m_high = _base_metrics(decode={"code": {"tokens_s": 79.9}, "prose": {"tokens_s": 30.0}, "structured": {"tokens_s": 120.0}})
        s_low = lb.compute_composite(m_low, fid_anc, fam_anc)
        s_high = lb.compute_composite(m_high, fid_anc, fam_anc)
        self.assertEqual(s_low["total"], s_high["total"])
        self.assertGreater(s_high["total_exact"], s_low["total_exact"])

    def test_quality_speed_reference_cohort(self):
        from leaderboard import build as lb

        def run(seconds, family="A", tier="tp2", current=True, **changes):
            task = dict(task="python-expiry", passed=True, finished=True, wall_s=seconds)
            task.update(changes)
            return dict(model_family=family, tp_tier=tier, is_current_best=current,
                        metrics={"quality": {"tasks": [task]}})

        refs = lb.task_references([
            run(10), run(30), run(1, current=False), run(1, passed=False),
            run(60, finished=False), run(0), run(None), run(float("inf")),
            run(3, family="B"), run(80, tier="tp4"), run(7, task="go-worker-pool"),
        ])
        self.assertEqual(refs[("A", "tp2")], {"python-expiry": (20, 2), "go-worker-pool": (7, 1)})
        self.assertEqual(refs[("B", "tp2")]["python-expiry"], (3, 1))
        self.assertEqual(refs[("A", "tp4")]["python-expiry"], (80, 1))

    def test_quality_speed_split_and_timeout(self):
        from leaderboard import build as lb
        run, errors = lb.load_and_validate_run(lb.RUNS_DIR / "glm-kindlingai-gr8-v120")
        self.assertFalse(errors)
        metrics = run["metrics"]
        tasks = [dict(task=k, passed=True, finished=True, wall_s=10) for k in sorted(lb.QUALITY_TASKS)]
        metrics.update(quality=dict(tasks=tasks, passed=12, total=12), gates_passed=15, gates_total=15)
        refs = lb.task_references([run])[run["model_family"], run["tp_tier"]]

        def score():
            return lb.compute_composite(metrics, task_refs=refs)

        self.assertEqual(score()["pillars"]["quality"], 16.0)
        self.assertEqual(score()["subscores"]["task_speed"], 2.5)
        self.assertEqual(lb.task_speed_fraction(tasks[0], 20), 1)
        self.assertEqual(lb.task_speed_fraction(tasks[0], 5), 0.5)
        tasks[0].update(finished=False, failure="TimeoutError")
        self.assertEqual(score()["subscores"]["task_checks"], 10.0)
        self.assertAlmostEqual(score()["subscores"]["task_speed"], 2.2917, places=4)
        self.assertEqual(score()["subscores"]["decode_gates"], 3.5)
        tasks[1].update(passed=False, wall_s=0.1)
        metrics["quality"]["passed"] = 11
        self.assertAlmostEqual(score()["subscores"]["task_speed"], 2.0833, places=4)
        self.assertAlmostEqual(score()["subscores"]["task_checks"], 9.1667, places=4)
        metrics["quality"] = dict(tasks=[], passed=0, total=0)
        self.assertEqual(score()["pillars"]["quality"], 3.5)

    def test_build_orders_by_total_exact(self):
        from leaderboard import build as lb
        from unittest.mock import patch
        with tempfile.TemporaryDirectory(dir=lb.ROOT) as tmp:
            path = Path(tmp) / "board.json"
            with patch.object(lb, "OUT_PATH", path):
                self.assertEqual(lb.build(), 0)
            payload = json.loads(path.read_text())
        self.assertEqual(payload["scoring_version"], "3.0")
        self.assertEqual(sum(payload["scoring_weights"].values()), 100)
        refs = lb.task_references(payload["runs"])
        for run in payload["runs"]:
            group = refs.get((run["model_family"], run["tp_tier"]), {})
            for task in run["metrics"]["quality"]["tasks"]:
                self.assertEqual((task["median_s"], task["reference_count"]),
                                 group.get(task["task"], (None, 0)))
                if not task["passed"] or not task["finished"]:
                    self.assertEqual(task["speed_fraction"], 0)
                elif run["is_current_best"] and task["reference_count"] == 1 and lb.timed_pass(task):
                    self.assertEqual(task["speed_fraction"], 1)
        active = [r for r in payload["runs"] if r["is_current_best"]]
        for prev, curr in zip(active, active[1:]):
            self.assertGreaterEqual(prev["composite"]["total_exact"], curr["composite"]["total_exact"],
                                    f"{prev['id']} ({prev['composite']['total_exact']}) before {curr['id']} ({curr['composite']['total_exact']})")
            if prev["composite"]["total_exact"] == curr["composite"]["total_exact"]:
                self.assertLessEqual(prev["id"], curr["id"])


class PrecisionPolicyTest(unittest.TestCase):
    def test_precision_contradictions_need_evidence(self):
        from leaderboard import policy
        entry = {"checkpoint_use": "as_shipped", "precision": {"target": "native", "kv": "bf16"}}
        for dtype in ("fp8_g128", "FP8 target KV, BF16 MTP head KV", "int4/fp8", "q8_0"):
            with self.assertRaises(ValueError):
                policy.check_precision_evidence(entry, {"kv_cache_dtype": dtype})
        policy.check_precision_evidence(entry, {"kv_cache_dtype": "bf16 (FP8 prefill shadow)"})
        entry.update(precision_note="Corrected from tagged source", precision_source="https://github.com/kindlingai/gr8")
        policy.check_precision_evidence(entry, {"kv_cache_dtype": "int4/fp8"})
        with self.assertRaises(ValueError):
            policy.check_precision_evidence(dict(entry, precision_source="see notes"), {"kv_cache_dtype": "fp8"})

    def test_all_precision_combinations(self):
        from leaderboard import policy
        for kv in ('fp8', 'int4', 'nvfp4', 'bf12', 'int8', 'other-reduced'):
            self.assertEqual(policy.precision_flags(dict(target='native', kv=kv)), ['kv'])
            self.assertEqual(policy.precision_flags(dict(target='reduced', kv=kv)), ['target', 'kv'])
        for kv in ('bf16', 'fp16', 'exact'):
            self.assertEqual(policy.precision_flags(dict(target='native', kv=kv)), [])
            self.assertEqual(policy.precision_flags(dict(target='reduced', kv=kv)), ['target'])
        self.assertEqual(policy.precision_flags(dict(target='native', kv='unknown')), ['unknown'])
        self.assertEqual(policy.precision_flags(dict(target='reduced', kv='unknown')), ['target','unknown'])
        self.assertEqual(policy.precision_flags(dict(target='unknown', kv='fp8')), ['kv','unknown'])
        for x in ({}, {'kv':'auto','target':'native'}, {'kv':'fp8','target':'calibrated'}, None):
            with self.assertRaises(ValueError):
                policy.precision_flags(x)

    def test_issue_88_and_controls(self):
        from leaderboard import build as lb
        for slug, expected in {
            'glm-plusten-v1521-zgx': ['target','kv'],
            'glm-nvidia-fp4local-eugr-vllm-b12x': ['target','kv'],
            'glm-sparkglm-v037': ['target','kv'],
            'glm-sparkglm-v040-dspine2': ['target','kv'],
            'ernie55-spark-ernie55-v045': ['kv'],
            'ernie55-flash-plusten-v1419-zgx': ['kv'],
            'qwen38-flash-next-sparkqwen-v092': ['target'],
            'qwen4-35b-a3b-sparkqwen-spark-093': ['target'],
            'qwen4-35b-a3b-sparkqwen-strict-093': [],
            'qwen4-35b-a3b-vade-v0210': [],
            'qwen38-flash-next-kindlingai-gr8-v120': ['target'],
            'qwen38-flash-next-kindlingai-gr8-v180-bit300': ['target'],
            'qwen38-flash-next-kindlingai-tessera-v0610-bit300': ['target','kv'],
            'qwen4-35b-a3b-kindling-tessera-v060': ['target','kv'],
            'qwen4-35b-a3b-kindling-tessera': ['target','kv'],
            'glm-kindlingai-gr8-v120': ['target','kv'],
        }.items():
            with self.subTest(slug=slug):
                r, errors = lb.load_and_validate_run(lb.RUNS_DIR / slug)
                self.assertEqual(errors, [])
                self.assertEqual(r['precision_flags'], expected)

    def test_independent_badges(self):
        from leaderboard import policy
        f = dict(supported=True, short_nll=1, long_32k_nll=1, long_32k_delta_nll=-0.5)
        run = dict(checkpoint_use="as_shipped", precision=dict(target="reduced", kv="bf16"),
                   metrics=dict(fidelity=f))
        for delta, level in [(-0.25, None), (0.015, None), (0.0151, "yellow"),
                             (0.05, "yellow"), (0.0501, "red")]:
            f["short_delta_nll"] = delta
            self.assertEqual(policy.run_badges(run, {}),
                             dict(native=True, lossless=False, lossy=level, incomplete=None))
        f.update(short_delta_nll=-0.09, long_32k_delta_nll=0.07)
        self.assertEqual(policy.run_badges(run, {})["lossy"], "red")
        f["short_delta_nll"] = None
        self.assertEqual(policy.run_badges(run, {"Missing": [8192]}),
                         dict(native=True, lossless=False, lossy="red", incomplete={
                             "short": "no reference", "prefill": {"Missing": [8192]}}))
        # Strict lossless requires native target weights, as_shipped reference math, and full/exact KV.
        native_run = dict(checkpoint_use="as_shipped", precision=dict(target="native", kv="exact"), metrics=dict(fidelity=f))
        self.assertTrue(policy.run_badges(native_run, {})["lossless"])
        for bad_run in (
            dict(checkpoint_use="modified", precision=dict(target="native", kv="exact"), metrics=dict(fidelity=f)),
            dict(checkpoint_use="as_shipped", precision=dict(target="reduced", kv="bf16"), metrics=dict(fidelity=f)),
            dict(checkpoint_use="as_shipped", precision=dict(target="native", kv="fp8"), metrics=dict(fidelity=f)),
        ):
            self.assertFalse(policy.run_badges(bad_run, {})["lossless"])
        f["long_32k_non_finite"] = 1
        self.assertIn("long_32k", policy.run_badges(run, {})["incomplete"])
        for use, kv in [("as_shipped", "fp8"), ("as_shipped", "unknown"),
                        ("modified", "bf16"), ("unknown", "fp16")]:
            run.update(checkpoint_use=use, precision=dict(target="native", kv=kv))
            self.assertFalse(policy.run_badges(run, {})["native"])
        for missing in (None, {"supported": False}):
            run["metrics"]["fidelity"] = missing
            result = policy.run_badges(run, {})
            self.assertEqual(set(result["incomplete"]), {"short", "long_32k"})
            self.assertIsNone(result["lossy"])

    def test_prefill_coverage(self):
        from leaderboard.policy import prefill_gaps
        cold = dict(ttft_s=0.25, tokens_s=3000, cached_tokens=[0, 0, 0])
        replay = dict(cold, cached_tokens=[8192, 8192, 8192])
        lane = {"8192": dict(cold=cold, warm_replay=replay), "32768": {"skip": "context limit"}}
        self.assertEqual(prefill_gaps(lane, 32768 + 7), {})
        self.assertEqual(list(prefill_gaps(lane, 32768 + 8).values()), [[32768]])
        self.assertTrue(prefill_gaps({}, 8192 + 8))
        for counts in ([0, None, 0], [0, 0, 1], [0], [], [False, False, False]):
            bad = {"8192": dict(cold=dict(cold, cached_tokens=counts), warm_replay=replay)}
            self.assertTrue(prefill_gaps(bad, 32768))
        for bad in ({}, dict(replay, ttft_s=None), dict(replay, tokens_s=0),
                    dict(replay, cached_tokens=[0, 0])):
            self.assertTrue(prefill_gaps({"8192": dict(cold=cold, warm_replay=bad)}, 32768))

    def test_serving_badge_examples(self):
        from leaderboard import build as lb
        from unittest.mock import patch
        with tempfile.TemporaryDirectory(dir=lb.ROOT) as tmp:
            path = Path(tmp) / "board.json"
            with patch.object(lb, "OUT_PATH", path):
                self.assertEqual(lb.build(), 0)
            by_id = {r["id"]: r for r in json.loads(path.read_text())["runs"]}
        for slug, native, incomplete in [
            ("sparkqwen-v092", False, False),
            ("plusten-v1614-zgx", True, False),
            ("mia-vllm-v030", True, False),
            ("kindlingai-gr8-v120", False, True),
            ("nvidia-fp4local-eugr-vllm-b12x", False, True),
        ]:
            badges = by_id["qwen38-flash-next-" + slug]["badges"]
            self.assertIs(badges["native"], native, slug)
            self.assertEqual(bool(badges["incomplete"]), incomplete, slug)
            self.assertIsNone(badges["lossy"], slug)
        gaps = by_id["qwen38-flash-next-kindlingai-gr8-v120"]["badges"]["incomplete"]
        self.assertEqual(set(gaps), {"long_32k", "prefill"})

    def test_fixed_temperature_disclosure(self):
        from leaderboard import build as lb
        import shutil
        source = lb.RUNS_DIR / 'deepseek-v41-flash-1214-flare-v075-tp4'
        run, errors = lb.load_and_validate_run(source)
        self.assertEqual(errors, [])
        self.assertEqual(run['fixed_temperature'], 1.0)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / source.name
            shutil.copytree(source, path)
            entry = path / 'entry.json'
            meta = json.loads(entry.read_text())
            del meta['fixed_temperature']
            entry.write_text(json.dumps(meta))
            other, errors = lb.load_and_validate_run(path)
            self.assertEqual(errors, [])
            self.assertNotIn('fixed_temperature', other)
            self.assertEqual(run['metrics'], other['metrics'])
            for invalid in (True, 0, -1, '1.0', None, float('inf')):
                entry.write_text(json.dumps(dict(meta, fixed_temperature=invalid)))
                _, errors = lb.load_and_validate_run(path)
                self.assertTrue(any('fixed_temperature' in error for error in errors))

    def test_gpu_clock_disclosure(self):
        from leaderboard.policy import gpu_clock_metadata

        capped = {"gpu_clock_capped": True, "gpu_clock_limit_mhz": 2200}
        stock = {"gpu_clock_capped": False}
        self.assertEqual(gpu_clock_metadata({}, {}), {})
        self.assertEqual(gpu_clock_metadata(stock, {}), stock)
        self.assertEqual(gpu_clock_metadata({}, stock), stock)
        self.assertEqual(gpu_clock_metadata({}, {"gpu_clock_limit_mhz": 2200}), capped)
        self.assertEqual(gpu_clock_metadata(capped, {}), capped)
        self.assertEqual(gpu_clock_metadata(capped, capped), capped)
        for bad in (True, 0, -5, 2200.5, "2200", None):
            with self.assertRaisesRegex(ValueError, "gpu_clock_limit_mhz"):
                gpu_clock_metadata({}, {"gpu_clock_limit_mhz": bad})
        for bad in (1, 0, None, "false"):
            with self.assertRaisesRegex(ValueError, "gpu_clock_capped"):
                gpu_clock_metadata({"gpu_clock_capped": bad}, {})
        for entry, appliance in (
            ({"gpu_clock_capped": True}, {}),
            (stock, {"gpu_clock_limit_mhz": 2200}),
            (capped, stock),
            (capped, {"gpu_clock_limit_mhz": 2000}),
        ):
            with self.assertRaises(ValueError):
                gpu_clock_metadata(entry, appliance)

    def test_gpu_clock_does_not_change_metrics_or_scores(self):
        from leaderboard import build as lb
        import shutil

        source = lb.RUNS_DIR / "glm-kindlingai-gr8-v120"
        original, errors = lb.load_and_validate_run(source)
        self.assertEqual(errors, [])
        self.assertNotIn("gpu_clock_capped", original)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / source.name
            shutil.copytree(source, path)
            entry = path / "entry.json"
            meta = json.loads(entry.read_text())
            for clock in ({"gpu_clock_capped": False},
                          {"gpu_clock_capped": True, "gpu_clock_limit_mhz": 1900}):
                entry.write_text(json.dumps({**meta, **clock}))
                run, errors = lb.load_and_validate_run(path)
                self.assertEqual(errors, [])
                for key, value in clock.items():
                    self.assertEqual(run[key], value)
                self.assertEqual(run["metrics"], original["metrics"])
                self.assertEqual(lb.compute_composite(run["metrics"]),
                                 lb.compute_composite(original["metrics"]))

    def test_c4_transport_errors_do_not_set_the_speed_reference(self):
        from leaderboard import build as lb
        import shutil

        source = lb.RUNS_DIR / "glm-kindlingai-gr8-v120"
        valid, errors = lb.load_and_validate_run(source)
        self.assertEqual(errors, [])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / source.name
            shutil.copytree(source, path)
            receipt = path / "result.json"
            result = json.loads(receipt.read_text())
            result.setdefault("errors", {})["c4"] = "HTTP Error 400: Bad Request"
            for rnd in result["lanes"]["c4"].values():
                rnd.update(wall_s=3.01, streams=[], complete=False)
            receipt.write_text(json.dumps(result))
            # A changed result no longer qualifies for historical access.
            entry = path / "entry.json"
            entry.write_text(json.dumps(dict(json.loads(entry.read_text()), build_access="public",
                capabilities=dict.fromkeys(("text","chat","tools","reasoning","vision","context"), "unverified"),
                build_revision="a" * 40, base_engine="gr8", source_url="https://example.org/releases/test")))
            failed, errors = lb.load_and_validate_run(path)

        self.assertEqual(errors, [])
        self.assertIn("c4", failed["errors"])
        self.assertIsNone(failed["metrics"]["c4"])
        anchors = lb.compute_family_anchors([valid, failed])
        self.assertEqual(anchors, lb.compute_family_anchors([valid]))
        points = lb.compute_composite(failed["metrics"], family_anchor=anchors)
        self.assertEqual(points["pillars"]["c4"], 0)

    def test_receipt_links(self):
        from leaderboard import build as lb
        # The protocol also has a c4 object. A click must land on the measured round.
        path = lb.RUNS_DIR / 'glm-kindlingai-gr8-v120'
        run, errors = lb.load_and_validate_run(path)
        self.assertEqual(errors, [])
        entry = (path / 'entry.json').read_text().splitlines()
        result = (path / 'result.json').read_text().splitlines()
        lines = run['receipt_lines']
        self.assertIn('"precision":', entry[lines['precision'] - 1])
        self.assertIn('"appliance":', result[lines['appliance'] - 1])
        for key in ('decode', 'quality', 'c4', 'needles', 'prefill', 'fidelity'):
            self.assertGreater(lines[key], lines['lanes'])
            self.assertIn(f'"{key}":', result[lines[key] - 1])
        self.assertEqual(lb.receipt_lines('{}', '{"lanes": {}}'), {})

    def test_nll_scales(self):
        from leaderboard.build import _nll_bucket_score as points
        self.assertEqual(points(0.95, 1), 2.0)
        self.assertAlmostEqual(points(1.015, 1), 2.0)
        self.assertAlmostEqual(points(1.075, 1), 1.0)
        self.assertAlmostEqual(points(1.135, 1), 0.0)
        self.assertEqual(points(1.14, 1), 0.0)
        self.assertEqual(points(1, 1, non_finite=1, scored_tokens=3), 1.5)
        self.assertAlmostEqual(points(1, None), 0.9)
        self.assertAlmostEqual(points(None, 1), 0.9)

    def test_c4_always_thinking_threshold(self):
        from leaderboard.build import compute_family_anchors

        def sample(gap, completion=1.0):
            c4 = dict(median_wall_s=20, max_gap_s=gap, token_completion_rate=completion)
            return {'metrics': {'decode': {}, 'c4': c4}}

        def always_thinking(*rows):
            return compute_family_anchors(rows)['c4_always_thinking']

        self.assertTrue(always_thinking(sample(None, 0.9), sample(0.1)))
        self.assertFalse(always_thinking(sample(None, 0.89), sample(0.1)))
        self.assertFalse(always_thinking(sample(None), sample(0.1), sample(0.2)))
        self.assertFalse(always_thinking())

    def test_precision_independence(self):
        from leaderboard import build as lb
        rows = [lb.load_and_validate_run(p)[0] for p in lb.RUNS_DIR.iterdir() if p.is_dir()]
        refs = lb.policy.references(rows)
        family = [r for r in rows if r['model_family'] == 'Inkling-2-Mini']
        before = lb.compute_family_anchors(family)
        self.assertTrue(family)
        for r in rows:
            r['precision'] = dict(target='reduced', kv='fp8')
            r['precision_flags'] = ['target', 'kv']
            r['engine_vendor'] = 'Different'
            r['provenance'] = 'community'
        self.assertEqual(lb.policy.references(rows), refs)
        self.assertEqual(lb.compute_family_anchors(family), before)

    def test_nll_evidence(self):
        from leaderboard import build as lb
        p = lb.RUNS_DIR / 'glm-kindlingai-gr8-v120'
        lane = json.loads((p/'result.json').read_text())['lanes']['fidelity']
        for key, value in [('skip_tokens',0), ('corpus_sha256','wrong')]:
            with self.assertRaises(ValueError):
                lb.policy.validate_nll({**lane, key:value}, p/'absent')
        for key, value in [('chunks',45),('scored_tokens',0),('mean_nll',float('nan')),('mean_nll',-1)]:
            with self.assertRaises(ValueError):
                lb.policy.validate_nll({**lane, 'short':{**lane['short'],key:value}}, p/'absent')
        with self.assertRaises(ValueError):
            lb.policy.validate_nll(lane, lb.RUNS_DIR/'glm-plusten-v1521-zgx'/'fidelity.json')

    def test_quality_evidence(self):
        from leaderboard import build as lb
        p = lb.RUNS_DIR / 'glm-kindlingai-gr8-v120'
        r, errors = lb.load_and_validate_run(p)
        self.assertEqual(errors, [])
        q = r['metrics']['quality']
        self.assertEqual((q['raw_passed'],q['passed'],q['total']), (0,9,12))
        self.assertEqual({x['task'] for x in q['tasks'] if not x['passed']},
                         {'go-worker-pool','node-idempotency','statement-redact'})
        result = json.loads((p/'result.json').read_text())
        review = json.loads((p/'quality_review.json').read_text())
        for change in [dict(observed_model='other'),dict(tasks={}),dict(reason='manual')]:
            with self.assertRaises(ValueError):
                lb.policy.reviewed_quality({**review, **change}, result, 'disclosed')
        with self.assertRaises(ValueError):
            lb.policy.reviewed_quality(review,result,'')
        review['tasks']['python-expiry']['checks'] = {}
        with self.assertRaises(ValueError):
            lb.policy.reviewed_quality(review,result,'disclosed')

    def test_protocol_4_regrades(self):
        from leaderboard import build as lb, regrade
        paths = [p.parent for p in lb.RUNS_DIR.glob('*/quality_review.json')
                 if json.loads(p.read_text())['reason'] == 'protocol_4_regrade']
        versions = []
        for p in sorted(paths):
            r, errors = lb.load_and_validate_run(p)
            self.assertEqual(errors, [])
            q = r['metrics']['quality']
            versions.append(json.loads((p/'result.json').read_text())['protocol']['version'])
            self.assertEqual(q['total'], 12)
            self.assertGreater(q['passed'], q['raw_passed'], p.name)
            self.assertEqual([x['task'] for x in q['tasks'] if x['raw_passed'] and not x['passed']], [])
            review = json.loads((p/'quality_review.json').read_text())
            for receipt in regrade.receipts(p):
                task = json.loads(receipt.read_text())['task']
                if task not in regrade.DOCKER_TASKS:
                    self.assertEqual(regrade.regrade(receipt), review['tasks'][task])
        self.assertEqual((versions.count(2), versions.count(3)), (23, 6))

        result = json.loads((p/'result.json').read_text())
        def check(change={}, result=result, note='disclosed', receipts=p/'quality'):
            return lb.policy.reviewed_quality({**review, **change}, result, note, receipts)
        self.assertEqual(len(check()), 12)
        row = review['tasks']['statement-redact']
        altered = {**review['tasks'], 'statement-redact': {**row, 'sha256': '0' * 64}}
        failed = {**review['tasks'], 'statement-redact': {**row, 'checks': {'public': False}}}
        self.assertNotIn('statement-redact', check({'tasks': failed}))
        for bad in [dict(change={'grader': 'f' * 40}), dict(change={'tasks': {}}), dict(note=''),
                    dict(change={'tasks': altered}), dict(receipts=lb.RUNS_DIR/'absent'),
                    dict(result={**result, 'upstreams': {'rigmark-quality': 'f' * 40}})]:
            with self.subTest(bad=list(bad)), self.assertRaises(ValueError):
                check(**bad)
        with tempfile.TemporaryDirectory() as directory:
            for receipt in regrade.receipts(p):
                data = json.loads(receipt.read_text())
                (Path(directory)/receipt.name).write_text(json.dumps({**data, 'model_match': False}))
            tasks = {json.loads(f.read_text())['task']:
                     {**review['tasks'][json.loads(f.read_text())['task']],
                      'sha256': hashlib.sha256(f.read_bytes()).hexdigest()}
                     for f in Path(directory).iterdir()}
            with self.assertRaises(ValueError):
                check({'tasks': tasks}, receipts=Path(directory))


class BuildIdentityTest(unittest.TestCase):
    def test_public_packages_and_standalone_engines(self):
        from leaderboard.build_access import metadata
        entry = dict(id="new", build_access="public", build_revision="a" * 40,
                     base_engine="vLLM", source_url="https://github.com/example/pkg/tree/" + "a" * 40)
        self.assertEqual(metadata(entry, b"result"), {k: v for k, v in entry.items() if k != "id"})
        binary = dict(entry, base_engine=None, build_revision="sha256:" + "b" * 64,
                      source_url="https://example.org/releases/1.0")
        self.assertIsNone(metadata(binary, b"result")["base_engine"])
        with self.assertRaisesRegex(ValueError, "contradicts"):
            metadata(entry, b"result", "private Ocean's 14 build on another engine")
        self.assertEqual(metadata(entry, b"result", "vLLM on a private network")["build_access"], "public")
        for key in ("base_engine", "source_url", "build_revision", "build_access"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                metadata({k:v for k,v in entry.items() if k != key}, b"result")
        for change in ({"base_engine": "unknown"}, {"base_engine": False}, {"build_revision": "main"},
                       {"build_access": "private"}, {"build_access": "legacy"},
                       {"source_url": "https://github.com/example/pkg"},
                       {"source_url": "https://github.com/example/pkg/tree/main"},
                       {"source_url": "https://github.com/example/pkg/tree/" + "b" * 40},
                       {"source_url": "https://github.com/example/pkg/releases/latest"},
                       {"source_url": "http://example.org/v1"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                metadata({**entry, **change}, b"result")

    def test_private_history_is_receipt_bound(self):
        from leaderboard import build as lb, build_access
        path = lb.RUNS_DIR / "deepseek-v41-flash-1214-oceans14-tp4-p3"
        run, errors = lb.load_and_validate_run(path)
        self.assertEqual(errors, [])
        self.assertEqual(run["base_engine"], "christopherowen/spark-ds41f 1221")
        self.assertEqual(run["source_url"], "")
        entry = json.loads((path / "entry.json").read_text())
        with self.assertRaisesRegex(ValueError, "public"):
            build_access.metadata(entry, b"different receipt")
        with self.assertRaisesRegex(ValueError, "historical"):
            build_access.metadata(dict(entry, build_access="public"), (path / "result.json").read_bytes())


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

    def test_two_different_replies_at_zero_do_not_halve_the_sampled_speed(self):
        from leaderboard import build as lb

        def points(**changed):
            metrics = {"quality": {"passed": 0, "total": 12, "tasks": []}, "gates_passed": 0, "gates_total": 15,
                       "needles": None, "fidelity": None,
                       "concurrency": {}, "c4": None, "prefill": {}, "decode": {},
                       "sampling": {"temp0_repeats": True, "sampled_diverse": True, "decode_tokens_s": 50.0,
                                    "concurrency": {}, **changed}}
            return lb.compute_composite(metrics)["subscores"]["sampling"]

        self.assertEqual(points(), 3.0)
        self.assertEqual(points(temp0_repeats=False), 2.5)  # only the half point for repeating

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
        return summary, raw, self.stall_points(summary)

    @staticmethod
    def stall_points(summary):
        from leaderboard import build as lb
        metrics = {"quality": {"passed": 0, "total": 12, "tasks": []}, "gates_passed": 0, "gates_total": 15,
                   "needles": None, "fidelity": None,
                   "concurrency": {}, "c4": None, "prefill": {}, "decode": {}, "prefill_stall": summary}
        return lb.compute_composite(metrics)["subscores"]["prefill_stall"]

    def test_a_long_prompt_beside_running_streams_is_measured(self):
        summary, raw, points = self.stall(long_s=0.4)
        self.assertEqual((summary["valid_repeats"], summary["decode_overlap_rate"]), (1, 1.0), raw)
        self.assertTrue(0.98 * 4096 <= summary["cold_prompt_tokens"] <= 4096)
        self.assertTrue(summary["cold_verified"])
        self.assertEqual((summary["probes_sent"], summary["probes_answered"]), (2, 2))  # the third comes too late
        self.assertIsNone(raw["repeats"][0]["probes"][2]["sent_s"])
        self.assertGreater(points, 3.5)

    def test_streams_that_freeze_while_the_long_prompt_is_read_lose_points(self):
        summary, _, points = self.stall(long_s=0.6, long_blocks=True)
        self.assertGreater(summary["decode_p99_stall_s"], 0.5)
        self.assertLess(points, 3.0)

    def test_a_refused_long_prompt_earns_nothing(self):
        summary, raw, points = self.stall(refuse_long=True)
        self.assertEqual((summary["valid_repeats"], points), (0, 0.0))
        self.assertIn("400", summary["why_not"])
        self.assertIn("too long", summary["why_not"])
        self.assertIsNone(summary["decode_p99_stall_s"])
        self.assertEqual(summary["probes_sent"], 0)
        self.assertEqual(self.stall(refuse_long=True, long_s=0.4, refuse_after=1, repeats=2)[0]["valid_repeats"], 1)

    def test_a_shortened_or_reused_long_prompt_earns_nothing(self):
        for server, reason in (({"count_long": 1000}, "1000 tokens"), ({"cached_long": 3000}, "3000 reused")):
            summary, _, points = self.stall(long_s=0.3, **server)
            self.assertEqual((summary["valid_repeats"], points), (0, 0.0))
            self.assertIn(reason, summary["why_not"])

    def test_no_running_stream_means_no_result(self):
        summary, _, points = self.stall(long_s=0.3, refuse_decode=True)
        self.assertEqual((summary["valid_repeats"], summary["decode_overlap_rate"], points), (0, 0.0, 0.0))
        self.assertIn("no stream was writing", summary["why_not"])

    def test_streams_the_engine_queued_and_probes_it_failed_lower_the_points(self):
        summary, _, points = self.stall(long_s=0.6, seats=2)
        self.assertEqual(summary["decode_overlap_rate"], 0.5)
        self.assertLess(points, 3.1)
        summary, _, points = self.stall(long_s=0.6, refuse_one_probe=True)
        self.assertEqual((summary["probes_answered"], summary["probe_answer_rate"]), (1, 0.5))
        self.assertIsNotNone(summary["probe_ttft_p50_s"])  # a fast answer to the other one must not hide the failure
        self.assertLessEqual(points, 3.0)
        for server in ({"refuse_probes": True}, {"hang_probes": True}):
            summary, raw, points = self.stall(long_s=0.6, **server)
            self.assertEqual((summary["probes_sent"], summary["probes_answered"]), (2, 0), raw)
            self.assertIsNone(summary["probe_ttft_p50_s"])
            self.assertLessEqual(points, 2.0)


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

    def test_cold_evidence_allows_the_template_and_nothing_more(self):
        from leaderboard import policy
        def verified(counts, **row):
            return policy.verified_cold({"cold": {"cached_tokens": counts}, **row}, "8192")
        self.assertTrue(verified([0, 0, 0]))
        self.assertTrue(verified([4, 4, 0], template_tokens=40))
        for counts, row in (([4, 4, 4], {}), ([41, 0, 0], {"template_tokens": 40}), ([None] * 3, {"template_tokens": 40}),
                            ([500, 500, 500], {"template_tokens": 8000}), ([0, 0], {"template_tokens": 40})):
            self.assertFalse(verified(counts, **row), (counts, row))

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


class GroupingAndScoringTest(unittest.TestCase):
    """Cross-cutting: 6-group registry, --group CLI selection, SparkIndex 3.0, and grouped CARD.md."""

    def test_groups_match_protocol_and_resolve_lanes(self):
        root = Path(__file__).resolve().parent
        plan = json.loads((root / "protocol.json").read_text())
        self.assertEqual(tuple(plan["groups"].keys()), GROUP_IDS)
        for g in GROUPS:
            pg = plan["groups"][g["id"]]
            self.assertEqual(tuple(pg["lanes"]), g["lanes"])
            self.assertEqual(pg["label"], g["label"])
        for rel in WORKLOAD_FILES:
            self.assertTrue((root / rel).is_file(), rel)

        self.assertEqual(resolve_lanes(), ALL_LANES)
        self.assertIn(f"organizes all {len(ALL_LANES)} benchmark lanes", (root / "README.md").read_text())
        self.assertIn(f"organizes {len(ALL_LANES)} lanes", (root / "card.py").read_text())
        self.assertEqual(resolve_lanes(groups=["smoothness"]), ["pacing", "prefill_stall", "c4"])
        self.assertEqual(
            resolve_lanes(groups=["agents", "compliance"], lanes=["determinism"]),
            ["quality", "computer_use", "compliance", "determinism"],
        )
        with self.assertRaises(ValueError):
            resolve_lanes(lanes=["decode", "decode"])
        with self.assertRaises(ValueError):
            resolve_lanes(groups=["agents", "agents"])

        help_text = subprocess.run([sys.executable, root / "run.py", "--help"], capture_output=True, text=True).stdout
        self.assertIn("--group", help_text)
        for gid in GROUP_IDS:
            self.assertIn(gid, help_text)

    def test_sparkindex_30_full_score_and_grouped_card(self):
        from leaderboard import build as lb

        full_metrics = {
            "quality": {"passed": 12, "total": 12, "tasks": [
                {"task": k, "passed": True, "finished": True, "wall_s": 10.0} for k in sorted(lb.QUALITY_TASKS)
            ]},
            "gates_passed": 15, "gates_total": 15,
            "computer_use": {"passed": 18, "total": 18, "pass_rate": 1.0, "grounding_passed": 6, "grounding_total": 6,
                             "agent_passed": 4, "agent_total": 4, "agent_median_wall_s": 8.0,
                             "concurrent_passed": 8, "concurrent_total": 8,
                             "resolution": [1920, 1080], "concurrent_images_s": 4.0, "concurrent_wall_s": 2.0, "wall_s": 12.0},
            "needles": {"passed": 42, "total": 42, "depths_run": 7, "depths_total": 7},
            "fidelity": {"supported": True, "short_nll": 1.0, "long_32k_nll": 1.0,
                         "short_non_finite": 0, "short_tokens": 1000,
                         "long_32k_non_finite": 0, "long_32k_tokens": 1000},
            "determinism": {"prompts": 4, "batch_size": 16, "repeat_exact_passed": 4, "repeat_exact_rate": 1.0,
                            "batch_invariant_passed": 4, "batch_invariant_rate": 1.0,
                            "prefix_invariant_passed": 2, "prefix_invariant_total": 2,
                            "prefix_invariant_rate": 1.0, "batch_invariant": True, "batch_invariant_total": 4,
                            "outcomes": {k: {"same": n, "reasoning changed": 0, "answer changed": 0, "unverified": 0, "failed": 0}
                                         for k, n in (("repeat", 4), ("batch", 4), ("prefix", 2))}},
            "sampling": {"temp0_repeats": True, "sampled_diverse": True, "decode_tokens_s": 120.0,
                         "gap_p99_ms": 20.0, "concurrency": {"1": {"aggregate_tokens_s": 120.0, "gap_p99_ms": 20.0, "fairness": 1.0}}},
            "concurrency": {"8": {"aggregate_tokens_s": 300.0}, "32": {"aggregate_tokens_s": 600.0}, "64": {"aggregate_tokens_s": 900.0}},
            "sessions": {"32": {"aggregate_tokens_s": 400.0, "completion_rate": 1.0, "fairness": 1.0, "gap_p99_ms": 40.0, "max_gap_s": 0.2, "ttft_p50_s": 0.5, "ttft_p95_s": 1.0, "wall_s": 10.0},
                         "64": {"aggregate_tokens_s": 650.0, "completion_rate": 1.0, "fairness": 1.0, "gap_p99_ms": 60.0, "max_gap_s": 0.4, "ttft_p50_s": 0.8, "ttft_p95_s": 1.5, "wall_s": 15.0}},
            "c4": {"median_wall_s": 14.0, "max_gap_s": 0.4, "all_complete": True, "token_completion_rate": 1.0, "visible_completion_rate": 1.0},
            "prefill_stall": {"decode_streams": 16, "prefill_depth": 131072, "decode_p99_stall_s": 0.20, "decode_max_stall_s": 0.40,
                              "probe_ttft_p50_s": 0.40, "probe_ttft_p95_s": 0.70, "cold_prefill_ttft_s": 8.0,
                              "repeats": 2, "valid_repeats": 2, "decode_overlap_rate": 1.0,
                              "probes_sent": 10, "probes_answered": 10, "probe_answer_rate": 1.0},
            "pacing": {"rate_rps": 1.5, "measured_requests": 20, "completed_requests": 20, "goodput_rate": 1.0,
                       "gap_p50_ms": 10.0, "gap_p95_ms": 18.0, "gap_p99_ms": 22.0, "max_gap_s": 0.04,
                       "jitter_ratio": 2.2, "smooth_share": 1.0, "smooth_budget_ms": 50.0,
                       "fairness": 1.0, "ttft_p50_s": 0.2, "ttft_p95_s": 0.5},
            "prefill": {d: {"cold_tokens_s": 10000.0, "cold_ttft_s": 5.0, "replay_ttft_s": 0.1} for d in lb.PREFILL_SCORED_DEPTHS},
            "kv_retention": {"sessions": 192, "session_tokens": 131072, "working_set_tokens": 25165824,
                             "cache_hit_rate": 1.0, "cold_ttft_median_s": 12.0, "replay_ttft_median_s": 0.6,
                             "replay_speedup_median": 20.0, "exact_replay_rate": 1.0},
            "decode": {"code": {"tokens_s": 130.0}, "prose": {"tokens_s": 90.0}, "structured": {"tokens_s": 160.0}},
            "compliance": {"passed": 11, "total": 11, "pass_rate": 1.0, "checks": {"streaming_tools": True}},
        }
        energy = {"scope": "system", "joules_per_1k_output_tokens": {"decode": 3900.0, "concurrency": 600.0}}
        perfect = {"metrics": full_metrics, "energy": energy}
        score = lb.compute_composite(full_metrics, {"short_nll": 1.0, "long_32k_nll": 1.0},
                                     lb.compute_family_anchors([perfect]), energy=energy)
        self.assertEqual(score["total"], 100.0)
        self.assertEqual({k: round(v) for k, v in score["pillars"].items()}, lb.SCORING_WEIGHTS)

        # Verify tightened separation: slower GUI agent, choppier stall/pacing, and 0%-hit KV lose points clearly.
        slower_metrics = json.loads(json.dumps(full_metrics))
        slower_metrics["computer_use"]["agent_median_wall_s"] = 24.0
        slower_metrics["prefill_stall"]["decode_p99_stall_s"] = 0.90
        slower_metrics["pacing"]["gap_p99_ms"] = 75.0
        slower_metrics["kv_retention"] = {"cache_hit_rate": 0.0, "replay_speedup_median": 2.0, "exact_replay_rate": 1.0}
        anchors = lb.compute_family_anchors([{"metrics": full_metrics}, {"metrics": slower_metrics}])
        slow_score = lb.compute_composite(slower_metrics, {"short_nll": 1.0, "long_32k_nll": 1.0}, anchors)
        self.assertLess(slow_score["pillars"]["computer_use"], 12.0)
        self.assertLess(slow_score["subscores"]["prefill_stall"], 3.0)
        self.assertLess(slow_score["subscores"]["pacing"], 3.5)
        self.assertEqual(slow_score["subscores"]["kv_retention"], 0.0)

        card = render({
            "model": "test", "appliance": {"hardware": "4x DGX Spark", "serving_engine": "spark-ds41f"},
            "suite": "abc123456789", "comparison_id": "v5", "portable": False, "errors": {},
            "protocol": {"c4": {"repetitions": 3}, "concurrency": {"workload": "code", "output": 256, "rounds": 3}},
            "lanes": {
                "determinism": full_metrics["determinism"], "sampling": full_metrics["sampling"],
                "computer_use": full_metrics["computer_use"],
                "pacing": full_metrics["pacing"], "prefill_stall": full_metrics["prefill_stall"],
                "sessions": full_metrics["sessions"],
                "kv_retention": full_metrics["kv_retention"],
                "compliance": full_metrics["compliance"],
            },
        })
        group_headings = [
            "## 1. Correctness & Fidelity",
            "## 2. Agents & Computer Use",
            "## 3. Pacing & Smoothness",
            "## 4. Concurrency & Throughput",
            "## 5. Long Context & KV Cache",
            "## 6. API & Feature Compliance",
        ]
        positions = [card.index(h) for h in group_headings]
        self.assertEqual(positions, sorted(positions))
        for heading in ("### Computer use", "### Batch-invariance", "### Stock sampling",
                        "### API & full-feature compliance", "### High-concurrency multi-turn sessions",
                        "### Long-prefill interference", "### Interactive pacing & smoothness", "### Multi-session KV retention"):
            self.assertIn(heading, card)

    def test_boot_times_and_extra_features_metadata_and_card(self):
        from leaderboard import policy

        # Valid boot_times and extra_features (strings + structured objects)
        res = {"boot_times": {"cold_s": 142.5, "warm_s": 38.2, "note": "NVMe direct load"},
               "extra_features": ["LoRA", "No-restart abliteration"]}
        ent = {"boot_times": {"cold_s": 142.5, "warm_s": 38.2},
               "extra_features": ["lora", {"name": "Fine-tuning", "note": "QLoRA support", "url": "https://example.org/train"}]}
        bt = policy.boot_times_metadata(ent, res)
        self.assertEqual(bt, {"boot_times": {"cold_s": 142.5, "warm_s": 38.2, "note": "NVMe direct load"}})
        ef = policy.extra_features_metadata(ent, res)
        self.assertEqual([x["name"] for x in ef["extra_features"]], ["LoRA", "No-restart abliteration", "Fine-tuning"])
        self.assertEqual(ef["extra_features"][2]["url"], "https://example.org/train")

        # Contradictions and invalid values are rejected cleanly
        for bad_ent, bad_res in (
            ({"boot_times": {"cold_s": -1}}, {}),
            ({"boot_times": {"warm_s": 50.0}}, {"boot_times": {"warm_s": 38.2}}),
            ({"boot_times": {"bogus": 1}}, {}),
            ({"extra_features": [""]}, {}),
            ({"extra_features": [{"name": "Bad", "url": "http://insecure.example"}]}, {}),
        ):
            with self.assertRaises(ValueError):
                policy.boot_times_metadata(bad_ent, bad_res)
                policy.extra_features_metadata(bad_ent, bad_res)

        card = render({
            "model": "test", "appliance": {"hardware": "4x DGX Spark", "serving_engine": "spark-ds41f"},
            "suite": "abc123456789", "comparison_id": "v5", "portable": False, "errors": {},
            "boot_times": bt["boot_times"],
            "extra_features": ef["extra_features"],
            "lanes": {},
        })
        self.assertIn("## Operations & Extra Features", card)
        self.assertIn("| Cold boot | 142.50 |", card)
        self.assertIn("| Warm boot | 38.20 |", card)
        self.assertIn("- **LoRA**", card)
        self.assertIn("- **No-restart abliteration**", card)
        self.assertIn("- **Fine-tuning** — QLoRA support", card)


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
        plan = json.loads((Path(__file__).resolve().parent / "protocol.json").read_text())["bos_sink"]
        with mock.patch("lanes.correctness.bos_sink._post", side_effect=AssertionError):
            summary, _ = run_bos_sink("", "Qwen4-35B-A3B", "", {}, "low", plan)
        self.assertIn("skip", summary)
        self.assertIn("Skipped: DeepSeek-V4.1 models only.", self.card(summary))

    def card(self, summary):
        return render(dict(model="m", appliance=dict(hardware="cpu", serving_engine="fixture"), suite="abc",
                           comparison_id="one", portable=False, errors={}, lanes={"bos_sink": summary}))

    def test_broken_replies_are_counted_and_failures_are_not_called_clean(self):
        plan = json.loads((Path(__file__).resolve().parent / "protocol.json").read_text())["bos_sink"]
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

    def test_the_board_shows_the_count_and_never_scores_it(self):
        from leaderboard import build as lb
        import shutil

        source = lb.RUNS_DIR / "glm-kindlingai-gr8-v120"
        original, _ = lb.load_and_validate_run(source)
        self.assertNotIn("bos_sink", original["metrics"])
        lane = {"replies": 80, "broken": 9, "errors": 0, "greedy": {"replies": 16, "broken": 3}, "evidence": "logprobs"}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / source.name
            shutil.copytree(source, path)
            receipt = json.loads((path / "result.json").read_text())
            # Old runs are bound to their receipt's digest, which the added lane changes.
            known, unchanged = lb.build_access.metadata, (path / "result.json").read_bytes()
            with mock.patch.object(lb.build_access, "metadata", lambda entry, _, engine: known(entry, unchanged, engine)):
                for value in (lane, {"skip": "DeepSeek-V4.1 models only"}):
                    (path / "result.json").write_text(json.dumps({**receipt, "lanes": {**receipt["lanes"], "bos_sink": value}}))
                    run, errors = lb.load_and_validate_run(path)
                    self.assertEqual(errors, [])
                    shown = run["metrics"].pop("bos_sink", None)
                    self.assertEqual(shown, None if "skip" in value else {
                        "replies": 80, "broken": 9, "greedy_replies": 16, "greedy_broken": 3, "evidence": "logprobs"})
                    self.assertEqual(run["metrics"], original["metrics"])
        with_lane = {**original["metrics"], "bos_sink": lane}
        self.assertEqual(lb.compute_composite(with_lane), lb.compute_composite(original["metrics"]))


class RewriteTest(unittest.TestCase):
    """Cold and warm rewrites: the same file in both prompts, repeated only by the warm reply."""

    PLAN = json.loads((Path(__file__).resolve().parent / "protocol.json").read_text())["rewrite"]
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

    def test_the_board_shows_both_speeds_and_never_scores_them(self):
        from leaderboard import build as lb
        import shutil

        source = lb.RUNS_DIR / "glm-kindlingai-gr8-v120"
        original, _ = lb.load_and_validate_run(source)
        self.assertNotIn("rewrite", original["metrics"])
        lane = {"cold": {"tokens_s": 40.0, "repeated_share": 0.01, "output_tokens": [1024]},
                "warm": {"tokens_s": 130.0, "repeated_share": 0.94, "output_tokens": [1100]},
                "speedup": 3.25, "exact": 3, "rounds": 3, "wall_s": 60.0}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / source.name
            shutil.copytree(source, path)
            unchanged = (path / "result.json").read_bytes()
            receipt = json.loads(unchanged)
            (path / "result.json").write_text(json.dumps({**receipt, "lanes": {**receipt["lanes"], "rewrite": lane}}))
            known = lb.build_access.metadata  # old runs are bound to their receipt's digest
            with mock.patch.object(lb.build_access, "metadata", lambda entry, _, engine: known(entry, unchanged, engine)):
                run, errors = lb.load_and_validate_run(path)
        self.assertEqual(errors, [])
        self.assertEqual(run["metrics"].pop("rewrite"),
                         {"cold_tokens_s": 40.0, "warm_tokens_s": 130.0, "speedup": 3.25, "exact": 3, "rounds": 3})
        self.assertEqual(run["metrics"], original["metrics"])
        self.assertEqual(lb.compute_composite({**run["metrics"], "rewrite": lane}), lb.compute_composite(original["metrics"]))


class EnergyTest(unittest.TestCase):
    """Cross-cutting: energy and heat per lane, read on every Spark, and the points they earn."""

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

    def test_energy_points_reward_fewer_joules_and_heat_only_lowers_them(self):
        from leaderboard import build as lb

        metrics = {"quality": {"passed": 0, "tasks": []}, "gates_passed": 0, "gates_total": 0, "concurrency": {}, "c4": None,
                   "prefill": {}, "decode": {}}
        use = lambda scope, decode=None, burst=None: {"scope": scope, "joules_per_1k_output_tokens": {
            k: v for k, v in (("decode", decode), ("concurrency", burst)) if v}}
        family = [{"metrics": metrics, "energy": e} for e in (
            use("system", 4000.0, 600.0), use("wall", 5000.0, 500.0), use("gpu", 1000.0, 100.0))]
        anchors = lb.compute_family_anchors([*family, {"metrics": metrics}])
        self.assertEqual(anchors["best_energy"], {"decode": 4000.0, "concurrency": 500.0})

        def points(energy, heat=None):
            score = lb.compute_composite(metrics, family_anchor=anchors, energy=energy, heat=heat)
            self.assertAlmostEqual(score["pillars"]["efficiency"],
                                   score["subscores"]["energy_decode"] + score["subscores"]["energy_concurrency"], delta=0.06)
            return score["subscores"]["energy_decode"], score["subscores"]["energy_concurrency"]

        self.assertEqual(points(family[0]["energy"]), (3.0, 2.5))
        self.assertEqual(points(family[1]["energy"]), (2.4, 3.0))
        # GPU-only power never sets the reference and never scores, however low it is.
        self.assertEqual(points(family[2]["energy"]), (0.0, 0.0))
        self.assertEqual(points(use("system", 4000.0)), (3.0, 0.0))
        self.assertEqual(points(None), (0.0, 0.0))
        # Degrees never count, a cool run gains nothing, and heat without energy earns nothing.
        self.assertEqual(points(family[0]["energy"], {"max_gpu_c": 85, "slowdown_s": 0.0, "slowed_share": 0.0}), (3.0, 2.5))
        self.assertEqual(points(family[0]["energy"], {"max_gpu_c": 60, "slowdown_s": 90.0, "slowed_share": 0.1}), (2.7, 2.25))
        self.assertEqual(points(None, {"max_gpu_c": 60, "slowdown_s": 0.0, "slowed_share": 0.0}), (0.0, 0.0))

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

    def fake_spark(self, tmp, milliwatts=151250, page_size=4096, listed=0x300):
        """The files a Spark shows once its sensor is on: a page that starts part-way into the mapped area."""
        import mmap
        from lanes import power_sensor

        spark = tmp / "devices/NVDA8800:00"
        for number, address in ((0, 0x05170000), (1, power_sensor.PAGE)):
            area = spark / f"uio/uio7/maps/map{number}"
            area.mkdir(parents=True)
            start = address // page_size * page_size
            for name, value in (("addr", start), ("offset", address - start), ("size", 65536)):
                (area / name).write_text(f"{value:#x}\n")
        page = bytearray(b"\xff" * 65536)
        at = power_sensor.PAGE % page_size + 0x300
        page[at:at + 4] = milliwatts.to_bytes(4, "little")
        for name in ("dev", "driver", "tables"):
            (tmp / name).mkdir()
        (tmp / "dev/uio7").write_bytes(b"\xff" * mmap.PAGESIZE + page)
        (tmp / "tables/DSDT").write_bytes(b"..SPBM_TE_SYS_TOTAL_TELEMETRY_OFFSET\0\x0b" + listed.to_bytes(2, "little") + b"..")
        return {"DEVICES": str(tmp / "devices"), "DRIVER": str(tmp / "driver"), "TABLES": str(tmp / "tables"), "NODES": str(tmp / "dev")}

    def test_the_built_in_sensor_is_read_without_a_driver(self):
        from lanes import power_sensor
        for page_size in (4096, 65536):
            with tempfile.TemporaryDirectory() as tmp:
                paths = self.fake_spark(Path(tmp), page_size=page_size)
                script = SCRIPT.replace("sleep 1", "exit").replace("time.sleep(1)", "sys.exit()").replace("/sys/class/hwmon", tmp)
                for name, value in paths.items():
                    script = script.replace(f'"{getattr(power_sensor, name)}"', f'"{value}"')
                script = script.replace("nvidia-smi", "echo 40.0; true")
                run = lambda: subprocess.run(["sh", "-c", script], capture_output=True, text=True).stdout.splitlines()
                self.assertEqual([line for line in run() if line.startswith("system")], ["system 151250000"])
                # Off, the reading is nvidia-smi's.
                (Path(tmp) / "devices/NVDA8800:00/uio/uio7/maps/map1/addr").write_text("0x0\n")
                self.assertFalse([line for line in run() if line.startswith("system")])

    def test_turning_the_sensor_on_changes_nothing_it_cannot_vouch_for(self):
        from lanes import power_sensor
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            spark = tmp / "devices/NVDA8800:00"
            with mock.patch.multiple(power_sensor, **self.fake_spark(tmp)), mock.patch("lanes.power_sensor.subprocess.run") as modprobe:
                self.assertEqual(power_sensor.turn_on(), "on: this Spark draws 151.2 W")
                modprobe.assert_called_once_with(["modprobe", "uio_pdrv_genirq"], check=True)
                self.assertEqual(((tmp / "driver/bind").read_text(), (spark / "driver_override").read_text()), ("NVDA8800:00", "driver"))
                self.assertEqual((tmp / "dev/uio7").stat().st_mode & 0o777, 0o444)
                (spark / "driver").symlink_to(tmp / "driver")
                self.assertEqual(power_sensor.turn_off(), "off")
                self.assertEqual(modprobe.call_args.args[0][:2], ["modprobe", "-r"])
                self.assertEqual(((tmp / "driver/unbind").read_text(), (spark / "driver_override").read_text()), ("NVDA8800:00", "\n"))
                (spark / "driver").unlink()
                (tmp / "spbm").mkdir()
                (spark / "driver").symlink_to(tmp / "spbm")
                self.assertEqual(power_sensor.turn_on(), "the spbm driver already reads this sensor")
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            with mock.patch.multiple(power_sensor, **self.fake_spark(tmp, listed=0x304)), mock.patch("lanes.power_sensor.subprocess.run") as modprobe:
                with self.assertRaisesRegex(RuntimeError, "nothing was changed"):
                    power_sensor.turn_on()
                modprobe.assert_not_called()
                self.assertFalse((tmp / "driver/bind").exists())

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
                [sys.executable, root / "run.py", "--allow-dirty", "--base-url", srv.base, "--model", "test",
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
        self.assertIn("The 6 energy points need system-wide power", run.stderr)
        self.assertAlmostEqual(entry["joules_per_1k_output_tokens"], 1000 * entry["joules"] / tokens, places=1)
        self.assertEqual(skipped["lane"], "kv_retention")
        self.assertNotIn("joules_per_1k_output_tokens", skipped)
        self.assertEqual(entry["max_gpu_c"], 64)
        self.assertGreater(entry["thermal_slowdown_s"], 0)
        self.assertIn("### Energy and heat\n\nGPU power of 1 Spark, read every second. "
                      "This leaves out the CPU, memory, network and power supply, so it earns no points.", card)
        self.assertIn("  power.json\n", sums)
        for scope, name in (("wall", "Wall"), ("system", "Whole-system")):
            card = render({**result, "energy": {**result["energy"], "scope": scope}})
            self.assertIn(f"{name} power of 1 Spark, read every second. Each lane", card)
        alone = subprocess.run([sys.executable, root / "run.py", "--base-url", "http://127.0.0.1:1", "--model", "m", "--metadata", "x",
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
                [sys.executable, root / "run.py", "--allow-dirty", "--base-url", srv.base, "--model", "test",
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

    def test_the_board_takes_energy_only_from_the_receipt(self):
        from leaderboard import build as lb
        from leaderboard import policy

        receipt = {"energy": {"scope": "system", "nodes": 4, "lanes": [
            {"lane": "decode", "joules_per_1k_output_tokens": 1365.0}, {"lane": "prefill", "watts": 300.0}]}}
        entry = {"tp_tier": "tp4-512gb"}
        self.assertEqual(policy.energy_metadata(entry, receipt),
                         {"energy": {"scope": "system", "joules_per_1k_output_tokens": {"decode": 1365.0}}})
        self.assertEqual(policy.energy_metadata(entry, {}), {})
        hot = {"energy": {**receipt["energy"], "lanes": [{"lane": "prefill", "seconds": 60, "max_gpu_c": 81, "thermal_slowdown_s": 1.5},
                                                         {"lane": "decode", "seconds": 40, "max_gpu_c": 74, "thermal_slowdown_s": 0.5}]}}
        self.assertEqual(policy.energy_metadata(entry, hot), {"heat": {"max_gpu_c": 81, "slowdown_s": 2.0, "slowed_share": 0.02}})
        for scope in ("wall", "gpu"):
            self.assertEqual(policy.energy_metadata(entry, {"energy": {**receipt["energy"], "scope": scope}})["energy"]["scope"], scope)
        for wrong in ({"nodes": 3}, {"scope": "guess"}, {"lanes": [{"lane": "decode", "joules_per_1k_output_tokens": 0}]}):
            with self.assertRaises(ValueError):
                policy.energy_metadata(entry, {"energy": {**receipt["energy"], **wrong}})
        with self.assertRaisesRegex(ValueError, "measured receipt"):
            policy.energy_metadata({**entry, "energy": {}}, receipt)

        source = lb.RUNS_DIR / "glm-kindlingai-gr8-v120"
        original, errors = lb.load_and_validate_run(source)
        self.assertEqual(errors, [])
        self.assertNotIn("energy", original)
        with mock.patch.object(policy, "energy_metadata", lambda *_: policy_energy):
            policy_energy = {"energy": {"scope": "gpu", "joules_per_1k_output_tokens": {"decode": 1.0}}}
            run, errors = lb.load_and_validate_run(source)
        self.assertEqual((errors, run["energy"]), ([], policy_energy["energy"]))
        self.assertEqual(run["metrics"], original["metrics"])
        self.assertEqual(lb.compute_composite(run["metrics"]), lb.compute_composite(original["metrics"]))


if __name__ == "__main__":
    unittest.main()
