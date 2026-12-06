"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Card from "@/components/Card/Card";
import CodeEditor from "@/components/CodeEditor/CodeEditor";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getSubmission } from "@/services/api";
import SubmissionResult from "../../../SubmissionResult";
import styles from "../../../problems.module.css";

const s = strings.submission;

// One submission: verdicts and the code (the author or the problem owner).
export default function SubmissionDetailView({ problemId, submissionId }) {
  const [state, setState] = useState({ status: "loading", sub: null, error: null });

  const load = useCallback(() => {
    getSubmission(submissionId)
      .then((sub) => setState({ status: "ready", sub, error: null }))
      .catch((error) => setState({ status: "error", sub: null, error }));
  }, [submissionId]);

  useEffect(() => {
    load();
  }, [load]);

  // Still being judged: refresh until done.
  useEffect(() => {
    if (state.sub && state.sub.status !== "done") {
      const timer = setTimeout(load, 1500);
      return () => clearTimeout(timer);
    }
    return undefined;
  }, [state.sub, load]);

  const back = (
    <Link href={`/problems/${problemId}/submissions`} className={styles.back}>
      ← {s.backToList}
    </Link>
  );

  if (state.status === "loading") return <StateMessage kind="loading" />;
  if (state.status === "error") {
    return (
      <div className={`${styles.page} ${styles.narrow}`}>
        {back}
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { sub } = state;
  return (
    <div className={`${styles.page} ${styles.narrow}`}>
      {back}
      <header>
        <h1 className={styles.title}>{sub.problem_title}</h1>
        <p className={styles.subtitle}>
          {sub.student_name} • {formatDateTime(sub.created_at)}
          {sub.attempt_id ? ` • ${s.examOnly}` : ""}
        </p>
      </header>
      <Card>
        <SubmissionResult sub={sub} />
      </Card>
      <Card>
        <CodeEditor label={s.sourceCode} value={sub.source_code} onChange={() => {}} readOnly rows={20} />
      </Card>
    </div>
  );
}
