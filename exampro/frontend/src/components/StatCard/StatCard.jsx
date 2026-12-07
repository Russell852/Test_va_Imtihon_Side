import CountUp from "@/components/CountUp/CountUp";
import styles from "./StatCard.module.css";

// Simple line icons (24x24), drawn with currentColor so they follow the theme.
const ICONS = {
  trophy: "M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0V4ZM7 6H4v1a3 3 0 0 0 3 3M17 6h3v1a3 3 0 0 1-3 3",
  star: "m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9L12 3Z",
  check: "M4 4h16v16H4zM8 12l3 3 5-6",
  chart: "M4 20V10M10 20V4M16 20v-7M22 20H2",
  test: "M6 3h9l4 4v14H6zM9 10h7M9 14h7M9 18h4",
  exam: "M4 5h16v15H4zM4 9h16M9 3v4M15 3v4",
  users: "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM2 21a7 7 0 0 1 14 0M17 11a3 3 0 1 0 0-6M19 21a6 6 0 0 0-3-5.2",
  live: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 7v5l3 2",
};

// tone: "primary" | "success" | "warning" | "danger"
export default function StatCard({ icon = "chart", tone = "primary", value, label }) {
  return (
    <div className={styles.card}>
      <span className={`${styles.icon} ${styles[tone]}`} aria-hidden="true">
        <svg viewBox="0 0 24 24">
          <path d={ICONS[icon]} />
        </svg>
      </span>
      <div className={styles.text}>
        <span className={styles.value}>
          <CountUp value={value} />
        </span>
        <span className={styles.label}>{label}</span>
      </div>
    </div>
  );
}
