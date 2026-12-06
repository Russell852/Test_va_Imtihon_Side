import styles from "./ProgressBar.module.css";

// Thin purple bar. label is the visible text on the right (optional).
export default function ProgressBar({ value, max, label }) {
  const percent = max > 0 ? Math.min(100, Math.round((value * 100) / max)) : 0;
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
        <div className={styles.fill} style={{ width: `${percent}%` }} />
      </div>
      {label && <span className={styles.label}>{label}</span>}
    </div>
  );
}
