"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Badge, { DIFFICULTY_TONE } from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { deleteExam, getExam, setExamItems, updateExam } from "@/services/api";
import ProblemPicker from "../../../problems/ProblemPicker";
import { BankPicker } from "../../../tests/[id]/edit/TestEditor";
import editorStyles from "../../../tests/editor.module.css";
import styles from "../../../tests/[id]/edit/test-editor.module.css";
import ExamSettingsForm from "../../ExamSettingsForm";
import { STATUS_TONE } from "../../examStatus";
import examStyles from "../../exams.module.css";

const x = strings.exams;
const e = x.editor;

function settingsOf(exam) {
  return {
    title: exam.title,
    description: exam.description,
    group_id: exam.group_id,
    starts_at: exam.starts_at,
    ends_at: exam.ends_at,
    duration_minutes: exam.duration_minutes,
    pass_percent: exam.pass_percent,
    shuffle: exam.shuffle,
    is_published: exam.is_published,
  };
}

// items -> request body [{ question_id | problem_id, points }]
const toBody = (items) =>
  items.map((i) => ({
    ...(i.question ? { question_id: i.question.id } : { problem_id: i.problem.id }),
    points: i.points,
  }));

// Exam questions with per-exam points, reorder and remove.
function ItemList({ items, busy, locked, onChange }) {
  const body = toBody(items);
  const move = (index, delta) => {
    const next = [...body];
    [next[index], next[index + delta]] = [next[index + delta], next[index]];
    onChange(next);
  };
  const setPoints = (index, value) => {
    const points = Math.min(100, Math.max(1, Number(value) || 1));
    if (points === body[index].points) return;
    onChange(body.map((item, i) => (i === index ? { ...item, points } : item)));
  };
  if (items.length === 0) return <StateMessage kind="empty" text={e.noQuestions} />;
  return (
    <ol className={styles.questionList}>
      {items.map((item, index) => {
        const q = item.question || item.problem;
        return (
          <li key={q.id} className={styles.questionRow}>
            <span className={styles.number}>{index + 1}</span>
            <div className={styles.questionMain}>
              <p className={styles.questionText}>{item.question ? q.text : q.title}</p>
              <div className={styles.badges}>
                {item.problem && <Badge tone="primary">{e.problemBadge}</Badge>}
                <Badge tone={DIFFICULTY_TONE[q.difficulty]}>{strings.difficulty[q.difficulty]}</Badge>
                {q.topic && <Badge tone="primary">{q.topic}</Badge>}
              </div>
            </div>
            <input
              key={`${q.id}-${item.points}`}
              className={examStyles.pointsInput}
              type="number"
              min={1}
              max={100}
              defaultValue={item.points}
              disabled={busy || locked}
              aria-label={e.pointsLabel(index + 1)}
              title={strings.questions.form.points}
              onBlur={(ev) => setPoints(index, ev.target.value)}
            />
            {!locked && (
              <div className={styles.rowActions}>
                <button
                  type="button"
                  className={styles.iconButton}
                  onClick={() => move(index, -1)}
                  disabled={busy || index === 0}
                  title={strings.tests.editor.moveUp}
                  aria-label={`${strings.tests.editor.moveUp}: ${index + 1}`}
                >
                  ↑
                </button>
                <button
                  type="button"
                  className={styles.iconButton}
                  onClick={() => move(index, 1)}
                  disabled={busy || index === items.length - 1}
                  title={strings.tests.editor.moveDown}
                  aria-label={`${strings.tests.editor.moveDown}: ${index + 1}`}
                >
                  ↓
                </button>
                <button
                  type="button"
                  className={`${styles.iconButton} ${styles.danger}`}
                  onClick={() => onChange(body.filter((_, i) => i !== index))}
                  disabled={busy}
                  title={strings.tests.editor.remove}
                  aria-label={`${strings.tests.editor.remove}: ${index + 1}`}
                >
                  ×
                </button>
              </div>
            )}
          </li>
        );
      })}
    </ol>
  );
}

export default function ExamEditor({ id }) {
  const router = useRouter();
  const [state, setState] = useState({
    status: "loading",
    exam: null,
    error: null,
  });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [bankTab, setBankTab] = useState("questions");

  const load = useCallback(() => {
    getExam(id)
      .then((exam) => setState({ status: "ready", exam, error: null }))
      .catch((err) => setState({ status: "error", exam: null, error: err }));
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const setExam = (exam) => setState({ status: "ready", exam, error: null });

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (state.status === "loading") return <StateMessage kind="loading" />;
  if (state.status === "error") {
    return (
      <div className={editorStyles.page}>
        <Link href="/practice#exams" className={editorStyles.back}>
          ← {x.teacherTitle}
        </Link>
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { exam } = state;
  const locked = exam.is_locked || exam.has_attempts;
  const ids = exam.items.filter((i) => i.question).map((i) => i.question.id);
  const problemIds = exam.items.filter((i) => i.problem).map((i) => i.problem.id);
  const changeItems = (items) => run(async () => setExam(await setExamItems(exam.id, items)));
  const togglePublish = () =>
    run(async () =>
      setExam(
        await updateExam(exam.id, {
          ...settingsOf(exam),
          is_published: !exam.is_published,
        }),
      ),
    );
  const remove = () => {
    if (!window.confirm(e.deleteConfirm)) return;
    run(async () => {
      await deleteExam(exam.id);
      router.push("/practice#exams");
    });
  };
  async function saveSettings(data) {
    // Locked: only wording and the pass mark change; keep the stored times exactly.
    const timing = exam.is_locked
      ? {
          starts_at: exam.starts_at,
          ends_at: exam.ends_at,
          duration_minutes: exam.duration_minutes,
        }
      : {};
    setExam(
      await updateExam(exam.id, {
        ...data,
        ...timing,
        is_published: exam.is_published,
      }),
    );
  }

  return (
    <div className={`${editorStyles.page} ${styles.wide}`}>
      <Link href="/practice#exams" className={editorStyles.back}>
        ← {x.teacherTitle}
      </Link>

      <header className={styles.header}>
        <div>
          <h1 className={editorStyles.title}>{exam.title}</h1>
          <p className={styles.muted}>
            {x.meta(exam.question_count, exam.duration_minutes)} • {x.group(exam.group_name)}
          </p>
          <p className={styles.muted}>{x.window(formatDateTime(exam.starts_at), formatDateTime(exam.ends_at))}</p>
        </div>
        <div className={styles.headerActions}>
          <Badge tone={exam.is_published ? "success" : "neutral"}>{exam.is_published ? x.published : x.draft}</Badge>
          {exam.is_published && <Badge tone={STATUS_TONE[exam.status]}>{x.status[exam.status]}</Badge>}
          <Link href={`/exams/${exam.id}/results`} className={styles.resultsLink}>
            {x.results}
          </Link>
          {!exam.is_locked && (
            <Button variant={exam.is_published ? "ghost" : "primary"} onClick={togglePublish} disabled={busy}>
              {exam.is_published ? e.unpublish : e.publish}
            </Button>
          )}
        </div>
      </header>
      <p className={styles.muted}>
        {exam.is_locked ? e.lockedNote : exam.is_published ? e.publishedNote : e.draftNote}
      </p>

      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      <Card>
        <h2 className={styles.sectionTitle}>{e.settings}</h2>
        <ExamSettingsForm
          key={`${exam.id}-${exam.is_locked}`}
          exam={exam}
          locked={exam.is_locked}
          submitLabel={strings.common.save}
          onSubmit={saveSettings}
        />
      </Card>

      <Card>
        <div className={styles.sectionHeader}>
          <h2 className={styles.sectionTitle}>{e.questions}</h2>
          <span className={styles.muted}>{e.questionsMeta(exam.question_count, exam.total_points)}</span>
        </div>
        <ItemList items={exam.items} busy={busy} locked={locked} onChange={changeItems} />
      </Card>

      {!locked && (
        <Card>
          <div className={styles.sectionHeader}>
            <h2 className={styles.sectionTitle}>
              {bankTab === "questions" ? strings.tests.editor.bank : e.problemBank}
            </h2>
            <div className={examStyles.tabs} role="tablist">
              {[
                ["questions", e.tabQuestions],
                ["problems", e.tabProblems],
              ].map(([value, label]) => (
                <button
                  key={value}
                  type="button"
                  role="tab"
                  aria-selected={bankTab === value}
                  className={bankTab === value ? `${examStyles.tab} ${examStyles.tabActive}` : examStyles.tab}
                  onClick={() => setBankTab(value)}
                >
                  {label}
                </button>
              ))}
            </div>
          </div>
          {bankTab === "questions" ? (
            <BankPicker
              excludeIds={ids}
              busy={busy}
              refreshKey={0}
              onAdd={(questionId) => changeItems([...toBody(exam.items), { question_id: questionId, points: null }])}
            />
          ) : (
            <ProblemPicker
              excludeIds={problemIds}
              busy={busy}
              onAdd={(problemId) => changeItems([...toBody(exam.items), { problem_id: problemId, points: null }])}
            />
          )}
        </Card>
      )}

      {!exam.has_attempts && (
        <div className={styles.dangerZone}>
          <Button variant="ghost" onClick={remove} disabled={busy}>
            {e.deleteExam}
          </Button>
        </div>
      )}
    </div>
  );
}
