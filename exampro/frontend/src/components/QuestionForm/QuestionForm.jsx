"use client";

import { useState } from "react";
import Button from "@/components/Button/Button";
import FormField from "@/components/FormField/FormField";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import styles from "./QuestionForm.module.css";

const t = strings.questions.form;
const MIN_OPTIONS = 2;
const MAX_OPTIONS = 6;
let nextKey = 0;
const newOption = (text = "", isCorrect = false) => ({ key: nextKey++, text, is_correct: isCorrect });

function initialOptions(question) {
  if (question?.options?.length) return question.options.map((o) => newOption(o.text, o.is_correct));
  return [newOption(), newOption(), newOption(), newOption()];
}

// Create / edit one MCQ question (exactly one correct option).
// onSubmit(data) must return a promise; it may throw ApiError (message is shown).
export default function QuestionForm({ question, submitLabel, onSubmit, onCancel }) {
  const hydrated = useHydrated();
  const [options, setOptions] = useState(() => initialOptions(question));
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  function setOption(key, patch) {
    setOptions((prev) => prev.map((o) => (o.key === key ? { ...o, ...patch } : o)));
  }

  function markCorrect(key) {
    setOptions((prev) => prev.map((o) => ({ ...o, is_correct: o.key === key })));
  }

  function removeOption(key) {
    setOptions((prev) => prev.filter((o) => o.key !== key));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    if (!options.some((o) => o.is_correct)) {
      setError(t.needCorrect);
      return;
    }
    setPending(true);
    setError("");
    try {
      await onSubmit({
        text: form.get("text"),
        explanation: form.get("explanation"),
        topic: form.get("topic"),
        difficulty: form.get("difficulty"),
        points: Number(form.get("points")),
        visibility: form.get("visibility"),
        options: options.map((o) => ({ text: o.text, is_correct: o.is_correct })),
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  return (
    <form className={styles.form} method="post" onSubmit={handleSubmit}>
      <FormField
        as="textarea"
        label={t.text}
        name="text"
        placeholder={t.textPlaceholder}
        defaultValue={question?.text}
        maxLength={5000}
        required
      />

      <fieldset className={styles.options}>
        <legend className={styles.legend}>{t.options}</legend>
        <p className={styles.hint}>{t.optionsHint}</p>
        {options.map((option, index) => (
          <div key={option.key} className={option.is_correct ? `${styles.option} ${styles.correct}` : styles.option}>
            <input
              type="radio"
              name="correct"
              className={styles.radio}
              checked={option.is_correct}
              onChange={() => markCorrect(option.key)}
              aria-label={`${t.correct}: ${index + 1}`}
            />
            <input
              className={styles.optionInput}
              value={option.text}
              onChange={(e) => setOption(option.key, { text: e.target.value })}
              placeholder={t.optionPlaceholder(index + 1)}
              aria-label={t.optionPlaceholder(index + 1)}
              maxLength={500}
              required
            />
            <button
              type="button"
              className={styles.remove}
              onClick={() => removeOption(option.key)}
              disabled={options.length <= MIN_OPTIONS}
              aria-label={`${t.removeOption}: ${index + 1}`}
              title={t.removeOption}
            >
              ×
            </button>
          </div>
        ))}
        {options.length < MAX_OPTIONS && (
          <Button variant="ghost" onClick={() => setOptions((prev) => [...prev, newOption()])}>
            + {t.addOption}
          </Button>
        )}
      </fieldset>

      <FormField
        as="textarea"
        label={t.explanation}
        hint={t.explanationHint}
        name="explanation"
        defaultValue={question?.explanation ?? ""}
        maxLength={5000}
      />

      <div className={styles.row}>
        <FormField label={t.topic} name="topic" defaultValue={question?.topic ?? ""} maxLength={100} />
        <FormField as="select" label={t.difficulty} name="difficulty" defaultValue={question?.difficulty ?? "medium"}>
          {Object.entries(strings.difficulty).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </FormField>
        <FormField
          label={t.points}
          name="points"
          type="number"
          min={1}
          max={100}
          defaultValue={question?.points ?? 1}
          required
        />
        <FormField as="select" label={t.visibility} name="visibility" defaultValue={question?.visibility ?? "private"}>
          <option value="private">{t.visibilityPrivate}</option>
          <option value="public">{t.visibilityPublic}</option>
        </FormField>
      </div>

      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}

      <div className={styles.actions}>
        {onCancel && (
          <Button variant="ghost" onClick={onCancel}>
            {strings.common.cancel}
          </Button>
        )}
        <Button type="submit" loading={pending} disabled={!hydrated}>
          {submitLabel}
        </Button>
      </div>
    </form>
  );
}
