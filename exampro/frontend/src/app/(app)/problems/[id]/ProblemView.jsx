"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/AuthProvider/AuthProvider";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { copyProblem, getProblem, listSubmissions } from "@/services/api";
import ProblemSolver from "../ProblemSolver";
import ProblemStatement from "../ProblemStatement";
import styles from "../problems.module.css";

const p = strings.problems;

// The newest practice submission (not one sent inside an exam), to restore the code.
async function lastPracticeSubmission(problemId) {
  const data = await listSubmissions(problemId, { limit: 10 });
  return data.items.find((s) => !s.attempt_id)?.id ?? null;
}

// Student: statement + solver (practice). Teacher: read-only statement (copy or manage).
export default function ProblemView({ id }) {
  const { user } = useAuth();
  const router = useRouter();
  const isStudent = user.role === "student";
  const [state, setState] = useState({ status: "loading", problem: null, lastId: null, error: null });
  const [code, setCode] = useState(null);
  const [copying, setCopying] = useState(false);
  const [error, setError] = useState("");

  const load = useCallback(() => {
    (async () => {
      const problem = await getProblem(id);
      const lastId = isStudent ? await lastPracticeSubmission(problem.id) : null;
      setState({ status: "ready", problem, lastId, error: null });
    })().catch((err) => setState({ status: "error", problem: null, lastId: null, error: err }));
  }, [id, isStudent]);

  useEffect(() => {
    load();
  }, [load]);

  const back = (
    <Link href="/practice#problems" className={styles.back}>
      ← {isStudent ? p.studentTitle : p.teacherTitle}
    </Link>
  );

  if (state.status === "loading") return <StateMessage kind="loading" />;
  if (state.status === "error") {
    return (
      <div className={styles.page}>
        {back}
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { problem } = state;

  async function copy() {
    setCopying(true);
    setError("");
    try {
      const created = await copyProblem(problem.id);
      router.push(`/problems/${created.id}/edit`);
    } catch (err) {
      setError(err.message);
      setCopying(false);
    }
  }

  return (
    <div className={styles.page}>
      {back}
      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>{problem.title}</h1>
          <p className={styles.muted}>
            {p.author}: {problem.owner_name}
          </p>
        </div>
        <div className={styles.badges}>
          {isStudent && (
            <Link href={`/problems/${problem.id}/submissions`} className={styles.link}>
              {p.submissionsLink}
            </Link>
          )}
          {!isStudent && problem.is_mine && (
            <Link href={`/problems/${problem.id}/edit`} className={styles.secondaryLink}>
              {p.manage}
            </Link>
          )}
          {!isStudent && !problem.is_mine && (
            <Button variant="secondary" onClick={copy} loading={copying}>
              {p.copy}
            </Button>
          )}
        </div>
      </header>
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      {isStudent ? (
        <div className={styles.split}>
          <Card>
            <h2 className={styles.sectionTitle}>{p.statement}</h2>
            <ProblemStatement problem={problem} />
          </Card>
          <Card>
            <ProblemSolver problem={problem} code={code} onCodeChange={setCode} lastSubmissionId={state.lastId} />
          </Card>
        </div>
      ) : (
        <Card>
          <ProblemStatement problem={problem} />
        </Card>
      )}
    </div>
  );
}
