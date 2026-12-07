"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/components/AuthProvider/AuthProvider";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import FormField from "@/components/FormField/FormField";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import { createGroup, joinGroup, listGroups, regenerateInviteCode } from "@/services/api";
import styles from "./groups.module.css";

const t = strings.groups;

// Small form: one text field + submit. Used for "create group" and "join group".
function InlineForm({ title, label, placeholder, button, maxLength, onSubmit }) {
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);
  const hydrated = useHydrated();

  async function handle(event) {
    event.preventDefault();
    const formEl = event.currentTarget;
    const value = new FormData(formEl).get("value").trim();
    if (!value) return;
    setPending(true);
    setError("");
    try {
      await onSubmit(value);
      formEl.reset();
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <Card>
      <h2 className={styles.sectionTitle}>{title}</h2>
      <form className={styles.inlineForm} method="post" onSubmit={handle}>
        <FormField
          className={styles.grow}
          label={label}
          name="value"
          placeholder={placeholder}
          maxLength={maxLength}
          autoComplete="off"
          required
        />
        <Button type="submit" loading={pending} disabled={!hydrated}>
          {button}
        </Button>
      </form>
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
    </Card>
  );
}

function InviteCode({ group, onChanged }) {
  const [copied, setCopied] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function copy() {
    try {
      await navigator.clipboard.writeText(group.invite_code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard can be blocked (http, permissions); the code is still visible.
    }
  }

  async function regenerate() {
    if (!window.confirm(t.regenerateConfirm)) return;
    setPending(true);
    setError("");
    try {
      onChanged(await regenerateInviteCode(group.id));
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <div className={styles.codeBox}>
      <span className={styles.codeLabel}>{t.inviteCode}</span>
      <code className={styles.code}>{group.invite_code}</code>
      <div className={styles.codeActions}>
        <Button variant="secondary" onClick={copy} aria-live="polite">
          {copied ? strings.common.copied : strings.common.copy}
        </Button>
        <Button variant="ghost" onClick={regenerate} loading={pending}>
          {t.regenerate}
        </Button>
      </div>
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

function GroupCard({ group, isTeacher, onChanged }) {
  return (
    <Card as="li" className={styles.groupCard}>
      <h3 className={styles.groupName}>{group.name}</h3>
      <p className={styles.meta}>
        {isTeacher ? t.memberCount(group.member_count) : `${t.teacher}: ${group.owner_name}`}
      </p>
      {isTeacher && (
        <>
          <InviteCode group={group} onChanged={onChanged} />
          <Link href={`/groups/${group.id}`} className={styles.link}>
            {t.viewMembers} →
          </Link>
        </>
      )}
    </Card>
  );
}

export default function GroupsView() {
  const { user } = useAuth();
  const isTeacher = user.role === "teacher";
  const [state, setState] = useState({ status: "loading", items: [], error: null });
  const [notice, setNotice] = useState("");

  const load = useCallback(() => {
    listGroups()
      .then((data) => setState({ status: "ready", items: data.items, error: null }))
      .catch((error) => setState({ status: "error", items: [], error }));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  function upsert(group) {
    setState((prev) => {
      const exists = prev.items.some((g) => g.id === group.id);
      const items = exists
        ? prev.items.map((g) => (g.id === group.id ? group : g))
        : [group, ...prev.items];
      return { ...prev, status: "ready", items };
    });
  }

  async function onCreate(name) {
    upsert(await createGroup(name));
  }

  async function onJoin(code) {
    const group = await joinGroup(code);
    upsert(group);
    setNotice(`${t.joined}: ${group.name}`);
  }

  let list;
  if (state.status === "loading") {
    list = <StateMessage kind="loading" />;
  } else if (state.status === "error") {
    list = <StateMessage kind="error" text={state.error.message} onRetry={load} />;
  } else if (state.items.length === 0) {
    list = <StateMessage kind="empty" text={isTeacher ? t.emptyTeacher : t.emptyStudent} />;
  } else {
    list = (
      <ul className={styles.grid}>
        {state.items.map((g) => (
          <GroupCard key={g.id} group={g} isTeacher={isTeacher} onChanged={upsert} />
        ))}
      </ul>
    );
  }

  return (
    <div className={styles.page}>
      <header>
        <span className="path-label">{strings.paths.groups}</span>
        <h1 className={styles.title}>{t.title}</h1>
        <p className={styles.subtitle}>{isTeacher ? t.teacherSubtitle : t.studentSubtitle}</p>
      </header>

      {isTeacher ? (
        <InlineForm
          title={t.createTitle}
          label={t.nameLabel}
          placeholder={t.namePlaceholder}
          button={t.createButton}
          maxLength={100}
          onSubmit={onCreate}
        />
      ) : (
        <InlineForm
          title={t.joinTitle}
          label={t.codeLabel}
          placeholder={t.codePlaceholder}
          button={t.joinButton}
          maxLength={16}
          onSubmit={onJoin}
        />
      )}

      {notice && (
        <p className={styles.notice} role="status">
          {notice}
        </p>
      )}

      {list}
    </div>
  );
}
