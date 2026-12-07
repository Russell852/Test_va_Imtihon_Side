"use client";

import { useEffect, useState } from "react";

const DURATION_MS = 700;
const NUMBER_RE = /^(\d+(?:\.\d+)?)(.*)$/s;

function parse(value) {
  const match = NUMBER_RE.exec(String(value));
  if (!match) return null; // "—" and other text: shown as is
  const [, num, rest] = match;
  return { target: Number(num), decimals: num.split(".")[1]?.length ?? 0, rest };
}

const easeOut = (t) => 1 - (1 - t) ** 3;

// Counts the leading number of `value` up from 0 ("85%", "3 / 5", 12).
// Screen readers get the final value only; reduced motion shows it at once.
export default function CountUp({ value }) {
  const parsed = parse(value);
  const target = parsed?.target ?? 0;
  // Progress 0..1 of the animation towards `for` (a new target starts from 0 again).
  const [progress, setProgress] = useState({ for: null, t: 0 });

  useEffect(() => {
    const instant = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    let frame;
    let start;
    const tick = (now) => {
      start ??= now;
      const t = instant ? 1 : Math.min(1, (now - start) / DURATION_MS);
      setProgress({ for: target, t });
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [target]);

  if (!parsed) return value;
  const shown = target * easeOut(progress.for === target ? progress.t : 0);
  return (
    <>
      <span aria-hidden="true">
        {shown.toFixed(parsed.decimals)}
        {parsed.rest}
      </span>
      <span className="sr-only">{value}</span>
    </>
  );
}
