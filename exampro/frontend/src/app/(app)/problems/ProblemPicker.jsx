"use client";

import { useCallback, useEffect, useState } from "react";
import Badge, { DIFFICULTY_TONE } from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { listProblems } from "@/services/api";
import styles from "../tests/[id]/edit/test-editor.module.css";

const e = strings.exams.editor;

// Teacher's own C++ problems that are not in the exam yet (exam editor).
export default function ProblemPicker({ excludeIds, busy, onAdd }) {
  const [state, setState] = useState({ status: "loading", items: [], error: null });

  const load = useCallback(() => {
    const controller = new AbortController();
    listProblems({ scope: "mine", limit: 100 }, { signal: controller.signal })
      .then((data) => setState({ status: "ready", items: data.items, error: null }))
      .catch((error) => {
        if (error.name !== "AbortError") setState({ status: "error", items: [], error });
      });
    return () => controller.abort();
  }, []);

  useEffect(() => load(), [load]);

  const available = state.items.filter((p) => !excludeIds.includes(p.id));
  if (state.status === "loading") return <StateMessage kind="loading" />;
  if (state.status === "error") return <StateMessage kind="error" text={state.error.message} onRetry={load} />;
  if (available.length === 0) return <StateMessage kind="empty" text={e.problemBankEmpty} />;
  return (
    <ul className={styles.bankList}>
      {available.map((p) => (
        <li key={p.id} className={styles.bankRow}>
          <div className={styles.questionMain}>
            <p className={styles.questionText}>{p.title}</p>
            <div className={styles.badges}>
              <Badge tone={DIFFICULTY_TONE[p.difficulty]}>{strings.difficulty[p.difficulty]}</Badge>
              {p.topic && <Badge tone="primary">{p.topic}</Badge>}
              <span className={styles.muted}>{strings.problems.meta(p.test_count, p.total_points)}</span>
            </div>
          </div>
          <Button variant="secondary" onClick={() => onAdd(p.id)} disabled={busy || p.test_count === 0}>
            + {strings.tests.editor.add}
          </Button>
        </li>
      ))}
    </ul>
  );
}
