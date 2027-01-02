# SPDX-License-Identifier: AGPL-3.0-only
"""Verify the inputs against DeepSeek's pinned Git tree (including all LFS objects)."""

import hashlib
import json
import sys
from pathlib import Path

revision = "1589ebaad349c28fa53ee02584ff0b48c1728522"


def verify(root, manifest, measured):
    assert manifest["sha"] == revision and manifest["id"] == "deepseek-ai/DeepSeek-V4.1-Flash-1214"
    files = []
    for obj in manifest["siblings"]:
        name = obj["rfilename"]
        if name.startswith("inference/"):
            path = Path("upstream") / name.split("/", 1)[1]
            if name.startswith("inference/examples/"):
                continue
        elif name.endswith(".safetensors") or name in (
            "tokenizer.json",
            "tokenizer_config.json",
            "chat_template.jinja",
            "config.json",
            "encoding/encoding.py",
            "model.safetensors.index.json",
        ):
            path = root / name
        else:
            continue
        assert path.stat().st_size == obj["size"], name
        entry = dict(path=name, size=obj["size"])
        if "lfs" in obj:
            assert measured[name] == obj["lfs"]["sha256"], name
            entry["sha256"] = measured[name]
        else:
            data = path.read_bytes()
            h = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            assert h == obj["blobId"], name
            entry["git_blob"] = h
        files.append(entry)
    assert sum("sha256" in e for e in files) == 48
    return files


if __name__ == "__main__":
    hashes = {line.split()[1]: line.split()[0] for line in Path("hashes").read_text().splitlines()}
    result = verify(Path(sys.argv[1]), json.loads(Path("hf.json").read_text()), hashes)
    Path("verified.json").write_text(json.dumps(result, indent=2) + "\n")
    print(len(result), "verified files")
