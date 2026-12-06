"use client";

import { useEffect, useState } from "react";
import Button from "@/components/Button/Button";
import FormField from "@/components/FormField/FormField";
import { fromTashkentInput, toTashkentInput } from "@/lib/format";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import { listGroups } from "@/services/api";
import settingsStyles from "../tests/settings.module.css";
import styles from "./exams.module.css";

const f = strings.exams.form;

// Exam settings. Times are typed in Tashkent time and sent as ISO with +05:00.
// Publishing is a separate button in the editor. onSubmit(data) may throw ApiError.
// locked: the exam has started; the time/group fields are read-only.
export default function ExamSettingsForm({ exam, submitLabel, onSubmit, locked = false }) {
  const hydrated = useHydrated();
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
    const startsAt = fromTashkentInput(form.get("starts_at"));
    const endsAt = fromTashkentInput(form.get("ends_at"));
    setError("");
    setNotice("");
    if (startsAt && endsAt && new Date(endsAt) <= new Date(startsAt)) {
      setError(f.badWindow);
      return;
    }
    setPending(true);
    try {
      await onSubmit({
        title: form.get("title"),
        description: form.get("description"),
        group_id: form.get("group_id"),
        starts_at: startsAt,
        ends_at: endsAt,
        duration_minutes: Number(form.get("duration")),
        pass_percent: Number(form.get("pass_percent")),
        shuffle: form.get("shuffle") === "on",
      });
      setNotice(strings.exams.editor.saved);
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
        defaultValue={exam?.title}
        maxLength={200}
        required
      />
      <FormField
        as="textarea"
        label={f.description}
        name="description"
        defaultValue={exam?.description ?? ""}
        maxLength={5000}
      />
      <div className={settingsStyles.row}>
        <FormField
          as="select"
          label={f.group}
          name="group_id"
          defaultValue={exam?.group_id ?? ""}
          hint={groups && groups.length === 0 ? f.noGroups : undefined}
          disabled={locked}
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
        <FormField
          label={f.startsAt}
          hint={f.timeHint}
          name="starts_at"
          type="datetime-local"
          defaultValue={toTashkentInput(exam?.starts_at)}
          readOnly={locked}
          required
        />
        <FormField
          label={f.endsAt}
          hint={f.timeHint}
          name="ends_at"
          type="datetime-local"
          defaultValue={toTashkentInput(exam?.ends_at)}
          readOnly={locked}
          required
        />
      </div>
      <div className={settingsStyles.row}>
        <FormField
          label={f.duration}
          hint={f.durationHint}
          name="duration"
          type="number"
          min={1}
          max={600}
          defaultValue={exam?.duration_minutes ?? 45}
          readOnly={locked}
          required
        />
        <FormField
          label={f.passPercent}
          name="pass_percent"
          type="number"
          min={0}
          max={100}
          defaultValue={exam?.pass_percent ?? 60}
          required
        />
      </div>
      <label className={styles.checkbox}>
        <input type="checkbox" name="shuffle" defaultChecked={exam?.shuffle ?? true} disabled={locked} />
        {f.shuffle}
      </label>
      {/* Disabled controls are not submitted: keep their values when locked. */}
      {locked && (
        <>
          <input type="hidden" name="group_id" value={exam.group_id} />
          {exam.shuffle && <input type="hidden" name="shuffle" value="on" />}
        </>
      )}
      {error && (
        <p className={settingsStyles.error} role="alert">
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
