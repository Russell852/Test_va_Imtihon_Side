"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getTest, listTestResults } from "@/services/api";
import { percentTone } from "../take/TakeView";
import styles from "./results.module.css";

const t = strings.testResults;
const PAGE_SIZE = 50;

export default function TestResultsView({ testId }) {
  const [state, setState] = useState({ status: "loading", test: null, items: [], total: 0, error: null });
  const [loadingMore, setLoadingMore] = useState(false);

  const load = useCallback(() => {
    Promise.all([getTest(testId), listTestResults(testId, { limit: PAGE_SIZE })])
      .then(([test, page]) =>
        setState({ status: "ready", test, items: page.items, total: page.total, error: null }),
      )
      .catch((error) => setState({ status: "error", test: null, items: [], total: 0, error }));
  }, [testId]);

  useEffect(() => {
    load();
  }, [load]);

  async function loadMore() {
    setLoadingMore(true);
    try {
      const page = await listTestResults(testId, { limit: PAGE_SIZE, offset: state.items.length });
      setState((prev) => ({ ...prev, items: [...prev.items, ...page.items], total: page.total }));
    } catch (error) {
      setState((prev) => ({ ...prev, status: "error", error }));
    } finally {
      setLoadingMore(false);
    }
  }

  const back = (
    <Link href={`/tests/${testId}/edit`} className={styles.link}>
      ← {strings.tests.editor.title}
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

  return (
    <div className={styles.page}>
      {back}
      <header>
        <h1 className={styles.title}>
          {t.title}: {state.test.title}
        </h1>
        <p className={styles.muted}>{strings.tests.meta(state.test.question_count, state.test.duration_minutes)}</p>
      </header>
      {state.items.length === 0 ? (
        <StateMessage kind="empty" text={t.empty} />
      ) : (
        <Card className={styles.tableCard}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">{t.columns.student}</th>
                <th scope="col">{t.columns.attempt}</th>
                <th scope="col">{t.columns.status}</th>
                <th scope="col">{t.columns.score}</th>
                <th scope="col">{t.columns.percent}</th>
                <th scope="col">{t.columns.date}</th>
                <th scope="col">
                  <span className="sr-only">{t.view}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {state.items.map((row) => (
                <tr key={row.id}>
                  <td>
                    <div className={styles.name}>{row.student_name}</div>
                    <div className={styles.muted}>{row.student_email}</div>
                  </td>
                  <td>{row.attempt_no}</td>
                  <td>{strings.result.status[row.status]}</td>
                  <td>{row.score === null ? "—" : `${row.score} / ${row.max_score}`}</td>
                  <td>{row.percent === null ? "—" : <Badge tone={percentTone(row.percent)}>{row.percent}%</Badge>}</td>
                  <td>{formatDateTime(row.submitted_at || row.started_at)}</td>
                  <td>
                    {row.status !== "in_progress" && (
                      <Link href={`/attempts/${row.id}`} className={styles.link}>
                        {t.view}
                      </Link>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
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
