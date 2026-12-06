"use client";

import { useEffect, useState } from "react";
import Button from "@/components/Button/Button";
import FormField from "@/components/FormField/FormField";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import { listGroups } from "@/services/api";
import styles from "./settings.module.css";

const f = strings.tests.form;

// Test settings (title, time, who sees it). Publishing is a separate button in the editor.
// onSubmit(data) returns a promise and may throw ApiError.
export default function TestSettingsForm({ test, submitLabel, onSubmit }) {
  const hydrated = useHydrated();
  const [visibility, setVisibility] = useState(test?.visibility ?? "private");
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
    const duration = String(form.get("duration") ?? "").trim();
    setPending(true);
    setError("");
    setNotice("");
    try {
      await onSubmit({
        title: form.get("title"),
        description: form.get("description"),
        difficulty: form.get("difficulty"),
        duration_minutes: duration ? Number(duration) : null,
        visibility,
        group_id: visibility === "group" ? form.get("group_id") || null : null,
      });
      setNotice(strings.tests.editor.saved);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <form className={styles.form} method="post" onSubmit={handleSubmit}>
      <FormField
        label={f.title}
        name="title"
        placeholder={f.titlePlaceholder}
        defaultValue={test?.title}
        maxLength={200}
        required
      />
      <FormField
        as="textarea"
        label={f.description}
        name="description"
        defaultValue={test?.description ?? ""}
        maxLength={5000}
      />
      <div className={styles.row}>
        <FormField as="select" label={f.difficulty} name="difficulty" defaultValue={test?.difficulty ?? "medium"}>
          {Object.entries(strings.difficulty).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </FormField>
        <FormField
          label={f.duration}
          hint={f.durationHint}
          name="duration"
          type="number"
          min={1}
          max={600}
          defaultValue={test?.duration_minutes ?? ""}
        />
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
            defaultValue={test?.group_id ?? ""}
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
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
      <div className={styles.actions}>
        {notice && (
          <span className={styles.notice} role="status">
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
