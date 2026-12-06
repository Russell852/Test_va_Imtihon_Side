"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge, { DIFFICULTY_TONE } from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import { getTest, listMyAttempts, startAttempt } from "@/services/api";
import AttemptRunner from "./AttemptRunner";
import styles from "./take.module.css";

const a = strings.attempt;

export function percentTone(percent) {
  if (percent === null || percent === undefined) return "neutral";
  return percent >= 60 ? "success" : "danger";
}

// Intro (start / resume + history), then the attempt itself.
export default function TakeView({ testId }) {
  const hydrated = useHydrated();
  const [state, setState] = useState({ status: "loading", test: null, history: [], error: null });
  const [attempt, setAttempt] = useState(null);
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState("");

  const load = useCallback(() => {
    Promise.all([getTest(testId), listMyAttempts({ test_id: testId, limit: 20 })])
      .then(([test, history]) => setState({ status: "ready", test, history: history.items, error: null }))
      .catch((error) => setState({ status: "error", test: null, history: [], error }));
  }, [testId]);

  // A kept-alive page is hidden on leave (cleanup) and shown again later (effect):
  // always come back to a fresh intro, never to an old attempt screen.
  useEffect(() => {
    load();
    return () => {
      setAttempt(null);
      setStartError("");
      setState({ status: "loading", test: null, history: [], error: null });
    };
  }, [load]);

  async function begin() {
    setStarting(true);
    setStartError("");
    try {
      setAttempt({ data: await startAttempt(testId), loadedAt: Date.now() });
    } catch (err) {
      setStartError(err.message);
    } finally {
      setStarting(false);
    }
  }

  if (attempt) return <AttemptRunner attempt={attempt.data} loadedAt={attempt.loadedAt} />;
  if (state.status === "loading") return <StateMessage kind="loading" />;
  if (state.status === "error") {
    return (
      <div className={styles.introPage}>
        <Link href="/practice#tests" className={styles.back}>
          ← {strings.result.backToTests}
        </Link>
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { test, history } = state;
  const unfinished = history.find((h) => h.status === "in_progress");
  const finished = history.filter((h) => h.status !== "in_progress");

  return (
    <div className={styles.introPage}>
      <Link href="/practice#tests" className={styles.back}>
        ← {strings.result.backToTests}
      </Link>
      <Card className={styles.intro}>
        <h1 className={styles.introTitle}>{test.title}</h1>
        <p className={styles.muted}>
          {strings.tests.author}: {test.owner_name}
        </p>
        {test.description && <p className={styles.description}>{test.description}</p>}
        <div className={styles.introMeta}>
          <Badge tone={DIFFICULTY_TONE[test.difficulty]}>{strings.difficulty[test.difficulty]}</Badge>
          <span className={styles.muted}>{strings.tests.meta(test.question_count, test.duration_minutes)}</span>
        </div>
        <p className={styles.muted}>{unfinished ? a.intro.resumeNote : a.intro.rules}</p>
        {startError && (
          <p className={styles.error} role="alert">
            {startError}
          </p>
        )}
        <div>
          <Button onClick={begin} loading={starting} disabled={!hydrated}>
            {unfinished ? a.intro.resume : a.intro.start} →
          </Button>
        </div>
      </Card>

      <Card>
        <h2 className={styles.sectionTitle}>{a.intro.history}</h2>
        {finished.length === 0 ? (
          <p className={styles.muted}>{a.intro.noHistory}</p>
        ) : (
          <ul className={styles.history}>
            {finished.map((h) => (
              <li key={h.id} className={styles.historyRow}>
                <span className={styles.historyName}>{a.intro.attemptNo(h.attempt_no)}</span>
                <span className={styles.muted}>{formatDateTime(h.submitted_at)}</span>
                <span className={styles.muted}>
                  {h.score} / {h.max_score}
                </span>
                <Badge tone={percentTone(h.percent)}>{h.percent}%</Badge>
                <Link href={`/attempts/${h.id}`} className={styles.textLink}>
                  {a.intro.view}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
