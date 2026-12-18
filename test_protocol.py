# SPDX-License-Identifier: AGPL-3.0-only
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from card import render
from fidelity import measure_fidelity
from field_guide import capture
from needles import grade_answer, run_needles


class ProtocolTest(unittest.TestCase):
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
            request_queue_size = 16  # eight requests open at once

        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as tmp, Server(("127.0.0.1", 0), Endpoint) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            meta = Path(tmp) / "meta.json"
            meta.write_text(json.dumps(dict(
                hardware="cpu", topology="none", model="test", model_revision="1", quantisation="none",
                kv_cache_dtype="none", serving_engine="fixture", context_limit=4096, competing_traffic="none")))
            try:
                run = subprocess.run([sys.executable, root / "run.py", "--base-url",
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
        self.assertEqual(lane["8"]["output_tokens"], [8 * 256] * plan["rounds"])
        self.assertEqual(len(seen), sum(plan["levels"]) * plan["rounds"])
        self.assertTrue(all(b["max_tokens"] == plan["output"] and b["reasoning_effort"] == "low" for b in seen))
        self.assertIn("## RigMark · concurrency", card)

    def test_concurrency_is_not_a_default_lane(self):
        help_text = subprocess.run([sys.executable, Path(__file__).resolve().parent / "run.py", "--help"],
                                   capture_output=True, text=True).stdout
        self.assertIn("concurrency", help_text)
        result = dict(model="test", appliance=dict(hardware="cpu", serving_engine="fixture"),
                      suite="abc", comparison_id="one", portable=False, errors={}, lanes={})
        self.assertNotIn("concurrency", render(result))

    def test_protocol_defaults_include_quality_12_fidelity_and_needles(self):
        root = Path(__file__).resolve().parent
        plan = json.loads((root / "protocol.json").read_text())
        self.assertEqual(plan["version"], 2)
        self.assertEqual(len(plan["quality_tasks"]), 12)
        self.assertNotIn("arkade-add", plan["quality_tasks"])
        self.assertTrue((root / plan["fidelity"]["corpus"]).is_file())
        self.assertEqual(len(plan["needles"]["depths"]), 4)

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
        self.assertGreater(sb["subscores"]["cold_prefill"], 8.0)
        self.assertGreater(sb["subscores"]["replay"], 1.8)
        self.assertLess(sb["subscores"]["replay"], 3.0)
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
        self.assertEqual(s_fast["pillars"]["c4"], 20.0)
        self.assertGreater(s_fast["pillars"]["c4"], s_leak["pillars"]["c4"])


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
                             dict(native=True, lossy=level, incomplete=None))
        f.update(short_delta_nll=-0.09, long_32k_delta_nll=0.07)
        self.assertEqual(policy.run_badges(run, {})["lossy"], "red")
        f["short_delta_nll"] = None
        self.assertEqual(policy.run_badges(run, {"Missing": [8192]}),
                         dict(native=True, lossy="red", incomplete={
                             "short": "no reference", "prefill": {"Missing": [8192]}}))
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
        self.assertEqual(points(0.95, 1), 4)
        self.assertAlmostEqual(points(1.015, 1), 4)
        self.assertAlmostEqual(points(1.075, 1), 2)
        self.assertAlmostEqual(points(1.135, 1), 0)
        self.assertEqual(points(1.14, 1), 0)
        self.assertEqual(points(1, 1, non_finite=1, scored_tokens=3), 3)
        self.assertEqual(points(1, None), 1.8)
        self.assertEqual(points(None, 1), 1.8)

    def test_precision_independence(self):
        from leaderboard import build as lb
        rows = [lb.load_and_validate_run(p)[0] for p in lb.RUNS_DIR.iterdir() if p.is_dir()]
        refs = lb.policy.references(rows)
        family = [r for r in rows if r['model_family'] == 'Inkling-2-Mini']
        before = lb.compute_family_anchors(family)
        self.assertTrue(before['c4_always_thinking'])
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


if __name__ == "__main__":
    unittest.main()
