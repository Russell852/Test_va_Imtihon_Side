import Link from "next/link";
import Badge from "@/components/Badge/Badge";
import { formatDate } from "@/lib/format";
import strings from "@/lib/strings.uz";
import styles from "./student-home.module.css";

const t = strings.results;

// One finished attempt: title, date, percent and pass/fail badge.
export function ResultBadge({ row }) {
  if (row.pending) return <Badge tone="primary">{t.pending}</Badge>;
  if (row.percent === null) return <Badge tone="neutral">—</Badge>;
  return <Badge tone={row.passed ? "success" : "danger"}>{row.passed ? t.passed : t.failed}</Badge>;
}

// So'nggi natijalar on the student Bosh sahifa.
export default function RecentResults({ rows }) {
  return (
    <ul className={styles.list}>
      {rows.map((row) => (
        <li key={row.attempt_id} className={styles.listRow}>
          <div className={styles.listMain}>
            <Link href={`/attempts/${row.attempt_id}`} className={styles.listTitle}>
              {row.title}
            </Link>
            <span className={styles.listMeta}>
              {t.kinds[row.kind]} • {formatDate(row.submitted_at)}
            </span>
          </div>
          <span className={styles.percent}>{row.percent === null ? "—" : `${row.percent}%`}</span>
          <ResultBadge row={row} />
        </li>
      ))}
    </ul>
  );
}
