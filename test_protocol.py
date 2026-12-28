# SPDX-License-Identifier: AGPL-3.0-only
import hashlib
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
        self.assertEqual(plan["version"], 5)
        self.assertEqual(plan["task_output_cap"], 16384)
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

        # 3. Replay scoring is continuous across REPLAY_INSTANT_TTFT_S (0.25s),
        # strictly monotonic in replay TTFT, and awards 0 when speedup <= 1.0 even below 0.25s.
        def _replay_score(cold_t, rep_t):
            m = _base_metrics(prefill={
                "32768": {"cold_tokens_s": 32768.0 / cold_t, "cold_ttft_s": cold_t, "replay_ttft_s": rep_t},
            })
            return lb.compute_composite(m, fid_anc, fam_anc)["subscores"]["replay"]

        # Fast cold prefill (2.17s): 0.25s -> 6.0, 0.294s -> smooth ~5.5 (not a 2.5-pt cliff!)
        self.assertEqual(_replay_score(2.17, 0.02), 6.0)
        self.assertEqual(_replay_score(2.17, 0.25), 6.0)
        r_260 = _replay_score(2.17, 0.26)
        r_294 = _replay_score(2.17, 0.294)
        r_500 = _replay_score(2.17, 0.50)
        self.assertGreater(r_260, 5.8)
        self.assertLess(r_260, 6.0)
        self.assertGreater(r_294, 5.4)
        self.assertLess(r_294, r_260)
        self.assertLess(r_500, r_294)
        self.assertEqual(_replay_score(2.17, 2.17), 0.0)
        # No free replay credit when cold_t <= 0.25s and there is no cache speedup
        self.assertEqual(_replay_score(0.20, 0.20), 0.0)
        # Slow cold prefill (>= 7.5s) still requires 30x speedup for full 6.0 credit
        self.assertEqual(_replay_score(15.0, 0.50), 6.0)
        self.assertLess(_replay_score(15.0, 0.60), 6.0)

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

        self.assertEqual(score()["pillars"]["quality"], 25)
        self.assertEqual(score()["subscores"]["task_speed"], 4)
        self.assertEqual(lb.task_speed_fraction(tasks[0], 20), 1)
        self.assertEqual(lb.task_speed_fraction(tasks[0], 5), 0.5)
        tasks[0].update(finished=False, failure="TimeoutError")
        self.assertEqual(score()["subscores"]["task_checks"], 16)
        self.assertEqual(score()["subscores"]["task_speed"], 3.6667)
        self.assertEqual(score()["subscores"]["decode_gates"], 5)
        tasks[1].update(passed=False, wall_s=0.1)
        metrics["quality"]["passed"] = 11
        self.assertEqual(score()["subscores"]["task_speed"], 3.3333)
        self.assertEqual(score()["subscores"]["task_checks"], 14.6667)
        metrics["quality"] = dict(tasks=[], passed=0, total=0)
        self.assertEqual(score()["pillars"]["quality"], 5)

    def test_build_orders_by_total_exact(self):
        from leaderboard import build as lb
        from unittest.mock import patch
        with tempfile.TemporaryDirectory(dir=lb.ROOT) as tmp:
            path = Path(tmp) / "board.json"
            with patch.object(lb, "OUT_PATH", path):
                self.assertEqual(lb.build(), 0)
            payload = json.loads(path.read_text())
        self.assertEqual(payload["scoring_version"], "2.4")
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


class FamilyRankingTest(unittest.TestCase):
    def test_reviewed_modes_and_new_aliases(self):
        from leaderboard import build as lb
        registry = {"packages": {"p": "e", "q": "e", "r": "e"}, "precision_modes": []}
        def row(package, score, unchanged):
            return dict(id=package, package=package, composite={"total_exact": score},
                        date="2026-12-27", badges={"unchanged": unchanged},
                        model_family="m", tp_tier="t", is_current_best=True,
                        engine_family=package, ranking_mode=package)
        runs = [row("p", 91, False), row("q", 90, False), row("r", 89, True)]
        lb.rank_families(runs, registry, True)
        self.assertEqual([r["is_current_best"] for r in runs], [True, False, False])
        self.assertTrue(all(r["scoring_reference"] for r in runs))
        self.assertEqual(runs[2]["superseded_by"], "p")
        registry["precision_modes"].append("e")
        runs = [row("p", 91, False), row("q", 90, False), row("r", 89, True)]
        lb.rank_families(runs, registry, True)
        self.assertEqual([r["is_current_best"] for r in runs], [True, False, True])
        with self.assertRaisesRegex(ValueError, "Missing maintainer family"):
            lb.rank_families([row("alias", 99, True)], registry, True)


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

    def test_gpu_clock_preserves_raw_metrics_and_applies_clock_penalty(self):
        from leaderboard import build as lb, policy
        import shutil

        source = lb.RUNS_DIR / "glm-kindlingai-gr8-v120"
        original, errors = lb.load_and_validate_run(source)
        self.assertEqual(errors, [])
        self.assertNotIn("gpu_clock_capped", original)
        orig_pen = policy.compute_penalties(original)
        self.assertEqual(orig_pen["clock"], 2.5)
        self.assertIn("clock_undisclosed", orig_pen["reasons"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / source.name
            shutil.copytree(source, path)
            entry = path / "entry.json"
            meta = json.loads(entry.read_text())
            for clock, expected_clock_pen in (
                ({"gpu_clock_capped": False}, 5.0),
                ({"gpu_clock_capped": True, "gpu_clock_limit_mhz": 2520}, 5.0),
                ({"gpu_clock_capped": True, "gpu_clock_limit_mhz": 2200}, 0.0),
                ({"gpu_clock_capped": True, "gpu_clock_limit_mhz": 1900}, 0.0),
            ):
                entry.write_text(json.dumps({**meta, **clock}))
                run, errors = lb.load_and_validate_run(path)
                self.assertEqual(errors, [])
                for key, value in clock.items():
                    self.assertEqual(run[key], value)
                self.assertEqual(run["metrics"], original["metrics"])
                pen = policy.compute_penalties(run)
                self.assertEqual(pen["clock"], expected_clock_pen)
                comp_orig = lb.compute_composite(original["metrics"], penalties=orig_pen)
                comp_run = lb.compute_composite(run["metrics"], penalties=pen)
                self.assertEqual(comp_run["raw_total_exact"], comp_orig["raw_total_exact"])
                self.assertAlmostEqual(
                    comp_run["total_exact"],
                    max(0.0, comp_run["raw_total_exact"] - pen["_total_exact"]),
                    places=4,
                )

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
            from unittest.mock import patch
            self.assertIn("historical result", lb.load_and_validate_run(path)[1][0])
            with patch.dict(lb.HISTORICAL, {path.name: hashlib.sha256(receipt.read_bytes()).hexdigest()}):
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


class OfficialWeightsTest(unittest.TestCase):
    def test_official_weights_come_from_the_maker_and_run_unmodified(self):
        sys.path.insert(0, str(Path(__file__).parent / "leaderboard"))
        from capabilities import official_weights

        def run(profile, model, target="reduced", native=True):
            return dict(capabilities={"profile": profile}, appliance={"model": model},
                        precision={"target": target}, badges={"native": native})

        for want, *args in (
                (True, "Qwen4-35B-A3B", "Qwen4-35B-A3B", "native"),
                (True, "MiniCPM5-15B-A2.5B", "openbmb/MiniCPM5-15B-A2.5B-GGUF (Q4_K_M)"),
                (False, "Qwen4-35B-A3B", "Qwen4-35B-A3B", "native", False),
                (False, "Qwen3.8-27B", "nvidia/Qwen3.8-27B-NVFP4"),
                (False, "Qwen3.8-27B", "Qwen-fans/Qwen3.8-27B-Q4"),
                (False, "Nemotron Super VL", "local checkpoint", "native")):
            self.assertIs(official_weights(run(*args)), want, args)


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


class RankedDecodeTests(unittest.TestCase):
    def test_matched_and_fresh(self):
        from leaderboard.decode5 import cases
        a = list(cases("paired"))
        self.assertEqual(a, list(cases("paired")))
        self.assertEqual(len({c[2] for c in a}), 15)
        self.assertEqual(len({c[3] for c in a if c[3]}), 5)
        for kind in ("code", "prose", "structured"):
            self.assertNotEqual([c[2] for c in a if c[0] == kind],
                                [c[2] for c in cases("fresh") if c[0] == kind])

    def test_ranked_receipt(self):
        from leaderboard import decode5 as d
        plan = json.loads((d.ROOT / "protocol.json").read_text())
        result = dict(protocol=plan, trial="test", model="m", comparison_id="test", effort="low")
        prompts = iter(d.cases("test"))

        class Client:
            def stream(self, path, body):
                kind, i, prompt, spec = next(prompts)
                self_outer.assertTrue(body["messages"][-1]["content"].endswith(prompt))
                text = "repeated output"
                if spec:
                    a, b, start = spec
                    text = json.dumps([{a: n, b: n*n} for n in range(start, start+50)])
                return dict(output=text, output_sha256=d.digest(text), finish_reason="stop",
                            stream_done_marker=True, completion_tokens=101, decode_seconds=1,
                            decode_tokens_per_second=100, measured_sse_events=5,
                            ttft_seconds=.1, time_to_last_output_seconds=1.1, wall_seconds=1.2)
        self_outer = self
        raw, summary = d.measure(result, Client())
        self.assertEqual(len(raw["duplicate_outputs"]), 9)
        self.assertEqual(summary["structured"]["gate"]["passed"], 5)
        result["lanes"] = {"decode": summary}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "rigmark.json").write_text(json.dumps(raw))
            d.validate(path, result)
            for change in (dict(trial="other"), dict(protocol={"version": 4}), dict(experimental=True)):
                with self.assertRaises(ValueError):
                    d.validate(path, dict(result, **change))
            row = raw["decode"]["structured"]["runs"][0]
            row.update(output="[]", output_sha256=d.digest("[]"))
            (path / "rigmark.json").write_text(json.dumps(raw))
            with self.assertRaises(ValueError):
                d.validate(path, result)


class IntegrityScoringTest(unittest.TestCase):
    def _clean_telemetry(self, count=1, name="NVIDIA GB10", cap="12.1", cur_mhz=2190, max_mhz=3003, app_mhz=None):
        gpus = [{
            "name": name,
            "pci_device_id": "0x290010DE",
            "memory_total_mib": None,
            "clocks_max_sm_mhz": max_mhz,
            "clocks_applications_graphics_mhz": app_mhz,
            "clocks_current_graphics_mhz": cur_mhz,
            "enforced_power_limit_w": 140.0,
            "driver_version": "580.178.04",
            "compute_cap": cap,
        } for _ in range(count)]
        sample = {
            "scope": "local_endpoint",
            "verified": True,
            "arch": "aarch64",
            "mem_total_kib": 134217728,
            "gpu_count": count,
            "gpus": gpus,
            "max_observed_sm_clock_mhz": cur_mhz,
        }
        return {**sample, "samples": {"start": sample, "end": sample}}

    def _clean_run(self, **overrides):
        base = {
            "id": "clean-run",
            "model_family": "Qwen4-35B-A3B",
            "tp_tier": "tp1-128gb",
            "hardware_group": "1× DGX Spark",
            "hardware_short": "1× DGX Spark (TP1)",
            "context_limit": 1048576,
            "gpu_clock_capped": True,
            "gpu_clock_limit_mhz": 2200,
            "appliance": {"hardware": "1x NVIDIA DGX Spark (GB10, 128 GB unified memory)", "context_limit": 1048576},
            "capabilities": {
                "profile": "Qwen4-35B-A3B",
                "status": "complete",
                "features": {
                    "text": "verified", "chat": "verified", "tools": "verified",
                    "reasoning": "verified", "context": "verified", "vision": "verified", "video": "verified",
                },
            },
            "hardware_telemetry": self._clean_telemetry(count=1, cur_mhz=2190),
        }
        base.update(overrides)
        return base

    def test_clean_run_gets_zero_penalty(self):
        from leaderboard import build as lb, policy
        run = self._clean_run()
        pen = policy.compute_penalties(run)
        self.assertEqual(pen["vision"], 0.0)
        self.assertEqual(pen["context"], 0.0)
        self.assertEqual(pen["hardware"], 0.0)
        self.assertEqual(pen["clock"], 0.0)
        self.assertEqual(pen["total"], 0.0)
        self.assertEqual(pen["reasons"], [])
        metrics = {
            "quality": {"passed": 12, "total": 12, "tasks": []},
            "gates_passed": 15, "gates_total": 15,
            "needles": {"passed": 24, "total": 24, "depths_run": 4, "depths_total": 4},
            "fidelity": {"supported": True, "short_nll": 1.0, "long_32k_nll": 1.0,
                         "short_non_finite": 0, "short_tokens": 1000,
                         "long_32k_non_finite": 0, "long_32k_tokens": 1000},
            "c4": {"median_wall_s": 40.0, "max_gap_s": 1.0, "all_complete": True,
                   "token_completion_rate": 1.0, "visible_completion_rate": 1.0},
            "prefill": {"32768": {"cold_tokens_s": 2000.0, "cold_ttft_s": 16.0, "replay_ttft_s": 0.2}},
            "decode": {"code": {"tokens_s": 80.0}, "prose": {"tokens_s": 60.0}, "structured": {"tokens_s": 90.0}},
            "concurrency": {"8": {"aggregate_tokens_s": 120.0}},
        }
        comp = lb.compute_composite(metrics, {"short_nll": 1.0, "long_32k_nll": 1.0}, penalties=pen)
        self.assertEqual(comp["total"], comp["raw_total"])
        self.assertEqual(comp["total_exact"], comp["raw_total_exact"])
        self.assertEqual(comp["penalties"], {"vision": 0.0, "context": 0.0, "hardware": 0.0, "clock": 0.0, "total": 0.0, "reasons": []})

    def test_vision_penalties_are_profile_driven(self):
        from leaderboard import policy
        for state, expected, reason in (
            ("verified", 0.0, None),
            ("unverified", 4.0, "vision_unverified"),
            ("reported", 4.0, "vision_unverified"),
            ("disabled", 8.0, "vision_disabled"),
            ("unsupported", 8.0, "vision_unsupported"),
        ):
            run = self._clean_run()
            run["capabilities"]["features"]["vision"] = state
            pen = policy.compute_penalties(run)
            self.assertEqual(pen["vision"], expected, state)
            if reason:
                self.assertIn(reason, pen["reasons"])
            else:
                self.assertEqual(pen["reasons"], [])

        # Text-only profiles without vision requirement incur zero vision penalty.
        for model, ctx in (("ERNIE-5.5-Flash", 1048576), ("MiniCPM5-15B-A2.5B", 524288)):
            run = self._clean_run(
                model_family=model,
                context_limit=ctx,
                appliance={"hardware": "1x NVIDIA DGX Spark (GB10)", "context_limit": ctx},
                capabilities={"profile": model, "features": {"text": "verified", "chat": "verified",
                              "tools": "verified", "reasoning": "verified", "context": "verified"}},
            )
            pen = policy.compute_penalties(run)
            self.assertEqual(pen["vision"], 0.0, model)
            self.assertEqual(pen["total"], 0.0, model)

    def test_context_establishment_penalties(self):
        from leaderboard import policy
        for limit, state, expected, reason in (
            (1048576, "verified", 0.0, None),
            (1048576, "reported", 4.0, "context_unverified"),
            (1048576, "unverified", 4.0, "context_unverified"),
            (1048576, "limited", 8.0, "context_limited"),
            (524288, "limited", 4.0, "context_limited"),
            (270336, "limited", 5.9, "context_limited"),
            (131072, "limited", 8.0, "context_limited"),
            (0, "unverified", 8.0, "context_limited"),
            (None, "unverified", 8.0, "context_limited"),
        ):
            run = self._clean_run(context_limit=limit)
            run["appliance"]["context_limit"] = limit
            run["capabilities"]["features"]["context"] = state
            pen = policy.compute_penalties(run)
            self.assertEqual(pen["context"], expected, (limit, state))
            if reason:
                self.assertIn(reason, pen["reasons"])

        # Profile with context=0 (unresolved historical reference) gets 0 context penalty.
        run = self._clean_run(
            model_family="Nemotron Super VL",
            context_limit=131072,
            capabilities={"profile": "Nemotron Super VL", "features": {"vision": "verified", "context": "unverified"}},
        )
        self.assertEqual(policy.compute_penalties(run)["context"], 0.0)

    def test_hardware_mismatch_telemetry_and_clock_penalties(self):
        from leaderboard import build as lb, policy
        import shutil

        # Legitimate GB10 OEMs pass with zero hardware mismatch.
        for tier, hg, ah in (
            ("tp1-128gb", "1× DGX Spark", "1x NVIDIA DGX Spark (GB10, 128 GB)"),
            ("tp1-128gb", "1× HP ZGX Nano", "1x HP ZGX Nano (NVIDIA GB10)"),
            ("tp2-256gb", "2× ASUS Ascent GX10", "2x ASUS Ascent GX10 (NVIDIA GB10)"),
            ("tp4-512gb", "4× DGX Spark", "4x NVIDIA GB10: 2x DGX Spark + 1x ASUS Ascent GX10 + 1x Acer Veriton GN100"),
        ):
            self.assertFalse(policy.declared_hardware_mismatch({"tp_tier": tier, "hardware_group": hg}, {"hardware": ah}))

        # Non-GB10 architectures and GPU count mismatches trigger -25.0 hardware_mismatch.
        for tier, hg, ah in (
            ("tp1-128gb", "1× RTX 5090", "1x NVIDIA GeForce RTX 5090 (32 GB)"),
            ("tp1-128gb", "1× RTX PRO 6000", "1x NVIDIA RTX PRO 6000 Blackwell Workstation Edition (96 GB)"),
            ("tp1-128gb", "1× NVIDIA H100", "1x NVIDIA H100 SXM5 80GB"),
            ("tp1-128gb", "1× NVIDIA B200", "1x NVIDIA B200"),
            ("tp1-128gb", "1× Mac Studio M4 Max", "Apple Silicon M4 Max 128 GB"),
            ("tp1-128gb", "1× AMD Strix Halo", "AMD Ryzen AI Max+ 395 Strix Halo"),
            ("tp1-128gb", "2× DGX Spark", "2x NVIDIA DGX Spark (GB10)"),
            ("tp2-256gb", "2× DGX Spark", "4x NVIDIA DGX Spark (GB10)"),
        ):
            self.assertTrue(policy.declared_hardware_mismatch({"tp_tier": tier, "hardware_group": hg}, {"hardware": ah}), (tier, hg, ah))
            run = self._clean_run(tp_tier=tier, hardware_group=hg, hardware_short=hg,
                                  appliance={"hardware": ah, "context_limit": 1048576}, hardware_telemetry=None)
            pen = policy.compute_penalties(run)
            self.assertEqual(pen["hardware"], 25.0)
            self.assertIn("hardware_mismatch", pen["reasons"])
            self.assertNotIn("hardware_unverified", pen["reasons"])

        # Multi-node TP>=2 Spark clusters report 1 local GB10 GPU on the head node; allow 1 <= count <= expected.
        tp2_run = self._clean_run(
            tp_tier="tp2-256gb",
            hardware_group="2× DGX Spark",
            hardware_short="2× DGX Spark",
            appliance={"hardware": "2x NVIDIA DGX Spark (GB10)", "context_limit": 1048576},
            hardware_telemetry=self._clean_telemetry(count=1, name="NVIDIA GB10", cap="12.1"),
        )
        tp2_pen = policy.compute_penalties(tp2_run)
        self.assertEqual(tp2_pen["hardware"], 0.0)
        self.assertEqual(tp2_pen["reasons"], [])

        # Missing / remote telemetry on valid GB10 hardware incurs -3.0 hardware_unverified.
        for tel in (None, {"scope": "remote_endpoint", "verified": False}, {"scope": "local_endpoint", "verified": False, "gpus": []}):
            run = self._clean_run(hardware_telemetry=tel)
            pen = policy.compute_penalties(run)
            self.assertEqual(pen["hardware"], 3.0)
            self.assertIn("hardware_unverified", pen["reasons"])

        # Clock policy checks: uncapped, >2250 cap, observed >2250, undisclosed, capped <=2250.
        self.assertEqual(policy.compute_penalties(self._clean_run(gpu_clock_capped=False, gpu_clock_limit_mhz=None))["clock"], 5.0)
        self.assertEqual(policy.compute_penalties(self._clean_run(gpu_clock_capped=True, gpu_clock_limit_mhz=2520))["clock"], 5.0)
        self.assertEqual(
            policy.compute_penalties(self._clean_run(hardware_telemetry=self._clean_telemetry(cur_mhz=2800)))["clock"],
            5.0,
        )
        self.assertEqual(policy.compute_penalties(self._clean_run(gpu_clock_capped=None, gpu_clock_limit_mhz=None))["clock"], 2.5)
        self.assertEqual(policy.compute_penalties(self._clean_run(gpu_clock_capped=True, gpu_clock_limit_mhz=2250))["clock"], 0.0)
        self.assertEqual(
            policy.compute_penalties(self._clean_run(
                gpu_clock_capped=None, gpu_clock_limit_mhz=None,
                hardware_telemetry=self._clean_telemetry(cur_mhz=2180, app_mhz=2200),
            ))["clock"],
            0.0,
        )

        # Telemetry contradicting entry.json fails load_and_validate_run.
        source = lb.RUNS_DIR / "glm-kindlingai-gr8-v120"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / source.name
            shutil.copytree(source, path)
            receipt = path / "result.json"
            base_res = json.loads(receipt.read_text())
            entry_p = path / "entry.json"
            entry_data = json.loads(entry_p.read_text())
            from unittest.mock import patch
            for bad_tel, expected_msg in (
                (self._clean_telemetry(count=1, name="NVIDIA RTX PRO 6000", cap="12.0"), "non-GB10"),
                (self._clean_telemetry(count=2, name="NVIDIA GB10", cap="12.1"), "GPU count"),
            ):
                bad_res = {**base_res, "hardware_telemetry": bad_tel}
                receipt.write_text(json.dumps(bad_res))
                entry_p.write_text(json.dumps({
                    **entry_data,
                    "tp_tier": "tp1-128gb",
                    "hardware_group": "1× DGX Spark",
                    "build_access": "public",
                    "build_revision": "a" * 40,
                    "base_engine": "gr8",
                    "source_url": "https://example.org/releases/test",
                    "capabilities": dict.fromkeys(("text", "chat", "tools", "reasoning", "vision", "context"), "unverified"),
                }))
                with patch.dict(lb.HISTORICAL, {path.name: hashlib.sha256(receipt.read_bytes()).hexdigest()}):
                    _, errors = lb.load_and_validate_run(path)
                self.assertTrue(any(expected_msg in e for e in errors), errors)

        # Mismatched hardware runs cannot set family speed anchors.
        fast_bad = {"hardware_mismatch": True, "metrics": {"decode": {"code": {"tokens_s": 900.0}, "prose": {"tokens_s": 900.0}, "structured": {"tokens_s": 900.0}}, "prefill": {}, "concurrency": {}}}
        normal = {"hardware_mismatch": False, "metrics": {"decode": {"code": {"tokens_s": 100.0}, "prose": {"tokens_s": 100.0}, "structured": {"tokens_s": 100.0}}, "prefill": {}, "concurrency": {}}}
        anchors = lb.compute_family_anchors([fast_bad, normal])
        self.assertEqual(anchors["best_decode_gm"], 100.0)

    def test_capture_hardware_telemetry_helper(self):
        from unittest.mock import MagicMock, patch
        import run as runner

        self.assertEqual(
            runner.capture_hardware_telemetry("https://remote.example.com:8000"),
            {"scope": "remote_endpoint", "verified": False},
        )
        fake_proc = MagicMock(stdout="NVIDIA GB10, 0x290010DE, [N/A], 3003, [N/A], 2190, 140.00, 580.178.04, 12.1\n")
        with patch.object(runner.subprocess, "run", return_value=fake_proc):
            start = runner.capture_hardware_telemetry("http://127.0.0.1:8000")
        self.assertTrue(start["verified"])
        self.assertEqual(start["scope"], "local_endpoint")
        self.assertEqual(start["gpu_count"], 1)
        self.assertEqual(start["gpus"][0]["name"], "NVIDIA GB10")
        self.assertEqual(start["gpus"][0]["compute_cap"], "12.1")
        self.assertIsNone(start["gpus"][0]["memory_total_mib"])
        self.assertEqual(start["max_observed_sm_clock_mhz"], 2190)

        fake_end = MagicMock(stdout="NVIDIA GB10, 0x290010DE, [N/A], 3003, [N/A], 2205, 140.00, 580.178.04, 12.1\n")
        with patch.object(runner.subprocess, "run", return_value=fake_end):
            end = runner.capture_hardware_telemetry("http://localhost:8000")
        merged = runner.merge_hardware_telemetry(
            start,
            end,
            active_clocks={"max_observed_sm_clock_mhz": 2548, "clock_sample_count": 12},
        )
        self.assertTrue(merged["verified"])
        self.assertEqual(merged["max_observed_sm_clock_mhz"], 2548)
        self.assertEqual(merged["clock_sample_count"], 12)
        self.assertIn("start", merged["samples"])
        self.assertIn("end", merged["samples"])

        with patch.object(runner.subprocess, "run", side_effect=FileNotFoundError("nvidia-smi not found")):
            missing = runner.capture_hardware_telemetry("http://127.0.0.1:8000")
        self.assertFalse(missing["verified"])
        self.assertEqual(missing["scope"], "local_endpoint")
        self.assertIn("probe_error", missing)


if __name__ == "__main__":
    unittest.main()
