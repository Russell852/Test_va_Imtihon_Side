"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/AuthProvider/AuthProvider";
import Badge, { DIFFICULTY_TONE } from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import Icon from "@/components/Icon/Icon";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { copyProblem, listProblems } from "@/services/api";
import styles from "./problems.module.css";

const p = strings.problems;
const PAGE_SIZE = 24;

export function visibilityText(problem) {
  return problem.visibility === "group"
    ? p.visibilityLabel.group(problem.group_name)
    : p.visibilityLabel[problem.visibility];
}

function TeacherRow({ problem, onCopy, copying }) {
  return (
    <Card as="li" className={styles.row}>
      <div className={styles.rowMain}>
        <h2 className={styles.rowTitle}>{problem.title}</h2>
        <p className={styles.meta}>
          {p.meta(problem.test_count, problem.total_points)} •{" "}
          {problem.is_mine ? visibilityText(problem) : `${p.author}: ${problem.owner_name}`}
        </p>
      </div>
      <Badge tone={DIFFICULTY_TONE[problem.difficulty]}>{strings.difficulty[problem.difficulty]}</Badge>
      {problem.is_mine ? (
        <>
          <Badge tone={problem.is_published ? "success" : "neutral"}>
            {problem.is_published ? p.published : p.draft}
          </Badge>
          <Link href={`/problems/${problem.id}/edit`} className={styles.secondaryLink}>
            {p.manage}
          </Link>
        </>
      ) : (
        <>
          <Link href={`/problems/${problem.id}`} className={styles.secondaryLink}>
            {p.view}
          </Link>
          <Button variant="secondary" onClick={() => onCopy(problem.id)} loading={copying === problem.id}>
            {p.copy}
          </Button>
        </>
      )}
    </Card>
  );
}

function StudentCard({ problem }) {
  const my = problem.my;
  return (
    <Card as="li" className={styles.card}>
      <h2 className={styles.rowTitle}>{problem.title}</h2>
      <p className={styles.meta}>
        {p.author}: {problem.owner_name}
      </p>
      <p className={styles.meta}>{p.meta(problem.test_count, problem.total_points)}</p>
      <div className={styles.badges}>
        <Badge tone={DIFFICULTY_TONE[problem.difficulty]}>{strings.difficulty[problem.difficulty]}</Badge>
        {problem.topic && <Badge tone="primary">{problem.topic}</Badge>}
        {my?.solved && <Badge tone="success">✓ {p.solved}</Badge>}
        {my && !my.solved && my.best_max_score && (
          <Badge tone="warning">{p.tried(my.best_score, my.best_max_score)}</Badge>
        )}
      </div>
      <Link href={`/problems/${problem.id}`} className={styles.primaryLink}>
        {p.solve} →
      </Link>
    </Card>
  );
}

// "C++ masalalar" block of the Mashg'ulotlar page; q / difficulty come from its filter bar.
export default function ProblemsSection({ q = "", difficulty = "" }) {
  const { user } = useAuth();
  const router = useRouter();
  const isTeacher = user.role === "teacher";
  const [scope, setScope] = useState("mine");
  const [state, setState] = useState({ status: "loading", items: [], total: 0, error: null });
  const [loadingMore, setLoadingMore] = useState(false);
  const [copying, setCopying] = useState(null);
  const [error, setError] = useState("");

  const filtered = Boolean(q || difficulty);
  const params = useCallback(
    (offset = 0) => ({ scope, q, difficulty, limit: PAGE_SIZE, offset }),
    [scope, q, difficulty],
  );

  const load = useCallback(() => {
    setState((prev) => ({ ...prev, status: "loading" }));
    listProblems(params())
      .then((data) => setState({ status: "ready", items: data.items, total: data.total, error: null }))
      .catch((err) => setState({ status: "error", items: [], total: 0, error: err }));
  }, [params]);

  useEffect(() => {
    load();
  }, [load]);

  async function loadMore() {
    setLoadingMore(true);
    try {
      const data = await listProblems(params(state.items.length));
      setState((prev) => ({ ...prev, items: [...prev.items, ...data.items], total: data.total }));
    } catch (err) {
      setState((prev) => ({ ...prev, status: "error", error: err }));
    } finally {
      setLoadingMore(false);
    }
  }

  async function copy(id) {
    setCopying(id);
    setError("");
    try {
      const created = await copyProblem(id);
      router.push(`/problems/${created.id}/edit`);
    } catch (err) {
      setError(err.message);
      setCopying(null);
    }
  }

  let emptyText = p.emptyStudent;
  if (isTeacher) emptyText = scope === "mine" ? p.emptyTeacher : p.emptyPublic;
  if (filtered) emptyText = strings.practice.noMatch;

  let body;
  if (state.status === "loading") body = <StateMessage kind="loading" />;
  else if (state.status === "error") body = <StateMessage kind="error" text={state.error.message} onRetry={load} />;
  else if (state.items.length === 0)
    body = (
      <StateMessage kind="empty" text={emptyText}>
        {isTeacher && scope === "mine" && !filtered && (
          <Link href="/problems/new" className={styles.primaryLink}>
            {p.newButton}
          </Link>
        )}
      </StateMessage>
    );
  else
    body = (
      <>
        <ul className={isTeacher ? styles.rows : styles.grid}>
          {state.items.map((problem) =>
            isTeacher ? (
              <TeacherRow key={problem.id} problem={problem} onCopy={copy} copying={copying} />
            ) : (
              <StudentCard key={problem.id} problem={problem} />
            ),
          )}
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

  return (
    <section id="problems" className={styles.section} aria-labelledby="problems-title">
      <header className={styles.sectionHead}>
        <h2 id="problems-title" className={styles.sectionTitle}>
          <Icon name="code" className={styles.sectionIcon} />
          {strings.practice.problemsTitle}
          {state.status === "ready" && <span className={styles.count}>{state.total}</span>}
        </h2>
        {isTeacher && (
          <Link href="/problems/new" className={styles.secondaryLink}>
            + {p.newButton}
          </Link>
        )}
      </header>
      {isTeacher && (
        <div className={styles.tabs} role="tablist">
          {[
            ["mine", p.tabMine],
            ["public", p.tabPublic],
          ].map(([value, label]) => (
            <button
              key={value}
              type="button"
              role="tab"
              aria-selected={scope === value}
              className={scope === value ? `${styles.tab} ${styles.tabActive}` : styles.tab}
              onClick={() => setScope(value)}
            >
              {label}
            </button>
          ))}
        </div>
      )}
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
      {body}
    </section>
  );
}
