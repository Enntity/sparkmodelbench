# SPDX-License-Identifier: AGPL-3.0-only
import torch

import kernel

torch.manual_seed(33377335)
torch.set_default_device("cuda")
for width in (51, 76, 128, 179, 640):
    q = torch.randn(1, 17, 64, 512, dtype=torch.bfloat16)
    kv = torch.randn(1, 8220, 512, dtype=torch.bfloat16)
    sink = torch.randn(64)
    ids = torch.randint(0, 8220, (1, 17, width), dtype=torch.int32)
    ids[:, 0, 1:] = -1
    ids[:, 3, ::4] = -1
    scale = 512**-0.5
    got = kernel.sparse_attn(q, kv, sink, ids, scale)
    k = kv[0, ids.clamp_min(0).long()].float()
    scores = q.float() @ k.transpose(-2, -1) * scale
    scores.masked_fill_(ids.unsqueeze(-2) < 0, -torch.inf)
    p = torch.cat((scores, sink.expand(1, 17, -1).unsqueeze(-1)), dim=-1).softmax(-1)
    expected = p[..., :-1] @ k
    diff = got.float() - expected
    err = diff.norm() / expected.norm()
    cos = torch.nn.functional.cosine_similarity(got.flatten().float(), expected.flatten(), dim=0)
    print(width, "relative L2", err.item(), "cosine", cos.item())
    assert err < 0.01
