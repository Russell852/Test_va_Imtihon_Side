"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/Badge/Badge";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { listExams, listGroups } from "@/services/api";
import { STATUS_TONE } from "../exams/examStatus";
import home from "../home.module.css";
import styles from "./results.module.css";

const t = strings.results;

export default function TeacherResults() {
  const [state, setState] = useState({ status: "loading", groups: [], exams: [], error: null });

  const load = useCallback(() => {
    Promise.all([listGroups({ limit: 100 }), listExams({ limit: 100 })])
      .then(([groups, exams]) =>
        setState({
          status: "ready",
          groups: groups.items,
          exams: exams.items.filter((e) => e.is_published),
          error: null,
        }),
      )
      .catch((error) => setState({ status: "error", groups: [], exams: [], error }));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const header = (
    <header>
      <h1 className={styles.title}>{t.title}</h1>
      <p className={home.muted}>{t.teacherSubtitle}</p>
    </header>
  );

  if (state.status !== "ready") {
    return (
      <div className={home.page}>
        {header}
        {state.status === "loading" ? (
          <StateMessage kind="loading" />
        ) : (
          <StateMessage kind="error" text={state.error.message} onRetry={load} />
        )}
      </div>
    );
  }

  return (
    <div className={home.page}>
      {header}
      <div className={home.twoCols}>
        <Card>
          <h2 className={home.sectionTitle}>{t.groupsTitle}</h2>
          {state.groups.length === 0 ? (
            <StateMessage kind="empty" text={t.noGroups}>
              <Link href="/groups" className={home.link}>
                {strings.groups.createTitle} →
              </Link>
            </StateMessage>
          ) : (
            <ul className={home.list}>
              {state.groups.map((g) => (
                <li key={g.id} className={home.listRow}>
                  <div className={home.listMain}>
                    <span className={home.listTitle}>{g.name}</span>
                    <span className={home.muted}>{strings.groups.memberCount(g.member_count)}</span>
                  </div>
                  <Link href={`/groups/${g.id}/analytics`} className={home.link}>
                    {strings.home.analytics} →
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <h2 className={home.sectionTitle}>{t.examsTitle}</h2>
          {state.exams.length === 0 ? (
            <StateMessage kind="empty" text={t.noExams}>
              <Link href="/exams/new" className={home.link}>
                {strings.home.newExam} →
              </Link>
            </StateMessage>
          ) : (
            <ul className={home.list}>
              {state.exams.map((exam) => (
                <li key={exam.id} className={home.listRow}>
                  <div className={home.listMain}>
                    <span className={home.listTitle}>{exam.title}</span>
                    <span className={home.muted}>
                      {exam.group_name} • {formatDateTime(exam.starts_at)}
                    </span>
                  </div>
                  <Badge tone={STATUS_TONE[exam.status]}>{strings.exams.status[exam.status]}</Badge>
                  <Link href={`/exams/${exam.id}/results`} className={home.link}>
                    {t.openResults} →
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
