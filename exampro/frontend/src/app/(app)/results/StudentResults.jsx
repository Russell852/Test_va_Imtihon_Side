"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import ResultsChart from "@/components/ResultsChart/ResultsChart";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getMyResults } from "@/services/api";
import { ResultBadge } from "../RecentResults";
import StatsRow from "../StatsRow";
import home from "../home.module.css";
import styles from "./results.module.css";

const t = strings.results;
const PAGE_SIZE = 20;
const FILTERS = ["all", "exam", "test"];

export default function StudentResults() {
  const [kind, setKind] = useState("all");
  const [state, setState] = useState({ status: "loading", data: null, error: null });
  const [loadingMore, setLoadingMore] = useState(false);

  const load = useCallback(() => {
    getMyResults({ kind: kind === "all" ? undefined : kind, limit: PAGE_SIZE })
      .then((data) => setState({ status: "ready", data, error: null }))
      .catch((error) => setState({ status: "error", data: null, error }));
  }, [kind]);

  useEffect(() => {
    load();
  }, [load]);

  // Loading is shown from the event, not from the effect (react-hooks/set-state-in-effect).
  function changeKind(next) {
    if (next === kind) return;
    setState((prev) => ({ ...prev, status: "loading" }));
    setKind(next);
  }

  function retry() {
    setState((prev) => ({ ...prev, status: "loading" }));
    load();
  }

  async function loadMore() {
    setLoadingMore(true);
    try {
      const more = await getMyResults({
        kind: kind === "all" ? undefined : kind,
        limit: PAGE_SIZE,
        offset: state.data.items.length,
      });
      setState((prev) => ({ ...prev, data: { ...more, items: [...prev.data.items, ...more.items] } }));
    } catch (error) {
      setState({ status: "error", data: null, error });
    } finally {
      setLoadingMore(false);
    }
  }

  const header = (
    <header>
      <span className="path-label">{strings.paths.results}</span>
      <h1 className={styles.title}>{t.title}</h1>
      <p className={home.muted}>{t.subtitle}</p>
    </header>
  );

  if (state.status === "error") {
    return (
      <div className={home.page}>
        {header}
        <StateMessage kind="error" text={state.error.message} onRetry={retry} />
      </div>
    );
  }
  if (!state.data) {
    return (
      <div className={home.page}>
        {header}
        <StateMessage kind="loading" />
      </div>
    );
  }

  const { data } = state;
  return (
    <div className={home.page}>
      {header}
      <StatsRow stats={data.stats} />
      <Card>
        <h2 className={home.sectionTitle}>{strings.chart.dynamicsTitle}</h2>
        <ResultsChart dynamics={data.dynamics} />
      </Card>

      <Card className={styles.tableCard}>
        <div className={styles.tableHead}>
          <h2 className={home.sectionTitle}>{t.history}</h2>
          <div className={styles.filters} role="group" aria-label={t.filterLabel}>
            {FILTERS.map((f) => (
              <button
                key={f}
                type="button"
                className={f === kind ? `${styles.filter} ${styles.filterActive}` : styles.filter}
                aria-pressed={f === kind}
                onClick={() => changeKind(f)}
              >
                {t.filters[f]}
              </button>
            ))}
          </div>
        </div>
        {state.status === "loading" ? (
          <StateMessage kind="loading" />
        ) : data.items.length === 0 ? (
          <StateMessage kind="empty" text={kind === "all" ? t.empty : t.emptyFiltered}>
            {kind === "all" && (
              <Link href="/practice#tests" className={home.link}>
                {strings.home.startPractice} →
              </Link>
            )}
          </StateMessage>
        ) : (
          <div className={styles.scroll}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th scope="col">{t.columns.title}</th>
                  <th scope="col">{t.columns.kind}</th>
                  <th scope="col">{t.columns.date}</th>
                  <th scope="col">{t.columns.score}</th>
                  <th scope="col">{t.columns.percent}</th>
                  <th scope="col">
                    <span className="sr-only">{t.view}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((row) => (
                  <tr key={row.attempt_id}>
                    <td>
                      <div className={styles.name}>{row.title}</div>
                      <div className={home.muted}>
                        {t.attemptNo(row.attempt_no)}
                        {row.kind === "exam" && row.is_final && (
                          <>
                            {" "}
                            <Badge tone="primary">{t.counted}</Badge>
                          </>
                        )}
                      </div>
                    </td>
                    <td>{t.kinds[row.kind]}</td>
                    <td>{formatDateTime(row.submitted_at)}</td>
                    <td>{row.score === null ? "—" : `${row.score} / ${row.max_score}`}</td>
                    <td>
                      <span className={styles.percent}>{row.percent === null ? "—" : `${row.percent}%`}</span>{" "}
                      <ResultBadge row={row} />
                    </td>
                    <td>
                      <Link href={`/attempts/${row.attempt_id}`} className={home.link}>
                        {t.view}
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      {state.status === "ready" && data.items.length < data.total && (
        <div className={styles.more}>
          <Button variant="secondary" onClick={loadMore} loading={loadingMore}>
            {strings.common.loadMore}
          </Button>
        </div>
      )}
    </div>
  );
}
