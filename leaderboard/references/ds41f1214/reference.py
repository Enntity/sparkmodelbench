# SPDX-License-Identifier: AGPL-3.0-only
# Adapted from DeepSeek-V4.1-Flash-1214 inference/{model,convert,generate}.py (MIT).
"""Serial text generation with the publisher's inference code and disk-backed experts."""

import hashlib
import json
import mmap
import os
import struct
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import model as m
import torch
from encoding import encode_messages, tokenize_prompt
from safetensors import safe_open
from transformers import AutoTokenizer

root = Path("/weights")
pool = ThreadPoolExecutor(12)
start = time.monotonic()


def log(*s):
    print(round(time.monotonic() - start, 2), *s, flush=True)


class Shard:
    def __init__(self, path):
        self.fd = os.open(path, os.O_RDONLY)
        n = struct.unpack("<Q", os.read(self.fd, 8))[0]
        self.meta = json.loads(os.read(self.fd, n))
        self.base = n + 8

    def loc(self, key):
        a, b = self.meta[key]["data_offsets"]
        return self.base + a, b - a


class PagedExpert(torch.nn.Module):
    def __init__(self, *a, **kw):
        super().__init__()
        self.slots = []

    def forward(self, x, weights=None):
        # Reuse one upstream Expert in serial order on the default CUDA stream.
        assert len(self.slots) == 6
        expert = self.unit[0]
        for part, name, shape, dtype, i, n in self.slots:
            getattr(getattr(expert, part), name).copy_(self.buffer[0][i : i + n].view(dtype).view(shape))
        return expert(x, weights)


class DiskEmbedding(m.ParallelEngramEmbedding):
    def __init__(self, *args):
        with torch.device("meta"):
            super().__init__(*args)

    def setup(self, shard, key):
        self.mm = mmap.mmap(shard.fd, 0, access=mmap.ACCESS_COPY)
        self.mm.madvise(mmap.MADV_RANDOM)
        for typ in ("weight", "scale"):
            pos, n = shard.loc(key + typ)
            t = getattr(self, typ)
            assert list(t.shape) == shard.meta[key + typ]["shape"] and n == t.numel()
            setattr(
                self,
                "rows_" + typ,
                torch.frombuffer(self.mm, dtype=torch.uint8, count=n, offset=pos).view(t.shape),
            )

    def forward(self, indices):
        # Read only requested rows. Deduplication and sorting are undone before dequantization.
        ii, restore = indices.cpu().flatten().unique(sorted=True, return_inverse=True)
        assert ii.min() >= 0 and ii.max() < self.num_embeddings

        def take(field):
            a = getattr(self, "rows_" + field).index_select(0, ii)
            return (
                a.index_select(0, restore)
                .cuda()
                .view(getattr(self, field).dtype)
                .view(*indices.shape, -1)
            )

        return (
            (
                take("weight").float().unflatten(-1, (-1, self.block_size))
                * take("scale").float().unsqueeze(-1)
            )
            .flatten(-2)
            .bfloat16()
        )


orig = m.Expert


def factory(*a, **kw):
    if kw.get("dtype") == torch.float4_e2m1fn_x2:
        return PagedExpert()
    return orig(*a, **kw)


m.Expert = factory
m.ParallelEngramEmbedding = DiskEmbedding


def attach(ffn, shard, unit, buffer, stage):
    prefix = f"layers.{ffn.layer_id}.ffn.experts."
    size = sum(t.nbytes for t in unit.parameters())
    for j, e in enumerate(ffn.experts):
        e.unit = [unit]
        e.buffer = buffer
        e.spans = []
        for name, p in unit.named_parameters():
            key = f"{prefix}{j}.{name}"
            pos, n = shard.loc(key)
            assert p.nbytes == n and list(p.shape) == shard.meta[key]["shape"]
            assert shard.meta[key]["dtype"] == ("I8" if name.endswith("weight") else "F8_E8M0")
            e.spans.append((pos, n, *name.split("."), p.shape, p.dtype))

    def read(job):
        dst, src, n = job
        if os.preadv(shard.fd, [stage[dst : dst + n]], src) != n:
            raise IOError("short expert read")

    def load(_, inputs, out):
        # Route with the upstream gate, then stage exactly the selected tensors.
        # Sort by byte offset for I/O only. The original MoE still controls evaluation order.
        ids = out[1].unique().tolist()
        spans = sorted(
            (pos, n, e, part, name, shape, dtype)
            for j in ids
            for e in [ffn.experts[j]]
            for pos, n, part, name, shape, dtype in e.spans
        )
        for j in ids:
            ffn.experts[j].slots.clear()
        jobs = []
        cursor = 0
        for pos, n, e, part, name, shape, dtype in spans:
            e.slots.append((part, name, shape, dtype, cursor, n))
            if jobs and jobs[-1][1] + jobs[-1][2] == pos and jobs[-1][2] < 24000000:
                jobs[-1][2] += n
            else:
                jobs.append([cursor, pos, n])
            cursor += n
        assert cursor == len(ids) * size
        list(pool.map(read, jobs))
        buffer[0] = torch.frombuffer(stage, dtype=torch.uint8, count=cursor).cuda()
        if inputs[0].shape[0] > 1 and ffn.layer_id % 5 == 0:
            log("layer", ffn.layer_id, len(ids))

    ffn.gate.register_forward_hook(load)


@torch.inference_mode()
def load_model(tok):
    cfg = m.ModelArgs(
        **json.load(open("upstream/config.json")), max_seq_len=16384, max_batch_size=1, temperature=0
    )
    cfg.vision_n_layers = cfg.dspark_block_size = 0
    with torch.device("cuda"):
        net = m.Transformer(cfg, tok)
        unit = orig(
            cfg.dim, cfg.moe_inter_dim, dtype=torch.float4_e2m1fn_x2, swiglu_limit=cfg.swiglu_limit
        )
    log("built")
    index = json.load(open(root / "model.safetensors.index.json"))["weight_map"]
    files = {f: safe_open(root / f, framework="pt", device="cpu") for f in set(index.values())}

    def get(k):
        return files[index[k]].get_tensor(k)

    for k, p in net.named_parameters():
        if ".engram.embed." in k:
            continue
        v = get(k)
        # Match convert.py at MP=1. Its only dense conversion expands wo_a to BF16.
        if k.endswith(".wo_a.weight"):
            s = get(k.replace("weight", "scale")).cuda()
            v = (
                (
                    v.cuda().unflatten(0, (-1, 32)).unflatten(-1, (-1, 32)).float()
                    * s[:, None, :, None].float()
                )
                .reshape(v.shape)
                .bfloat16()
            )
        assert v.shape == p.shape, (k, v.shape, p.shape)
        p.copy_(v)
    buffer = [None]
    stage = memoryview(mmap.mmap(-1, sum(t.nbytes for t in unit.parameters()) * 384))
    for i, layer in enumerate(net.layers):
        attach(
            layer.ffn, Shard(root / index[f"layers.{i}.ffn.experts.0.w1.weight"]), unit, buffer, stage
        )
        if layer.engram is not None:
            prefix = f"layers.{i}.engram.embed."
            layer.engram.embed.setup(Shard(root / index[prefix + "weight"]), prefix)
    torch.set_default_device("cuda")
    log("loaded", torch.cuda.mem_get_info())
    return net


@torch.inference_mode()
def generate(net, tok, request, trace):
    assert (
        request["chat_template_kwargs"] == {"enable_thinking": False}
        and request["temperature"] == 0
        and request["top_p"] == 1
    )
    ids = tokenize_prompt(encode_messages(request["messages"], thinking_mode="chat"), tok)
    assert len(ids) + request["max_tokens"] <= net.max_seq_len
    log("prefill", len(ids))
    x = torch.tensor([ids], dtype=torch.long)
    pos = 0
    seq = []
    tokens = []
    for _ in range(request["max_tokens"]):
        output, logits, _ = net(x, pos)
        pos += x.shape[1]
        t = output.item()
        assert torch.isfinite(logits).all()
        if t == tok.eos_token_id:
            break
        seq.append(t)
        if trace:
            piece = tok.decode([t], skip_special_tokens=False, clean_up_tokenization_spaces=False)
            tokens.append(dict(bytes=list(piece.encode()), logprob=logits.log_softmax(-1)[0, t].item()))
        x = output.reshape(1, 1)

    text = tok.decode(seq, skip_special_tokens=False, clean_up_tokenization_spaces=False)
    if trace:
        assert b"".join(bytes(item["bytes"]) for item in tokens) == text.encode()
    return dict(
        text=text,
        tokens=tokens,
        finish="stop" if t == tok.eos_token_id else "length",
        usage=dict(prompt_tokens=len(ids), completion_tokens=pos - len(ids) + 1, total_tokens=pos + 1),
        prompt_sha256=hashlib.sha256(json.dumps(ids).encode()).hexdigest(),
        output_ids=seq,
        stop_id=t,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("validation requires Python assertions")
    assert sys.argv[2] in ("trace", "plain")
    torch.set_num_threads(8)
    torch.manual_seed(33377335)
    torch.set_default_dtype(torch.bfloat16)
    tok = AutoTokenizer.from_pretrained("/weights", local_files_only=True)
    assert tok.eos_token_id == 1
    log("tokenizer", len(tok))
    requests = json.load(open("requests.json"))
    net = load_model(tok)
    with open(sys.argv[1], "x") as f:
        for j in map(int, sys.argv[3:]) if len(sys.argv) > 3 else range(len(requests)):
            row = generate(net, tok, requests[j], sys.argv[2] == "trace")
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            log(j, row["finish"], repr(row["text"])[:160])
