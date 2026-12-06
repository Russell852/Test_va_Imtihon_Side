"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/AuthProvider/AuthProvider";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDate } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getStudentDashboard, listGroups } from "@/services/api";
import StatsRow from "../StatsRow";
import home from "../home.module.css";
import styles from "./profile.module.css";

const p = strings.profile;

// Own account, groups and (students) a short results summary.
export default function ProfileView() {
  const { user } = useAuth();
  const isStudent = user.role === "student";
  const [state, setState] = useState({ status: "loading", groups: [], stats: null, error: null });

  const load = useCallback(() => {
    Promise.all([listGroups({ limit: 100 }), isStudent ? getStudentDashboard() : Promise.resolve(null)])
      .then(([groups, dashboard]) =>
        setState({ status: "ready", groups: groups.items, stats: dashboard?.stats ?? null, error: null }),
      )
      .catch((error) => setState({ status: "error", groups: [], stats: null, error }));
  }, [isStudent]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className={home.page}>
      <Card className={styles.card}>
        <span className={styles.avatar} aria-hidden="true">
          {user.full_name.trim().charAt(0).toUpperCase()}
        </span>
        <div className={styles.info}>
          <h1 className={styles.name}>{user.full_name}</h1>
          <dl className={styles.fields}>
            <div>
              <dt>{p.email}</dt>
              <dd>{user.email}</dd>
            </div>
            <div>
              <dt>{p.role}</dt>
              <dd>{strings.roles[user.role]}</dd>
            </div>
            <div>
              <dt>{p.registeredAt}</dt>
              <dd>{formatDate(user.created_at)}</dd>
            </div>
          </dl>
        </div>
      </Card>

      {state.status === "loading" && <StateMessage kind="loading" />}
      {state.status === "error" && <StateMessage kind="error" text={state.error.message} onRetry={load} />}
      {state.status === "ready" && (
        <>
          {state.stats && (
            <section className={home.page}>
              <div className={home.sectionHead}>
                <h2 className={home.sectionTitle}>{p.summary}</h2>
                <Link href="/results" className={home.link}>
                  {p.allResults} →
                </Link>
              </div>
              <StatsRow stats={state.stats} />
            </section>
          )}
          <Card>
            <div className={home.sectionHead}>
              <h2 className={home.sectionTitle}>{p.groups}</h2>
              <Link href="/groups" className={home.link}>
                {p.manageGroups} →
              </Link>
            </div>
            {state.groups.length === 0 ? (
              <p className={home.muted}>{isStudent ? p.noGroupsStudent : p.noGroupsTeacher}</p>
            ) : (
              <ul className={home.list}>
                {state.groups.map((g) => (
                  <li key={g.id} className={home.listRow}>
                    <div className={home.listMain}>
                      <span className={home.listTitle}>{g.name}</span>
                      <span className={home.muted}>
                        {strings.groups.memberCount(g.member_count)}
                        {isStudent && ` • ${g.owner_name}`}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
