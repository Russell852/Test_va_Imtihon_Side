"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Avatar from "@/components/Avatar/Avatar";
import Card from "@/components/Card/Card";
import CountUp from "@/components/CountUp/CountUp";
import Countdown from "@/components/Countdown/Countdown";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDateTime } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getStudentDashboard, listGroups } from "@/services/api";
import HomePractice from "./HomePractice";
import RecentResults from "./RecentResults";
import { pct } from "./StatsRow";
import styles from "./student-home.module.css";

const h = strings.home;
const s = strings.stats;

// "Talaba · balocha +2": first group, the rest as a number. Opens the Guruhlar page.
function GroupLine({ groups }) {
  if (groups.length === 0) {
    return (
      <Link href="/groups" className={styles.groupLink}>
        {strings.roles.student} · {h.joinGroup} →
      </Link>
    );
  }
  return (
    <Link href="/groups" className={styles.groupLink} title={h.groupsLink}>
      {strings.roles.student} · {groups[0].name}
      {groups.length > 1 && <span className={styles.groupMore}>{h.groupMore(groups.length - 1)}</span>}
    </Link>
  );
}

// Bottom of the profile card: the nearest scheduled exam with a server-clock countdown.
function NextExam({ exam, offsetMs, onStart }) {
  if (!exam) {
    return (
      <div className={styles.nextExam}>
        <h3 className="mono-label">{h.nextExam}</h3>
        <p className={styles.muted}>{h.noNextExam}</p>
      </div>
    );
  }
  return (
    <div className={styles.nextExam}>
      <h3 className="mono-label">{h.nextExam}</h3>
      <div className={styles.nextExamBody}>
        <div className={styles.nextExamMain}>
          <span className={styles.nextExamTitle}>{exam.title}</span>
          <span className={styles.muted}>
            {formatDateTime(exam.starts_at)} • {h.examMeta(exam.duration_minutes, exam.question_count)} •{" "}
            {exam.group_name}
          </span>
        </div>
        <Countdown targetAt={exam.starts_at} offsetMs={offsetMs} onDone={onStart} />
      </div>
      <Link href="/practice#exams" className={styles.link}>
        {h.viewExam} →
      </Link>
    </div>
  );
}

function ProfileCard({ user, groups, stats, nextExam, offsetMs, onStart }) {
  const cells = [
    [s.completed, stats.completed],
    [s.average, pct(stats.average_percent), true],
    [s.passed, pct(stats.passed_percent)],
    [s.best, pct(stats.best_percent)],
  ];
  return (
    <Card brackets className={styles.profile}>
      <div className={styles.profileTop}>
        <Avatar name={user.full_name} src={user.avatar} className={styles.avatar} />
        <div className={styles.profileName}>
          <h2 className={styles.name}>{user.full_name}</h2>
          <GroupLine groups={groups} />
        </div>
      </div>
      <dl className={styles.stats}>
        {cells.map(([label, value, accent]) => (
          <div key={label} className={styles.stat}>
            <dt className="mono-label">{label}</dt>
            <dd className={accent ? `${styles.statValue} ${styles.accent}` : styles.statValue}>
              <CountUp value={value} />
            </dd>
          </div>
        ))}
      </dl>
      <NextExam key={nextExam?.id} exam={nextExam} offsetMs={offsetMs} onStart={onStart} />
    </Card>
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

  const header = (
    <header className={styles.header}>
      <div className={styles.headText}>
        <span className="path-label">{h.path}</span>
        <h1 className={styles.title}>{h.welcome(user.full_name.split(" ")[0])}</h1>
        <p className={styles.muted}>{h.studentSubtitle}</p>
      </div>
      <Link href="/practice#exams" className={styles.cta}>
        {h.viewExams} →
      </Link>
    </header>
  );

  let main;
  if (state.status === "loading") main = <StateMessage kind="loading" />;
  else if (state.status === "error") main = <StateMessage kind="error" text={state.error.message} onRetry={load} />;
  else {
    const { data, offsetMs, groups } = state;
    main = (
      <>
        {data.open_exams.length > 0 && (
          <Card className={styles.openExams}>
            <h2 className="mono-label">{h.openExams}</h2>
            <ul className={styles.openList}>
              {data.open_exams.map((exam) => (
                <li key={exam.id} className={styles.openRow}>
                  <div className={styles.openMain}>
                    <span className={styles.openTitle}>{exam.title}</span>
                    <span className={styles.muted}>
                      {exam.group_name} • {h.openUntil(formatDateTime(exam.ends_at))}
                    </span>
                  </div>
                  <Link href={`/exams/${exam.id}/take`} className={styles.cta}>
                    {h.startExam} →
                  </Link>
                </li>
              ))}
            </ul>
          </Card>
        )}

        <div className={styles.mainRow}>
          <ProfileCard
            user={user}
            groups={groups}
            stats={data.stats}
            nextExam={data.next_exam}
            offsetMs={offsetMs}
            onStart={reloadSoon}
          />
          <Card brackets className={styles.recent}>
            <div className={styles.sectionHead}>
              <h2 className="mono-label">{h.recent}</h2>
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
      </>
    );
  }

  return (
    <div className={styles.page}>
      {header}
      {main}
      {/* Loads on its own: a practice list error does not hide the dashboard. */}
      <HomePractice />
    </div>
  );
}
