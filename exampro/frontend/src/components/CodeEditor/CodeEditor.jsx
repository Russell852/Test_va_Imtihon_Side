"use client";

import { useId, useRef } from "react";
import styles from "./CodeEditor.module.css";

const INDENT = "    ";

// Plain <textarea> code field (no editor library): monospace, Tab indents,
// Ctrl/Cmd+Enter calls onSubmit. Controlled: value + onChange(text).
export default function CodeEditor({ label, hint, value, onChange, onSubmit, readOnly = false, rows = 18 }) {
  const id = useId();
  const ref = useRef(null);

  function insert(text) {
    const el = ref.current;
    const { selectionStart: start, selectionEnd: end } = el;
    const next = value.slice(0, start) + text + value.slice(end);
    onChange(next);
    // Put the caret after the inserted text once React has rendered the new value.
    requestAnimationFrame(() => {
      el.selectionStart = el.selectionEnd = start + text.length;
    });
  }

  function handleKeyDown(event) {
    if (readOnly) return;
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      onSubmit?.();
      return;
    }
    if (event.key === "Tab" && !event.shiftKey && !event.altKey) {
      event.preventDefault();
      insert(INDENT);
      return;
    }
    if (event.key === "Enter" && !event.shiftKey) {
      // Keep the indentation of the current line.
      const start = event.currentTarget.selectionStart;
      const lineStart = value.lastIndexOf("\n", start - 1) + 1;
      const indent = /^[ \t]*/.exec(value.slice(lineStart, start))[0];
      if (indent) {
        event.preventDefault();
        insert(`\n${indent}`);
      }
    }
  }

  return (
    <div className={styles.field}>
      {label && (
        <label htmlFor={id} className={styles.label}>
          {label}
        </label>
      )}
      <textarea
        id={id}
        ref={ref}
        className={styles.code}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={handleKeyDown}
        readOnly={readOnly}
        rows={rows}
        spellCheck={false}
        autoCapitalize="off"
        autoComplete="off"
        autoCorrect="off"
        wrap="off"
        aria-describedby={hint ? `${id}-hint` : undefined}
      />
      {hint && (
        <span id={`${id}-hint`} className={styles.hint}>
          {hint}
        </span>
      )}
    </div>
  );
}
