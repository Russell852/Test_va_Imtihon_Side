"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/AuthProvider/AuthProvider";
import Badge from "@/components/Badge/Badge";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import Icon from "@/components/Icon/Icon";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { listExams } from "@/services/api";
import listStyles from "../tests/tests.module.css";
import { STATUS_TONE, countdownText, liveStatus } from "./examStatus";
import styles from "./exams.module.css";

const x = strings.exams;
const PAGE_SIZE = 24;

function Window({ exam }) {
  return <p className={listStyles.meta}>{x.window(formatDateTime(exam.starts_at), formatDateTime(exam.ends_at))}</p>;
}

function TeacherRow({ exam, offsetMs }) {
  const status = liveStatus(exam, offsetMs);
  return (
    <Card as="li" className={listStyles.row}>
      <div className={listStyles.rowMain}>
        <h2 className={listStyles.rowTitle}>{exam.title}</h2>
        <p className={listStyles.meta}>
          {x.meta(exam.question_count, exam.duration_minutes)} • {x.group(exam.group_name)}
        </p>
        <Window exam={exam} />
      </div>
      <div className={styles.badges}>
        <Badge tone={exam.is_published ? "success" : "neutral"}>{exam.is_published ? x.published : x.draft}</Badge>
        {exam.is_published && <Badge tone={STATUS_TONE[status]}>{x.status[status]}</Badge>}
      </div>
      <div className={styles.rowLinks}>
        <Link href={`/exams/${exam.id}/results`} className={listStyles.secondaryLink}>
          {x.results}
        </Link>
        <Link href={`/exams/${exam.id}/edit`} className={listStyles.secondaryLink}>
          {x.manage}
        </Link>
      </div>
    </Card>
  );
}

function StudentCard({ exam, offsetMs }) {
  const status = liveStatus(exam, offsetMs);
  const my = exam.my;
  return (
    <Card as="li" className={listStyles.card}>
      <div className={styles.cardTop}>
        <h2 className={listStyles.cardTitle}>{exam.title}</h2>
        <Badge tone={STATUS_TONE[status]}>{x.status[status]}</Badge>
      </div>
      <p className={listStyles.meta}>
        {strings.tests.author}: {exam.owner_name} • {x.group(exam.group_name)}
      </p>
      <Window exam={exam} />
      <p className={listStyles.meta}>{x.meta(exam.question_count, exam.duration_minutes)}</p>
      {countdownText(exam, offsetMs) && <p className={styles.countdown}>{countdownText(exam, offsetMs)}</p>}
      <div className={styles.badges}>
        <span className={listStyles.meta}>{x.attempts(my.attempts_used, my.attempts_allowed)}</span>
        {my.best_percent !== null && (
          <Badge tone={my.passed ? "success" : "danger"}>
            {x.best(my.best_percent)} • {my.passed ? x.passed : x.failed}
          </Badge>
        )}
      </div>
      <Link href={`/exams/${exam.id}/take`} className={listStyles.primaryLink}>
        {x.open} →
      </Link>
    </Card>
  );
}

// "Imtihonlar" block of the Mashg'ulotlar page (/practice).
export default function ExamsSection() {
  const { user } = useAuth();
  const isTeacher = user.role === "teacher";
  const [state, setState] = useState({ status: "loading", items: [], total: 0, offsetMs: 0, error: null });
  const [loadingMore, setLoadingMore] = useState(false);
  const [, setTick] = useState(0);

  const load = useCallback(() => {
    listExams({ limit: PAGE_SIZE })
      .then((data) =>
        setState({
          status: "ready",
          items: data.items,
          total: data.total,
          offsetMs: data.items[0] ? new Date(data.items[0].server_now).getTime() - Date.now() : 0,
          error: null,
        }),
      )
      .catch((error) => setState({ status: "error", items: [], total: 0, offsetMs: 0, error }));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Re-render every 30 s so statuses and countdowns stay current.
  useEffect(() => {
    const id = setInterval(() => setTick((n) => n + 1), 30000);
    return () => clearInterval(id);
  }, []);

  async function loadMore() {
    setLoadingMore(true);
    try {
      const data = await listExams({ limit: PAGE_SIZE, offset: state.items.length });
      setState((prev) => ({ ...prev, items: [...prev.items, ...data.items], total: data.total }));
    } catch (error) {
      setState((prev) => ({ ...prev, status: "error", error }));
    } finally {
      setLoadingMore(false);
    }
  }

  let body;
  if (state.status === "loading") body = <StateMessage kind="loading" />;
  else if (state.status === "error") body = <StateMessage kind="error" text={state.error.message} onRetry={load} />;
  else if (state.items.length === 0)
    body = (
      <StateMessage kind="empty" text={isTeacher ? x.emptyTeacher : x.emptyStudent}>
        {isTeacher ? (
          <Link href="/exams/new" className={listStyles.primaryLink}>
            {x.newButton}
          </Link>
        ) : (
          <Link href="/groups" className={listStyles.secondaryLink}>
            {strings.groups.joinTitle}
          </Link>
        )}
      </StateMessage>
    );
  else
    body = (
      <>
        <ul className={isTeacher ? listStyles.rows : listStyles.grid}>
          {state.items.map((exam) =>
            isTeacher ? (
              <TeacherRow key={exam.id} exam={exam} offsetMs={state.offsetMs} />
            ) : (
              <StudentCard key={exam.id} exam={exam} offsetMs={state.offsetMs} />
            ),
          )}
        </ul>
        {state.items.length < state.total && (
          <div className={listStyles.more}>
            <Button variant="secondary" onClick={loadMore} loading={loadingMore}>
              {strings.common.loadMore}
            </Button>
          </div>
        )}
      </>
    );

  return (
    <section id="exams" className={listStyles.section} aria-labelledby="exams-title">
      <header className={listStyles.sectionHead}>
        <h2 id="exams-title" className={listStyles.sectionTitle}>
          <Icon name="exam" className={listStyles.sectionIcon} />
          {strings.practice.examsTitle}
        </h2>
        {isTeacher && (
          <Link href="/exams/new" className={listStyles.secondaryLink}>
            + {x.newButton}
          </Link>
        )}
      </header>
      {body}
    </section>
  );
}
