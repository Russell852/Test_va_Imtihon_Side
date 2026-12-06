import Badge from "@/components/Badge/Badge";
import strings from "@/lib/strings.uz";
import { stateText, verdictTone } from "./verdict";
import styles from "./problems.module.css";

const s = strings.submission;

// Verdict, score and per-test results of one submission. Hidden tests show only
// their number and verdict (the API never sends their data).
export default function SubmissionResult({ sub }) {
  const done = sub.status === "done";
  return (
    <div className={styles.result} aria-live="polite">
      <div className={styles.resultTop}>
        {done ? (
          <Badge tone={verdictTone(sub.verdict)}>{stateText(sub)}</Badge>
        ) : (
          <span className={styles.pending}>
            <span className={styles.spinner} aria-hidden="true" />
            {stateText(sub)}
          </span>
        )}
        {done && sub.verdict !== "cancelled" && sub.verdict !== "compile_error" && sub.total_count > 0 && (
          <>
            <span className={styles.muted}>{s.passed(sub.passed_count, sub.total_count)}</span>
            <span className={styles.muted}>{s.score(sub.score ?? 0, sub.max_score ?? 0)}</span>
            <span className={styles.muted}>{s.usage(sub.time_ms, sub.memory_kb)}</span>
          </>
        )}
      </div>

      {sub.compile_output && (
        <details className={styles.details} open={sub.verdict === "compile_error"}>
          <summary>{s.compileOutput}</summary>
          <pre className={styles.pre}>{sub.compile_output}</pre>
        </details>
      )}

      {sub.results?.length > 0 && (
        <>
          <ul className={styles.testGrid}>
            {sub.results.map((r) => (
              <li key={r.position} className={styles.testCell}>
                <span>{s.testRow(r.position, r.is_sample)}</span>
                <Badge tone={verdictTone(r.verdict)}>{s.verdict[r.verdict]}</Badge>
              </li>
            ))}
          </ul>
          <p className={styles.muted}>{s.hiddenNote}</p>
        </>
      )}
      {done && sub.verdict === "cancelled" && <p className={styles.muted}>{s.stopped}</p>}
      {done && sub.verdict !== "accepted" && sub.verdict !== "cancelled" && (
        <p className={styles.muted}>{s.retryNote}</p>
      )}
    </div>
  );
}
