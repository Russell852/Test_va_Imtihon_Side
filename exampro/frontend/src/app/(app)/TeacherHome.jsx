"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Badge from "@/components/Badge/Badge";
import Card from "@/components/Card/Card";
import { TeacherScene } from "@/components/Illustration/Illustration";
import StatCard from "@/components/StatCard/StatCard";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getTeacherDashboard, listExams, listGroups, listTests } from "@/services/api";
import { STATUS_TONE } from "./exams/examStatus";
import styles from "./home.module.css";

const h = strings.home;
const s = strings.stats;

function Section({ title, href, children }) {
  return (
    <Card>
      <div className={styles.sectionHead}>
        <h2 className={styles.sectionTitle}>{title}</h2>
        {href && (
          <Link href={href} className={styles.link}>
            {h.all} →
          </Link>
        )}
      </div>
      {children}
    </Card>
  );
}

export default function TeacherHome({ user }) {
  const [state, setState] = useState({ status: "loading", data: null, error: null });

  const load = useCallback(() => {
    Promise.all([
      getTeacherDashboard(),
      listTests({ limit: 3 }),
      listExams({ limit: 3 }),
      listGroups({ limit: 4 }),
    ])
      .then(([dashboard, tests, exams, groups]) =>
        setState({
          status: "ready",
          data: { dashboard, tests: tests.items, exams: exams.items, groups: groups.items },
          error: null,
        }),
      )
      .catch((error) => setState({ status: "error", data: null, error }));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const hero = (
    <Card brackets className={styles.hero}>
      <div className={styles.heroText}>
        <span className="path-label">{h.path}</span>
        <h1 className={styles.heroTitle}>{h.welcome(user.full_name.split(" ")[0])}</h1>
        <p className={styles.muted}>{h.teacherSubtitle}</p>
        <Link href="/practice" className={styles.primaryButton}>
          {h.toPractice} →
        </Link>
      </div>
      <TeacherScene className={styles.heroArt} />
    </Card>
  );

  if (state.status !== "ready") {
    return (
      <div className={styles.page}>
        {hero}
        {state.status === "loading" ? (
          <StateMessage kind="loading" />
        ) : (
          <StateMessage kind="error" text={state.error.message} onRetry={load} />
        )}
      </div>
    );
  }

  const { dashboard, tests, exams, groups } = state.data;
  return (
    <div className={styles.page}>
      {hero}
      <div className={styles.stats}>
        <StatCard icon="test" value={dashboard.total_tests} label={s.totalTests} />
        <StatCard icon="exam" value={dashboard.total_exams} label={s.totalExams} />
        <StatCard icon="users" tone="success" value={dashboard.total_students} label={s.totalStudents} />
        <StatCard icon="live" tone="warning" value={dashboard.active_exams} label={s.activeExams} />
      </div>

      <Section title={h.activeExams}>
        {dashboard.active_exam_list.length === 0 ? (
          <p className={styles.muted}>{h.noActiveExams}</p>
        ) : (
          <ul className={styles.list}>
            {dashboard.active_exam_list.map((exam) => (
              <li key={exam.id} className={styles.listRow}>
                <div className={styles.listMain}>
                  <span className={styles.listTitle}>{exam.title}</span>
                  <span className={styles.muted}>
                    {exam.group_name} • {h.openUntil(formatDateTime(exam.ends_at))}
                  </span>
                </div>
                <Link href={`/exams/${exam.id}/results`} className={styles.link}>
                  {h.viewResults} →
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <div className={styles.twoCols}>
        <Section title={h.myTests} href="/practice#tests">
          {tests.length === 0 ? (
            <StateMessage kind="empty" text={h.noTests}>
              <Link href="/tests/new" className={styles.link}>
                {h.newTest} →
              </Link>
            </StateMessage>
          ) : (
            <ul className={styles.list}>
              {tests.map((test) => (
                <li key={test.id} className={styles.listRow}>
                  <div className={styles.listMain}>
                    <Link href={`/tests/${test.id}/edit`} className={styles.listTitle}>
                      {test.title}
                    </Link>
                    <span className={styles.muted}>{h.testMeta(test.question_count, test.duration_minutes)}</span>
                  </div>
                  <Badge tone={test.is_published ? "success" : "neutral"}>
                    {test.is_published ? h.published : h.draft}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
        </Section>
        <Section title={h.myExams} href="/practice#exams">
          {exams.length === 0 ? (
            <StateMessage kind="empty" text={h.noExams}>
              <Link href="/exams/new" className={styles.link}>
                {h.newExam} →
              </Link>
            </StateMessage>
          ) : (
            <ul className={styles.list}>
              {exams.map((exam) => (
                <li key={exam.id} className={styles.listRow}>
                  <div className={styles.listMain}>
                    <Link href={`/exams/${exam.id}/edit`} className={styles.listTitle}>
                      {exam.title}
                    </Link>
                    <span className={styles.muted}>
                      {exam.group_name} • {formatDateTime(exam.starts_at)}
                    </span>
                  </div>
                  {exam.is_published ? (
                    <Badge tone={STATUS_TONE[exam.status]}>{strings.exams.status[exam.status]}</Badge>
                  ) : (
                    <Badge tone="neutral">{h.draft}</Badge>
                  )}
                </li>
              ))}
            </ul>
          )}
        </Section>
      </div>

      <Section title={h.myGroups} href="/groups">
        {groups.length === 0 ? (
          <p className={styles.muted}>{strings.groups.emptyTeacher}</p>
        ) : (
          <ul className={styles.list}>
            {groups.map((g) => (
              <li key={g.id} className={styles.listRow}>
                <div className={styles.listMain}>
                  <Link href={`/groups/${g.id}`} className={styles.listTitle}>
                    {g.name}
                  </Link>
                  <span className={styles.muted}>{strings.groups.memberCount(g.member_count)}</span>
                </div>
                <Link href={`/groups/${g.id}/analytics`} className={styles.link}>
                  {h.analytics} →
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Section>
    </div>
  );
}
