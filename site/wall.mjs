// SPDX-License-Identifier: AGPL-3.0-only
// A wall of lights, one per token. Each comes on the moment its engine writes that token.
import { written } from "./picks.mjs?v=12";

const GAP = 24, STRIP = 10, TRAIL = 14;
const shade = (n) => { const s = Math.sin(n * 91.7) * 43758.5; return s - Math.floor(s); };

// The biggest square cell that still fits every token.
function grid(tokens, w, h) {
  let cols = Math.ceil(Math.sqrt((tokens * w) / h));
  while (Math.ceil(tokens / cols) * (w / cols) > h) cols++;
  return { cols, step: w / cols };
}

export function drawWall(canvas, race, t) {
  const box = canvas.getContext("2d"), style = getComputedStyle(canvas);
  const k = Math.min(devicePixelRatio, 2), w = canvas.clientWidth, h = canvas.clientHeight;
  const [colors, hot] = [["--left", "--right"].map((v) => style.getPropertyValue(v)), style.getPropertyValue("--ink")];
  if (canvas.width !== Math.round(w * k) || canvas.height !== Math.round(h * k)) { canvas.width = Math.round(w * k); canvas.height = Math.round(h * k); }
  box.setTransform(k, 0, 0, k, 0, 0);
  box.clearRect(0, 0, w, h);
  const wide = (w - GAP * (race.runs.length - 1)) / race.runs.length;
  race.runs.forEach((run, side) => {
    const streams = run?.streams || [null], high = (h - STRIP * (streams.length - 1)) / streams.length;
    const { cols, step } = grid(race.tokens, wide, high), size = step * 0.76;
    streams.forEach((stream, row) => {
      const left = side * (wide + GAP), top = row * (high + STRIP);
      const lit = stream ? written(race, stream, t) : 0, busy = stream && t < run.total;
      // While an engine reads its prompt, a scan crosses the dark wall.
      const scan = stream && t >= stream.arrive && t < stream.first ? ((t - stream.arrive) / (stream.first - stream.arrive)) * (cols + 6) : null;
      for (let i = 0; i < race.tokens; i++) {
        const col = i % cols, age = lit - i, behind = scan === null ? -1 : scan - col;
        const x = left + col * step, y = top + Math.floor(i / cols) * step;
        box.fillStyle = colors[side];
        box.globalAlpha = age > 0 ? 0.36 + 0.64 * shade(i + 1) : behind > 0 ? 0.09 + 0.45 * Math.exp(-behind / 3) : 0.09;
        box.fillRect(x, y, size, size);
        if (busy && age > 0 && age < TRAIL && lit < race.tokens) {
          box.fillStyle = hot;
          box.globalAlpha = 1 - age / TRAIL;
          box.fillRect(x, y, size, size);
        }
      }
    });
  });
  box.globalAlpha = 1;
}
