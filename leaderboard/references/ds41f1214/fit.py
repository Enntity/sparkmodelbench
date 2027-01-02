# SPDX-License-Identifier: AGPL-3.0-only
"""Fit upstream sparse attention in GB10 shared memory. Keep 64-key reduction blocks."""

from pathlib import Path

src = Path("upstream/kernel.py").read_text()
old = "    num_stages = 2\n    threads = 256\n    block = 64"
assert src.count(old) == 1
src = src.replace(old, "    num_stages = 1\n    threads = 64\n    block = 64")
src = src.replace(
    "    # Pad heads",
    """    if h == 64:
        return torch.cat([sparse_attn(q[:, :, i:i+16].contiguous(), kv, attn_sink[i:i+16],
                                     topk_idxs, softmax_scale) for i in range(0, h, 16)], dim=2)
    # Pad heads""",
)
Path("kernel.py").write_text(src)
