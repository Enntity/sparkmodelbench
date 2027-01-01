# SPDX-License-Identifier: AGPL-3.0-only
"""Extract OpenBMB's native BF16 language model for a text-only reference."""
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen

REVISION = "22e33b1e4e59ae15bf1ea925605e6c79917dfd32"
SOURCE = f"https://huggingface.co/openbmb/MiniCPM-o-5_5/resolve/{REVISION}"
BANK = Path(__file__).resolve().parents[1] / "MiniCPM-o-5.5-answers-v3.json"


def fetch(name, files, scratch):
    spec = files[name]
    path = scratch / name
    with urlopen(f"{SOURCE}/{name}", timeout=300) as res, path.open("xb") as out:
        shutil.copyfileobj(res, out, 8 << 20)
    size = path.stat().st_size
    if "sha256" in spec:
        with path.open("rb") as f:
            ok = hashlib.file_digest(f, "sha256").hexdigest() == spec["sha256"]
    else:
        obj = f"blob {size}\0".encode() + path.read_bytes()
        ok = hashlib.sha1(obj).hexdigest() == spec["git_blob"]
    if size != spec["size"] or not ok:
        raise ValueError(f"incorrect upstream file {name}")
    return path


def extract(source, out, expected):
    """Repack only the header and offsets. Copy every selected byte in order."""
    length, = struct.unpack("<Q", source.read(8))
    tensors = json.loads(source.read(length))
    data_start = source.tell()
    names = sorted((k for k in tensors if k.startswith("llm.")),
                   key=lambda k: tensors[k]["data_offsets"][0])
    if set(names) != expected:
        raise ValueError("text tensor names differ from the upstream index")
    offset = 0
    header = {"__metadata__": {"format": "pt"}}
    for name in names:
        tensor = tensors[name]
        start, end = tensor["data_offsets"]
        if tensor["dtype"] != "BF16" or end - start != 2 * math.prod(tensor["shape"]):
            raise ValueError(f"not a BF16 tensor: {name}")
        header[name[4:]] = dict(tensor, data_offsets=[offset, offset + end - start])
        offset += end - start
    body = json.dumps(header, separators=(",", ":")).encode()
    body += b" " * (-len(body) % 8)
    out.write(struct.pack("<Q", len(body)) + body)
    for name in names:
        start, end = tensors[name]["data_offsets"]
        source.seek(data_start + start)
        remaining = end - start
        while remaining:
            data = source.read(min(8 << 20, remaining))
            if not data:
                raise ValueError(f"truncated tensor: {name}")
            out.write(data)
            remaining -= len(data)
    return offset


def configure(config):
    # Match modeling_minicpmo.py's text submodel. The remaining fields
    # starting at query_num configure the modality-specific modules.
    if config["text_model_type"] != "qwen3_5_moe_text":
        raise ValueError("wrong text architecture")
    keys = list(config)
    excluded = {"auto_map", "architectures", "model_type", "text_model_type",
                "mrope_mode", "version"}
    text = {k: config[k] for k in keys[:keys.index("query_num")] if k not in excluded}
    return dict(text, architectures=["Qwen3_5MoeForCausalLM"],
                model_type=config["text_model_type"])


def prepare(dest):
    bank = json.loads(BANK.read_bytes())
    if bank["revision"] != REVISION:
        raise ValueError("unexpected reference revision")
    files = {f["path"]: f for f in bank["files"]}
    dest.mkdir()
    with TemporaryDirectory(dir=dest) as tmp:
        scratch = Path(tmp)

        def read(name):
            return json.loads(fetch(name, files, scratch).read_bytes())

        def write(name, data):
            (dest / name).write_text(json.dumps(data, indent=2) + "\n")

        write("config.json", configure(read("config.json")))
        tok = read("tokenizer_config.json")
        tok.pop("auto_map")
        tok["tokenizer_class"] = "PreTrainedTokenizerFast"
        write("tokenizer_config.json", tok)
        for name in ("tokenizer.json", "chat_template.jinja", "generation_config.json",
                     "special_tokens_map.json"):
            shutil.copyfile(fetch(name, files, scratch), dest / name)
        index = read("model.safetensors.index.json")["weight_map"]
        weights = {k[4:]: v for k, v in index.items() if k.startswith("llm.")}
        total = 0
        for name in sorted(set(weights.values())):
            if Path(name).name != name or not name.endswith(".safetensors"):
                raise ValueError("invalid shard path")
            path = fetch(name, files, scratch)
            expected = {"llm." + k for k, v in weights.items() if v == name}
            with path.open("rb") as source, (dest / name).open("xb") as out:
                total += extract(source, out, expected)
            path.unlink()
            print(name, len(expected), flush=True)
        if len(weights) != 693 or total != 69_319_976_192:
            raise ValueError("incomplete language backbone")
        write("model.safetensors.index.json",
              dict(metadata=dict(total_size=total), weight_map=weights))


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
