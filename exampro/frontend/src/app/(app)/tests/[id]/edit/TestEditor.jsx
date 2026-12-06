"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Badge, { DIFFICULTY_TONE } from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import FormField from "@/components/FormField/FormField";
import QuestionForm from "@/components/QuestionForm/QuestionForm";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import {
  createQuestion,
  deleteTest,
  getTest,
  listQuestions,
  setTestQuestions,
  updateTest,
} from "@/services/api";
import TestSettingsForm from "../../TestSettingsForm";
import { visibilityText } from "../../TestsSection";
import editorStyles from "../../editor.module.css";
import styles from "./test-editor.module.css";

const t = strings.tests;
const e = t.editor;

function settingsOf(test) {
  return {
    title: test.title,
    description: test.description,
    difficulty: test.difficulty,
    duration_minutes: test.duration_minutes,
    visibility: test.visibility,
    group_id: test.group_id,
    is_published: test.is_published,
  };
}

// Questions already in the test, with reorder/remove.
function TestQuestionList({ questions, busy, onChange }) {
  const ids = questions.map((q) => q.id);
  const move = (index, delta) => {
    const next = [...ids];
    [next[index], next[index + delta]] = [next[index + delta], next[index]];
    onChange(next);
  };
  if (questions.length === 0) return <StateMessage kind="empty" text={e.noQuestions} />;
  return (
    <ol className={styles.questionList}>
      {questions.map((q, index) => (
        <li key={q.id} className={styles.questionRow}>
          <span className={styles.number}>{index + 1}</span>
          <div className={styles.questionMain}>
            <p className={styles.questionText}>{q.text}</p>
            <div className={styles.badges}>
              <Badge tone={DIFFICULTY_TONE[q.difficulty]}>{strings.difficulty[q.difficulty]}</Badge>
              {q.topic && <Badge tone="primary">{q.topic}</Badge>}
              <span className={styles.muted}>{strings.questions.points(q.points)}</span>
            </div>
          </div>
          <div className={styles.rowActions}>
            <button
              type="button"
              className={styles.iconButton}
              onClick={() => move(index, -1)}
              disabled={busy || index === 0}
              title={e.moveUp}
              aria-label={`${e.moveUp}: ${index + 1}`}
            >
              ↑
            </button>
            <button
              type="button"
              className={styles.iconButton}
              onClick={() => move(index, 1)}
              disabled={busy || index === questions.length - 1}
              title={e.moveDown}
              aria-label={`${e.moveDown}: ${index + 1}`}
            >
              ↓
            </button>
            <button
              type="button"
              className={`${styles.iconButton} ${styles.danger}`}
              onClick={() => onChange(ids.filter((id) => id !== q.id))}
              disabled={busy}
              title={e.remove}
              aria-label={`${e.remove}: ${index + 1}`}
            >
              ×
            </button>
          </div>
        </li>
      ))}
    </ol>
  );
}

// Own questions from the bank that are not in the test yet.
export function BankPicker({ excludeIds, busy, onAdd, refreshKey }) {
  const [draft, setDraft] = useState("");
  const [search, setSearch] = useState("");
  const [state, setState] = useState({ status: "loading", items: [], error: null });

  useEffect(() => {
    const timer = setTimeout(() => setSearch(draft), 300);
    return () => clearTimeout(timer);
  }, [draft]);

  const load = useCallback(() => {
    const controller = new AbortController();
    listQuestions({ scope: "mine", q: search, limit: 50 }, { signal: controller.signal })
      .then((data) => setState({ status: "ready", items: data.items, error: null }))
      .catch((error) => {
        if (error.name !== "AbortError") setState({ status: "error", items: [], error });
      });
    return () => controller.abort();
  }, [search]);

  useEffect(() => load(), [load, refreshKey]);

  const available = state.items.filter((q) => !excludeIds.includes(q.id));
  let body;
  if (state.status === "loading") body = <StateMessage kind="loading" />;
  else if (state.status === "error") body = <StateMessage kind="error" text={state.error.message} onRetry={load} />;
  else if (available.length === 0) body = <StateMessage kind="empty" text={e.bankEmpty} />;
  else
    body = (
      <ul className={styles.bankList}>
        {available.map((q) => (
          <li key={q.id} className={styles.bankRow}>
            <div className={styles.questionMain}>
              <p className={styles.questionText}>{q.text}</p>
              <div className={styles.badges}>
                <Badge tone={DIFFICULTY_TONE[q.difficulty]}>{strings.difficulty[q.difficulty]}</Badge>
                {q.topic && <Badge tone="primary">{q.topic}</Badge>}
              </div>
            </div>
            <Button variant="secondary" onClick={() => onAdd(q.id)} disabled={busy}>
              + {e.add}
            </Button>
          </li>
        ))}
      </ul>
    );

  return (
    <>
      <FormField
        label={e.bankSearch}
        type="search"
        value={draft}
        onChange={(ev) => setDraft(ev.target.value)}
        placeholder={strings.questions.searchPlaceholder}
        maxLength={200}
      />
      {body}
    </>
  );
}

export default function TestEditor({ id }) {
  const router = useRouter();
  const [state, setState] = useState({ status: "loading", test: null, error: null });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showNewQuestion, setShowNewQuestion] = useState(false);
  const [bankKey, setBankKey] = useState(0);

  const load = useCallback(() => {
    getTest(id)
      .then((test) => setState({ status: "ready", test, error: null }))
      .catch((err) => setState({ status: "error", test: null, error: err }));
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const setTest = (test) => setState({ status: "ready", test, error: null });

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
        <Link href="/practice#tests" className={editorStyles.back}>
          ← {t.teacherTitle}
        </Link>
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { test } = state;
  const ids = test.questions.map((q) => q.id);
  const changeQuestions = (next) => run(async () => setTest(await setTestQuestions(test.id, next)));
  const togglePublish = () =>
    run(async () => setTest(await updateTest(test.id, { ...settingsOf(test), is_published: !test.is_published })));
  const remove = () => {
    if (!window.confirm(e.deleteConfirm)) return;
    run(async () => {
      await deleteTest(test.id);
      router.push("/practice#tests");
    });
  };
  async function createAndAdd(data) {
    const question = await createQuestion(data);
    setTest(await setTestQuestions(test.id, [...ids, question.id]));
    setShowNewQuestion(false);
    setBankKey((k) => k + 1);
  }

  return (
    <div className={`${editorStyles.page} ${styles.wide}`}>
      <Link href="/practice#tests" className={editorStyles.back}>
        ← {t.teacherTitle}
      </Link>

      <header className={styles.header}>
        <div>
          <h1 className={editorStyles.title}>{test.title}</h1>
          <p className={styles.muted}>
            {t.meta(test.question_count, test.duration_minutes)} • {visibilityText(test)}
          </p>
        </div>
        <div className={styles.headerActions}>
          <Badge tone={test.is_published ? "success" : "neutral"}>{test.is_published ? t.published : t.draft}</Badge>
          <Link href={`/tests/${test.id}/results`} className={styles.resultsLink}>
            {strings.testResults.link}
          </Link>
          <Button variant={test.is_published ? "ghost" : "primary"} onClick={togglePublish} disabled={busy}>
            {test.is_published ? e.unpublish : e.publish}
          </Button>
        </div>
      </header>
      <p className={styles.muted}>{test.is_published ? e.publishedNote : e.draftNote}</p>

      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      <Card>
        <h2 className={styles.sectionTitle}>{e.settings}</h2>
        <TestSettingsForm
          key={test.id}
          test={test}
          submitLabel={strings.common.save}
          onSubmit={async (data) => setTest(await updateTest(test.id, { ...data, is_published: test.is_published }))}
        />
      </Card>

      <Card>
        <div className={styles.sectionHeader}>
          <h2 className={styles.sectionTitle}>{e.questions}</h2>
          <span className={styles.muted}>{e.questionsMeta(test.question_count, test.total_points)}</span>
        </div>
        <TestQuestionList questions={test.questions} busy={busy} onChange={changeQuestions} />
      </Card>

      <Card>
        <div className={styles.sectionHeader}>
          <h2 className={styles.sectionTitle}>{e.bank}</h2>
          <Button variant="secondary" onClick={() => setShowNewQuestion((v) => !v)}>
            {showNewQuestion ? strings.common.cancel : `+ ${e.newQuestion}`}
          </Button>
        </div>
        {showNewQuestion ? (
          <QuestionForm submitLabel={e.createAndAdd} onSubmit={createAndAdd} />
        ) : (
          <BankPicker
            excludeIds={ids}
            busy={busy}
            refreshKey={bankKey}
            onAdd={(questionId) => changeQuestions([...ids, questionId])}
          />
        )}
      </Card>

      <div className={styles.dangerZone}>
        <Button variant="ghost" onClick={remove} disabled={busy}>
          {e.deleteTest}
        </Button>
      </div>
    </div>
  );
}
