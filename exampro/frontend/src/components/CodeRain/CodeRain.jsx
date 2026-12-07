"use client";

import { useEffect, useRef } from "react";
import styles from "./CodeRain.module.css";

// Falling 0/1 columns drawn on one <canvas> (no DOM per glyph).
// mode: "landing" (bright, intro page) | "auth" (dimmer, slower: login/register)
//     | "ambient" (3-5% opacity, very slow: pages inside the app) | "static" (one still frame:
//       test / exam / C++ pages). prefers-reduced-motion always gives the still frame.
// The loop runs only while the tab is visible and the canvas is on screen (Next.js keeps
// visited pages alive but hidden, so a hidden page must not keep drawing).
// Colors come from tokens: --rain-head (column head) and --rain-trail.

const MODES = {
  landing: { cell: 18, speed: [4, 11], trail: [10, 24], coralHead: true, fps: 60 },
  auth: { cell: 18, speed: [2, 5], trail: [8, 18], coralHead: true, fps: 40 },
  ambient: { cell: 20, speed: [0.5, 1.2], trail: [6, 14], coralHead: false, fps: 20 },
  static: { cell: 20, speed: [0, 0], trail: [6, 14], coralHead: false, fps: 0 },
};

const MOBILE_WIDTH = 640;
const MAX_DPR = 1.5;

function rand(min, max) {
  return min + Math.random() * (max - min);
}

// "0" or "1" for a cell, stable while the column keeps its seed (no per-frame flicker).
function glyphAt(col, row, seed) {
  return ((Math.imul(col + 1, 73856093) ^ Math.imul(row + 1, 19349663) ^ seed) >>> 7) & 1;
}

export default function CodeRain({ mode = "ambient", className = "" }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext("2d");
    if (!ctx) return undefined;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const base = MODES[mode] ?? MODES.ambient;

    let cfg = base;
    let animated = false;
    let width = 0;
    let height = 0;
    let dpr = 1;
    let cols = 0;
    let rows = 0;
    let cell = base.cell;
    let headY, speed, trail, seed; // per-column typed arrays
    let sprites = null; // { head: [c0, c1], trail: [c0, c1] }
    let rafId = 0;
    let last = 0;
    let onScreen = true;

    function readColors() {
      const css = getComputedStyle(canvas);
      return {
        head: css.getPropertyValue("--rain-head").trim() || "#ff5a4e",
        trail: css.getPropertyValue("--rain-trail").trim() || "#f4f1ea",
        font: css.getPropertyValue("--font-mono").trim() || "monospace",
      };
    }

    // Pre-render each glyph once per color; drawImage is much cheaper than fillText per frame.
    function buildSprites() {
      const { head, trail: trailColor, font } = readColors();
      const size = Math.ceil(cell * dpr);
      const make = (char, color) => {
        const c = document.createElement("canvas");
        c.width = size;
        c.height = size;
        const g = c.getContext("2d");
        g.font = `${Math.round(cell * 0.8 * dpr)}px ${font}`;
        g.textAlign = "center";
        g.textBaseline = "middle";
        g.fillStyle = color;
        g.fillText(char, size / 2, size / 2);
        return c;
      };
      sprites = {
        head: [make("0", head), make("1", head)],
        trail: [make("0", trailColor), make("1", trailColor)],
      };
    }

    function resetColumn(i, anywhere) {
      headY[i] = anywhere ? rand(-rows * 0.5, rows) : rand(-rows * 0.6, 0);
      speed[i] = rand(cfg.speed[0], cfg.speed[1]);
      trail[i] = Math.round(rand(cfg.trail[0], cfg.trail[1]));
      seed[i] = (Math.random() * 0x7fffffff) | 0;
    }

    function setup() {
      const mobile = window.innerWidth < MOBILE_WIDTH;
      // Phone: fewer, wider columns and a slower fall.
      cfg = mobile ? { ...base, speed: base.speed.map((s) => s * 0.7) } : base;
      cell = mobile ? Math.round(base.cell * 1.4) : base.cell;
      dpr = Math.min(window.devicePixelRatio || 1, MAX_DPR);
      width = canvas.clientWidth;
      height = canvas.clientHeight;
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      cols = Math.ceil(width / cell);
      rows = Math.ceil(height / cell);
      headY = new Float32Array(cols);
      speed = new Float32Array(cols);
      trail = new Uint8Array(cols);
      seed = new Int32Array(cols);
      for (let i = 0; i < cols; i += 1) resetColumn(i, true);
      buildSprites();
    }

    function draw() {
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      const step = cell * dpr;
      for (let i = 0; i < cols; i += 1) {
        const head = Math.floor(headY[i]);
        const len = trail[i];
        for (let k = 0; k < len; k += 1) {
          const row = head - k;
          if (row < 0) break;
          if (row >= rows) continue;
          const g = glyphAt(i, row, seed[i]);
          const isHead = k === 0 && cfg.coralHead;
          ctx.globalAlpha = isHead ? 1 : (1 - k / len) ** 1.6 * 0.85;
          ctx.drawImage(isHead ? sprites.head[g] : sprites.trail[g], i * step, row * step);
        }
      }
      ctx.globalAlpha = 1;
    }

    function update(dt) {
      for (let i = 0; i < cols; i += 1) {
        headY[i] += speed[i] * dt;
        if (headY[i] - trail[i] > rows) resetColumn(i, false);
      }
    }

    function frame(now) {
      rafId = requestAnimationFrame(frame);
      const elapsed = now - last;
      if (elapsed < 1000 / cfg.fps - 1) return; // fps cap per mode
      last = now;
      update(Math.min(elapsed, 100) / 1000); // no jump after a long pause
      draw();
    }

    function stop() {
      cancelAnimationFrame(rafId);
      rafId = 0;
    }

    function start() {
      if (!animated || rafId || document.hidden || !onScreen) return;
      last = performance.now();
      rafId = requestAnimationFrame(frame);
    }

    function applyMotion() {
      stop();
      animated = mode !== "static" && !reducedMotion.matches;
      draw(); // still frame now; the loop (if any) continues from it
      start();
    }

    function onVisibility() {
      if (document.hidden) stop();
      else start();
    }

    // Theme switch changes --rain-* colors: rebuild the sprites.
    function onTheme() {
      buildSprites();
      draw();
    }

    setup();
    applyMotion();

    const resizeObserver = new ResizeObserver(() => {
      setup();
      draw();
    });
    resizeObserver.observe(canvas);

    const intersection = new IntersectionObserver(([entry]) => {
      onScreen = entry.isIntersecting;
      if (onScreen) start();
      else stop();
    });
    intersection.observe(canvas);

    const themeObserver = new MutationObserver(onTheme);
    themeObserver.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

    document.addEventListener("visibilitychange", onVisibility);
    reducedMotion.addEventListener("change", applyMotion);
    // The mono web font may arrive after the first sprites were drawn with the fallback.
    let alive = true;
    document.fonts?.ready.then(() => {
      if (alive) onTheme();
    });

    return () => {
      alive = false;
      stop();
      resizeObserver.disconnect();
      intersection.disconnect();
      themeObserver.disconnect();
      document.removeEventListener("visibilitychange", onVisibility);
      reducedMotion.removeEventListener("change", applyMotion);
    };
  }, [mode]);

  const modeClass = styles[mode] ?? styles.ambient;
  return <canvas ref={canvasRef} className={`${styles.canvas} ${modeClass} ${className}`.trim()} aria-hidden="true" />;
}
