"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge, { DIFFICULTY_TONE } from "@/components/Badge/Badge";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { listProblems, listTests } from "@/services/api";
import styles from "./student-home.module.css";

const h = strings.home;
const COUNT = 4;

// First items of the same lists the Mashg'ulotlar page shows (same API, limit 4).
function usePreview(fetchList) {
  const [state, setState] = useState({ status: "loading", items: [], error: null });
  const load = useCallback(() => {
    fetchList({ limit: COUNT })
      .then((data) => setState({ status: "ready", items: data.items.slice(0, COUNT), error: null }))
      .catch((error) => setState({ status: "error", items: [], error }));
  }, [fetchList]);
  useEffect(() => {
    load();
  }, [load]);
  const retry = () => {
    setState((prev) => ({ ...prev, status: "loading" }));
    load();
  };
  return [state, retry];
}

function Section({ id, title, allHref, state, onRetry, emptyText, renderItem }) {
  let body;
  if (state.status === "loading") body = <StateMessage kind="loading" />;
  else if (state.status === "error") body = <StateMessage kind="error" text={state.error.message} onRetry={onRetry} />;
  else if (state.items.length === 0) body = <StateMessage kind="empty" text={emptyText} />;
  else body = <ul className={styles.practiceGrid}>{state.items.map(renderItem)}</ul>;

  return (
    <section className={styles.practice} aria-labelledby={id}>
      <div className={styles.sectionHead}>
        <h2 id={id} className="mono-label">
          {title}
        </h2>
        <Link href={allHref} className={styles.link}>
          {h.seeAll} →
        </Link>
      </div>
      {body}
    </section>
  );
}

function PracticeCard({ href, title, meta, difficulty }) {
  return (
    <Card as="li" className={styles.item}>
      <h3 className={styles.itemTitle}>{title}</h3>
      <div className={styles.itemMeta}>
        <Badge tone={DIFFICULTY_TONE[difficulty]}>{strings.difficulty[difficulty]}</Badge>
        <span className={styles.muted}>{meta}</span>
      </div>
      <Link href={href} className={styles.itemLink}>
        {h.open} →
      </Link>
    </Card>
  );
}

export default function HomePractice() {
  const [problems, retryProblems] = usePreview(listProblems);
  const [tests, retryTests] = usePreview(listTests);

  return (
    <>
      <Section
        id="home-problems"
        title={h.practiceProblems}
        allHref="/practice#problems"
        state={problems}
        onRetry={retryProblems}
        emptyText={h.problemsEmpty}
        renderItem={(p) => (
          <PracticeCard
            key={p.id}
            href={`/problems/${p.id}`}
            title={p.title}
            meta={strings.problems.meta(p.test_count, p.total_points)}
            difficulty={p.difficulty}
          />
        )}
      />
      <Section
        id="home-tests"
        title={h.practiceTests}
        allHref="/practice#tests"
        state={tests}
        onRetry={retryTests}
        emptyText={h.testsEmpty}
        renderItem={(t) => (
          <PracticeCard
            key={t.id}
            href={`/tests/${t.id}/take`}
            title={t.title}
            meta={h.testMeta(t.question_count, t.duration_minutes)}
            difficulty={t.difficulty}
          />
        )}
      />
    </>
  );
}
