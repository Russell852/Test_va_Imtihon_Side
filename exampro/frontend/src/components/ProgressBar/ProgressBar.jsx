import styles from "./ProgressBar.module.css";

const MAX_SEGMENTS = 30;

// Segmented bar: one segment per item when there are few (e.g. questions), otherwise 20.
// label is the visible text on the right (optional).
export default function ProgressBar({ value, max, label }) {
  const percent = max > 0 ? Math.min(100, Math.round((value * 100) / max)) : 0;
  const count = max > 0 && max <= MAX_SEGMENTS ? max : 20;
  const filled = Math.round((percent / 100) * count);
  return (
    <div className={styles.wrap}>
      <div
        className={styles.track}
        role="progressbar"
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={value}
        aria-valuetext={label}
      >
        {Array.from({ length: count }, (_, i) => (
          <span
            key={i}
            className={i < filled ? `${styles.segment} ${styles.filled}` : styles.segment}
            // --i: stagger for the fill animation (left to right)
            style={{ "--i": i }}
          />
        ))}
      </div>
      {label && <span className={styles.label}>{label}</span>}
    </div>
  );
}
