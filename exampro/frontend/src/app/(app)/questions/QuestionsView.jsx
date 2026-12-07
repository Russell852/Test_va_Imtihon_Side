"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge, { DIFFICULTY_TONE } from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import FormField from "@/components/FormField/FormField";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { copyQuestion, deleteQuestion, listQuestions } from "@/services/api";
import styles from "./questions.module.css";

const t = strings.questions;
const PAGE_SIZE = 20;
const EMPTY_FILTERS = { q: "", topic: "", difficulty: "" };

function QuestionCard({ question, onDeleted, onCopied }) {
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  async function run(kind, action) {
    setBusy(kind);
    setError("");
    try {
      await action();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy("");
    }
  }

  function remove() {
    if (!window.confirm(t.deleteConfirm)) return;
    run("delete", async () => {
      await deleteQuestion(question.id);
      onDeleted(question.id);
    });
  }

  return (
    <Card as="li" className={styles.card}>
      <div className={styles.badges}>
        <Badge tone={DIFFICULTY_TONE[question.difficulty]}>{strings.difficulty[question.difficulty]}</Badge>
        {question.topic && <Badge tone="primary">{question.topic}</Badge>}
        <Badge>{t.visibility[question.visibility]}</Badge>
        <span className={styles.points}>{t.points(question.points)}</span>
      </div>
      <p className={styles.text}>{question.text}</p>
      <ol className={styles.optionList}>
        {question.options.map((o) => (
          <li key={o.id} className={o.is_correct ? styles.correctOption : undefined}>
            {o.text}
            {o.is_correct && <span className="sr-only"> ({strings.questions.form.correct})</span>}
          </li>
        ))}
      </ol>
      {!question.is_mine && (
        <p className={styles.author}>
          {t.author}: {question.owner_name}
        </p>
      )}
      <div className={styles.actions}>
        {question.is_mine ? (
          <>
            <Link href={`/questions/${question.id}/edit`} className={styles.linkButton}>
              {strings.common.edit}
            </Link>
            <Button variant="ghost" onClick={remove} loading={busy === "delete"}>
              {strings.common.delete}
            </Button>
          </>
        ) : (
          <Button
            variant="secondary"
            loading={busy === "copy"}
            onClick={() => run("copy", async () => onCopied(await copyQuestion(question.id)))}
          >
            {t.copy}
          </Button>
        )}
      </div>
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
    </Card>
  );
}

export default function QuestionsView() {
  const [scope, setScope] = useState("mine");
  const [draft, setDraft] = useState(EMPTY_FILTERS); // what the user is typing
  const [filters, setFilters] = useState(EMPTY_FILTERS); // applied after a short pause
  const [state, setState] = useState({ status: "loading", items: [], total: 0, error: null });
  const [loadingMore, setLoadingMore] = useState(false);
  const [notice, setNotice] = useState("");

  // Debounce typing so every key press does not hit the API.
  useEffect(() => {
    const timer = setTimeout(() => setFilters(draft), 300);
    return () => clearTimeout(timer);
  }, [draft]);

  const load = useCallback(() => {
    const controller = new AbortController();
    listQuestions({ scope, ...filters, limit: PAGE_SIZE, offset: 0 }, { signal: controller.signal })
      .then((data) => setState({ status: "ready", items: data.items, total: data.total, error: null }))
      .catch((error) => {
        if (error.name !== "AbortError") setState({ status: "error", items: [], total: 0, error });
      });
    return () => controller.abort();
  }, [scope, filters]);

  useEffect(() => load(), [load]);

  async function loadMore() {
    setLoadingMore(true);
    try {
      const data = await listQuestions({ scope, ...filters, limit: PAGE_SIZE, offset: state.items.length });
      setState((prev) => ({ ...prev, items: [...prev.items, ...data.items], total: data.total }));
    } catch (error) {
      setState((prev) => ({ ...prev, status: "error", error }));
    } finally {
      setLoadingMore(false);
    }
  }

  function switchScope(next) {
    if (next === scope) return;
    setScope(next);
    setNotice("");
    setState((prev) => ({ ...prev, status: "loading" }));
  }

  function onDeleted(id) {
    setState((prev) => ({ ...prev, items: prev.items.filter((q) => q.id !== id), total: prev.total - 1 }));
  }

  function onCopied() {
    setNotice(t.copied);
  }

  const filtered = Boolean(filters.q || filters.topic || filters.difficulty);
  let body;
  if (state.status === "loading") {
    body = <StateMessage kind="loading" />;
  } else if (state.status === "error") {
    body = <StateMessage kind="error" text={state.error.message} onRetry={load} />;
  } else if (state.items.length === 0) {
    const text = filtered ? t.emptyFiltered : scope === "mine" ? t.emptyMine : t.emptyPublic;
    body = (
      <StateMessage kind="empty" text={text}>
        {scope === "mine" && !filtered && (
          <Link href="/questions/new" className={styles.linkButton}>
            {t.newButton}
          </Link>
        )}
      </StateMessage>
    );
  } else {
    body = (
      <>
        <ul className={styles.list}>
          {state.items.map((q) => (
            <QuestionCard key={q.id} question={q} onDeleted={onDeleted} onCopied={onCopied} />
          ))}
        </ul>
        {state.items.length < state.total && (
          <div className={styles.more}>
            <Button variant="secondary" onClick={loadMore} loading={loadingMore}>
              {strings.common.loadMore}
            </Button>
          </div>
        )}
      </>
    );
  }

  return (
    <div className={styles.page}>
      <header className={styles.header}>
        <div>
          <span className="path-label">{strings.paths.questions}</span>
          <h1 className={styles.title}>{t.title}</h1>
          <p className={styles.subtitle}>{t.subtitle}</p>
        </div>
        <Link href="/questions/new" className={styles.primaryLink}>
          + {t.newButton}
        </Link>
      </header>

      <div className={styles.tabs} role="tablist">
        {[
          ["mine", t.tabMine],
          ["public", t.tabPublic],
        ].map(([value, label]) => (
          <button
            key={value}
            type="button"
            role="tab"
            aria-selected={scope === value}
            className={scope === value ? `${styles.tab} ${styles.tabActive}` : styles.tab}
            onClick={() => switchScope(value)}
          >
            {label}
          </button>
        ))}
      </div>

      <Card className={styles.filters}>
        <FormField
          label={t.searchLabel}
          type="search"
          placeholder={t.searchPlaceholder}
          value={draft.q}
          onChange={(e) => setDraft((d) => ({ ...d, q: e.target.value }))}
          maxLength={200}
        />
        <FormField
          label={t.topicLabel}
          placeholder={t.topicPlaceholder}
          value={draft.topic}
          onChange={(e) => setDraft((d) => ({ ...d, topic: e.target.value }))}
          maxLength={100}
        />
        <FormField
          as="select"
          label={t.difficultyLabel}
          value={draft.difficulty}
          onChange={(e) => setDraft((d) => ({ ...d, difficulty: e.target.value }))}
        >
          <option value="">{t.allDifficulties}</option>
          {Object.entries(strings.difficulty).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </FormField>
      </Card>

      {notice && (
        <p className={styles.notice} role="status">
          {notice}
        </p>
      )}

      {body}
    </div>
  );
}
