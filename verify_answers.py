#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
"""Collect only ordinary responses for a submitted run on its original server."""
import argparse
import http.client
import json
import os
from pathlib import Path
import re
from urllib.parse import urlsplit

from leaderboard import protocol6, responses


class RequestError(ValueError):
    def __init__(self, path, status):
        super().__init__(f"{path} returned HTTP {status}")
        self.status = status


class Client:
    def __init__(self, url):
        self.url = urlsplit(url)
        if (self.url.scheme not in ("http", "https") or not self.url.hostname or self.url.username
                or self.url.query or self.url.fragment or self.url.path.rstrip("/") not in ("", "/v1")):
            raise ValueError("provide an HTTP(S) base URL, optionally ending in /v1")

    def json(self, path, payload=None):
        kind = http.client.HTTPSConnection if self.url.scheme == "https" else http.client.HTTPConnection
        conn = kind(self.url.hostname, self.url.port, timeout=1800)
        try:
            headers = {"Content-Type": "application/json"}
            if os.getenv("OPENAI_API_KEY"):
                headers["Authorization"] = "Bearer " + os.environ["OPENAI_API_KEY"]
            body = json.dumps(payload) if payload else None
            conn.request("POST" if body else "GET", path, body, headers)
            response = conn.getresponse()
            if response.status != 200:
                raise RequestError(path, response.status)
            return json.load(response)
        finally:
            conn.close()


def verify(folder, client, revision=None):
    entry = json.loads((folder / "entry.json").read_text())
    raw = (folder / "result.json").read_bytes()
    result = json.loads(raw)
    family = entry["model_family"]
    if not responses.has_bank(entry):
        raise ValueError("no shared answer bank for this checkpoint")
    responses.reference(family)
    pinned = entry.get("build_revision")
    revision = revision or pinned
    if not revision or not re.fullmatch(r"[0-9a-f]{40}|sha256:[0-9a-f]{64}", revision):
        raise ValueError("specify the original full --build-revision for this historical run")
    if pinned and revision != pinned:
        raise ValueError("wrong build revision")
    primary = folder / "generation.json"
    if primary.exists() and json.loads(primary.read_text()).get("probe") == responses.PROBE:
        raise ValueError("shared answers already captured in generation.json")
    if (folder / responses.FILE).exists():
        raise ValueError("answers.json already exists, use a fresh checkout for a new capture")
    if result["model"] not in {i["id"] for i in client.json("/v1/models")["data"]}:
        raise ValueError(f"serve the original alias {result['model']}")
    print(f"{entry['id']} · {revision} · 32 requests, two passes per load", flush=True)
    receipt = protocol6.answer_candidate(client, raw, revision, family)
    return protocol6.save_answers(folder, receipt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", help="leaderboard run ID or directory")
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--build-revision", help="only needed for older entries missing a pin")
    args = parser.parse_args()
    folder = Path(args.run)
    if not folder.is_dir():
        folder = responses.BASE / "runs" / args.run
    try:
        if not verify(folder, Client(args.base_url), args.build_revision):
            parser.exit(1, "Capture incomplete. Check the server's final answer channel and concurrency.\n")
    except (ValueError, OSError, KeyError, http.client.HTTPException) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
