"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/Badge/Badge";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getExamStudentResult } from "@/services/api";
import styles from "../../../../tests/[id]/results/results.module.css";
import examStyles from "../../../exams.module.css";

const x = strings.exams;
const s = strings.examResults.student;
const kinds = strings.proctor.kinds;

// Teacher: one student's exam attempts and the anti-cheat timeline (information, not proof).
export default function StudentExamView({ examId, userId }) {
  const [state, setState] = useState({ status: "loading", data: null, error: null });

  const load = useCallback(() => {
    getExamStudentResult(examId, userId)
      .then((data) => setState({ status: "ready", data, error: null }))
      .catch((error) => setState({ status: "error", data: null, error }));
  }, [examId, userId]);

  useEffect(() => {
    load();
  }, [load]);

  const back = (
    <Link href={`/exams/${examId}/results`} className={styles.link}>
      ← {s.back}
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

  const { data } = state;
  const attemptNo = Object.fromEntries(data.attempts.map((a) => [a.id, a.attempt_no]));

  return (
    <div className={styles.page}>
      {back}
      <header>
        <h1 className={styles.title}>{data.student_name}</h1>
        <p className={styles.muted}>
          {data.student_email} • {data.exam_title} • {x.attempts(data.attempts.length, data.attempts_allowed)}
        </p>
      </header>

      <Card className={styles.tableCard}>
        <h2 className={styles.title}>{s.attempts}</h2>
        {data.attempts.length === 0 ? (
          <StateMessage kind="empty" text={s.noAttempts} />
        ) : (
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">{strings.testResults.columns.attempt}</th>
                <th scope="col">{strings.testResults.columns.status}</th>
                <th scope="col">{strings.testResults.columns.score}</th>
                <th scope="col">{strings.testResults.columns.percent}</th>
                <th scope="col">{strings.examResults.columns.events}</th>
                <th scope="col">{strings.testResults.columns.date}</th>
                <th scope="col">
                  <span className="sr-only">{strings.testResults.view}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {data.attempts.map((a) => (
                <tr key={a.id}>
                  <td>
                    {a.attempt_no}
                    {a.id === data.best_attempt_id && (
                      <div>
                        <Badge tone="primary">{s.best}</Badge>
                      </div>
                    )}
                  </td>
                  <td>{strings.result.status[a.status]}</td>
                  <td>{a.score === null ? "—" : `${a.score} / ${a.max_score}`}</td>
                  <td>
                    {a.percent === null ? (
                      "—"
                    ) : (
                      <Badge tone={a.passed ? "success" : "danger"}>
                        {a.percent}% • {a.passed ? x.passed : x.failed}
                      </Badge>
                    )}
                  </td>
                  <td>
                    {Object.keys(a.events_by_kind).length === 0
                      ? "0"
                      : Object.entries(a.events_by_kind).map(([kind, count]) => (
                          <div key={kind} className={styles.muted}>
                            {kinds[kind]}: {count}
                          </div>
                        ))}
                  </td>
                  <td>{formatDateTime(a.submitted_at || a.started_at)}</td>
                  <td>
                    {a.status !== "in_progress" && (
                      <Link href={`/attempts/${a.id}`} className={styles.link}>
                        {strings.testResults.view}
                      </Link>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>

      <Card>
        <h2 className={styles.title}>{s.timeline}</h2>
        <p className={examStyles.note}>{s.eventsNote}</p>
        {data.events.length === 0 ? (
          <StateMessage kind="empty" text={s.noEvents} />
        ) : (
          <ol className={examStyles.timeline}>
            {data.events.map((ev, i) => (
              <li key={`${ev.at}-${i}`} className={examStyles.timelineRow}>
                <span className={styles.muted}>{formatDateTime(ev.at)}</span>
                <Badge tone="warning">{kinds[ev.kind]}</Badge>
                <span className={styles.muted}>{s.attemptLabel(attemptNo[ev.attempt_id])}</span>
              </li>
            ))}
          </ol>
        )}
      </Card>
    </div>
  );
}
