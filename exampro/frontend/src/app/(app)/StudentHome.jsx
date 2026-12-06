"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Card from "@/components/Card/Card";
import Countdown from "@/components/Countdown/Countdown";
import { AlarmClock, StudentScene } from "@/components/Illustration/Illustration";
import ResultsChart from "@/components/ResultsChart/ResultsChart";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getStudentDashboard, listGroups } from "@/services/api";
import RecentResults from "./RecentResults";
import StatsRow from "./StatsRow";
import styles from "./home.module.css";

const h = strings.home;

function ExamBanner({ exam, offsetMs, onStart }) {
  return (
    <section className={styles.banner} aria-labelledby="next-exam-title">
      <AlarmClock className={styles.bannerArt} />
      <div className={styles.bannerMain}>
        <span className={styles.bannerKicker}>{h.nextExam}</span>
        <h2 id="next-exam-title" className={styles.bannerTitle}>
          {exam.title}
        </h2>
        <span className={styles.bannerMeta}>
          {formatDateTime(exam.starts_at)} • {h.examMeta(exam.duration_minutes, exam.question_count)} • {exam.group_name}
        </span>
      </div>
      <Countdown targetAt={exam.starts_at} offsetMs={offsetMs} onDone={onStart} />
      <Link href="/practice#exams" className={styles.bannerButton}>
        {h.viewExam} →
      </Link>
    </section>
  );
}

export default function StudentHome({ user }) {
  const [state, setState] = useState({ status: "loading", data: null, groups: [], offsetMs: 0, error: null });

  const load = useCallback(() => {
    Promise.all([getStudentDashboard(), listGroups({ limit: 5 })])
      .then(([data, groups]) =>
        setState({
          status: "ready",
          data,
          groups: groups.items,
          // Server clock - client clock: the countdown never trusts the PC clock.
          offsetMs: new Date(data.server_now).getTime() - Date.now(),
          error: null,
        }),
      )
      .catch((error) => setState((prev) => ({ ...prev, status: "error", error })));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // The exam has started: reload a moment later so it moves to "open now".
  const reloadSoon = useCallback(() => {
    setTimeout(load, 1500);
  }, [load]);

  const hero = (
    <Card className={styles.hero}>
      <div className={styles.heroText}>
        <h1 className={styles.heroTitle}>{h.welcome(user.full_name.split(" ")[0])}</h1>
        <p className={styles.muted}>{h.studentSubtitle}</p>
        <Link href="/practice#exams" className={styles.primaryButton}>
          {h.viewExams} →
        </Link>
      </div>
      <StudentScene className={styles.heroArt} />
      {state.status === "ready" && (
        <div className={styles.heroSide}>
          <h2 className={styles.sideTitle}>{h.myGroups}</h2>
          {state.groups.length === 0 ? (
            <>
              <p className={styles.muted}>{h.noGroups}</p>
              <Link href="/groups" className={styles.link}>
                {h.joinGroup} →
              </Link>
            </>
          ) : (
            <ul className={styles.groupList}>
              {state.groups.map((g) => (
                <li key={g.id}>
                  <span className={styles.groupName}>{g.name}</span>
                  <span className={styles.muted}>
                    {strings.groups.memberCount(g.member_count)} • {g.owner_name}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </Card>
  );

  if (state.status === "loading") {
    return (
      <div className={styles.page}>
        {hero}
        <StateMessage kind="loading" />
      </div>
    );
  }
  if (state.status === "error") {
    return (
      <div className={styles.page}>
        {hero}
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { data, offsetMs } = state;
  return (
    <div className={styles.page}>
      {hero}

      {data.open_exams.length > 0 && (
        <Card>
          <h2 className={styles.sectionTitle}>{h.openExams}</h2>
          <ul className={styles.list}>
            {data.open_exams.map((exam) => (
              <li key={exam.id} className={styles.listRow}>
                <div className={styles.listMain}>
                  <span className={styles.listTitle}>{exam.title}</span>
                  <span className={styles.muted}>
                    {exam.group_name} • {h.openUntil(formatDateTime(exam.ends_at))}
                  </span>
                </div>
                <Link href={`/exams/${exam.id}/take`} className={styles.primaryButton}>
                  {h.startExam} →
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      )}

      {data.next_exam ? (
        <ExamBanner key={data.next_exam.id} exam={data.next_exam} offsetMs={offsetMs} onStart={reloadSoon} />
      ) : (
        <Card>
          <p className={styles.muted}>{h.noNextExam}</p>
        </Card>
      )}

      <StatsRow stats={data.stats} />

      <div className={styles.twoCols}>
        <Card>
          <h2 className={styles.sectionTitle}>{strings.chart.dynamicsTitle}</h2>
          <ResultsChart dynamics={data.dynamics} />
        </Card>
        <Card>
          <div className={styles.sectionHead}>
            <h2 className={styles.sectionTitle}>{h.recent}</h2>
            <Link href="/results" className={styles.link}>
              {h.all} →
            </Link>
          </div>
          {data.recent.length === 0 ? (
            <StateMessage kind="empty" text={h.recentEmpty}>
              <Link href="/practice#tests" className={styles.link}>
                {h.startPractice} →
              </Link>
            </StateMessage>
          ) : (
            <RecentResults rows={data.recent} />
          )}
        </Card>
      </div>
    </div>
  );
}
