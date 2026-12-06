import styles from "./Badge.module.css";

// tone: "success" | "warning" | "danger" | "primary" | "neutral"
export default function Badge({ tone = "neutral", children }) {
  return <span className={`${styles.badge} ${styles[tone]}`}>{children}</span>;
}

// Oson / O'rtacha / Qiyin -> green / orange / red, as in the design.
export const DIFFICULTY_TONE = { easy: "success", medium: "warning", hard: "danger" };
