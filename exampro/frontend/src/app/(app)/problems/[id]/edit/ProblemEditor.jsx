"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Badge from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { deleteProblem, getProblem, setTestCases, updateProblem } from "@/services/api";
import ProblemSettingsForm from "../../ProblemSettingsForm";
import ProblemStatement from "../../ProblemStatement";
import { visibilityText } from "../../ProblemsSection";
import TestCasesEditor from "./TestCasesEditor";
import styles from "../../problems.module.css";

const p = strings.problems;
const e = p.editor;

function settingsOf(problem) {
  return {
    title: problem.title,
    statement: problem.statement,
    topic: problem.topic,
    difficulty: problem.difficulty,
    time_limit_ms: problem.time_limit_ms,
    memory_limit_mb: problem.memory_limit_mb,
    starter_code: problem.starter_code,
    visibility: problem.visibility,
    group_id: problem.group_id,
    is_published: problem.is_published,
  };
}

export default function ProblemEditor({ id }) {
  const router = useRouter();
  const [state, setState] = useState({ status: "loading", problem: null, error: null });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  // Remount the tests editor after a save so it starts from the server's copy.
  const [testsKey, setTestsKey] = useState(0);

  const load = useCallback(() => {
    getProblem(id)
      .then((problem) => {
        // Someone else's public problem: read-only page.
        if (!problem.is_mine) router.replace(`/problems/${problem.id}`);
        else setState({ status: "ready", problem, error: null });
      })
      .catch((err) => setState({ status: "error", problem: null, error: err }));
  }, [id, router]);

  useEffect(() => {
    load();
  }, [load]);

  const setProblem = (problem) => setState({ status: "ready", problem, error: null });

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
      <div className={`${styles.page} ${styles.narrow}`}>
        <Link href="/practice#problems" className={styles.back}>
          ← {p.teacherTitle}
        </Link>
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { problem } = state;

  const togglePublish = () =>
    run(async () =>
      setProblem(await updateProblem(problem.id, { ...settingsOf(problem), is_published: !problem.is_published })),
    );
  const remove = () => {
    if (!window.confirm(e.deleteConfirm)) return;
    run(async () => {
      await deleteProblem(problem.id);
      router.push("/practice#problems");
    });
  };

  return (
    <div className={`${styles.page} ${styles.narrow}`}>
      <Link href="/practice#problems" className={styles.back}>
        ← {p.teacherTitle}
      </Link>

      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>{problem.title}</h1>
          <p className={styles.muted}>
            {p.meta(problem.test_count, problem.total_points)} • {visibilityText(problem)}
          </p>
        </div>
        <div className={styles.badges}>
          <Badge tone={problem.is_published ? "success" : "neutral"}>
            {problem.is_published ? p.published : p.draft}
          </Badge>
          <Link href={`/problems/${problem.id}/submissions`} className={styles.link}>
            {p.submissionsLink}
          </Link>
          <Button variant={problem.is_published ? "ghost" : "primary"} onClick={togglePublish} disabled={busy}>
            {problem.is_published ? e.unpublish : e.publish}
          </Button>
        </div>
      </header>
      <p className={styles.muted}>{problem.is_published ? e.publishedNote : e.draftNote}</p>

      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      <Card>
        <h2 className={styles.sectionTitle}>{e.settings}</h2>
        <ProblemSettingsForm
          key={problem.id}
          problem={problem}
          submitLabel={strings.common.save}
          onSubmit={async (data) =>
            setProblem(await updateProblem(problem.id, { ...data, is_published: problem.is_published }))
          }
        />
      </Card>

      <Card>
        <h2 className={styles.sectionTitle}>{e.tests}</h2>
        {problem.has_submissions && <p className={styles.muted}>{e.submissionsNote}</p>}
        <TestCasesEditor
          key={testsKey}
          initial={problem.test_cases}
          onSave={async (tests) => {
            setProblem(await setTestCases(problem.id, tests));
            setTestsKey((k) => k + 1);
          }}
        />
      </Card>

      <Card>
        <h2 className={styles.sectionTitle}>{e.preview}</h2>
        <ProblemStatement problem={problem} />
      </Card>

      <div className={styles.dangerZone}>
        <Button variant="ghost" onClick={remove} disabled={busy}>
          {e.deleteProblem}
        </Button>
      </div>
    </div>
  );
}
