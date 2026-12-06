"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getExam, getExamResults, grantExtraAttempts } from "@/services/api";
import styles from "../../../tests/[id]/results/results.module.css";
import { STATUS_TONE } from "../../examStatus";
import examStyles from "../../exams.module.css";

const x = strings.exams;
const t = strings.examResults;

// Extra attempts for one student (absolute value, 0..20).
function ExtraAttempts({ examId, row, onSaved }) {
  const [value, setValue] = useState(String(row.extra_count));
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const changed = Number(value) !== row.extra_count;

  async function save(event) {
    event.preventDefault();
    setPending(true);
    setError("");
    try {
      onSaved(await grantExtraAttempts(examId, row.student_id, Number(value)));
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <form className={examStyles.extraForm} onSubmit={save}>
      <input
        className={examStyles.pointsInput}
        type="number"
        min={0}
        max={20}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        aria-label={t.extraLabel(row.student_name)}
        required
      />
      <Button type="submit" variant="secondary" loading={pending} disabled={!changed}>
        {t.extraSave}
      </Button>
      {error && (
        <span className={styles.muted} role="alert">
          {error}
        </span>
      )}
    </form>
  );
}

export default function ExamResultsView({ examId }) {
  const [state, setState] = useState({ status: "loading", exam: null, rows: [], error: null });

  const load = useCallback(() => {
    Promise.all([getExam(examId), getExamResults(examId)])
      .then(([exam, page]) => setState({ status: "ready", exam, rows: page.items, error: null }))
      .catch((error) => setState({ status: "error", exam: null, rows: [], error }));
  }, [examId]);

  useEffect(() => {
    load();
  }, [load]);

  const replaceRow = (row) =>
    setState((prev) => ({ ...prev, rows: prev.rows.map((r) => (r.student_id === row.student_id ? row : r)) }));

  const back = (
    <Link href={`/exams/${examId}/edit`} className={styles.link}>
      ← {x.editor.title}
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

  const { exam, rows } = state;
  const wrote = rows.filter((r) => r.attempts_used > 0).length;
  const passedCount = rows.filter((r) => r.passed).length;

  return (
    <div className={styles.page}>
      {back}
      <header>
        <h1 className={styles.title}>
          {t.title}: {exam.title}
        </h1>
        <p className={styles.muted}>
          {x.group(exam.group_name)} • {x.window(formatDateTime(exam.starts_at), formatDateTime(exam.ends_at))} •{" "}
          {x.passMark(exam.pass_percent)}
        </p>
        <div className={examStyles.badges}>
          <Badge tone={STATUS_TONE[exam.status]}>{x.status[exam.status]}</Badge>
          <span className={styles.muted}>{t.summary(wrote, rows.length, passedCount)}</span>
        </div>
      </header>
      {rows.length === 0 ? (
        <StateMessage kind="empty" text={t.empty} />
      ) : (
        <Card className={styles.tableCard}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">{t.columns.student}</th>
                <th scope="col">{t.columns.attempts}</th>
                <th scope="col">{t.columns.score}</th>
                <th scope="col">{t.columns.percent}</th>
                <th scope="col">{t.columns.events}</th>
                <th scope="col">{t.columns.extra}</th>
                <th scope="col">
                  <span className="sr-only">{t.details}</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.student_id}>
                  <td>
                    <div className={styles.name}>{row.student_name}</div>
                    <div className={styles.muted}>{row.student_email}</div>
                  </td>
                  <td>
                    {row.attempts_used} / {row.attempts_allowed}
                    {row.in_progress && (
                      <div>
                        <Badge tone="warning">{t.inProgress}</Badge>
                      </div>
                    )}
                  </td>
                  <td>{row.score === null ? "—" : `${row.score} / ${row.max_score}`}</td>
                  <td>
                    {row.percent === null ? (
                      <span className={styles.muted}>{row.attempts_used ? "—" : t.notWritten}</span>
                    ) : (
                      <Badge tone={row.passed ? "success" : "danger"}>
                        {row.percent}% • {row.passed ? x.passed : x.failed}
                      </Badge>
                    )}
                  </td>
                  <td>{row.event_count > 0 ? <Badge tone="warning">{row.event_count}</Badge> : "0"}</td>
                  <td>
                    <ExtraAttempts key={row.extra_count} examId={exam.id} row={row} onSaved={replaceRow} />
                  </td>
                  <td>
                    <Link href={`/exams/${exam.id}/results/${row.student_id}`} className={styles.link}>
                      {t.details}
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
