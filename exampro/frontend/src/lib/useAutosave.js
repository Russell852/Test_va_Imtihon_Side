"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { saveAnswer } from "@/services/api";

const DEBOUNCE_MS = 500;
const RETRY_MS = 3000;
// The attempt is closed on the server: stop saving, the page moves to the result.
const FATAL = new Set(["ATTEMPT_EXPIRED", "ATTEMPT_FINISHED", "FORBIDDEN", "NOT_FOUND"]);

// Autosave answers of one attempt (.claude/skills/exam-session-rules):
// keeps only the latest answer per question, sends one request at a time (so the
// server sees writes in order), retries when the network fails.
// status: "idle" | "saving" | "saved" | "error"
export function useAutosave(attemptId, onFatal) {
  const pending = useRef(new Map()); // questionId -> optionId | null
  const running = useRef(null); // promise of the current send loop
  const timer = useRef(null);
  const stopped = useRef(false);
  const onFatalRef = useRef(onFatal);
  const retryRef = useRef(null); // set to run() below
  const [status, setStatus] = useState("idle");

  useEffect(() => {
    onFatalRef.current = onFatal;
  }, [onFatal]);

  const sendLoop = useCallback(async () => {
    while (pending.current.size > 0 && !stopped.current) {
      const [questionId, optionId] = pending.current.entries().next().value;
      pending.current.delete(questionId);
      try {
        await saveAnswer(attemptId, questionId, optionId);
      } catch (err) {
        if (FATAL.has(err.code)) {
          stopped.current = true;
          pending.current.clear();
          onFatalRef.current?.(err);
          return;
        }
        // keep it unless the student already picked something newer
        if (!pending.current.has(questionId)) pending.current.set(questionId, optionId);
        setStatus("error");
        clearTimeout(timer.current);
        timer.current = setTimeout(() => retryRef.current?.(), RETRY_MS);
        return;
      }
    }
    if (!stopped.current) setStatus("saved");
  }, [attemptId]);

  const run = useCallback(() => {
    if (running.current) return running.current;
    running.current = sendLoop().finally(() => {
      running.current = null;
    });
    return running.current;
  }, [sendLoop]);

  useEffect(() => {
    retryRef.current = run;
  }, [run]);

  const queue = useCallback(
    (questionId, optionId) => {
      if (stopped.current) return;
      pending.current.set(questionId, optionId);
      setStatus("saving");
      clearTimeout(timer.current);
      timer.current = setTimeout(run, DEBOUNCE_MS);
    },
    [run],
  );

  // Send everything now (before submit). Resolves true when nothing is left.
  const flush = useCallback(async () => {
    clearTimeout(timer.current);
    if (running.current) await running.current;
    if (pending.current.size > 0) await run();
    return pending.current.size === 0;
  }, [run]);

  const hasUnsaved = useCallback(() => pending.current.size > 0 || running.current !== null, []);

  useEffect(() => {
    stopped.current = false;
    const map = pending.current;
    return () => {
      clearTimeout(timer.current);
      stopped.current = true;
      map.clear();
    };
  }, [attemptId]);

  return { status, queue, flush, hasUnsaved };
}
