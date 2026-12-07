import Button from "@/components/Button/Button";
import strings from "@/lib/strings.uz";
import styles from "./StateMessage.module.css";

// Loading / empty / error block. kind: "loading" | "empty" | "error".
// Loading = skeleton lines + the text; empty / error = a terminal-style line.
export default function StateMessage({ kind, text, onRetry, children }) {
  if (kind === "loading") {
    return (
      <div className={`${styles.box} ${styles.loading}`} role="status">
        <span className={styles.skeleton} aria-hidden="true">
          <span className={styles.line} />
          <span className={styles.line} />
          <span className={`${styles.line} ${styles.lineShort}`} />
        </span>
        <span className={styles.loadingText}>{text || strings.common.loading}</span>
      </div>
    );
  }
  return (
    <div className={kind === "error" ? `${styles.box} ${styles.error}` : styles.box} role={kind === "error" ? "alert" : undefined}>
      <p className={styles.text}>{text}</p>
      {onRetry && (
        <Button variant="secondary" onClick={onRetry}>
          {strings.common.retry}
        </Button>
      )}
      {children}
    </div>
  );
}
