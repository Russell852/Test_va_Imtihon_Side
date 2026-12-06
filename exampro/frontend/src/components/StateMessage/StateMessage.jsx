import Button from "@/components/Button/Button";
import strings from "@/lib/strings.uz";
import styles from "./StateMessage.module.css";

// Loading / empty / error block. kind: "loading" | "empty" | "error".
export default function StateMessage({ kind, text, onRetry, children }) {
  if (kind === "loading") {
    return (
      <div className={styles.box} role="status">
        <span className={styles.spinner} aria-hidden="true" />
        {text || strings.common.loading}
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
