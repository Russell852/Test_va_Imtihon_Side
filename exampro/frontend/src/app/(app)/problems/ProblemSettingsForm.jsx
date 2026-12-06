"use client";

import { useEffect, useState } from "react";
import Button from "@/components/Button/Button";
import CodeEditor from "@/components/CodeEditor/CodeEditor";
import FormField from "@/components/FormField/FormField";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import { listGroups } from "@/services/api";
import styles from "./problems.module.css";
import settingsStyles from "../tests/settings.module.css";

const f = strings.problems.form;

// Problem settings (statement, limits, who sees it). Tests and publishing live in the editor.
// onSubmit(data) returns a promise and may throw ApiError.
export default function ProblemSettingsForm({ problem, submitLabel, onSubmit }) {
  const hydrated = useHydrated();
  const [visibility, setVisibility] = useState(problem?.visibility ?? "private");
  const [starter, setStarter] = useState(problem?.starter_code ?? "");
  const [groups, setGroups] = useState(null); // null = loading
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    listGroups({ limit: 100 })
      .then((data) => setGroups(data.items))
      .catch(() => setGroups([]));
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setPending(true);
    setError("");
    setNotice("");
    try {
      await onSubmit({
        title: form.get("title"),
        statement: form.get("statement"),
        topic: form.get("topic") || null,
        difficulty: form.get("difficulty"),
        time_limit_ms: Number(form.get("time_limit_ms")),
        memory_limit_mb: Number(form.get("memory_limit_mb")),
        starter_code: starter.trim() ? starter : null,
        visibility,
        group_id: visibility === "group" ? form.get("group_id") || null : null,
      });
      setNotice(strings.problems.editor.saved);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <form className={settingsStyles.form} method="post" onSubmit={handleSubmit}>
      <FormField
        label={f.title}
        name="title"
        placeholder={f.titlePlaceholder}
        defaultValue={problem?.title}
        maxLength={200}
        required
      />
      <FormField
        as="textarea"
        label={f.statement}
        hint={f.statementHint}
        name="statement"
        defaultValue={problem?.statement ?? ""}
        maxLength={20000}
        rows={10}
        required
      />
      <div className={settingsStyles.row}>
        <FormField as="select" label={f.difficulty} name="difficulty" defaultValue={problem?.difficulty ?? "medium"}>
          {Object.entries(strings.difficulty).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </FormField>
        <FormField
          label={f.topic}
          name="topic"
          placeholder={f.topicPlaceholder}
          defaultValue={problem?.topic ?? ""}
          maxLength={100}
        />
        <FormField
          label={f.timeLimit}
          hint={f.timeLimitHint}
          name="time_limit_ms"
          type="number"
          min={100}
          max={10000}
          step={100}
          defaultValue={problem?.time_limit_ms ?? 1000}
          required
        />
        <FormField
          label={f.memoryLimit}
          hint={f.memoryLimitHint}
          name="memory_limit_mb"
          type="number"
          min={16}
          max={1024}
          defaultValue={problem?.memory_limit_mb ?? 256}
          required
        />
      </div>
      <div className={settingsStyles.row}>
        <FormField
          as="select"
          label={f.visibility}
          name="visibility"
          value={visibility}
          onChange={(e) => setVisibility(e.target.value)}
        >
          <option value="private">{f.visibilityPrivate}</option>
          <option value="group">{f.visibilityGroup}</option>
          <option value="public">{f.visibilityPublic}</option>
        </FormField>
        {visibility === "group" && (
          <FormField
            as="select"
            label={f.group}
            name="group_id"
            defaultValue={problem?.group_id ?? ""}
            hint={groups && groups.length === 0 ? f.noGroups : undefined}
            required
          >
            <option value="" disabled>
              {groups === null ? strings.common.loading : f.chooseGroup}
            </option>
            {(groups ?? []).map((g) => (
              <option key={g.id} value={g.id}>
                {g.name}
              </option>
            ))}
          </FormField>
        )}
      </div>
      <CodeEditor label={f.starterCode} hint={f.starterHint} value={starter} onChange={setStarter} rows={8} />
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
      <div className={settingsStyles.actions}>
        {notice && (
          <span className={settingsStyles.notice} role="status">
            {notice}
          </span>
        )}
        <Button type="submit" loading={pending} disabled={!hydrated}>
          {submitLabel}
        </Button>
      </div>
    </form>
  );
}
