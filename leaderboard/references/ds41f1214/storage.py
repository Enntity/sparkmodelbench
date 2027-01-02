# SPDX-License-Identifier: AGPL-3.0-only
"""Check paged expert and Engram reads against independent safetensors loads."""

import json
import mmap
from types import SimpleNamespace
import torch
from safetensors import safe_open
import reference as ref


@torch.inference_mode()
def test_storage():
    torch.set_num_threads(8)
    torch.set_default_dtype(torch.bfloat16)
    torch.manual_seed(33377335)
    args = ref.m.ModelArgs(**json.load(open("upstream/config.json")))
    index = json.load(open(ref.root / "model.safetensors.index.json"))["weight_map"]
    layer = 14
    prefix = f"layers.{layer}.engram.embed."
    shard = ref.root / index[prefix + "weight"]
    ids = torch.tensor([[0, 1, 15432, 1, 384016681, 15432, 1048576]], dtype=torch.long)
    embed = ref.DiskEmbedding(args.engram_num_embeddings[1], args.engram_head_dim)
    embed.setup(ref.Shard(shard), prefix)
    got = embed(ids.cuda())
    with safe_open(shard, framework="pt", device="cpu") as f:

        def lookup(name):
            table = f.get_slice(prefix + name)
            return torch.cat([table[j : j + 1].float() for j in ids[0].tolist()])

        expected = (lookup("weight") * lookup("scale").repeat_interleave(32, 1)).bfloat16()
        assert torch.equal(got[0].cpu(), expected)
    print("Engram rows identical at repeated, interior and boundary IDs")
    prefix = f"layers.{layer}.ffn.experts."
    shard = ref.root / index[prefix + "0.w1.weight"]
    with torch.device("cuda"):
        unit = ref.orig(
            args.dim, args.moe_inter_dim, dtype=torch.float4_e2m1fn_x2, swiglu_limit=args.swiglu_limit
        )
        baseline = ref.orig(
            args.dim, args.moe_inter_dim, dtype=torch.float4_e2m1fn_x2, swiglu_limit=args.swiglu_limit
        )
        x = torch.randn(7, args.dim)
        weights = torch.rand(7, 1)

    class Routes(torch.nn.Module):
        def forward(self, x):
            return None, torch.tensor([383, 1, 0, 14, 100, 11, 1])

    ffn = SimpleNamespace(
        layer_id=layer, experts=[ref.PagedExpert() for i in range(args.n_routed_experts)], gate=Routes()
    )
    stage = memoryview(mmap.mmap(-1, sum(p.nbytes for p in unit.parameters()) * 6))
    ref.attach(ffn, ref.Shard(shard), unit, [None], stage)
    _, route = ffn.gate(x)
    with safe_open(shard, framework="pt", device="cpu") as f:
        for j in route.tolist():
            got = ffn.experts[j](x, weights)
            for k, p in baseline.named_parameters():
                p.copy_(f.get_tensor(f"{prefix}{j}.{k}").view(p.dtype))
                assert torch.equal(p.view(torch.uint8), unit.get_parameter(k).view(torch.uint8))
            expected = baseline(x, weights)
            assert torch.isfinite(got).all() and torch.equal(got, expected)
    print("Seven routed expert calls across six experts match tensor bytes and BF16 output exactly")


if __name__ == "__main__":
    test_storage()
