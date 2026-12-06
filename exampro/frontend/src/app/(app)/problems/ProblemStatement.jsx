import Badge, { DIFFICULTY_TONE } from "@/components/Badge/Badge";
import Markdown from "@/components/Markdown/Markdown";
import strings from "@/lib/strings.uz";
import styles from "./problems.module.css";

const p = strings.problems;

// Statement, limits and sample tests (the only tests a student ever sees).
export default function ProblemStatement({ problem, extra }) {
  return (
    <div className={styles.statement}>
      <div className={styles.badges}>
        <Badge tone={DIFFICULTY_TONE[problem.difficulty]}>{strings.difficulty[problem.difficulty]}</Badge>
        {problem.topic && <Badge tone="primary">{problem.topic}</Badge>}
        <span className={styles.muted}>{p.limits(problem.time_limit_ms, problem.memory_limit_mb)}</span>
        {extra}
      </div>
      <Markdown text={problem.statement} />
      {problem.samples?.length > 0 && (
        <div className={styles.samples}>
          <h3 className={styles.subTitle}>{p.samples}</h3>
          {problem.samples.map((sample, index) => (
            <div key={sample.position} className={styles.sample}>
              <span className={styles.sampleLabel}>{p.sampleNo(index + 1)}</span>
              <div className={styles.sampleGrid}>
                <div>
                  <span className={styles.muted}>{p.input}</span>
                  <pre className={styles.pre}>{sample.input || p.emptyInput}</pre>
                </div>
                <div>
                  <span className={styles.muted}>{p.output}</span>
                  <pre className={styles.pre}>{sample.expected_output}</pre>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
