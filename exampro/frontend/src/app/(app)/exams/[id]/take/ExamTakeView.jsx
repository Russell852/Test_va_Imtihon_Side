"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import { requestFullscreen } from "@/lib/useProctor";
import { getExam, listMyAttempts, startExamAttempt } from "@/services/api";
import AttemptRunner from "../../../tests/[id]/take/AttemptRunner";
import styles from "../../../tests/[id]/take/take.module.css";
import { STATUS_TONE, countdownText, liveStatus } from "../../examStatus";
import examStyles from "../../exams.module.css";

const x = strings.exams;
const k = x.take;

// Intro (rules, status, attempts), then the attempt in fullscreen with anti-cheat on.
export default function ExamTakeView({ examId }) {
  const hydrated = useHydrated();
  const [state, setState] = useState({ status: "loading", exam: null, history: [], offsetMs: 0, error: null });
  const [attempt, setAttempt] = useState(null);
  const [starting, setStarting] = useState(false);
  const [startError, setStartError] = useState("");
  const [, setTick] = useState(0);

  const load = useCallback(() => {
    Promise.all([getExam(examId), listMyAttempts({ exam_id: examId, limit: 20 })])
      .then(([exam, history]) =>
        setState({
          status: "ready",
          exam,
          history: history.items,
          offsetMs: new Date(exam.server_now).getTime() - Date.now(),
          error: null,
        }),
      )
      .catch((error) => setState({ status: "error", exam: null, history: [], offsetMs: 0, error }));
  }, [examId]);

  // A kept-alive page is hidden on leave and shown again later: always come back to the intro.
  useEffect(() => {
    load();
    return () => {
      setAttempt(null);
      setStartError("");
      setState({ status: "loading", exam: null, history: [], offsetMs: 0, error: null });
    };
  }, [load]);

  // Keep status and countdown current while the intro is open.
  useEffect(() => {
    const id = setInterval(() => setTick((n) => n + 1), 15000);
    return () => clearInterval(id);
  }, []);

  async function begin() {
    setStarting(true);
    setStartError("");
    // Must run inside the click handler (browsers allow fullscreen only on a user gesture).
    requestFullscreen();
    try {
      setAttempt({ data: await startExamAttempt(examId), loadedAt: Date.now() });
    } catch (err) {
      setStartError(err.message);
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      load();
    } finally {
      setStarting(false);
    }
  }

  const back = (
    <Link href="/practice#exams" className={styles.back}>
      ← {k.back}
    </Link>
  );

  if (attempt) return <AttemptRunner attempt={attempt.data} loadedAt={attempt.loadedAt} />;
  if (state.status === "loading") return <StateMessage kind="loading" />;
  if (state.status === "error") {
    return (
      <div className={styles.introPage}>
        {back}
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { exam, history, offsetMs } = state;
  const my = exam.my;
  const status = liveStatus(exam, offsetMs);
  const unfinished = history.find((h) => h.status === "in_progress");
  const finished = history.filter((h) => h.status !== "in_progress");
  const attemptsLeft = my.attempts_used < my.attempts_allowed;
  const canStart = status === "open" && (unfinished || attemptsLeft);
  let blocked = "";
  if (!unfinished) {
    if (status === "scheduled") blocked = k.notStarted;
    else if (status === "closed") blocked = k.closed;
    else if (!attemptsLeft) blocked = k.noAttemptsLeft;
  }
  const countdown = countdownText(exam, offsetMs);

  return (
    <div className={styles.introPage}>
      {back}
      <Card className={styles.intro}>
        <div className={examStyles.cardTop}>
          <h1 className={styles.introTitle}>{exam.title}</h1>
          <Badge tone={STATUS_TONE[status]}>{x.status[status]}</Badge>
        </div>
        <p className={styles.muted}>
          {strings.tests.author}: {exam.owner_name} • {x.group(exam.group_name)}
        </p>
        {exam.description && <p className={styles.description}>{exam.description}</p>}
        <div className={styles.introMeta}>
          <span className={styles.muted}>{x.window(formatDateTime(exam.starts_at), formatDateTime(exam.ends_at))}</span>
          <span className={styles.muted}>{x.meta(exam.question_count, exam.duration_minutes)}</span>
          <span className={styles.muted}>{x.passMark(exam.pass_percent)}</span>
          <span className={styles.muted}>{x.attempts(my.attempts_used, my.attempts_allowed)}</span>
        </div>
        {countdown && <p className={examStyles.countdown}>{countdown}</p>}

        <h2 className={styles.sectionTitle}>{k.rulesTitle}</h2>
        <ul className={examStyles.rules}>
          {k.rules.map((rule) => (
            <li key={rule}>{rule}</li>
          ))}
        </ul>

        {unfinished && <p className={styles.muted}>{k.resumeNote}</p>}
        {blocked && <p className={styles.warningBox}>{blocked}</p>}
        {startError && (
          <p className={styles.error} role="alert">
            {startError}
          </p>
        )}
        {canStart && (
          <div>
            <Button onClick={begin} loading={starting} disabled={!hydrated}>
              {unfinished ? k.resume : k.start} →
            </Button>
          </div>
        )}
      </Card>

      {finished.length > 0 && (
        <Card>
          <h2 className={styles.sectionTitle}>{k.history}</h2>
          <ul className={styles.history}>
            {finished.map((h) => (
              <li key={h.id} className={styles.historyRow}>
                <span className={styles.historyName}>{strings.attempt.intro.attemptNo(h.attempt_no)}</span>
                <span className={styles.muted}>{formatDateTime(h.submitted_at)}</span>
                <span className={styles.muted}>
                  {h.score} / {h.max_score}
                </span>
                <Badge tone={h.passed ? "success" : "danger"}>
                  {h.percent}% • {h.passed ? x.passed : x.failed}
                </Badge>
                <Link href={`/attempts/${h.id}`} className={styles.textLink}>
                  {k.viewResult}
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
