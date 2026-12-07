import StatCard from "@/components/StatCard/StatCard";
import strings from "@/lib/strings.uz";
import styles from "./home.module.css";

const s = strings.stats;

export function pct(value) {
  return value === null ? "—" : `${value}%`;
}

// Student summary cards (dashboard and results pages).
export default function StatsRow({ stats }) {
  return (
    <div className={styles.stats}>
      <StatCard icon="trophy" tone="warning" value={stats.completed} label={s.completed} />
      <StatCard icon="star" tone="warning" value={pct(stats.average_percent)} label={s.average} />
      <StatCard icon="check" tone="success" value={pct(stats.passed_percent)} label={s.passed} />
      <StatCard icon="chart" tone="primary" value={pct(stats.best_percent)} label={s.best} />
    </div>
  );
}
