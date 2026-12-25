# SPDX-License-Identifier: AGPL-3.0-only
"""Deterministic offline Computer Use benchmark: high-res UI grounding, multi-step GUI loop, and concurrent visual sessions."""
import base64
import concurrent.futures
import json
import random
import re
from statistics import median
import struct
import threading
import time
import urllib.error
import urllib.request
import zlib

from lanes.controls import chat_params

# Minimal crisp 5x7 uppercase/digit bitmap font for rendering readable labels on synthetic desktop screenshots.
FONT_5X7 = {
    " ": (0, 0, 0, 0, 0, 0, 0),
    "A": (0b01110, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "B": (0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110),
    "C": (0b01110, 0b10001, 0b10000, 0b10000, 0b10000, 0b10001, 0b01110),
    "D": (0b11100, 0b10010, 0b10001, 0b10001, 0b10001, 0b10010, 0b11100),
    "E": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b11111),
    "F": (0b11111, 0b10000, 0b10000, 0b11110, 0b10000, 0b10000, 0b10000),
    "G": (0b01110, 0b10001, 0b10000, 0b10111, 0b10001, 0b10001, 0b01110),
    "H": (0b10001, 0b10001, 0b10001, 0b11111, 0b10001, 0b10001, 0b10001),
    "I": (0b01110, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "J": (0b00111, 0b00010, 0b00010, 0b00010, 0b10010, 0b10010, 0b01100),
    "K": (0b10001, 0b10010, 0b10100, 0b11000, 0b10100, 0b10010, 0b10001),
    "L": (0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b10000, 0b11111),
    "M": (0b10001, 0b11011, 0b10101, 0b10101, 0b10001, 0b10001, 0b10001),
    "N": (0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001),
    "O": (0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "P": (0b11110, 0b10001, 0b10001, 0b11110, 0b10000, 0b10000, 0b10000),
    "Q": (0b01110, 0b10001, 0b10001, 0b10001, 0b10101, 0b10010, 0b01101),
    "R": (0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001),
    "S": (0b01111, 0b10000, 0b10000, 0b01110, 0b00001, 0b00001, 0b11110),
    "T": (0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100),
    "U": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110),
    "V": (0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01010, 0b00100),
    "W": (0b10001, 0b10001, 0b10001, 0b10101, 0b10101, 0b11011, 0b10001),
    "X": (0b10001, 0b10001, 0b01010, 0b00100, 0b01010, 0b10001, 0b10001),
    "Y": (0b10001, 0b10001, 0b01010, 0b00100, 0b00100, 0b00100, 0b00100),
    "Z": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b10000, 0b11111),
    "0": (0b01110, 0b10001, 0b10011, 0b10101, 0b11001, 0b10001, 0b01110),
    "1": (0b00100, 0b01100, 0b00100, 0b00100, 0b00100, 0b00100, 0b01110),
    "2": (0b01110, 0b10001, 0b00001, 0b00110, 0b01000, 0b10000, 0b11111),
    "3": (0b11110, 0b00001, 0b00001, 0b01110, 0b00001, 0b00001, 0b11110),
    "4": (0b00010, 0b00110, 0b01010, 0b10010, 0b11111, 0b00010, 0b00010),
    "5": (0b11111, 0b10000, 0b11110, 0b00001, 0b00001, 0b10001, 0b01110),
    "6": (0b01110, 0b10000, 0b11110, 0b10001, 0b10001, 0b10001, 0b01110),
    "7": (0b11111, 0b00001, 0b00010, 0b00100, 0b01000, 0b01000, 0b01000),
    "8": (0b01110, 0b10001, 0b10001, 0b01110, 0b10001, 0b10001, 0b01110),
    "9": (0b01110, 0b10001, 0b10001, 0b01111, 0b00001, 0b00001, 0b01110),
    "-": (0b00000, 0b00000, 0b00000, 0b11111, 0b00000, 0b00000, 0b00000),
    ":": (0b00000, 0b00100, 0b00100, 0b00000, 0b00100, 0b00100, 0b00000),
    ".": (0b00000, 0b00000, 0b00000, 0b00000, 0b00000, 0b00100, 0b00100),
}

UI_BUTTON_LABELS = (
    "DEPLOY", "EXPORT", "SETTINGS", "REBUILD", "ARCHIVE", "APPROVE",
    "CANCEL", "REFRESH", "METRICS", "LOGS", "BILLING", "SECURITY",
)

COMPUTER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "click",
            "description": "Click at pixel coordinates (x, y) on the 1920x1080 screen.",
            "parameters": {
                "type": "object",
                "properties": {
                    "x": {"type": "integer", "description": "Horizontal pixel coordinate (0..1919)."},
                    "y": {"type": "integer", "description": "Vertical pixel coordinate (0..1079)."},
                },
                "required": ["x", "y"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "type_text",
            "description": "Type text into the currently focused input field.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string", "description": "Exact text to enter."},
                },
                "required": ["text"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "finish",
            "description": "Finish the task and report the confirmation code shown on screen.",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string", "description": "Confirmation code displayed after completing the workflow."},
                },
                "required": ["code"],
            },
        },
    },
]


def _encode_png(width, height, rgb_buf):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    stride = width * 3
    rows = bytearray((stride + 1) * height)
    for y in range(height):
        dst = y * (stride + 1)
        rows[dst] = 0
        src = y * stride
        rows[dst + 1:dst + 1 + stride] = rgb_buf[src:src + stride]
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(rows), 1)) + chunk(b"IEND", b"")
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


def _fill_rect(buf, width, height, x0, y0, x1, y1, color):
    x0 = max(0, min(width, x0))
    x1 = max(0, min(width, x1))
    y0 = max(0, min(height, y0))
    y1 = max(0, min(height, y1))
    if x1 <= x0 or y1 <= y0:
        return
    row_bytes = bytes(color) * (x1 - x0)
    stride = width * 3
    for y in range(y0, y1):
        off = y * stride + x0 * 3
        buf[off:off + len(row_bytes)] = row_bytes


def _draw_text(buf, width, height, x, y, text, color, scale=3):
    cx = x
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for ry, bits in enumerate(glyph):
            for rx in range(5):
                if bits & (1 << (4 - rx)):
                    _fill_rect(
                        buf, width, height,
                        cx + rx * scale, y + ry * scale,
                        cx + (rx + 1) * scale, y + (ry + 1) * scale,
                        color,
                    )
        cx += 6 * scale


def render_desktop_scene(width, height, widgets, banner="CONSOLE", status_text=""):
    """Render a deterministic desktop UI screenshot with crisp buttons, inputs, and status banner."""
    buf = bytearray(bytes((24, 28, 38)) * (width * height))
    # Top window chrome bar
    _fill_rect(buf, width, height, 0, 0, width, 72, (36, 44, 62))
    _draw_text(buf, width, height, 32, 22, banner, (235, 240, 250), scale=4)
    if status_text:
        _draw_text(buf, width, height, width - 520, 24, status_text, (130, 235, 175), scale=3)
    # Main app card
    _fill_rect(buf, width, height, 80, 110, width - 80, height - 80, (242, 245, 250))
    for w in widgets:
        x0, y0, x1, y1 = w["bbox"]
        fill = w.get("fill", (45, 98, 212))
        border = w.get("border", (20, 32, 56))
        fg = w.get("fg", (255, 255, 255))
        _fill_rect(buf, width, height, x0 - 3, y0 - 3, x1 + 3, y1 + 3, border)
        _fill_rect(buf, width, height, x0, y0, x1, y1, fill)
        _draw_text(buf, width, height, x0 + 22, y0 + max(14, (y1 - y0 - 21) // 2), w["label"], fg, scale=3)
    return _encode_png(width, height, buf)


def _make_grounding_case(rng, width, height, idx):
    labels = list(UI_BUTTON_LABELS)
    rng.shuffle(labels)
    chosen = labels[:6]
    cols, rows = 3, 2
    cell_w = (width - 280) // cols
    cell_h = (height - 280) // rows
    widgets = []
    palette = [
        (37, 99, 235), (16, 138, 86), (185, 62, 42),
        (118, 58, 198), (18, 128, 148), (178, 102, 18),
    ]
    for i, label in enumerate(chosen):
        c, r = i % cols, i // cols
        jx = rng.randint(15, max(20, cell_w - 300))
        jy = rng.randint(25, max(30, cell_h - 130))
        x0 = 140 + c * cell_w + jx
        y0 = 180 + r * cell_h + jy
        bw = max(210, len(label) * 18 + 54)
        bh = 76
        widgets.append({"label": label, "bbox": [x0, y0, x0 + bw, y0 + bh], "fill": palette[i % len(palette)]})
    target = rng.choice(widgets)
    img = render_desktop_scene(width, height, widgets, banner=f"WORKSPACE {idx + 1}")
    return {"id": f"ground-{idx + 1}", "target_label": target["label"], "bbox": target["bbox"],
            "widgets": widgets, "image_url": img}


def _parse_coords(text, width, height):
    """Extract (x, y) pixel coordinates from JSON, click(x, y), or grounding tokens."""
    if not text:
        return None
    cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    # Try JSON object first
    for m in re.finditer(r"\{[^{}]*\}", cleaned):
        try:
            obj = json.loads(m.group(0))
            if "x" in obj and "y" in obj:
                x, y = float(obj["x"]), float(obj["y"])
                if 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0:
                    return int(round(x * width)), int(round(y * height))
                return int(round(x)), int(round(y))
        except (ValueError, TypeError):
            pass
    # Try coordinate pair like (x, y), [x, y], or x=..., y=...
    m = re.search(r"(?:click\s*)?[\(\[]\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*[\)\]]", cleaned, flags=re.I)
    if m:
        x, y = float(m.group(1)), float(m.group(2))
        if 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0:
            return int(round(x * width)), int(round(y * height))
        return int(round(x)), int(round(y))
    return None


def _in_bbox(pt, bbox):
    if pt is None:
        return False
    x, y = pt
    x0, y0, x1, y1 = bbox
    return x0 <= x <= x1 and y0 <= y <= y1


def _chat(base, model, key, payload, timeout=600):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(payload).encode("utf-8"), headers=headers)
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    elapsed = time.monotonic() - t0
    if isinstance(data, dict) and data.get("error"):
        raise RuntimeError(str(data["error"])[:200])
    return data, elapsed


def _run_grounding(base, model, key, width, height, high_res, count, max_tokens, effort, seed, timeout, portable=False):
    rng = random.Random(seed)
    hi_w, hi_h = int(high_res[0]), int(high_res[1])
    cases = []
    passed = 0
    total_wall = 0.0
    for idx in range(count):
        w, h = (hi_w, hi_h) if (idx % 2 == 1) else (width, height)
        case = _make_grounding_case(rng, w, h, idx)
        prompt = (
            f"You are viewing a {w}x{h} desktop screenshot. "
            f"Locate the button labeled \"{case['target_label']}\" and return its center pixel coordinates "
            "as JSON {\"x\": <int>, \"y\": <int>} with no other text."
        )
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": case["image_url"]}},
            ]}],
            "max_tokens": max_tokens,
            **chat_params(thinking=True, effort=effort, temperature=0, top_p=1, seed=seed + idx, portable=portable),
        }
        t0 = time.monotonic()
        try:
            data, wall = _chat(base, model, key, payload, timeout=timeout)
            msg = data["choices"][0].get("message") or {}
            pt = _parse_coords(msg.get("content") or "", w, h)
            ok = _in_bbox(pt, case["bbox"])
            err = None
        except (OSError, ValueError, KeyError, IndexError, RuntimeError, urllib.error.URLError) as exc:
            wall = time.monotonic() - t0
            pt, ok, err = None, False, str(exc)[:200]
        if ok:
            passed += 1
        total_wall += wall
        cases.append({
            "id": case["id"],
            "resolution": [w, h],
            "target": case["target_label"],
            "bbox": case["bbox"],
            "predicted": list(pt) if pt else None,
            "passed": ok,
            "wall_s": round(wall, 3),
            "error": err,
        })
    return {"passed": passed, "total": count, "pass_rate": round(passed / count, 4) if count else 0.0,
            "wall_s": round(total_wall, 2), "cases": cases}


def _run_agent_workflow(base, model, key, width, height, count, max_tokens, max_turns, agent_steps, effort, seed, timeout, portable=False):
    """Multi-turn screenshot -> tool-call -> updated-screenshot GUI wizard (up to 8 screenshots in one trajectory)."""
    rng = random.Random(seed + 900)
    cases = []
    passed = 0
    total_wall = 0.0
    stages = max(4, min(int(agent_steps or 8), 8))
    for idx in range(count):
        token = f"TK{rng.randint(1000, 9999)}"
        confirm_code = f"OK-{rng.randint(1000, 9999)}"
        # Deterministic stage widgets across up to 8 screens
        ix0, iy0 = rng.randint(140, 320), rng.randint(200, 340)
        input_box = [ix0, iy0, ix0 + 420, iy0 + 76]
        sx0, sy0 = rng.randint(760, 1140), rng.randint(460, 660)
        submit_box = [sx0, sy0, sx0 + 260, sy0 + 76]
        extra_labels = ["VERIFY", "AUDIT", "STAGE", "APPROVE"]
        extra_boxes = []
        for s_i in range(max(0, stages - 4)):
            ex0 = 160 + (s_i % 2) * 520 + rng.randint(0, 60)
            ey0 = 240 + (s_i // 2) * 180 + rng.randint(0, 40)
            extra_boxes.append((extra_labels[s_i % len(extra_labels)], [ex0, ey0, ex0 + 260, ey0 + 76]))
        distractor_box = [160, 740, 420, 816]

        focused = False
        typed = ""
        extra_idx = 0
        submitted = False
        screenshots_sent = 0

        def render_state():
            nonlocal screenshots_sent
            screenshots_sent += 1
            if extra_idx < len(extra_boxes) and typed == token:
                lbl, box = extra_boxes[extra_idx]
                widgets = [
                    {"label": f"STEP {extra_idx + 1}: {lbl}", "bbox": box, "fill": (118, 58, 198), "fg": (255, 255, 255)},
                    {"label": "CANCEL", "bbox": distractor_box, "fill": (185, 62, 42), "fg": (255, 255, 255)},
                ]
                status = f"STAGE {extra_idx + 1} OF {len(extra_boxes)}"
            else:
                widgets = [
                    {"label": f"CODE: {typed}" if typed else "CODE INPUT",
                     "bbox": input_box,
                     "fill": (255, 255, 255),
                     "border": (37, 99, 235) if focused else (120, 130, 148),
                     "fg": (20, 24, 34)},
                    {"label": "SUBMIT", "bbox": submit_box, "fill": (16, 138, 86), "fg": (255, 255, 255)},
                    {"label": "CANCEL", "bbox": distractor_box, "fill": (185, 62, 42), "fg": (255, 255, 255)},
                ]
                status = f"DONE {confirm_code}" if submitted else "READY"
            return render_desktop_scene(width, height, widgets, banner=f"TASK {idx + 1}", status_text=status)

        extra_desc = (
            f"3) Click each purple STEP button shown in sequence ({len(extra_boxes)} confirmation screens).\n"
            if extra_boxes else ""
        )
        messages = [{
            "role": "user",
            "content": [
                {"type": "text", "text": (
                    f"Complete this multi-step GUI workflow on the {width}x{height} screen using the tools:\n"
                    f"1) Click the CODE INPUT box.\n"
                    f"2) Type the exact token {token}.\n"
                    f"{extra_desc}"
                    f"{'4' if extra_boxes else '3'}) Click SUBMIT when it appears.\n"
                    f"{'5' if extra_boxes else '4'}) Read the confirmation code shown in the top-right status bar after submitting and call finish(code)."
                )},
                {"type": "image_url", "image_url": {"url": render_state()}},
            ],
        }]
        ok = False
        err = None
        turns = 0
        actions = []
        turn_cached_tokens = []
        t_start = time.monotonic()
        try:
            for turn in range(max_turns):
                turns = turn + 1
                payload = {
                    "model": model,
                    "messages": messages,
                    "tools": COMPUTER_TOOLS,
                    "max_tokens": max_tokens,
                    **chat_params(thinking=True, effort=effort, temperature=0, top_p=1,
                                  seed=seed + idx * 20 + turn, portable=portable),
                }
                data, _ = _chat(base, model, key, payload, timeout=timeout)
                usage = data.get("usage") or {}
                pt_details = usage.get("prompt_tokens_details") or {}
                ct = pt_details.get("cached_tokens", usage.get("cached_tokens"))
                if isinstance(ct, int):
                    turn_cached_tokens.append(ct)
                msg = data["choices"][0].get("message") or {}
                messages.append(msg)
                calls = msg.get("tool_calls") or []
                if not calls:
                    break
                finished_task = False
                for call in calls:
                    fn = call.get("function") or {}
                    name = fn.get("name")
                    raw_args = fn.get("arguments") or "{}"
                    args = json.loads(raw_args) if isinstance(raw_args, str) else dict(raw_args)
                    actions.append({"tool": name, "args": args})
                    if name == "click":
                        pt = (int(round(float(args["x"]))), int(round(float(args["y"]))))
                        if extra_idx < len(extra_boxes) and typed == token:
                            lbl, box = extra_boxes[extra_idx]
                            if _in_bbox(pt, box):
                                extra_idx += 1
                                tool_out = f"Clicked {lbl} ({extra_idx}/{len(extra_boxes)})."
                            else:
                                tool_out = f"Clicked ({pt[0]}, {pt[1]})."
                        elif _in_bbox(pt, input_box):
                            focused = True
                            tool_out = "Clicked CODE INPUT (focused)."
                        elif _in_bbox(pt, submit_box):
                            if typed == token and extra_idx >= len(extra_boxes):
                                submitted = True
                                tool_out = "Clicked SUBMIT. Status updated."
                            else:
                                tool_out = "Clicked SUBMIT, prerequisites incomplete."
                        else:
                            tool_out = f"Clicked ({pt[0]}, {pt[1]})."
                    elif name == "type_text":
                        if focused:
                            typed = str(args.get("text", "")).strip()
                            tool_out = f"Typed '{typed}'."
                        else:
                            tool_out = "No input focused."
                    elif name == "finish":
                        got_code = str(args.get("code", "")).strip().upper()
                        ok = submitted and got_code == confirm_code
                        tool_out = "Recorded."
                        finished_task = True
                    else:
                        tool_out = f"Unknown tool {name}."
                    messages.append({"role": "tool", "tool_call_id": call["id"], "content": tool_out})
                if finished_task:
                    break
                messages.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Updated screen after your action:"},
                        {"type": "image_url", "image_url": {"url": render_state()}},
                    ],
                })
        except (OSError, ValueError, KeyError, IndexError, TypeError, RuntimeError, urllib.error.URLError) as exc:
            err = str(exc)[:200]
        wall = time.monotonic() - t_start
        if ok:
            passed += 1
        total_wall += wall
        cases.append({
            "id": f"agent-{idx + 1}",
            "token": token,
            "confirm_code": confirm_code,
            "turns": turns,
            "screenshots": screenshots_sent,
            "cached_tokens_per_turn": turn_cached_tokens,
            "actions": actions,
            "passed": ok,
            "wall_s": round(wall, 3),
            "error": err,
        })
    passed_walls = [c["wall_s"] for c in cases if c["passed"] and c["wall_s"] > 0]
    total_cached = sum(sum(c["cached_tokens_per_turn"]) for c in cases)
    return {
        "passed": passed,
        "total": count,
        "pass_rate": round(passed / count, 4) if count else 0.0,
        "median_wall_s": round(median(passed_walls), 3) if passed_walls else None,
        "cached_tokens_total": total_cached,
        "wall_s": round(total_wall, 2),
        "cases": cases,
    }


def _run_concurrent_vision(base, model, key, width, height, concurrency, max_tokens, effort, seed, timeout, portable=False):
    """Fire concurrent high-res UI grounding requests to test vision concurrency throughput."""
    rng = random.Random(seed + 1800)
    fixtures = [_make_grounding_case(rng, width, height, i) for i in range(concurrency)]
    barrier = threading.Barrier(concurrency) if concurrency > 1 else None

    def worker(i):
        case = fixtures[i]
        prompt = (
            f"Locate the button labeled \"{case['target_label']}\" on this {width}x{height} screen. "
            "Return JSON {\"x\": <int>, \"y\": <int>}."
        )
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": case["image_url"]}},
            ]}],
            "max_tokens": max_tokens,
            **chat_params(thinking=True, effort=effort, temperature=0, top_p=1, seed=seed + 500 + i, portable=portable),
        }
        if barrier:
            barrier.wait()
        t0 = time.monotonic()
        try:
            data, wall = _chat(base, model, key, payload, timeout=timeout)
            msg = data["choices"][0].get("message") or {}
            pt = _parse_coords(msg.get("content") or "", width, height)
            ok = _in_bbox(pt, case["bbox"])
            err = None
        except (OSError, ValueError, KeyError, IndexError, RuntimeError, urllib.error.URLError) as exc:
            wall = time.monotonic() - t0
            ok, err = False, str(exc)[:200]
        return {"stream": i, "passed": ok, "wall_s": round(wall, 3), "error": err}

    t0 = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool:
        rows = list(pool.map(worker, range(concurrency)))
    wall = time.monotonic() - t0
    passed = sum(1 for r in rows if r["passed"])
    return {
        "concurrency": concurrency,
        "passed": passed,
        "total": concurrency,
        "pass_rate": round(passed / concurrency, 4) if concurrency else 0.0,
        "wall_s": round(wall, 2),
        "images_per_s": round(concurrency / max(wall, 1e-6), 3),
        "streams": rows,
    }


def run_computer_use(base, model, key, effort, settings, portable=False):
    """Run all three Computer Use sub-benchmarks (high-res grounding, 8-screen GUI agent, concurrent vision)."""
    width, height = int(settings["resolution"][0]), int(settings["resolution"][1])
    high_res = settings.get("high_res") or [width, height]
    seed = int(settings.get("seed", 20261224))
    max_tokens = int(settings.get("max_tokens", 2048))
    max_turns = int(settings.get("max_turns", 12))
    agent_steps = int(settings.get("agent_steps", 8))
    timeout = int(settings.get("timeout_s", 600))

    grounding = _run_grounding(
        base, model, key, width, height, high_res, int(settings.get("grounding_tasks", 6)),
        max_tokens, effort, seed, timeout, portable=portable,
    )
    agent = _run_agent_workflow(
        base, model, key, width, height, int(settings.get("agent_tasks", 4)),
        max_tokens, max_turns, agent_steps, effort, seed, timeout, portable=portable,
    )
    concurrent_vis = _run_concurrent_vision(
        base, model, key, width, height, int(settings.get("concurrent_images", 8)),
        max_tokens, effort, seed, timeout, portable=portable,
    )

    total_passed = grounding["passed"] + agent["passed"] + concurrent_vis["passed"]
    total_cases = grounding["total"] + agent["total"] + concurrent_vis["total"]
    summary = {
        "resolution": [width, height],
        "high_res": [int(high_res[0]), int(high_res[1])],
        "agent_steps": agent_steps,
        "grounding_passed": grounding["passed"],
        "grounding_total": grounding["total"],
        "agent_passed": agent["passed"],
        "agent_total": agent["total"],
        "agent_median_wall_s": agent["median_wall_s"],
        "agent_cached_tokens": agent["cached_tokens_total"],
        "concurrent_passed": concurrent_vis["passed"],
        "concurrent_total": concurrent_vis["total"],
        "concurrent_wall_s": concurrent_vis["wall_s"],
        "concurrent_images_s": concurrent_vis["images_per_s"],
        "passed": total_passed,
        "total": total_cases,
        "pass_rate": round(total_passed / total_cases, 4) if total_cases else 0.0,
        "wall_s": round(grounding["wall_s"] + agent["wall_s"] + concurrent_vis["wall_s"], 2),
    }
    raw = {"summary": summary, "grounding": grounding, "agent": agent, "concurrent": concurrent_vis}
    return summary, raw
