"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/Badge/Badge";
import Card from "@/components/Card/Card";
import PercentBarChart from "@/components/PercentBarChart/PercentBarChart";
import StatCard from "@/components/StatCard/StatCard";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getGroupAnalytics } from "@/services/api";
import { STATUS_TONE } from "../../../exams/examStatus";
import home from "../../../home.module.css";
import styles from "./analytics.module.css";

const a = strings.analytics;

function pct(value) {
  return value === null || value === undefined ? "—" : `${value}%`;
}

function tone(value) {
  if (value === null || value === undefined) return "neutral";
  if (value >= 60) return "success";
  return value >= 40 ? "warning" : "danger";
}

// Percent badge; no value yet -> a plain dash.
function PercentBadge({ value }) {
  if (value === null || value === undefined) return <span className={home.muted}>—</span>;
  return <Badge tone={tone(value)}>{pct(value)}</Badge>;
}

function ExamsTable({ exams }) {
  return (
    <div className={styles.scroll}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">{a.examColumns.exam}</th>
            <th scope="col">{a.examColumns.status}</th>
            <th scope="col">{a.examColumns.written}</th>
            <th scope="col">{a.examColumns.passed}</th>
            <th scope="col">{a.examColumns.average}</th>
            <th scope="col">
              <span className="sr-only">{a.viewResults}</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {exams.map((e) => (
            <tr key={e.id}>
              <td>
                <div className={styles.name}>{e.title}</div>
                <div className={home.muted}>{formatDateTime(e.starts_at)}</div>
              </td>
              <td>
                <Badge tone={STATUS_TONE[e.status]}>{strings.exams.status[e.status]}</Badge>
              </td>
              <td>{e.written}</td>
              <td>{e.passed}</td>
              <td>
                <PercentBadge value={e.average_percent} />
              </td>
              <td>
                <Link href={`/exams/${e.id}/results`} className={home.link}>
                  {a.viewResults} →
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function StudentsTable({ students, exams }) {
  // One column per exam when there are only a few; otherwise just the summary.
  const perExam = exams.length <= 6 ? exams : [];
  const c = a.studentColumns;
  return (
    <div className={styles.scroll}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">{c.student}</th>
            <th scope="col">{c.written}</th>
            <th scope="col">{c.passed}</th>
            <th scope="col">{c.average}</th>
            <th scope="col">{c.best}</th>
            {perExam.map((e) => (
              <th key={e.id} scope="col" className={styles.examCol} title={e.title}>
                {e.title}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {students.map((s) => (
            <tr key={s.student_id}>
              <td>
                <div className={styles.name}>{s.student_name}</div>
                <div className={home.muted}>
                  {s.student_email}
                  {!s.is_member && (
                    <>
                      {" "}
                      <Badge tone="warning">{a.notMember}</Badge>
                    </>
                  )}
                </div>
              </td>
              <td>{s.exams_written}</td>
              <td>{s.passed_count}</td>
              <td>
                <PercentBadge value={s.average_percent} />
              </td>
              <td>{pct(s.best_percent)}</td>
              {perExam.map((e) => (
                <td key={e.id}>
                  {s.results[e.id] === undefined ? (
                    <span className={home.muted}>{strings.examResults.notWritten}</span>
                  ) : (
                    <Link href={`/exams/${e.id}/results/${s.student_id}`} className={home.link}>
                      {pct(s.results[e.id])}
                    </Link>
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function GroupAnalyticsView({ groupId }) {
  const [examId, setExamId] = useState("");
  const [state, setState] = useState({ status: "loading", data: null, exams: [], error: null });

  const load = useCallback(() => {
    getGroupAnalytics(groupId, { exam_id: examId || undefined })
      .then((data) =>
        // Keep the full exam list for the filter while one exam is selected.
        setState((prev) => ({ status: "ready", data, exams: examId ? prev.exams : data.exams, error: null })),
      )
      .catch((error) => setState((prev) => ({ ...prev, status: "error", error })));
  }, [groupId, examId]);

  useEffect(() => {
    load();
  }, [load]);

  // Loading is shown from the event, not from the effect (react-hooks/set-state-in-effect).
  function changeExam(next) {
    setState((prev) => ({ ...prev, status: "loading" }));
    setExamId(next);
  }

  function retry() {
    setState((prev) => ({ ...prev, status: "loading" }));
    load();
  }

  const back = (
    <Link href={`/groups/${groupId}`} className={home.link}>
      ← {a.back}
    </Link>
  );

  if (state.status === "error") {
    return (
      <div className={home.page}>
        {back}
        <StateMessage kind="error" text={state.error.message} onRetry={retry} />
      </div>
    );
  }
  if (!state.data) return <StateMessage kind="loading" />;

  const { data } = state;
  const written = data.exams.reduce((sum, e) => sum + e.written, 0);
  const examBars = data.exams
    .filter((e) => e.average_percent !== null)
    .map((e) => ({ key: e.id, label: e.title, value: e.average_percent }));
  // Questions nobody was given yet (e.g. a scheduled exam) have no rate: left out of the chart and table.
  const askedQuestions = data.questions.filter((q) => q.correct_rate !== null);
  const questionBars = askedQuestions.map((q, i) => ({
    key: `${q.exam_id}-${q.question_id}`,
    label: a.questionNo(i + 1),
    value: q.correct_rate,
    hint: q.text,
  }));

  return (
    <div className={home.page}>
      {back}
      <header className={styles.header}>
        <h1 className={styles.title}>{a.title(data.group_name)}</h1>
        {state.exams.length > 0 && (
          <label className={styles.filter}>
            <span className={home.muted}>{a.examFilter}</span>
            <select value={examId} onChange={(e) => changeExam(e.target.value)} className={styles.select}>
              <option value="">{a.allExams}</option>
              {state.exams.map((e) => (
                <option key={e.id} value={e.id}>
                  {e.title}
                </option>
              ))}
            </select>
          </label>
        )}
      </header>

      <div className={home.stats}>
        <StatCard icon="users" tone="success" value={data.member_count} label={a.members} />
        <StatCard icon="exam" value={data.exams.length} label={a.examsCount} />
        <StatCard icon="star" tone="warning" value={pct(data.average_percent)} label={a.average} />
        <StatCard icon="check" tone="success" value={pct(data.pass_rate)} label={a.passRate} />
      </div>

      {state.status === "loading" ? (
        <StateMessage kind="loading" />
      ) : data.exams.length === 0 ? (
        <StateMessage kind="empty" text={a.noExams}>
          <Link href="/exams/new" className={home.link}>
            {strings.home.newExam} →
          </Link>
        </StateMessage>
      ) : (
        <>
          <Card className={styles.tableCard}>
            <h2 className={`${home.sectionTitle} ${styles.pad}`}>{strings.results.examsTitle}</h2>
            <ExamsTable exams={data.exams} />
          </Card>

          {written === 0 ? (
            <StateMessage kind="empty" text={a.noResults} />
          ) : (
            <>
              <div className={home.twoCols}>
                <Card>
                  <h2 className={home.sectionTitle}>{a.examsChart}</h2>
                  <PercentBarChart data={examBars} ariaLabel={a.examsChartLabel} />
                </Card>
                <Card>
                  <h2 className={home.sectionTitle}>{a.hardestTitle}</h2>
                  {data.hardest_questions.length === 0 ? (
                    <p className={home.muted}>{a.noQuestions}</p>
                  ) : (
                    <ol className={home.list}>
                      {data.hardest_questions.map((q) => (
                        <li key={`${q.exam_id}-${q.question_id}`} className={home.listRow}>
                          <div className={home.listMain}>
                            <span className={styles.questionText}>{q.text}</span>
                            <span className={home.muted}>
                              {q.exam_title} • {q.correct} / {q.attempts}
                            </span>
                          </div>
                          <PercentBadge value={q.correct_rate} />
                        </li>
                      ))}
                    </ol>
                  )}
                </Card>
              </div>

              <Card className={styles.tableCard}>
                <h2 className={`${home.sectionTitle} ${styles.pad}`}>{a.studentsTitle}</h2>
                <StudentsTable students={data.students} exams={data.exams} />
              </Card>

              {questionBars.length > 0 && (
                <Card>
                  <h2 className={home.sectionTitle}>{a.questionsTitle}</h2>
                  <PercentBarChart data={questionBars} ariaLabel={a.questionsChartLabel} />
                  <div className={styles.scroll}>
                    <table className={styles.table}>
                      <thead>
                        <tr>
                          <th scope="col">#</th>
                          <th scope="col">{a.questionColumns.question}</th>
                          <th scope="col">{a.questionColumns.exam}</th>
                          <th scope="col">{a.questionColumns.correct}</th>
                          <th scope="col">{a.questionColumns.rate}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {askedQuestions.map((q, i) => (
                          <tr key={`${q.exam_id}-${q.question_id}`}>
                            <td>{i + 1}</td>
                            <td className={styles.questionText}>{q.text}</td>
                            <td>{q.exam_title}</td>
                            <td>
                              {q.correct} / {q.attempts}
                            </td>
                            <td>
                              <PercentBadge value={q.correct_rate} />
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              )}

              {data.problems.length > 0 && (
                <Card className={styles.tableCard}>
                  <h2 className={`${home.sectionTitle} ${styles.pad}`}>{a.problemsTitle}</h2>
                  <div className={styles.scroll}>
                    <table className={styles.table}>
                      <thead>
                        <tr>
                          <th scope="col">{a.problemColumns.problem}</th>
                          <th scope="col">{a.problemColumns.exam}</th>
                          <th scope="col">{a.problemColumns.solved}</th>
                          <th scope="col">{a.problemColumns.rate}</th>
                          <th scope="col">{a.problemColumns.average}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {data.problems.map((p) => (
                          <tr key={`${p.exam_id}-${p.problem_id}`}>
                            <td className={styles.name}>{p.title}</td>
                            <td>{p.exam_title}</td>
                            <td>
                              {p.solved} / {p.attempts}
                            </td>
                            <td>
                              <PercentBadge value={p.solve_rate} />
                            </td>
                            <td>{pct(p.average_percent)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}
