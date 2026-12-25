# SPDX-License-Identifier: AGPL-3.0-only
"""Decode speed on new text (cold) and on text the request already holds (warm).

Some speculative drafters copy: when a reply repeats a passage of its own prompt or
of itself, they propose what followed it there. Coding agents repeat a lot, because
they send files back with small edits. Both halves of a pair hold the same file in
context, so they differ only in how much of the reply repeats it. The repeated text is
inside each request: sending one prompt twice warms a prompt cache, not a drafter.
"""
import random
import re
from statistics import median
from string import Template
import time

from lanes.concurrency.sessions import _stream_chat
from lanes.controls import chat_params

SOURCE = Template('''"""Track $things from intake to $done."""
import csv
import datetime as dt
from collections import defaultdict
from dataclasses import dataclass, field

$LIMIT = $limit
RETRY_SECONDS = $retry
STATES = ("$s0", "$s1", "$s2", "$done")


class ${Thing}Error(ValueError):
    """A $thing that breaks one of the rules below."""


@dataclass
class $Thing:
    ref: str
    owner: str
    weight_g: int
    state: str = STATES[0]
    notes: list[str] = field(default_factory=list)
    due: dt.date | None = None

    def advance(self):
        position = STATES.index(self.state)
        if position == len(STATES) - 1:
            raise ${Thing}Error(f"{self.ref} is already {self.state}")
        self.state = STATES[position + 1]
        return self.state


class $Store:
    def __init__(self, clock=dt.date.today):
        self._clock = clock
        self._by_ref = {}
        self._history = defaultdict(list)

    def add(self, $thing):
        if $thing.ref in self._by_ref:
            raise ${Thing}Error(f"duplicate reference {$thing.ref}")
        if not 0 < $thing.weight_g <= $LIMIT:
            raise ${Thing}Error(f"weight must be between 1 and {$LIMIT} grams")
        self._by_ref[$thing.ref] = $thing
        self._history[$thing.ref].append((self._clock(), $thing.state))

    def move(self, ref, note=""):
        found = self._by_ref.get(ref)
        if found is None:
            raise KeyError(ref)
        state = found.advance()
        if note:
            found.notes.append(note.strip())
        self._history[ref].append((self._clock(), state))
        return state

    def overdue(self):
        today = self._clock()
        late = [item for item in self._by_ref.values()
                if item.due and item.due < today and item.state != STATES[-1]]
        return sorted(late, key=lambda item: (item.due, item.ref))

    def weight_by_owner(self):
        totals = defaultdict(int)
        for item in self._by_ref.values():
            totals[item.owner] += item.weight_g
        return dict(sorted(totals.items(), key=lambda pair: -pair[1]))

    def split(self, refs):
        """Group references into loads that each stay within the limit."""
        loads, current, used = [], [], 0
        for ref in refs:
            grams = self._by_ref[ref].weight_g
            if current and used + grams > $LIMIT:
                loads.append(current)
                current, used = [], 0
            current.append(ref)
            used += grams
        if current:
            loads.append(current)
        return loads

    def days_in_state(self, ref):
        spent = defaultdict(int)
        steps = self._history[ref]
        for (start, state), (end, _) in zip(steps, steps[1:] + [(self._clock(), "")]):
            spent[state] += (end - start).days
        return dict(spent)


def load(path, store):
    skipped = []
    with open(path, newline="", encoding="utf-8") as handle:
        for number, row in enumerate(csv.DictReader(handle), start=2):
            try:
                due = dt.date.fromisoformat(row["due"]) if row.get("due") else None
                store.add($Thing(row["ref"], row["owner"], int(row["weight_g"]), due=due))
            except (KeyError, ValueError) as error:
                skipped.append(f"line {number}: {error}")
    return skipped


def retry(action, attempts=$attempts, sleep=None):
    for attempt in range(1, attempts + 1):
        try:
            return action()
        except ConnectionError:
            if attempt == attempts:
                raise
            if sleep:
                sleep(RETRY_SECONDS * attempt)


def report(store):
    lines = [f"{owner:<20}{grams / 1000:>9.2f} kg" for owner, grams in store.weight_by_owner().items()]
    late = store.overdue()
    lines.append(f"{len(late)} overdue" if late else "nothing overdue")
    return "\\n".join(lines)
''')
THINGS = (("parcel", "Depot", "delivered"), ("sample", "Freezer", "archived"), ("pallet", "Warehouse", "shipped"),
          ("casting", "Foundry", "inspected"), ("crate", "Quayside", "released"), ("reel", "Vault", "restored"))
STAGES = ("booked", "weighed", "sorted", "labelled", "sealed", "queued", "checked", "staged")
# Cold work: unrelated to the file above and different every round.
NEW_FILES = (
    "expression.py: a tokenizer, a recursive-descent parser and an evaluator for arithmetic with variables, unary minus and min/max calls",
    "calendar_slots.py: merge busy intervals from several people and find the free meeting slots inside working hours",
    "text_wrap.py: wrap paragraphs to a column width with hanging indents, long-word splitting and optional justification",
    "lru_cache.py: a thread-safe least-recently-used cache with per-entry expiry, an injectable clock and hit statistics",
)
RUN = 8  # words and marks in a row that count as repeated


def make_file(seed):
    """(source, edit instructions, the exact file they ask for)."""
    rng = random.Random(seed)
    thing, store, done = rng.choice(THINGS)
    old, new = rng.sample(("MAX_WEIGHT_G", "LOAD_LIMIT_G", "WEIGHT_CAP_G", "CEILING_G"), 2)
    retry = rng.randrange(20, 50)
    stages = rng.sample(STAGES, 3)
    source = SOURCE.substitute(
        thing=thing, things=thing + "s", Thing=thing.capitalize(), Store=store, done=done, LIMIT=old,
        limit=rng.randrange(12, 60) * 1000, retry=retry, attempts=rng.randrange(3, 7), s0=stages[0], s1=stages[1], s2=stages[2])
    anchor, added = "            found.notes.append(note.strip())", '            found.notes = found.notes[-20:]'
    edits = (f"1. Rename the constant {old} to {new} everywhere.\n"
             f"2. Change RETRY_SECONDS from {retry} to {retry + 15}.\n"
             f"3. Directly below the line `{anchor.strip()}`, add this line at the same indentation: `{added.strip()}`")
    wanted = (source.replace(old, new).replace(f"RETRY_SECONDS = {retry}\n", f"RETRY_SECONDS = {retry + 15}\n")
              .replace(anchor + "\n", anchor + "\n" + added + "\n"))
    return source, edits, wanted


def code_in(reply):
    """The reply's code block, or all of it, without trailing spaces."""
    block = re.search(r"```[^\n]*\n(.*?)(?:```|\Z)", reply, re.DOTALL)
    return "\n".join(line.rstrip() for line in (block.group(1) if block else reply).strip().splitlines())


def repeated_share(prompt, reply):
    """Share of the reply's words and marks that end a run of RUN already seen in the prompt or earlier in the reply."""
    words = re.findall(r"\w+|[^\w\s]", prompt)
    start = len(words)
    words += re.findall(r"\w+|[^\w\s]", reply)
    seen, repeated = set(), 0
    for end in range(RUN, len(words) + 1):
        run = tuple(words[end - RUN:end])
        repeated += end > start and run in seen
        seen.add(run)
    return repeated / (len(words) - start) if len(words) > start else 0.0


def run_rewrite(base, model, key, effort, settings, portable=False):
    seed, rounds, rows, t0 = int(settings["seed"]), int(settings["rounds"]), [], time.monotonic()
    for index in range(rounds):
        source, edits, wanted = make_file(seed + index)
        shared = f"Here is a Python file.\n\n```python\n{source}```\n\n"
        asks = {
            "cold": (shared + f"Now write a different, unrelated file, {NEW_FILES[index % len(NEW_FILES)]}. Do not reuse code from the "
                     "file above. Reply with the complete new file in one code block and nothing else.", settings["new_output"]),
            "warm": (shared + f"Make exactly these edits and no others:\n{edits}\n\nReply with the complete edited file in one code "
                     "block and nothing else.", settings["edit_output"])}
        for kind, (prompt, cap) in asks.items():
            res = _stream_chat(base, model, key, {
                "model": model, "messages": [{"role": "user", "content": prompt}], "max_tokens": int(cap),
                "stream": True, "stream_options": {"include_usage": True},
                **chat_params(thinking=False, effort=effort, seed=seed + index, portable=portable)}, timeout=int(settings["timeout_s"]))
            window, tokens = sum(res.pop("gaps_s")), res["completion_tokens"]
            if tokens < 2 or window <= 0:
                raise RuntimeError(f"{kind} reply {index + 1} gave no streamed tokens to time")
            row = {"kind": kind, "round": index + 1, "tokens_s": round((tokens - 1) / window, 2),
                   "repeated_share": round(repeated_share(prompt, res["content"]), 4), **res}
            if kind == "warm":
                row["exact"] = code_in(res["content"]) == wanted.strip()
            rows.append(row)
    summary = {}
    for kind in ("cold", "warm"):
        mine = [row for row in rows if row["kind"] == kind]
        summary[kind] = {"tokens_s": round(median(row["tokens_s"] for row in mine), 2),
                         "repeated_share": round(median(row["repeated_share"] for row in mine), 4),
                         "output_tokens": [row["completion_tokens"] for row in mine]}
    summary |= {"speedup": round(summary["warm"]["tokens_s"] / summary["cold"]["tokens_s"], 2),
                "exact": sum(row.get("exact", False) for row in rows), "rounds": rounds, "wall_s": round(time.monotonic() - t0, 2)}
    return summary, {"rounds": rows}
