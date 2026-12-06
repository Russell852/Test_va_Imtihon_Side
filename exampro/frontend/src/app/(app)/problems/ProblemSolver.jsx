"use client";

import { useEffect, useRef, useState } from "react";
import Button from "@/components/Button/Button";
import CodeEditor from "@/components/CodeEditor/CodeEditor";
import strings from "@/lib/strings.uz";
import { cancelSubmission, getSubmission, submitSolution } from "@/services/api";
import SubmissionResult from "./SubmissionResult";
import { DEFAULT_CODE } from "./verdict";
import styles from "./problems.module.css";

const s = strings.submission;
const POLL_MS = 1500;

// Code editor + send/stop + live verdict for one problem. Used on the practice page
// and inside an exam attempt (attemptId). The parent owns the code (so it survives
// switching between exam items): code === null means "not loaded yet", then this
// component fills it from the last submission or the starter code.
// onSubmission(sub) is called whenever the submission state changes.
export default function ProblemSolver({
  problem,
  attemptId = null,
  code,
  onCodeChange,
  lastSubmissionId = null,
  onSubmission,
  disabled = false,
}) {
  const [sub, setSub] = useState(null);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const onChangeRef = useRef(onCodeChange);
  const onSubmissionRef = useRef(onSubmission);
  useEffect(() => {
    onChangeRef.current = onCodeChange;
    onSubmissionRef.current = onSubmission;
  });

  // Load the last submission once (its code fills an empty editor).
  useEffect(() => {
    if (!lastSubmissionId) {
      if (code === null) onChangeRef.current(problem.starter_code || DEFAULT_CODE);
      return undefined;
    }
    let cancelled = false;
    getSubmission(lastSubmissionId)
      .then((data) => {
        if (cancelled) return;
        setSub(data);
        if (code === null) onChangeRef.current(data.source_code);
      })
      .catch(() => {
        if (!cancelled && code === null) onChangeRef.current(problem.starter_code || DEFAULT_CODE);
      });
    return () => {
      cancelled = true;
    };
    // Only when the problem or the remembered submission changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [problem.id, lastSubmissionId]);

  // Poll while queued/running.
  const subId = sub?.id;
  const subStatus = sub?.status;
  useEffect(() => {
    if (!subId || subStatus === "done") return undefined;
    const timer = setTimeout(() => {
      getSubmission(subId)
        .then((data) => {
          setSub(data);
          if (data.status === "done") onSubmissionRef.current?.(data);
        })
        .catch(() => setSub((prev) => (prev ? { ...prev } : prev))); // retry on the next tick
    }, POLL_MS);
    return () => clearTimeout(timer);
  }, [subId, subStatus, sub]);

  const active = sub && sub.status !== "done";

  async function send() {
    if (sending || active || disabled || !code?.trim()) return;
    setSending(true);
    setError("");
    try {
      const created = await submitSolution(problem.id, code, attemptId);
      setSub(created);
      onSubmissionRef.current?.(created);
    } catch (err) {
      setError(err.message);
    } finally {
      setSending(false);
    }
  }

  async function stop() {
    if (!sub) return;
    setError("");
    try {
      const data = await cancelSubmission(sub.id);
      setSub(data);
      onSubmissionRef.current?.(data);
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <div className={styles.solver}>
      <CodeEditor
        label={s.editor}
        hint={s.editorHint}
        value={code ?? ""}
        onChange={onCodeChange}
        onSubmit={send}
        readOnly={disabled || code === null}
      />
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
      <div className={styles.solverActions}>
        {active ? (
          <Button variant="secondary" onClick={stop}>
            ■ {s.cancel}
          </Button>
        ) : (
          <Button onClick={send} loading={sending} disabled={disabled || !code?.trim()}>
            ▶ {s.submit}
          </Button>
        )}
      </div>
      {sub && (
        <div>
          <h3 className={styles.subTitle}>{s.lastResult}</h3>
          <SubmissionResult sub={sub} />
        </div>
      )}
    </div>
  );
}
