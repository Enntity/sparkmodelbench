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


class AutomaticEvidenceTest(unittest.TestCase):
    def test_profiles_replay_native_controls_and_media(self):
        from leaderboard import capabilities as cap, feature_probes as probes
        self.assertEqual(set(cap.PROFILES), set(probes.MODES))
        for profile, settings in cap.PROFILES.items():
            for feature in cap.EXTENDED.intersection(settings["requires"]):
                with self.subTest(profile=profile, feature=feature):
                    calls = []
                    nonce = "6d" * 16
                    for mode, query, expected, thinking in probes.challenges(
                            feature, profile, "model", nonce, cap.image_url):
                        msg = dict(content=expected, reasoning="trace" if thinking else "")
                        response = dict(choices=[dict(message=msg, finish_reason="stop")],
                                        usage=dict(prompt_tokens=100 if mode == "preserve" else 20))
                        calls.append(dict(mode=mode, request=query, path=probes.PATH,
                                          response=response, expected=expected))
                    receipt = dict(version=2, profile=profile, nonce=nonce, checks={feature: calls})
                    self.assertTrue(cap.replay(feature, receipt, "model", settings["context"]))
                    self.assertFalse(cap.replay(feature, receipt, "other", settings["context"]))
                    if profile.startswith("NemoChonk") and feature == "reasoning":
                        off, echo = calls[-2:]
                        off["response"]["choices"][0]["message"]["content"] = "156"
                        ok, issues = probes.inspect(feature, receipt, "model", cap.image_url)
                        self.assertTrue(ok)
                        self.assertEqual(issues, ["off wrong final answer"])
                        echo["response"]["choices"][0]["message"]["reasoning"] = "ignored switch"
                        self.assertFalse(cap.replay(feature, receipt, "model", settings["context"]))
                    if feature == "video":
                        self.assertEqual(len(calls), 4)
                        self.assertNotEqual(calls[0]["expected"], calls[2]["expected"])
                    if feature == "audio":
                        self.assertEqual([c["expected"] for c in calls], ["higher", "lower"])
                    if profile.startswith("Qwen4") and feature == "reasoning":
                        self.assertEqual([c["mode"] for c in calls], ["low", "high", "xhigh", "off",
                                                                     "off-echo", "preserve", "discard"])
                        calls[-2]["response"]["usage"]["prompt_tokens"] = 20
                        self.assertFalse(cap.replay(feature, receipt, "model", settings["context"]))
                    calls.pop()
                    self.assertFalse(cap.replay(feature, receipt, "model", settings["context"]))

    def test_failed_native_mode_preserved_and_no_self_certification(self):
        from leaderboard import capabilities as cap, responses
        from unittest.mock import patch

        class Client:
            def json(self, path, body):
                if body.get("reasoning_effort") == "max":
                    raise OSError("do not record the secret")
                prompt = body["messages"][0]["content"]
                if prompt.startswith("Reply only"):
                    return dict(choices=[dict(message=dict(content=prompt.split()[-1]), finish_reason="stop")])
                number = int(prompt.split()[1])
                msg = dict(content=str(number * 13 + 17))
                if "reasoning_effort" in body:
                    msg["reasoning"] = "trace"
                return dict(choices=[dict(message=msg, finish_reason="stop")])

        profile = responses.NEMO
        required = cap.PROFILES[profile]["requires"]
        entry = dict(id="test-auto", model_family=profile, build_revision="a"*40,
                     capabilities={k: "reported" if k == "reasoning" else "disabled" for k in required})
        result = dict(model="test", appliance=dict(context_limit=1048576))
        raw = json.dumps(result).encode()
        r = cap.capture(Client(), "test", profile, raw, entry["build_revision"],
                        set(required) - {"reasoning"}, extended=True)
        calls = r["checks"]["reasoning"]
        self.assertEqual([q["mode"] for q in calls], ["low", "high", "max", "off", "off-echo"])
        self.assertEqual(calls[2]["error"], "OSError")
        self.assertNotIn("secret", json.dumps(r))
        self.assertIn("response", calls[3])
        self.assertFalse(cap.replay("reasoning", r, "test", 1048576))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "capabilities.json"
            def assess():
                path.write_text(json.dumps(r))
                return cap.assess(path.parent, entry, result, raw, False, 0, True)
            self.assertNotEqual(assess()["features"]["reasoning"], "verified")
            key = cap.review_key(entry, cap.PROFILES[profile], r)
            with patch.dict(cap.REVIEWS, {entry["id"]: key}):
                self.assertNotEqual(assess()["features"]["reasoning"], "verified")
                calls[3]["request"]["model"] = "altered"
                with self.assertRaisesRegex(ValueError, "changed since review"):
                    assess()
            with self.assertRaisesRegex(ValueError, "record a probe"):
                assess()

    def test_automatic_media_capture_with_failures(self):
        from leaderboard import capabilities as cap, responses
        class Offline:
            def json(self, path, body):
                raise TimeoutError()
        r = cap.capture(Offline(), "test", responses.MINICPM, b"{}", "a"*40,
                        {"text", "chat", "tools", "vision", "context"}, extended=True)
        self.assertEqual(set(r["checks"]), {"video", "audio", "reasoning"})
        for feature, count in (("audio", 2), ("video", 4), ("reasoning", 3)):
            self.assertEqual(len(r["checks"][feature]), count)
            self.assertTrue(all(c["error"] == "TimeoutError" for c in r["checks"][feature]))
            self.assertFalse(cap.replay(feature, r, "test", 262144))


    def test_default_p6_lanes_and_banked_postflight(self):
        import run
        from leaderboard import readiness, responses, protocol6
        from unittest.mock import patch
        from types import SimpleNamespace
        from test_answers import Endpoint

        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            meta = dict(hardware="fixture", topology="tp1", model="demo", model_revision="test",
                        quantisation="none", kv_cache_dtype="fp16", serving_engine="test",
                        context_limit=1048576, competing_traffic="none")
            (d / "meta").write_text(json.dumps(meta))
            (d / "exec").write_text(json.dumps(dict.fromkeys(protocol6.FIELDS, "fixture")))
            out = d / "capture"
            args = ["run.py", "--model", "demo", "--base-url", "http://127.0.0.1:8000",
                    "--metadata", str(d/"meta"), "--execution", str(d/"exec"), "--out", str(out),
                    "--capabilities", responses.INK, "--build-revision", "a"*40]
            for feature in run.capabilities.PROFILES[responses.INK]["requires"]:
                args.extend(["--skip-feature", feature])
            # No GPU, Docker or network. A failed lane must not suppress other attempts.
            sys.path.insert(0, str(run.PERF))
            self.addCleanup(sys.path.pop, 0)
            import bench
            failure = RuntimeError("fixture")
            fake = SimpleNamespace(check_output=subprocess.check_output, CalledProcessError=subprocess.CalledProcessError,
                                   run=lambda *a, **kw: self.fail("unexpected quality subprocess"))
            with (patch.object(sys, "argv", args), patch.object(bench, "Client", return_value=Endpoint()),
                  patch.object(run, "subprocess", fake), patch.object(fake, "run", side_effect=failure),
                  patch.object(run.decode5, "measure", side_effect=failure),
                  patch.object(bench, "run_prefill", side_effect=failure),
                  patch.object(bench, "run_concurrency", side_effect=failure),
                  patch.object(run, "capture", side_effect=failure),
                  patch.object(run, "run_needles", side_effect=failure),
                  patch.object(run, "measure_fidelity", side_effect=failure)):
                self.assertEqual(run.main(), 1)
            result = json.loads((out/"result.json").read_text())
            self.assertEqual(result["requested"], ["decode", "prefill", "c4", "quality", "needles",
                                                   "fidelity", "concurrency"])
            self.assertEqual(set(result["errors"]), set(readiness.LANES))
            report = json.loads((out/"readiness.json").read_text())
            self.assertEqual(report["decode"]["1"]["agreement"], 1)
            self.assertEqual(report["decode"]["4"]["agreement"], 1)
            self.assertTrue(report["review_required"])
            self.assertFalse((out/"entry.json").exists())
            self.assertEqual(len(report["features"]), 6)
            self.assertEqual(report["reference_gaps"], [])
            for line in (out/"SHA256SUMS").read_text().splitlines():
                digest, name = line.split("  ")
                self.assertEqual(digest, hashlib.sha256((out/name).read_bytes()).hexdigest())


    def test_postflight_separates_missing_keys_from_failed_checks(self):
        from leaderboard import readiness, protocol6, capabilities
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            plan = json.loads((protocol6.ROOT / "protocol.json").read_text())
            lanes = dict(quality={k: dict(passed=i < 10) for i, k in enumerate(plan["quality_tasks"])},
                         needles=dict(depths={}, passed=18, total=18),
                         decode={k: dict(gate=dict(passed=4, total=5)) for k in ("code", "prose", "structured")},
                         fidelity=dict(supported=True, short=dict(mean_nll=2), long_32k=dict(mean_nll=2)))
            result = dict(model="fixture", appliance=dict(context_limit=32768), lanes=lanes,
                          protocol=plan, errors={})
            raw = json.dumps(result).encode()
            (d/"result.json").write_bytes(raw)
            receipt = dict(profile="unbanked-fixture", build_revision="a"*40,
                           checks={}, version=2, result_sha256=capabilities.digest(raw))
            (d/"capabilities.json").write_text(json.dumps(receipt))
            (d/"generation.json").write_text(json.dumps(dict(generation={})))
            with patch.object(protocol6, "readiness", return_value={"4": dict(paired=8, expected=8, overlap=False)}):
                with patch.dict(capabilities.PROFILES, {
                    "unbanked-fixture": capabilities.PROFILES["Muse-Glimmer-1.5-30B"]
                }):
                    report = readiness.report(d)
                receipt["profile"] = "Muse-Glimmer-1.5-30B"
                (d/"capabilities.json").write_text(json.dumps(receipt))
                banked = readiness.report(d)
            self.assertEqual(banked["reference_gaps"], [])
            self.assertEqual(sum("prompt delta" in item for item in banked["below_threshold"]), 2)
            self.assertTrue(any("answers-v3" in item for item in banked["evidence_gaps"]))
            self.assertEqual(len(report["reference_gaps"]), 3)
            self.assertTrue(any("10/12" in item for item in report["below_threshold"]))
            self.assertTrue(any("12/15" in item for item in report["below_threshold"]))
            self.assertIn("retrieval needs every depth", report["evidence_gaps"])
            self.assertIn("4 client decode incomplete or missing overlap", report["evidence_gaps"])
            self.assertFalse(any("prompt delta" in item for item in report["below_threshold"]))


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
            with self.assertRaisesRegex(ValueError, "record a probe"):
                cap.assess(path.parent, entry, result, raw, False, 0, require_attempts=True)
            receipt = cap.capture(Client(), "endpoint", "fixture", raw, entry["build_revision"], [])
            path.write_text(json.dumps(receipt))
            self.assertEqual(state()["status"], "unverified")
            cap.assess(path.parent, entry, result, raw, False, 0, require_attempts=True)
            vision = receipt["checks"].pop("vision")
            path.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError, "vision"):
                cap.assess(path.parent, entry, result, raw, False, 0, require_attempts=True)
            limited = dict(entry, capabilities=dict(entry["capabilities"], vision="disabled"))
            cap.assess(path.parent, limited, result, raw, False, 0, require_attempts=True)
            receipt["checks"]["vision"] = [dict(vision[0], error="TimeoutError")]
            del receipt["checks"]["vision"][0]["response"]
            path.write_text(json.dumps(receipt))
            inconclusive = cap.assess(path.parent, entry, result, raw, False, 0, require_attempts=True)
            self.assertEqual(inconclusive["features"]["vision"], "reported")
            receipt["checks"]["vision"] = vision
            path.write_text(json.dumps(receipt))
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
                run = subprocess.run([sys.executable, root / "run.py", "--protocol", "5", "--base-url",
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
        self.assertIn("Ranked Protocol 5", card)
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
        self.assertEqual(plan["version"], 6)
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
        self.assertEqual(payload["scoring_version"], "2.3")
        for run in payload["runs"]:
            if not run["is_latest_release"]:
                self.assertFalse(run["scoring_reference"], run["id"])
                self.assertFalse(run["is_current_best"], run["id"])
                self.assertFalse(payload["sparkindex_24"][run["id"]]["is_current_best"], run["id"])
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


class SparkIndexPreviewTest(unittest.TestCase):
    def fixture(self):
        return dict(metrics=dict(quality=dict(passed=12), fidelity=dict(
            supported=True, short_delta_nll=0, short_tokens=100, long_32k_delta_nll=0,
            long_32k_tokens=100, long_32k_status="verified"),
            c4=dict(median_wall_s=10, max_gap_s=1,
                    rounds=[dict(round=str(i), ttfts_s=[1]*4, complete=True) for i in range(3)])),
            capabilities=dict(features={}, context=1048576), context_limit=1048576,
            composite=dict(pillars=dict(prefill=15, decode=12, concurrency=8),
                           subscores=dict(decode_gates=5, task_speed=4, needles=12)))

    def test_deductions_and_context_boundaries(self):
        from leaderboard.sparkindex24 import coverage
        def costs(limit, native=1048576, **features):
            return coverage(dict(context_limit=limit, capabilities=dict(context=native, features=features)))
        for limit, native in [(None, 1048576), (0, 1048576), (262144, 0), (1048576, 262144)]:
            self.assertEqual(costs(limit, native, tools="reported", reasoning="unverified", video="disabled"), {})
        self.assertEqual(costs(524288), {"context": 2})
        self.assertAlmostEqual(costs(270336)["context"], 3.911212, places=5)
        self.assertEqual(costs(131072), costs(65536))
        self.assertEqual(sum(costs(131072, 2097152, vision="disabled", tools="unsupported",
                                   reasoning="limited").values()), 15)

    def test_missing_evidence_and_staggered_wait(self):
        from leaderboard.sparkindex24 import adjusted
        r = self.fixture()
        self.assertEqual(adjusted(r, {}, {})["total"], 88)
        for row in r["metrics"]["c4"]["rounds"]:
            row["ttfts_s"] = [6, 5, 4, 3]
        self.assertLess(adjusted(r, {}, {})["total"], 87)
        r["metrics"]["c4"] = None
        self.assertEqual(adjusted(r, {}, {})["total"], 78)
        r["metrics"]["fidelity"]["short_non_finite"] = 1
        self.assertEqual(adjusted(r, {}, {})["total"], 74)
        r["metrics"]["fidelity"] = None
        self.assertEqual(adjusted(r, {}, {})["total"], 70)

    def test_reselect_without_changing_references(self):
        from leaderboard import build as lb
        registry = {"packages": {"p": "engine"}, "precision_modes": []}
        runs = [dict(self.fixture(), id=name, package="p", model_family="M", tp_tier="tp1",
                     date="2026-12-27", context_limit=limit, is_current_best=name == "fast")
                for name, limit in [("fast", 262144), ("full", 1048576)]]
        for r, score in zip(runs, [82, 81]):
            r["composite"]["total_exact"] = score
        lb.rank_families(runs, registry)
        before = json.dumps(runs)
        preview = lb.preview_24(runs, registry, {"M": {}}, {"fast": {}, "full": {}})
        self.assertEqual(json.dumps(runs), before)
        self.assertTrue(preview["full"]["is_current_best"])
        self.assertFalse(preview["fast"]["is_current_best"])
        self.assertEqual(preview["fast"]["total"], 84)

        # A supplement changes the representative only through earned points.
        for state, serial, parallel, total, winner in [
            ("awaiting review", 1, 1, 84, False),
            ("reviewed", 0, 0, 84, False),
            ("reviewed", 1, None, 90, True),
            ("reviewed", 1, 1, 96, True),
        ]:
            with self.subTest(state=state, serial=serial, parallel=parallel):
                generation = dict(status=state, profiles={"1": dict(agreement=serial),
                                                          "4": dict(agreement=parallel)})
                evidence = {"fast": dict(generation=generation), "full": {}}
                scores = lb.preview_24(runs, registry, {"M": {}}, evidence)
                self.assertEqual(scores["fast"]["total"], total)
                self.assertEqual(scores["fast"]["is_current_best"], winner)
                self.assertEqual(json.dumps(runs), before)

        # Extra verification can improve a historical score, never its release date.
        runs[0]["date"] = "2026-12-26"
        scores = lb.preview_24(runs, registry, {"M": {}}, evidence)
        self.assertGreater(scores["fast"]["total"], scores["full"]["total"])
        self.assertFalse(scores["fast"]["is_current_best"])
        self.assertTrue(scores["full"]["is_current_best"])

    def test_visible_probe_and_immutable_legacy_supplement(self):
        from leaderboard import protocol6 as p6
        from contextlib import redirect_stderr
        import io
        class Client:
            def json(self, path, body):
                if body.get("chat_template_kwargs") != {"enable_thinking": False} or "reasoning_effort" in body:
                    raise AssertionError("missing or conflicting non-thinking request")
                time.sleep(.01)
                if body.get("logprobs"):
                    raise ValueError("candidate traces are optional")
                return dict(choices=[dict(message=dict(content="answer"), finish_reason="stop")])

        settings = dict.fromkeys(p6.FIELDS, "test")
        entry = dict(id="test", build_revision="a"*40)
        result = dict(protocol=dict(version=6), model="test", execution=settings)
        raw = json.dumps(result).encode()
        receipt = p6.candidate(Client(), raw, entry["build_revision"], settings)
        data = receipt["generation"]
        self.assertEqual(data["probe"], "visible-v2")
        p6.validate(data, data["nonce"], result["model"])
        err = io.StringIO()
        with redirect_stderr(err):
            p6.report(data)
        self.assertNotIn("WARNING", err.getvalue())
        self.assertEqual(err.getvalue().count("8/8"), 2)
        old = json.loads(json.dumps(receipt))
        legacy = old["generation"]
        legacy.pop("probe")
        for row in legacy["rows"]:
            for req, response in zip(p6.prompts(data["nonce"], p6.LEGACY), row["responses"]):
                req["model"] = "test"
                if row["mode"] == "trace":
                    req.update(logprobs=True, top_logprobs=5)
                response.update(request=p6.digest(req), reasoning="thinking", text="", finish="length")
        with self.assertRaisesRegex(ValueError, "probe mismatch"):
            p6.compare(data, legacy)
        with self.assertRaisesRegex(ValueError, "invalid generation"):
            p6.validate(dict(legacy, probe=p6.PROBE), data["nonce"], "test")
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            path = folder / "generation.json"
            path.write_text(json.dumps(old))
            def assess():
                return p6.assess(folder, raw, entry, result, {})
            self.assertEqual(assess()["status"], "no usable load")
            with redirect_stderr(err):
                p6.report(legacy)
            self.assertEqual(err.getvalue().count("WARNING"), 2)
            self.assertIn("16 ordinary replies included reasoning", err.getvalue())
            receipt["original_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
            supplement = folder / p6.SUPPLEMENT
            supplement.write_text(json.dumps(receipt))
            self.assertEqual(assess()["status"], "awaiting reference")
            data["rows"][0]["responses"][0]["text"] = ""
            data["rows"][3]["responses"][0].update(start_s=0, end_s=0)
            supplement.write_text(json.dumps(receipt))
            checks = assess()["readiness"]
            self.assertEqual(checks["1"]["paired"], 7)
            self.assertFalse(checks["4"]["overlap"])
            self.assertEqual(assess()["status"], "no usable load")
            path.write_text(json.dumps(old) + "\n")
            with self.assertRaisesRegex(ValueError, "bind original"):
                assess()

    def test_generation_review_binding_and_trace_divergence(self):
        from leaderboard import protocol6 as p6, sparkindex24
        class Client:
            def json(self, path, body):
                time.sleep(0.01)  # keep the concurrent fixture in flight
                if path != "/v1/chat/completions" or body.get("echo"):
                    raise ValueError("expected ordinary generation")
                count = body["max_tokens"]
                token = dict(bytes=[97], logprob=-0.1, top_logprobs=[])
                return dict(choices=[dict(message=dict(content="a"*count), finish_reason="length",
                                          logprobs=dict(content=[token]*count))])

        profile = dict.fromkeys(p6.FIELDS, "fixture")
        entry = dict(id="example", build_revision="a"*40)
        result = dict(model="candidate", protocol=dict(version=6), execution=profile)
        raw = json.dumps(result).encode()
        receipt = p6.candidate(Client(), raw, entry["build_revision"], profile)
        data = receipt["generation"]
        ref = p6.capture(Client(), "reference", data["nonce"])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            def save():
                (path / "generation.json").write_text(json.dumps(receipt))
                (path / "generation_reference.json").write_text(json.dumps(
                    dict(revision="pinned", candidate=p6.digest(receipt), generation=ref)))
            def assess(reviews):
                return p6.assess(path, raw, entry, result, reviews)
            def score(g):
                return sparkindex24.adjusted(self.fixture(), {}, dict(generation=g))["total"]
            save()
            pending = assess({})
            self.assertEqual(score(pending), 88)
            approved = {"example": pending["review_key"]}
            self.assertEqual(score(assess(approved)), 100)
            # A good trace cannot rescue a different normal response.
            data["rows"][0]["responses"][0]["text"] = "b"*64
            save()
            with self.assertRaisesRegex(ValueError, "changed since review"):
                assess(approved)
            changed = assess({})["profiles"]["1"]
            self.assertLess(changed["agreement"], 1)
            self.assertLess(changed["trace_parity"], 1)
            ref["rows"][0]["responses"][0]["text"] = "c"*64
            save()
            self.assertIsNone(assess({})["profiles"]["1"]["agreement"])
            data["rows"][0]["responses"][0]["request"] = "altered"
            save()
            with self.assertRaisesRegex(ValueError, "invalid generation"):
                assess({})

    def test_protocol6_cli_candidate_and_independent_reference(self):
        from leaderboard import capabilities, protocol6 as p6
        class Endpoint(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                count = body["max_tokens"]
                choice = dict(message=dict(content="x"*count), finish_reason="length")
                if body.get("logprobs"):
                    choice["logprobs"] = dict(content=[dict(bytes=[120], logprob=0, top_logprobs=[])]*count)
                time.sleep(.025)
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(dict(choices=[choice])).encode())

            def log_message(self, *args):
                pass

        with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Endpoint) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            path = Path(tmp)
            out = path / "out"
            url = f"http://127.0.0.1:{server.server_port}"
            meta = dict(hardware="test", topology="one", model="test", model_revision="1",
                        quantisation="none", kv_cache_dtype="none", serving_engine="test",
                        context_limit=32768, competing_traffic="none")
            (path / "meta.json").write_text(json.dumps(meta))
            (path / "execution.json").write_text(json.dumps(dict.fromkeys(p6.FIELDS, "fixture")))
            revision = "a"*40
            profile = "DaisyRose-27B"  # exercise the unbanked visible-v2 workflow
            skip = [a for k in capabilities.PROFILES[profile]["requires"]
                    for a in ("--skip-feature", k)]
            def cli(*args):
                proc = subprocess.run([sys.executable, *args], cwd=p6.ROOT, text=True,
                                      capture_output=True, timeout=60)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                return proc.stdout
            try:
                cli("run.py", "--model", "test", "--base-url", url,
                    "--metadata", path/"meta.json", "--execution", path/"execution.json", "--out", out,
                    "--capabilities", profile, "--build-revision", revision, "--lanes", "prefill", "--portable", *skip)
                result = json.loads((out / "result.json").read_text())
                self.assertEqual(result["protocol"]["version"], 6)
                self.assertIn("Ranked Protocol 6", (out/"CARD.md").read_text())
                self.assertEqual(result["telemetry"]["scope"], "runner")
                self.assertIn("generation.json", (out/"SHA256SUMS").read_text())
                self.assertIn("readiness.json", (out/"SHA256SUMS").read_text())
                report = json.loads((out / "readiness.json").read_text())
                self.assertTrue(report["review_required"])
                self.assertIn("concurrency lane failed or omitted", report["evidence_gaps"])
                self.assertIn("reasoning skipped or unavailable", report["evidence_gaps"])
                self.assertTrue(any("no shared decode key" in item for item in report["reference_gaps"]))
                (out/"entry.json").write_text(json.dumps(dict(id="test", build_revision=revision)))
                cli("-m", "leaderboard.protocol6", out, "--base-url", url,
                    "--model", "reference", "--revision", "reference-fixture")
                report = cli("-m", "leaderboard.protocol6", out, "--review")
                self.assertIn('"agreement": 1.0', report)
                self.assertIn('"awaiting review"', report)

                # Supplement a published Protocol 5 run without replacing any files.
                legacy = path / "legacy"
                legacy.mkdir()
                entry = dict(id="legacy", build_revision=revision)
                prior = dict(model="test", appliance=meta, protocol=dict(version=5))
                raw = json.dumps(prior).encode()
                (legacy/"result.json").write_bytes(raw)
                (legacy/"entry.json").write_text(json.dumps(entry))
                fresh = path / "supplement"
                command = ["run.py", "--generation-only", "--protocol", "6", "--model", "test",
                           "--metadata", path/"meta.json", "--base-url", url, "--out", fresh,
                           "--execution", path/"execution.json", "--build-revision", revision]
                supplement = ["--supplement-result", legacy/"result.json"]
                other = path / "other.json"
                other.write_text(json.dumps(dict(result["execution"], weights="changed")))
                for options, message in [
                    ([], "requires --protocol 6 and --supplement-result"),
                    (supplement + ["--capabilities", profile], "cannot be combined"),
                    (supplement + ["--build-revision", "b"*40], "original build revision"),
                    (["--supplement-result", out/"result.json", "--execution", other], "original execution"),
                ]:
                    proc = subprocess.run([sys.executable, *command, *options], cwd=p6.ROOT,
                                          text=True, capture_output=True, timeout=15)
                    self.assertEqual(proc.returncode, 2, proc.stderr)
                    self.assertIn(message, proc.stderr)
                    self.assertFalse(fresh.exists())
                cli(*command, *supplement)
                self.assertEqual(list(fresh.iterdir()), [fresh/"generation.json"])
                (fresh/"generation.json").rename(legacy/"generation.json")
                self.assertEqual(p6.assess(legacy, raw, entry, prior, {})["status"], "awaiting reference")
                cli("-m", "leaderboard.protocol6", legacy, "--base-url", url,
                    "--model", "reference", "--revision", "reference-fixture")
                pending = p6.assess(legacy, raw, entry, prior, {})
                self.assertEqual(pending["status"], "awaiting review")
                reviewed = p6.assess(legacy, raw, entry, prior, {"legacy": pending["review_key"]})
                self.assertEqual(reviewed["status"], "reviewed")
                self.assertEqual([v["agreement"] for v in reviewed["profiles"].values()], [1, 1])
                self.assertEqual((legacy/"result.json").read_bytes(), raw)
                with self.assertRaisesRegex(ValueError, "match result and build"):
                    p6.assess(legacy, raw + b" ", entry, prior, {})
            finally:
                server.shutdown()
                thread.join()

    def test_staggered_c4_replays_raw_timestamps(self):
        from leaderboard import protocol6
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            rows = [dict(stream=i, start_s=i, end_s=8, complete=True,
                         events=[dict(s=5, visible=False), dict(s=6, visible=True), dict(s=7, visible=True)])
                    for i in range(4)]
            summary = dict(wall_s=8, complete=True,
                           streams=[dict(ttft_s=5-i, max_visible_gap_s=1) for i in range(4)])
            result = dict(lanes=dict(c4={str(i): summary for i in range(1, 4)}))
            for i in range(1, 4):
                (folder / f"c4-{i}.json").write_text(json.dumps(dict(wall_s=8, complete=True, requests=rows)))
            first = protocol6.timeline(folder, result)[0]
            self.assertEqual(first["first"], [5]*4)
            self.assertEqual(first["visible"], [6]*4)
            summary["streams"][0]["ttft_s"] = 1
            with self.assertRaisesRegex(ValueError, "timing mismatch"):
                protocol6.timeline(folder, result)

    def test_remote_telemetry_and_profile(self):
        from leaderboard import protocol6 as p6
        monitor = p6.Monitor("https://remote.example")
        monitor.start()
        self.assertEqual(monitor.finish(), dict(scope="remote", samples=[]))
        with self.assertRaises(ValueError):
            p6.disclosure({"weights": "ok"})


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

    def test_latest_release_supersedes_older_versions_regardless_of_score(self):
        from leaderboard import build as lb
        registry = {"packages": {"pkg-a": "fam", "pkg-b": "fam"}, "precision_modes": []}
        def row(rid, package, date, display, score):
            return dict(id=rid, package=package, date=date, engine_display=display,
                        composite={"total_exact": score}, badges={"unchanged": False},
                        model_family="m", tp_tier="t", is_current_best=True)

        # Newer date retires a higher-scoring older release of the same package.
        runs = [
            row("old-high", "pkg-a", "2026-12-26", "Engine v0.7.1", 95.0),
            row("new-lower", "pkg-a", "2026-12-31", "Engine v0.8.1", 90.0),
        ]
        lb.rank_families(runs, registry, True)
        self.assertEqual([r["is_current_best"] for r in runs], [False, True])
        self.assertEqual([r["is_latest_release"] for r in runs], [False, True])
        self.assertEqual(runs[0]["superseded_by"], "new-lower")

        # Parse the package release, ignoring the base engine and quantization.
        self.assertGreater(lb.release_version_key("Engine 1.0"), lb.release_version_key("Engine 1.0 RC2"))
        self.assertGreater(lb.release_version_key("Engine r9 (Base 0.1)"), lb.release_version_key("Engine r8 (Base 4.2)"))
        self.assertEqual(lb.release_version_key("Engine 2.8bpw"), lb.release_version_key("Engine"))

        # Higher same-day semver (and final release over rc) retires the earlier same-day release.
        runs = [
            row("rc", "pkg-a", "2027-01-01", "SparkOmni 0.4.4-rc.1", 96.0),
            row("v043", "pkg-a", "2027-01-01", "SparkOmni 0.4.3", 95.0),
            row("v044", "pkg-a", "2027-01-01", "SparkOmni 0.4.4", 91.0),
        ]
        lb.rank_families(runs, registry, True)
        self.assertEqual([r["is_current_best"] for r in runs], [False, False, True])
        self.assertEqual([r["is_latest_release"] for r in runs], [False, False, True])
        self.assertEqual(runs[1]["superseded_by"], "v044")

        # Across distinct packages in one family, each contributes only its latest release;
        # the higher-scoring active package wins, and an archived run cannot come back.
        runs = [
            row("a-old", "pkg-a", "2026-12-20", "PkgA v1.0.0", 99.0),
            row("a-new", "pkg-a", "2026-12-30", "PkgA v2.0.0", 85.0),
            row("b-cur", "pkg-b", "2026-12-25", "PkgB v1.0.0", 90.0),
        ]
        lb.rank_families(runs, registry, True)
        self.assertEqual([r["is_latest_release"] for r in runs], [False, True, True])
        self.assertEqual([r["is_current_best"] for r in runs], [False, False, True])
        self.assertEqual(runs[0]["superseded_by"], "b-cur")
        self.assertEqual(runs[1]["superseded_by"], "b-cur")

        # Same-date, same-version legacy configs remain tied and break ties by score.
        runs = [
            row("cfg-24g", "pkg-a", "2026-12-30", "Tessera 0.8.25 · 24g", 76.8),
            row("cfg-48g", "pkg-a", "2026-12-30", "Tessera 0.8.25 · 48g", 70.4),
        ]
        lb.rank_families(runs, registry, True)
        self.assertEqual([r["is_latest_release"] for r in runs], [True, True])
        self.assertEqual([r["is_current_best"] for r in runs], [True, False])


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

    def test_prompt_only_references_are_pinned_and_reproducible(self):
        from unittest.mock import patch
        from leaderboard import policy
        slug = 'minicpmo-55-bf16-nll-1'
        model = 'MiniCPM-o 5.5'
        root = policy.ROOT / 'leaderboard'
        raw = (root / 'references' / (slug + '.json')).read_bytes()
        manifest = json.loads((root / 'nll_references.json').read_text())
        pin = manifest['independent_runs'][slug]
        source = policy.independent_nll(slug, pin)
        with self.assertRaisesRegex(ValueError, 'digest mismatch'):
            policy.independent_nll(slug, 'f' * 64)
        with self.assertRaisesRegex(ValueError, 'source ID'):
            policy.independent_nll('../' + slug, pin)
        with tempfile.TemporaryDirectory() as tmp, patch.object(policy, 'ROOT', Path(tmp)):
            folder = Path(tmp) / 'leaderboard'
            (folder / 'references').mkdir(parents=True)
            dest = folder / 'references' / (slug + '.json')
            buckets = manifest['models'][model]
            manifest['models'] = {model: buckets}
            starts = list(buckets['short']['runs'])
            # The fixture copies only this model's receipts.
            pins = manifest['independent_runs'] = {
                name: manifest['independent_runs'][name] for name in starts
            }
            for name in starts:
                file = name + '.json'
                (folder / 'references' / file).write_bytes((root / 'references' / file).read_bytes())

            def save():
                (folder / 'nll_references.json').write_text(json.dumps(manifest))

            save()
            self.assertEqual(policy.references([])[model]['short_runs'], starts)
            with self.assertRaisesRegex(ValueError, 'duplicate'):
                policy.references([dict(id=slug)])
            for count in (1, 2):
                for spec in buckets.values():
                    spec['runs'] = starts[:count]
                save()
                with self.assertRaisesRegex(ValueError, 'same three'):
                    policy.references([])
            buckets['short']['runs'] = starts
            save()
            with self.assertRaisesRegex(ValueError, 'same three'):
                policy.references([])
            buckets['long_32k']['runs'] = starts
            other = json.loads((folder / 'references' / (starts[1] + '.json')).read_bytes())
            for field, value, message in (
                    ('launch', other['launch'], 'duplicate'),
                    ('command', source['command'] + ['--different'], 'configuration'),
                    ('revision', 'a' * 40, 'configuration')):
                dest.write_text(json.dumps(dict(source, **{field: value})))
                pins[slug] = hashlib.sha256(dest.read_bytes()).hexdigest()
                save()
                with self.assertRaisesRegex(ValueError, message):
                    policy.references([])
            pins[slug] = pin
            dest.write_bytes(raw)
            buckets['short']['nll'] += 0.1
            save()
            with self.assertRaisesRegex(ValueError, 'no longer reproducible'):
                policy.references([])
            manifest['models'] = {'another model': buckets}
            save()
            with self.assertRaisesRegex(ValueError, 'wrong model'):
                policy.references([])
            for field in ('corpus_sha256', 'skip_tokens'):
                damaged = json.loads(raw)
                damaged['summary'][field] = None
                dest.write_text(json.dumps(damaged))
                with self.assertRaises(ValueError):
                    policy.independent_nll(slug, hashlib.sha256(dest.read_bytes()).hexdigest())
            source['chunks'][0]['nll_sum'] += 1
            dest.write_text(json.dumps(source))
            with self.assertRaisesRegex(ValueError, 'do not reproduce'):
                policy.independent_nll(slug, hashlib.sha256(dest.read_bytes()).hexdigest())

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
    def test_protocol5_cutoff_preserves_exact_receipts_and_replay(self):
        from leaderboard import build as lb
        import shutil

        source = lb.RUNS_DIR / "inkling-gb10-v0226"
        self.assertEqual(json.loads((source / "result.json").read_bytes())["protocol"]["version"], 5)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / source.name
            shutil.copytree(source, folder)
            self.assertEqual(lb.load_and_validate_run(folder)[1], [])
            result = folder / "result.json"
            original = result.read_bytes()
            result.write_bytes(original + b" ")
            self.assertIn("require Protocol 6", lb.load_and_validate_run(folder)[1][0])
            result.write_bytes(original)
            clone = folder.rename(Path(tmp) / "new-run")
            self.assertIn("require Protocol 6", lb.load_and_validate_run(clone)[1][0])
            clone.rename(folder)
            # Even a grandfathered result must pass the original decode replay.
            (folder / "rigmark.json").write_text("{}")
            self.assertIn("invalid ranked receipt", lb.load_and_validate_run(folder)[1][0])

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


if __name__ == "__main__":
    unittest.main()
