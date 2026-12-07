"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import Badge from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import Icon from "@/components/Icon/Icon";
import ProgressBar from "@/components/ProgressBar/ProgressBar";
import QuestionNav from "@/components/QuestionNav/QuestionNav";
import Timer from "@/components/Timer/Timer";
import strings from "@/lib/strings.uz";
import { useAutosave } from "@/lib/useAutosave";
import { requestFullscreen, useProctor } from "@/lib/useProctor";
import { submitAttempt } from "@/services/api";
import ProblemSolver from "../../../problems/ProblemSolver";
import ProblemStatement from "../../../problems/ProblemStatement";
import styles from "./take.module.css";

const a = strings.attempt;
const LETTERS = "ABCDEF";

// The running attempt of a practice test or an exam (attempt.exam_id set: anti-cheat on).
// Exams may also have C++ problems (attempt.problems): they follow the questions.
// Time comes from the server: offset = server_now - local time at load.
export default function AttemptRunner({ attempt, loadedAt }) {
  const isExam = Boolean(attempt.exam_id);
  const router = useRouter();
  const questions = attempt.questions;
  const problems = useMemo(() => attempt.problems ?? [], [attempt.problems]);
  const total = questions.length + problems.length;
  const [current, setCurrent] = useState(0);
  // Per problem: editor code (null = not loaded) and the latest submission state.
  const [codes, setCodes] = useState(() => Object.fromEntries(problems.map((p) => [p.id, null])));
  const [lastSubs, setLastSubs] = useState(() =>
    Object.fromEntries(problems.map((p) => [p.id, p.last_submission ?? null])),
  );
  const [answers, setAnswers] = useState(() => ({ ...attempt.answers }));
  const [finishing, setFinishing] = useState(false);
  const [timeUp, setTimeUp] = useState(false);
  const [error, setError] = useState("");
  const done = useRef(false);

  const offsetMs = useMemo(() => new Date(attempt.server_now).getTime() - loadedAt, [attempt.server_now, loadedAt]);

  const goToResult = useCallback(() => {
    done.current = true;
    router.replace(`/attempts/${attempt.id}`);
  }, [router, attempt.id]);

  // The server closed the attempt (time is up or already submitted): show the result.
  const finishOnServer = useCallback(async () => {
    try {
      await submitAttempt(attempt.id);
      goToResult();
    } catch (err) {
      setError(err.message);
      setFinishing(false);
    }
  }, [attempt.id, goToResult]);

  const autosave = useAutosave(attempt.id, finishOnServer);
  const proctor = useProctor(attempt.id, isExam && attempt.status === "in_progress" && !finishing);

  useEffect(() => {
    if (attempt.status !== "in_progress") goToResult();
  }, [attempt.status, goToResult]);

  // Warn before closing the tab while answers are not saved yet.
  useEffect(() => {
    const handler = (event) => {
      if (!done.current && autosave.hasUnsaved()) {
        event.preventDefault();
        event.returnValue = a.leaveWarning;
      }
    };
    window.addEventListener("beforeunload", handler);
    return () => window.removeEventListener("beforeunload", handler);
  }, [autosave]);

  function choose(questionId, optionId) {
    setAnswers((prev) => ({ ...prev, [questionId]: optionId }));
    autosave.queue(questionId, optionId);
  }

  async function finish({ ask }) {
    if (finishing) return;
    const unanswered = questions.filter((q) => !answers[q.id]).length + problems.filter((p) => !lastSubs[p.id]).length;
    const pending = problems.filter((p) => lastSubs[p.id] && lastSubs[p.id].status !== "done").length;
    const message = pending
      ? `${a.problemsPending(pending)}

${a.confirmFinish(unanswered)}`
      : a.confirmFinish(unanswered);
    if (ask && !window.confirm(message)) return;
    setFinishing(true);
    setError("");
    await autosave.flush();
    await finishOnServer();
    if (isExam && document.fullscreenElement) document.exitFullscreen().catch(() => {});
  }

  const finishRef = useRef(finish);
  useEffect(() => {
    finishRef.current = finish;
  });
  const onExpire = useCallback(() => {
    setTimeUp(true);
    finishRef.current({ ask: false });
  }, []);

  const isProblem = current >= questions.length;
  const question = isProblem ? null : questions[current];
  const problem = isProblem ? problems[current - questions.length] : null;
  const answeredFlags = [
    ...questions.map((q) => Boolean(answers[q.id])),
    ...problems.map((p) => Boolean(lastSubs[p.id])),
  ];
  const answeredCount = answeredFlags.filter(Boolean).length;
  const saveText = { saving: a.saving, saved: a.saved, error: a.saveFailed }[autosave.status];

  return (
    <div className={styles.page}>
      <Card className={styles.header}>
        <div className={styles.headerTop}>
          <div className={styles.headerTitle}>
            <span className={styles.titleIcon} aria-hidden="true">
              <Icon name={isExam ? "exam" : "test"} />
            </span>
            <div>
              <h1 className={styles.title}>{attempt.title}</h1>
              <p className={styles.muted}>{a.subtitle}</p>
            </div>
          </div>
          {attempt.deadline_at ? (
            <Timer deadlineAt={attempt.deadline_at} offsetMs={offsetMs} onExpire={onExpire} />
          ) : (
            <span className={styles.muted}>{a.untimed}</span>
          )}
        </div>
        <ProgressBar value={current + 1} max={total} label={a.progress(current + 1, total)} />
      </Card>

      {isExam && (proctor.warning || !proctor.fullscreen) && (
        <div className={styles.warningBox} role="alert">
          <span>{strings.proctor.warning}</span>
          {!proctor.fullscreen && (
            <Button
              variant="secondary"
              onClick={() => {
                proctor.clearWarning();
                requestFullscreen();
              }}
            >
              {strings.proctor.backToFullscreen}
            </Button>
          )}
        </div>
      )}
      {timeUp && (
        <p className={styles.warningBox} role="alert">
          {a.timeUp}
        </p>
      )}
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      <div className={styles.body}>
        {problem ? (
          <Card className={styles.questionCard}>
            <div className={styles.questionTop}>
              <Badge tone="primary">{a.problemNo(current - questions.length + 1)}</Badge>
              <span className={styles.points}>{strings.questions.points(problem.points)}</span>
            </div>
            <h2 className={styles.questionText}>{problem.title}</h2>
            <ProblemStatement problem={problem} />
            <ProblemSolver
              key={problem.id}
              problem={problem}
              attemptId={attempt.id}
              code={codes[problem.id]}
              onCodeChange={(code) => setCodes((prev) => ({ ...prev, [problem.id]: code }))}
              lastSubmissionId={lastSubs[problem.id]?.id ?? null}
              onSubmission={(sub) => setLastSubs((prev) => ({ ...prev, [problem.id]: sub }))}
              disabled={finishing}
            />
          </Card>
        ) : (
          <Card className={styles.questionCard}>
            <div className={styles.questionTop}>
              <Badge tone="primary">{a.questionNo(current + 1)}</Badge>
              <span className={styles.points}>{strings.questions.points(question.points)}</span>
            </div>
            <fieldset className={styles.fieldset} disabled={finishing}>
              <legend className={styles.questionText}>{question.text}</legend>
              {question.options.map((option, index) => {
                const checked = answers[question.id] === option.id;
                return (
                  <label key={option.id} className={`${styles.option} ${checked ? styles.optionChecked : ""}`}>
                    <input
                      type="radio"
                      name={`q-${question.id}`}
                      value={option.id}
                      checked={checked}
                      onChange={() => choose(question.id, option.id)}
                    />
                    <span>
                      {LETTERS[index]}) {option.text}
                    </span>
                  </label>
                );
              })}
            </fieldset>
            <p className={styles.saveStatus} role="status">
              {saveText}
            </p>
          </Card>
        )}

        <Card className={styles.navCard}>
          <h2 className={styles.navTitle}>{a.nav}</h2>
          <QuestionNav current={current} answered={answeredFlags} onSelect={setCurrent} />
          <p className={styles.muted}>{a.answeredCount(answeredCount, total)}</p>
        </Card>
      </div>

      <div className={styles.actions}>
        <Button variant="secondary" onClick={() => setCurrent((i) => i - 1)} disabled={current === 0}>
          ← {a.prev}
        </Button>
        <Button onClick={() => setCurrent((i) => i + 1)} disabled={current === total - 1}>
          {a.next} →
        </Button>
        <Button className={styles.finish} onClick={() => finish({ ask: true })} loading={finishing}>
          ✓ {isExam ? strings.exams.finish : a.finish}
        </Button>
      </div>
    </div>
  );
}
