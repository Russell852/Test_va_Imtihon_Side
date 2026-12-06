"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { sendProctorEvent } from "@/services/api";

// The same kind is not sent again within this window (e.g. blur + tab_hidden storms).
const THROTTLE_MS = 2000;

export function isFullscreen() {
  return typeof document !== "undefined" && Boolean(document.fullscreenElement);
}

function fullscreenSupported() {
  return typeof document !== "undefined" && Boolean(document.fullscreenEnabled);
}

export function requestFullscreen() {
  const el = document.documentElement;
  if (!el.requestFullscreen || isFullscreen()) return Promise.resolve();
  return el.requestFullscreen().catch(() => {});
}

// Browser monitoring for a running exam attempt (.claude/skills/exam-session-rules).
// Records tab/window leaves, fullscreen exit, copy/paste/context menu. Information only:
// the student can always continue. Sending errors are ignored on purpose.
// Returns { warning, fullscreen, clearWarning }.
export function useProctor(attemptId, enabled) {
  const [warning, setWarning] = useState(false);
  // true where the browser has no fullscreen (phones): nothing to ask for there.
  const [fullscreen, setFullscreen] = useState(() => isFullscreen() || !fullscreenSupported());
  const lastSent = useRef({});

  const report = useCallback(
    (kind, { warn = true } = {}) => {
      const now = Date.now();
      if (now - (lastSent.current[kind] || 0) < THROTTLE_MS) return;
      lastSent.current[kind] = now;
      sendProctorEvent(attemptId, kind).catch(() => {});
      if (warn) setWarning(true);
    },
    [attemptId],
  );

  useEffect(() => {
    if (!enabled) return undefined;
    const onVisibility = () => {
      if (document.visibilityState === "hidden") report("tab_hidden");
    };
    const onBlur = () => {
      // A hidden tab also blurs the window: count it once, as tab_hidden.
      if (document.visibilityState === "visible") report("window_blur");
    };
    const onFullscreen = () => {
      setFullscreen(isFullscreen());
      if (!isFullscreen()) report("fullscreen_exit");
    };
    const onCopy = () => report("copy", { warn: false });
    const onPaste = () => report("paste", { warn: false });
    const onContextMenu = () => report("context_menu", { warn: false });

    document.addEventListener("visibilitychange", onVisibility);
    window.addEventListener("blur", onBlur);
    document.addEventListener("fullscreenchange", onFullscreen);
    document.addEventListener("copy", onCopy);
    document.addEventListener("paste", onPaste);
    document.addEventListener("contextmenu", onContextMenu);
    return () => {
      document.removeEventListener("visibilitychange", onVisibility);
      window.removeEventListener("blur", onBlur);
      document.removeEventListener("fullscreenchange", onFullscreen);
      document.removeEventListener("copy", onCopy);
      document.removeEventListener("paste", onPaste);
      document.removeEventListener("contextmenu", onContextMenu);
    };
  }, [enabled, report]);

  const clearWarning = useCallback(() => setWarning(false), []);
  return { warning, fullscreen, clearWarning };
}
