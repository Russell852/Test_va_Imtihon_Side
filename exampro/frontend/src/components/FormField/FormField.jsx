import { useId } from "react";
import styles from "./FormField.module.css";

// Label + control + optional hint. as: "input" (default) | "textarea" | "select".
// For "select" pass <option> elements as children. Extra props go to the control.
export default function FormField({ label, hint, as: Control = "input", className = "", children, ...controlProps }) {
  const id = useId();
  const hintId = hint ? `${id}-hint` : undefined;
  const controlClass = Control === "textarea" ? `${styles.input} ${styles.textarea}` : styles.input;
  return (
    <div className={`${styles.field} ${className}`.trim()}>
      <label htmlFor={id} className={styles.label}>
        {label}
      </label>
      <Control id={id} className={controlClass} aria-describedby={hintId} {...controlProps}>
        {children}
      </Control>
      {hint && (
        <span id={hintId} className={styles.hint}>
          {hint}
        </span>
      )}
    </div>
  );
}
