"use client";

import { useState } from "react";
import Button from "@/components/Button/Button";
import FormField from "@/components/FormField/FormField";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import styles from "../../problems.module.css";

const e = strings.problems.editor;

const blank = () => ({ input: "", expected_output: "", is_sample: false, points: 1 });

// Every test of the problem (input, expected output, sample flag, points), saved
// together (PUT replaces the list). onSave(tests) may throw ApiError.
export default function TestCasesEditor({ initial, onSave }) {
  const [tests, setTests] = useState(() =>
    initial.map(({ input, expected_output, is_sample, points }) => ({ input, expected_output, is_sample, points })),
  );
  const [dirty, setDirty] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  function change(index, patch) {
    setTests((prev) => prev.map((t, i) => (i === index ? { ...t, ...patch } : t)));
    setDirty(true);
  }

  function remove(index) {
    setTests((prev) => prev.filter((_, i) => i !== index));
    setDirty(true);
  }

  function add() {
    setTests((prev) => [...prev, blank()]);
    setDirty(true);
  }

  async function save() {
    setPending(true);
    setError("");
    try {
      await onSave(tests.map((t) => ({ ...t, points: Number(t.points) || 1 })));
      setDirty(false);
    } catch (err) {
      setError(err.message);
    } finally {
      setPending(false);
    }
  }

  const points = tests.reduce((sum, t) => sum + (Number(t.points) || 0), 0);

  return (
    <div className={styles.solver}>
      <p className={styles.muted}>{e.testsNote}</p>
      <p className={styles.muted}>{e.testsMeta(tests.length, points)}</p>
      {tests.length === 0 ? (
        <StateMessage kind="empty" text={e.noTests} />
      ) : (
        <ol className={styles.testList}>
          {tests.map((test, index) => (
            // Tests have no id before saving; the position is their identity here.
            <li key={index} className={styles.testItem}>
              <div className={styles.testHeader}>
                <strong>{e.testNo(index + 1)}</strong>
                <div className={styles.testOptions}>
                  <label className={styles.check}>
                    <input
                      type="checkbox"
                      checked={test.is_sample}
                      onChange={(ev) => change(index, { is_sample: ev.target.checked })}
                    />
                    {e.sample}
                  </label>
                  <label className={styles.check}>
                    {e.points}
                    <input
                      type="number"
                      className={styles.pointsInput}
                      min={1}
                      max={100}
                      value={test.points}
                      onChange={(ev) => change(index, { points: ev.target.value })}
                    />
                  </label>
                  <Button variant="ghost" onClick={() => remove(index)} aria-label={`${e.removeTest}: ${index + 1}`}>
                    × {e.removeTest}
                  </Button>
                </div>
              </div>
              <div className={styles.testFields}>
                <FormField
                  as="textarea"
                  label={e.input}
                  value={test.input}
                  onChange={(ev) => change(index, { input: ev.target.value })}
                  rows={4}
                  spellCheck={false}
                  maxLength={100000}
                />
                <FormField
                  as="textarea"
                  label={e.expected}
                  value={test.expected_output}
                  onChange={(ev) => change(index, { expected_output: ev.target.value })}
                  rows={4}
                  spellCheck={false}
                  maxLength={100000}
                  required
                />
              </div>
            </li>
          ))}
        </ol>
      )}
      {error && (
        <p className={styles.error} role="alert">
          {error}
        </p>
      )}
      <div className={styles.actionsRow}>
        {dirty && <span className={styles.muted}>{e.unsaved}</span>}
        <Button variant="secondary" onClick={add} disabled={tests.length >= 50}>
          + {e.addTest}
        </Button>
        <Button onClick={save} loading={pending} disabled={!dirty}>
          {e.saveTests}
        </Button>
      </div>
    </div>
  );
}
