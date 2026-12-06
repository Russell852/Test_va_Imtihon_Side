"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/AuthProvider/AuthProvider";
import Badge from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getProblem, listSubmissions } from "@/services/api";
import { stateText, verdictTone } from "../../verdict";
import styles from "../../problems.module.css";

const s = strings.submission;
const PAGE_SIZE = 50;

// Student: own submissions. Owner teacher: everyone's.
export default function SubmissionsView({ problemId, attemptId = null }) {
  const { user } = useAuth();
  const isTeacher = user.role === "teacher";
  const [state, setState] = useState({ status: "loading", problem: null, items: [], total: 0, error: null });
  const [loadingMore, setLoadingMore] = useState(false);

  const load = useCallback(() => {
    Promise.all([getProblem(problemId), listSubmissions(problemId, { limit: PAGE_SIZE, attempt_id: attemptId })])
      .then(([problem, data]) =>
        setState({ status: "ready", problem, items: data.items, total: data.total, error: null }),
      )
      .catch((error) => setState({ status: "error", problem: null, items: [], total: 0, error }));
  }, [problemId, attemptId]);

  useEffect(() => {
    load();
  }, [load]);

  async function loadMore() {
    setLoadingMore(true);
    try {
      const data = await listSubmissions(problemId, {
        limit: PAGE_SIZE,
        offset: state.items.length,
        attempt_id: attemptId,
      });
      setState((prev) => ({ ...prev, items: [...prev.items, ...data.items], total: data.total }));
    } catch (error) {
      setState((prev) => ({ ...prev, status: "error", error }));
    } finally {
      setLoadingMore(false);
    }
  }

  const backHref = isTeacher ? `/problems/${problemId}/edit` : `/problems/${problemId}`;
  const back = (
    <Link href={backHref} className={styles.back}>
      ← {s.backToProblem}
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

  return (
    <div className={`${styles.page} ${styles.narrow}`}>
      {back}
      <header>
        <h1 className={styles.title}>{s.historyTitle}</h1>
        <p className={styles.subtitle}>{state.problem.title}</p>
        {attemptId && <p className={styles.muted}>{s.attemptOnly}</p>}
      </header>
      <Card className={styles.tableCard}>
        {state.items.length === 0 ? (
          <StateMessage kind="empty" text={s.historyEmpty} />
        ) : (
          <table className={styles.table}>
            <thead>
              <tr>
                {isTeacher && <th scope="col">{s.columns.student}</th>}
                <th scope="col">{s.columns.date}</th>
                <th scope="col">{s.columns.verdict}</th>
                <th scope="col">{s.columns.score}</th>
                <th scope="col">{s.columns.time}</th>
                <th scope="col">
                  <span className="sr-only">{s.view}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {state.items.map((sub) => (
                <tr key={sub.id}>
                  {isTeacher && <td>{sub.student_name}</td>}
                  <td>
                    {formatDateTime(sub.created_at)}
                    {sub.attempt_id && <div className={styles.muted}>{s.examOnly}</div>}
                  </td>
                  <td>
                    <Badge tone={sub.status === "done" ? verdictTone(sub.verdict) : "primary"}>{stateText(sub)}</Badge>
                  </td>
                  <td>{sub.max_score ? `${sub.score} / ${sub.max_score}` : "—"}</td>
                  <td>{sub.time_ms == null ? "—" : `${sub.time_ms} ms`}</td>
                  <td>
                    <Link href={`/problems/${problemId}/submissions/${sub.id}`} className={styles.link}>
                      {s.view}
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      {state.items.length < state.total && (
        <div className={styles.more}>
          <Button variant="secondary" onClick={loadMore} loading={loadingMore}>
            {strings.common.loadMore}
          </Button>
        </div>
      )}
    </div>
  );
}
