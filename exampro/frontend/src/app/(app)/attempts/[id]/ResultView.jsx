"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/AuthProvider/AuthProvider";
import Badge from "@/components/Badge/Badge";
import Card from "@/components/Card/Card";
import CountUp from "@/components/CountUp/CountUp";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getAttemptResult } from "@/services/api";
import { verdictTone } from "../../problems/verdict";
import { percentTone } from "../../tests/[id]/take/TakeView";
import styles from "./result.module.css";

const r = strings.result;
const LETTERS = "ABCDEF";

// hidden: exam answers before ends_at (is_correct and explanation are null).
function QuestionResult({ question, index, isTeacher, hidden }) {
  const chosen = question.options.find((o) => o.id === question.selected_option_id);
  return (
    <li className={styles.question}>
      <div className={styles.questionTop}>
        <Badge tone="primary">{strings.attempt.questionNo(index + 1)}</Badge>
        {hidden ? (
          <span className={styles.muted}>{strings.questions.points(question.points)}</span>
        ) : (
          <Badge tone={question.is_correct ? "success" : "danger"}>
            {question.is_correct ? r.correct : r.wrong} •{" "}
            {strings.questions.points(question.is_correct ? question.points : 0)}
          </Badge>
        )}
      </div>
      <p className={styles.questionText}>{question.text}</p>
      <ul className={styles.options}>
        {question.options.map((o, i) => {
          const selected = o.id === question.selected_option_id;
          let tone = o.is_correct ? styles.correct : selected ? styles.wrong : "";
          if (hidden) tone = selected ? styles.selected : "";
          return (
            <li key={o.id} className={`${styles.option} ${tone}`}>
              <span>
                {LETTERS[i]}) {o.text}
              </span>
              <span className={styles.optionTags}>
                {o.id === question.selected_option_id && <span>{isTeacher ? r.studentAnswer : r.yourAnswer}</span>}
                {o.is_correct && <span>✓ {r.correctAnswer}</span>}
              </span>
            </li>
          );
        })}
      </ul>
      {!chosen && <p className={styles.muted}>{r.noAnswer}</p>}
      {question.explanation && (
        <p className={styles.explanation}>
          <strong>{r.explanation}:</strong> {question.explanation}
        </p>
      )}
    </li>
  );
}

// C++ problem of an exam: best submission before the deadline, scaled to the item points.
function ProblemResult({ problem, index, attemptId, isTeacher }) {
  const full = problem.earned === problem.points;
  const tone = full ? "success" : problem.earned > 0 ? "warning" : "danger";
  return (
    <li className={styles.question}>
      <div className={styles.questionTop}>
        <Badge tone="primary">{strings.attempt.problemNo(index + 1)}</Badge>
        <Badge tone={problem.pending && !problem.earned ? "neutral" : tone}>
          {r.problemScore(problem.earned, problem.points)}
        </Badge>
      </div>
      <p className={styles.questionText}>{problem.title}</p>
      <div className={styles.badges}>
        {problem.verdict ? (
          <Badge tone={verdictTone(problem.verdict)}>{strings.submission.verdict[problem.verdict]}</Badge>
        ) : (
          !problem.pending && <span className={styles.muted}>{r.noSubmission}</span>
        )}
        {problem.submission_count > 0 && (
          <span className={styles.muted}>{r.submissionsCount(problem.submission_count)}</span>
        )}
        {problem.best_submission_id && (
          <Link href={`/problems/${problem.id}/submissions/${problem.best_submission_id}`} className={styles.link}>
            {r.viewSubmission}
          </Link>
        )}
        {isTeacher && problem.submission_count > 0 && (
          <Link href={`/problems/${problem.id}/submissions?attempt=${attemptId}`} className={styles.link}>
            {r.allSubmissions}
          </Link>
        )}
      </div>
      {problem.pending && <p className={styles.muted}>{r.pending}</p>}
    </li>
  );
}

function backLink(result, isTeacher) {
  let href = "/practice#tests";
  let text = isTeacher ? strings.tests.teacherTitle : r.backToTests;
  if (result?.exam_id) {
    href = isTeacher ? `/exams/${result.exam_id}/results` : "/practice#exams";
    text = isTeacher ? r.backToExam : r.backToExams;
  } else if (result && isTeacher) {
    href = `/tests/${result.test_id}/results`;
    text = r.backToResults;
  }
  return (
    <Link href={href} className={styles.link}>
      ← {text}
    </Link>
  );
}

export default function ResultView({ id }) {
  const { user } = useAuth();
  const isTeacher = user.role === "teacher";
  const [state, setState] = useState({ status: "loading", result: null, error: null });

  const load = useCallback(() => {
    getAttemptResult(id)
      .then((result) => setState({ status: "ready", result, error: null }))
      .catch((error) => setState({ status: "error", result: null, error }));
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  // Code sent before the deadline is still being judged: the score may still go up.
  const pending = state.result?.pending_submissions ?? 0;
  useEffect(() => {
    if (!pending) return undefined;
    const timer = setTimeout(load, 3000);
    return () => clearTimeout(timer);
  }, [pending, state.result, load]);

  const back = backLink(state.result, isTeacher);

  if (state.status === "loading") return <StateMessage kind="loading" />;
  if (state.status === "error") {
    return (
      <div className={styles.page}>
        {back}
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { result } = state;
  const hidden = result.answers_hidden;
  const correctCount = result.questions.filter((q) => q.is_correct).length;

  return (
    <div className={styles.page}>
      {back}
      <Card className={styles.summary}>
        <div>
          <h1 className={styles.title}>
            {r.title}: {result.title}
          </h1>
          <p className={styles.muted}>
            {isTeacher && `${r.student}: ${result.student_name} • `}
            {strings.attempt.intro.attemptNo(result.attempt_no)} • {r.finishedAt}: {formatDateTime(result.submitted_at)}
          </p>
        </div>
        <div className={styles.stats}>
          <div className={styles.stat}>
            <span className={styles.statValue}>
              <CountUp value={`${result.percent}%`} />
            </span>
            <span className={styles.muted}>{r.percent}</span>
          </div>
          <div className={styles.stat}>
            <span className={styles.statValue}>
              <CountUp value={`${result.score} / ${result.max_score}`} />
            </span>
            <span className={styles.muted}>{r.score}</span>
          </div>
          {!hidden && result.questions.length > 0 && (
            <div className={styles.stat}>
              <span className={styles.statValue}>
                {correctCount} / {result.questions.length}
              </span>
              <span className={styles.muted}>{r.correctCount}</span>
            </div>
          )}
          <div className={styles.badges}>
            {result.passed === null || result.passed === undefined ? (
              <Badge tone={percentTone(result.percent)}>{result.percent}%</Badge>
            ) : (
              <Badge tone={result.passed ? "success" : "danger"}>{result.passed ? r.passed : r.failed}</Badge>
            )}
            <Badge tone={result.status === "expired" ? "warning" : "neutral"}>{r.status[result.status]}</Badge>
          </div>
        </div>
        {!isTeacher && (
          <div className={styles.actions}>
            <Link href="/practice" className={styles.primaryLink}>
              ← {r.toPractice}
            </Link>
            {result.test_id && (
              <Link href={`/tests/${result.test_id}/take`} className={styles.secondaryLink}>
                ↻ {r.retry}
              </Link>
            )}
          </div>
        )}
        {hidden && <p className={styles.muted}>{r.hiddenNote(formatDateTime(result.answers_visible_at))}</p>}
        {pending > 0 && (
          <p className={styles.muted} role="status">
            {r.pendingNote(pending)}
          </p>
        )}
      </Card>

      <ol className={styles.questions}>
        {result.questions.map((q, i) => (
          <QuestionResult key={q.id} question={q} index={i} isTeacher={isTeacher} hidden={hidden} />
        ))}
      </ol>

      {result.problems?.length > 0 && (
        <>
          <h2 className={styles.title}>{r.problems}</h2>
          <ol className={styles.questions}>
            {result.problems.map((p, i) => (
              <ProblemResult key={p.id} problem={p} index={i} attemptId={result.id} isTeacher={isTeacher} />
            ))}
          </ol>
        </>
      )}
    </div>
  );
}
