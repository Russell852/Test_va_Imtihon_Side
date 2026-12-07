"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/AuthProvider/AuthProvider";
import Badge, { DIFFICULTY_TONE } from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import Icon from "@/components/Icon/Icon";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { listTests } from "@/services/api";
import styles from "./tests.module.css";

const t = strings.tests;
const PAGE_SIZE = 24;

export function visibilityText(test) {
  return test.visibility === "group" ? t.visibilityLabel.group(test.group_name) : t.visibilityLabel[test.visibility];
}

function TeacherRow({ test }) {
  return (
    <Card as="li" className={styles.row}>
      <div className={styles.rowMain}>
        <h2 className={styles.rowTitle}>{test.title}</h2>
        <p className={styles.meta}>
          {t.meta(test.question_count, test.duration_minutes)} • {visibilityText(test)}
        </p>
      </div>
      <Badge tone={test.is_published ? "success" : "neutral"}>{test.is_published ? t.published : t.draft}</Badge>
      <Link href={`/tests/${test.id}/edit`} className={styles.secondaryLink}>
        {t.manage}
      </Link>
    </Card>
  );
}

function StudentCard({ test }) {
  return (
    <Card as="li" className={styles.card}>
      <h2 className={styles.cardTitle}>{test.title}</h2>
      <p className={styles.meta}>
        {t.author}: {test.owner_name}
      </p>
      {test.description && <p className={styles.description}>{test.description}</p>}
      <p className={styles.meta}>{t.meta(test.question_count, test.duration_minutes)}</p>
      <div>
        <Badge tone={DIFFICULTY_TONE[test.difficulty]}>{strings.difficulty[test.difficulty]}</Badge>
      </div>
      <Link href={`/tests/${test.id}/take`} className={styles.primaryLink}>
        {t.start} →
      </Link>
    </Card>
  );
}

// "Testlar" block of the Mashg'ulotlar page; q / difficulty come from its filter bar.
export default function TestsSection({ q = "", difficulty = "" }) {
  const { user } = useAuth();
  const isTeacher = user.role === "teacher";
  const [state, setState] = useState({ status: "loading", items: [], total: 0, error: null });
  const [loadingMore, setLoadingMore] = useState(false);

  const filtered = Boolean(q || difficulty);

  const load = useCallback(() => {
    listTests({ q, difficulty, limit: PAGE_SIZE })
      .then((data) => setState({ status: "ready", items: data.items, total: data.total, error: null }))
      .catch((error) => setState({ status: "error", items: [], total: 0, error }));
  }, [q, difficulty]);

  useEffect(() => {
    load();
  }, [load]);

  async function loadMore() {
    setLoadingMore(true);
    try {
      const data = await listTests({ q, difficulty, limit: PAGE_SIZE, offset: state.items.length });
      setState((prev) => ({ ...prev, items: [...prev.items, ...data.items], total: data.total }));
    } catch (error) {
      setState((prev) => ({ ...prev, status: "error", error }));
    } finally {
      setLoadingMore(false);
    }
  }

  let body;
  if (state.status === "loading") body = <StateMessage kind="loading" />;
  else if (state.status === "error") body = <StateMessage kind="error" text={state.error.message} onRetry={load} />;
  else if (state.items.length === 0)
    body = (
      <StateMessage kind="empty" text={filtered ? strings.practice.noMatch : isTeacher ? t.emptyTeacher : t.emptyStudent}>
        {isTeacher && !filtered && (
          <Link href="/tests/new" className={styles.primaryLink}>
            {t.newButton}
          </Link>
        )}
      </StateMessage>
    );
  else
    body = (
      <>
        <ul className={isTeacher ? styles.rows : styles.grid}>
          {state.items.map((test) =>
            isTeacher ? <TeacherRow key={test.id} test={test} /> : <StudentCard key={test.id} test={test} />,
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
    <section id="tests" className={styles.section} aria-labelledby="tests-title">
      <header className={styles.sectionHead}>
        <h2 id="tests-title" className={styles.sectionTitle}>
          <Icon name="test" className={styles.sectionIcon} />
          {strings.practice.testsTitle}
          {state.status === "ready" && <span className={styles.count}>{state.total}</span>}
        </h2>
        {isTeacher && (
          <Link href="/tests/new" className={styles.secondaryLink}>
            + {t.newButton}
          </Link>
        )}
      </header>
      {body}
    </section>
  );
}
