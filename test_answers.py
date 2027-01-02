# SPDX-License-Identifier: AGPL-3.0-only
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from leaderboard import protocol6 as p6, responses as r
import verify_answers
from reference_answers import final_choice, visible_tokens


class MiniCPMFrame(unittest.TestCase):
    def test_only_split_the_pinned_frame(self):
        text = " 2\n"
        raw = "steps\n</think>\n\n" + text
        tokens = [dict(bytes=[x], logprob=-0.2) for x in raw.encode()]
        choice = dict(message=dict(content=raw), logprobs=dict(content=tokens))
        visible = final_choice(choice, r.MINICPM)
        self.assertEqual(final_choice(choice, r.MINI5), visible)
        self.assertEqual(visible["message"]["content"], text)
        self.assertEqual(visible_tokens(visible), tokens[-len(text):])
        self.assertEqual(choice["message"]["content"], raw)
        self.assertIs(final_choice(choice, r.QWEN), choice)

    def test_incomplete_or_ambiguous_frame_is_unusable(self):
        for text in ("2", "steps</think>\n2", "a</think>\n\nb</think>\n\n2", None):
            choice = dict(message=dict(content=text))
            for family in (r.MINICPM, r.MINI5):
                self.assertIsNone(final_choice(choice, family)["message"]["content"])


class Endpoint:
    def json(self, path, payload=None):
        if path == "/v1/models":
            return {"data": [{"id": "demo"}]}
        time.sleep(0.01)
        answer = next(a for q, (_, a) in zip(r.requests_for_candidate(r.INK), r.cases(r.INK))
                      if dict(q, model="demo") == payload)
        return {"choices": [{"message": {"content": answer, "reasoning": "never retain this"},
                             "finish_reason": "stop"}]}


class AnswerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.entry = dict(id="demo-entry", model_family=r.INK, build_revision="a"*40)
        self.result = dict(model="demo", protocol=dict(version=5), lanes={})
        self.raw = json.dumps(self.result).encode()
        (self.folder / "result.json").write_bytes(self.raw)
        (self.folder / "entry.json").write_text(json.dumps(self.entry))
        self.bank = dict(probe=r.PROBE, requests=[q for q, _ in r.cases(r.INK)], family=r.INK, revision="c"*40, runtime="fixture",
                         checkpoint="fixture", image="test@sha256:" + "a"*64, files=["weights"], command="test",
                         starts=[dict(launch=str(i), trace=i == 0,
                                      answers=[dict(text=a, finish="stop",
                                                    tokens=[dict(bytes=[v], logprob=-0.5) for v in a.encode()])
                                               for _, a in r.cases(r.INK)]) for i in range(3)])
        ref = self.folder / "references" / "test.json"
        ref.parent.mkdir()
        ref.write_text(json.dumps(self.bank))
        for mock in (patch.object(r, "BASE", self.folder),
                     patch.dict(r.BANKS, {r.INK: (ref.name, r.sha(ref.read_bytes()))}),
                     patch.dict(r.REVIEWS, {}, clear=True)):
            mock.start()
            self.addCleanup(mock.stop)
        self.path = self.folder / r.FILE

    def assess(self):
        return p6.evidence(self.folder, self.raw, self.entry, self.result)["generation"]

    def test_frozen(self):
        ref = self.folder / "references" / "test.json"
        ref.write_text(ref.read_text() + " ")
        with self.assertRaisesRegex(ValueError, "hash"):
            r.reference(r.INK)
        self.bank["starts"][2]["answers"][0]["text"] = "wrong"
        with self.assertRaisesRegex(ValueError, "unstable"):
            r.check_bank(r.INK, self.bank)
        self.bank["starts"][0]["answers"][1]["tokens"].pop()
        with self.assertRaisesRegex(ValueError, "reconstruct"):
            r.check_bank(r.INK, self.bank)

    def test_supplement(self):
        with self.assertRaisesRegex(ValueError, "wrong build"):
            verify_answers.verify(self.folder, Endpoint(), "f"*40)
        self.assertTrue(verify_answers.verify(self.folder, Endpoint()))
        self.assertEqual(self.raw, (self.folder / "result.json").read_bytes())
        self.assertNotIn("never retain", self.path.read_text())
        with self.assertRaisesRegex(ValueError, "already exists"):
            verify_answers.verify(self.folder, Endpoint())
        data = self.assess()
        self.assertEqual(data["status"], "awaiting review")
        self.assertEqual(data["candidate_file"], "answers.json")
        self.assertEqual(data["readiness"]["1"]["incomplete"], [])
        r.REVIEWS[self.entry["id"]] = data["review_key"]
        self.assertEqual(self.assess()["status"], "reviewed")
        self.assertEqual([v["agreement"] for v in data["profiles"].values()], [1, 1])
        changed = json.loads(self.path.read_text())
        changed["rows"][0]["responses"][0]["text"] += "junk"
        self.path.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "changed since review"):
            self.assess()
        r.REVIEWS.clear()
        self.assertLess(self.assess()["profiles"]["1"]["agreement"], 1)
        changed["rows"][2]["responses"][0].update(start_s=12, end_s=13)
        self.path.write_text(json.dumps(changed))
        self.assertIsNone(self.assess()["profiles"]["4"]["agreement"])
        changed["rows"][0]["responses"][0]["text"] = "<think>unfinished"
        self.path.write_text(json.dumps(changed))
        self.assertEqual(self.assess()["status"], "no usable load")
        changed["rows"][1]["responses"][0]["request"] = "other"
        self.path.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "exchange"):
            self.assess()

    def test_new_capture(self):
        self.result.update(protocol=dict(version=6), telemetry=dict(scope="remote", samples=[]),
                           execution=dict.fromkeys(p6.FIELDS, "fixture"))
        self.raw = json.dumps(self.result).encode()
        answers = p6.answer_candidate(Endpoint(), self.raw, self.entry["build_revision"], r.INK)
        p6.save_answers(self.folder, answers, "generation.json")
        self.assertEqual(self.assess()["profiles"]["1"]["agreement"], 1)
        self.assertEqual(self.assess()["candidate_file"], "generation.json")
        for row in answers["rows"][2:]:
            row["responses"][4].update(finish="length", text="")
        (self.folder / "generation.json").write_text(json.dumps(answers))
        self.assertEqual(self.assess()["readiness"]["4"]["incomplete"],
                         ["ordered lookup (token limit, both passes)"])
        self.assertIsNone(self.assess()["profiles"]["4"]["agreement"])
        self.raw += b" "
        with self.assertRaisesRegex(ValueError, "match"):
            self.assess()


class PublishedReferences(unittest.TestCase):
    def test_1214_only(self):
        bank = r.reference(r.DS1214)
        self.assertEqual(bank["checkpoint"], "deepseek-ai/DeepSeek-V4.1-Flash-1214")
        self.assertEqual(bank["revision"], "1589ebaad349c28fa53ee02584ff0b48c1728522")
        self.assertEqual(bank["requests"], list(r.requests_for_candidate(r.DS1214)))
        self.assertTrue(all(q["chat_template_kwargs"] == {"enable_thinking": False}
                            for q in bank["requests"]))
        self.assertTrue(r.has_bank(dict(model_family=r.DS1214, id="example-1214")))
        self.assertFalse(r.has_bank(dict(model_family=r.DS1214, id="deepseek-v41-flash-beastllama-p17-tp2")))

    def test_prompt_and_answer_captures_share_three_launches(self):
        from leaderboard import policy
        manifest = json.loads((r.BASE / "nll_references.json").read_text())
        for family in (r.GLIMMER, r.MINI5):
            with self.subTest(family=family):
                bank = r.reference(family)
                self.assertEqual(bank["requests"], list(r.requests_for_candidate(family)))
                self.assertTrue(all(request.get("temperature") == 0 for request in bank["requests"]))
                buckets = manifest["models"][family]
                self.assertEqual(buckets["short"]["runs"], buckets["long_32k"]["runs"])
                for name, start in zip(buckets["short"]["runs"], bank["starts"], strict=True):
                    source = policy.independent_nll(name, manifest["independent_runs"][name])
                    self.assertEqual(source["launch"], start["launch"])
                    for field in ("checkpoint", "revision", "image", "runtime", "command", "hardware"):
                        self.assertEqual(source[field], bank[field])

    def test_published(self):
        for family in r.BANKS:
            with self.subTest(family=family):
                r.reference(family)


class TraceTest(unittest.TestCase):
    def test_only_visible_complete_tokens(self):
        from reference_answers import visible_tokens
        def choice(*pieces):
            return dict(message=dict(content="yes"),
                        logprobs=dict(content=[dict(bytes=list(piece), logprob=-0.5) for piece in pieces]))
        traced = visible_tokens(choice(b"private", b"y", b"es", b"<|content_model_end_sampling|>"))
        self.assertEqual([bytes(t["bytes"]) for t in traced], [b"y", b"es"])
        for end in (b"<|eot|>", b"<|end_of_text|>"):
            self.assertEqual(visible_tokens(choice(b"y", b"es", end)), traced)
        for invalid in [(b"yes", b"junk"), (b"prefixyes",), (b"es",), ()]:
            with self.assertRaises(ValueError):
                visible_tokens(choice(*invalid))


class MiniCPMWeights(unittest.TestCase):
    def test_only_the_language_tensors_survive_repacking(self):
        from io import BytesIO
        import struct
        from leaderboard.references.minicpmo55.prepare import extract
        header = {
            "llm.b": dict(dtype="BF16", shape=[1], data_offsets=[8, 10]),
            "vision": dict(dtype="BF16", shape=[2], data_offsets=[4, 8]),
            "llm.a": dict(dtype="BF16", shape=[2], data_offsets=[0, 4]),
        }
        body = json.dumps(header).encode()
        data = struct.pack("<Q", len(body)) + body + b"abcdSKIPef"
        output = BytesIO()
        self.assertEqual(extract(BytesIO(data), output, {"llm.a", "llm.b"}), 6)
        output.seek(0)
        size, = struct.unpack("<Q", output.read(8))
        fields = json.loads(output.read(size))
        self.assertEqual(set(fields), {"__metadata__", "a", "b"})
        self.assertEqual(fields["a"]["data_offsets"], [0, 4])
        self.assertEqual(fields["b"]["data_offsets"], [4, 6])
        self.assertEqual(output.read(), b"abcdef")
        with self.assertRaises(ValueError):
            extract(BytesIO(data), BytesIO(), {"llm.b"})
        with self.assertRaises(ValueError):
            extract(BytesIO(data[:-1]), BytesIO(), {"llm.a", "llm.b"})
