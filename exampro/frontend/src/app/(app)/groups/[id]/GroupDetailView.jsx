"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import Card from "@/components/Card/Card";
import StateMessage from "@/components/StateMessage/StateMessage";
import { formatDate } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { getGroup } from "@/services/api";
import styles from "./detail.module.css";

const t = strings.groups;

export default function GroupDetailView({ id }) {
  const [state, setState] = useState({ status: "loading", group: null, error: null });

  const load = useCallback(() => {
    getGroup(id)
      .then((group) => setState({ status: "ready", group, error: null }))
      .catch((error) => setState({ status: "error", group: null, error }));
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  const back = (
    <Link href="/groups" className={styles.back}>
      ← {strings.common.back}
    </Link>
  );

  if (state.status === "loading") return <StateMessage kind="loading" />;
  if (state.status === "error") {
    return (
      <div className={styles.page}>
        {back}
        <StateMessage kind="error" text={state.error.message} onRetry={load} />
      </div>
    );
  }

  const { group } = state;
  return (
    <div className={styles.page}>
      {back}
      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>{group.name}</h1>
          <p className={styles.meta}>{t.memberCount(group.member_count)}</p>
          <Link href={`/groups/${group.id}/analytics`} className={styles.analyticsLink}>
            {strings.home.analytics} →
          </Link>
        </div>
        <div className={styles.codeBox}>
          <span className={styles.codeLabel}>{t.inviteCode}</span>
          <code className={styles.code}>{group.invite_code}</code>
        </div>
      </header>

      <Card>
        <h2 className={styles.sectionTitle}>{t.members}</h2>
        {group.members.length === 0 ? (
          <StateMessage kind="empty" text={t.noMembers} />
        ) : (
          <div className={styles.tableWrap}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th scope="col">{strings.auth.fullName}</th>
                  <th scope="col">{strings.auth.email}</th>
                  <th scope="col">{t.joinedAt}</th>
                </tr>
              </thead>
              <tbody>
                {group.members.map((m) => (
                  <tr key={m.user_id}>
                    <td>{m.full_name}</td>
                    <td>{m.email}</td>
                    <td>{formatDate(m.joined_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
