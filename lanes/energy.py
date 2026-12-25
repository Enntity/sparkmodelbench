# SPDX-License-Identifier: AGPL-3.0-only
"""Energy and heat per lane, read on every Spark while the lane runs.

SparkIndex scores the energy per output token of ``decode`` and ``concurrency``, less the share of time slowed by heat.

Only system-wide power scores. It comes from the Spark's own sensor, which ``power_sensor.py`` turns
on with stock DGX OS, or from a power driver that already shows that sensor as the ``sys_total`` hwmon
channel (spark_hwmon or dgx-spark-power-control). A wall meter (``--power-meter``) also works. It counts
the power supply's loss, so it can never flatter a run. With none of these, the reading is nvidia-smi's
GPU power, which leaves out the CPU, memory, network and power supply.

GPU temperature and the time the GPU spent slowed by heat always come from nvidia-smi. They tell a
slow engine from a hot Spark. A driver that lacks those counters only loses those two figures.
"""
import json
import math
from pathlib import Path
import shlex
import subprocess
import threading
import time

MIN_SAMPLES = 5
MAX_GAP_S = 10
SCRIPT = (
    # One line per reading: "system <microwatts>", "<watts>", or "<Celsius>, <slowdown us>, <slowdown us>".
    'nvidia-smi --query-gpu=temperature.gpu,clocks_event_reasons_counters.sw_thermal_slowdown,'
    'clocks_event_reasons_counters.hw_thermal_slowdown --format=csv,noheader,nounits -lms 2000 2>/dev/null & h=$!; w=; '
    "trap 'kill $h $w 2>/dev/null' EXIT; trap exit HUP INT TERM; "
    'p=; for l in /sys/class/hwmon/hwmon*/power*_label; do '
    '[ "$(cat "$l" 2>/dev/null)" = sys_total ] && p="${l%_label}_input"; done; '
    'if [ -n "$p" ]; then while :; do echo "system $(cat "$p")" || exit; sleep 1; done; else '
    f's={shlex.quote((Path(__file__).parent / "power_sensor.py").read_text())}; '
    # Once the sensor has answered, a reader that stops must not turn into a GPU-only one.
    'if [ "$(python3 -c "$s" check 2>/dev/null)" ]; then python3 -c "$s" read & w=$!; wait $w; '
    'else nvidia-smi --query-gpu=power.draw --format=csv,noheader,nounits -lms 1000 & w=$!; wait $w; fi; fi'
)


def reading(line):
    """(scope, watts) or ("heat", Celsius, slowdown seconds so far) of one line, or None."""
    text = line.strip()
    if text.count(",") == 2:
        try:
            celsius, *slowed = (float(value) for value in text.split(","))
        except ValueError:
            return None
        return ("heat", celsius, sum(slowed) / 1e6) if all(map(math.isfinite, (celsius, *slowed))) else None
    scope = "system" if text.startswith("system ") else "gpu"
    try:
        watts = float(text.removeprefix("system ")) / (1e6 if scope == "system" else 1)
    except ValueError:
        return None
    return (scope, watts) if math.isfinite(watts) and watts >= 0 else None


def output_tokens(lane, row, out):
    """Every output token the lane generated, or None when any of them went uncounted.

    Lanes that mostly read prompts have no figure: dividing their energy by a few output tokens
    would say nothing about the cost of writing.
    """
    if lane in ("decode", "concurrency", "rewrite"):
        counts = [n for part in row.values() if isinstance(part, dict) for n in part["output_tokens"]]
    elif lane == "c4":
        counts = [s["usage"].get("completion_tokens") for part in row.values() for s in part["streams"]]
    elif lane == "quality":
        counts = [task["tokens"] for task in row.values()]
    elif lane in ("sessions", "pacing"):
        raw = json.loads((out / f"{lane}.json").read_text())
        requests = raw["requests"] if lane == "pacing" else [
            s for rounds in raw["levels"].values() for r in rounds for s in r["sessions"]]
        # A request that broke off generated tokens that nobody counted.
        counts = [r["completion_tokens"] if r["complete"] else None for r in requests]
    else:
        return None
    return sum(counts) if counts and all(type(n) is int for n in counts) else None


class PowerWatch:
    """Reads each node's power every second. ``local`` is this machine; anything else is an ssh name.

    ``meters`` are shell commands run here. Each prints the watts of one wall meter and exits, and
    together they must cover every node."""

    def __init__(self, nodes, meters=()):
        if len(set(nodes)) != len(nodes) or any(not n or n.startswith("-") for n in nodes):
            raise ValueError("name each Spark once")
        self.epoch = time.monotonic()
        self.lock = threading.Lock()
        self.samples = [[] for _ in nodes]
        self.heat = [[] for _ in nodes]
        self.scopes = [None] * len(nodes)
        self.lanes = {}
        self.processes = []
        self.closed = threading.Event()
        self.meters = [[] for _ in meters]
        for index, command in enumerate(meters):
            threading.Thread(target=self._read_meter, args=(index, command), daemon=True).start()
        for index, node in enumerate(nodes):
            command = ["sh", "-c", SCRIPT] if node == "local" else [
                "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=5", node, SCRIPT]
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL, text=True)
            self.processes.append(process)
            threading.Thread(target=self._read, args=(index, process), daemon=True).start()

    def _read(self, index, process):
        for line in process.stdout:
            value = reading(line)
            if value:
                at = round(time.monotonic() - self.epoch, 2)
                with self.lock:
                    if value[0] == "heat":
                        self.heat[index].append((at, value[1], round(value[2], 3)))
                    else:
                        self.scopes[index] = value[0]
                        self.samples[index].append((at, round(value[1], 2)))

    def _read_meter(self, index, command):
        while not self.closed.is_set():
            try:
                done = subprocess.run(command, shell=True, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=MAX_GAP_S)
                value = reading(done.stdout) if done.returncode == 0 else None
            except subprocess.TimeoutExpired:
                value = None
            if value and value[0] == "gpu":  # a bare number of watts
                with self.lock:
                    self.meters[index].append((round(time.monotonic() - self.epoch, 2), round(value[1], 2)))
            self.closed.wait(1)

    @property
    def scope(self):
        return "wall" if self.meters else self.scopes[0]

    def wait_ready(self, timeout=20):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and (None in self.scopes or [] in self.meters):
            time.sleep(0.1)
        if None in self.scopes:
            raise RuntimeError(f"no power reading from Spark {self.scopes.index(None) + 1} of {len(self.scopes)}")
        if [] in self.meters:
            raise RuntimeError(f"no reading from power meter {self.meters.index([]) + 1} of {len(self.meters)}: "
                               "its command must print a number of watts and exit")
        if not self.meters and len(set(self.scopes)) > 1:
            raise RuntimeError("some Sparks report whole-system power and others only GPU power; "
                               "turn on the power sensor on all of them or none")

    def record(self, lane, started, ended, row, out):
        """Keep the lane's window and return its energy, or say why there is none."""
        start, end = started - self.epoch, ended - self.epoch
        self.lanes[lane] = [round(start, 2), round(end, 2)]
        with self.lock:
            nodes, inside = ([[(at, watts) for at, watts in source if start <= at <= end] for source in sources]
                             for sources in (self.samples, self.meters or self.samples))
            heat = [[row for row in node if start <= row[0] <= end] for node in self.heat]
        entry = {"lane": lane, "seconds": round(end - start, 1), "samples": min(map(len, inside))}
        if min(map(len, heat)) >= 2:
            # The hottest Spark, and the one that heat slowed for longest: all of them wait for it.
            entry |= {"max_gpu_c": max(celsius for node in heat for _, celsius, _ in node),
                      "thermal_slowdown_s": round(max(node[-1][2] - node[0][2] for node in heat), 1)}
        if entry["samples"] < MIN_SAMPLES:
            return entry | {"skip": f"fewer than {MIN_SAMPLES} power readings from a {'meter' if self.meters else 'Spark'}"}
        for node in inside:
            times = [start, *(at for at, _ in node), end]
            if max(b - a for a, b in zip(times, times[1:])) > MAX_GAP_S:
                return entry | {"skip": f"a {'meter' if self.meters else 'Spark'}'s power readings stopped for over {MAX_GAP_S} seconds"}
        watts, own = (sum(sum(w for _, w in source) / len(source) for source in sources if source) for sources in (inside, nodes))
        if watts < own:
            # The Sparks' own readings are part of what comes through the wall.
            return entry | {"skip": "the meters read less than the Sparks' own sensors; check their units and that they cover every Spark"}
        entry |= {"watts": round(watts, 1), "joules": round(watts * (end - start), 1)}
        tokens = output_tokens(lane, row, out)
        if tokens:
            entry |= {"output_tokens": tokens, "joules_per_1k_output_tokens": round(1000 * entry["joules"] / tokens, 1)}
        return entry

    def receipt(self):
        """The raw readings per Spark in the order given: [seconds, watts], and for heat
        [seconds, Celsius, slowdown seconds so far]. Host names stay out."""
        with self.lock:
            return {"scope": self.scope, "nodes": len(self.samples), "lanes": self.lanes,
                    **({"meters": [list(meter) for meter in self.meters]} if self.meters else {}),
                    "samples": [list(node) for node in self.samples], "heat": [list(node) for node in self.heat]}

    def close(self):
        self.closed.set()
        for process in self.processes:
            process.terminate()
        for process in self.processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
