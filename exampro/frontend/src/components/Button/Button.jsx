import styles from "./Button.module.css";

// variant: "primary" | "secondary" | "ghost"
export default function Button({
  variant = "primary",
  type = "button",
  loading = false,
  disabled = false,
  fullWidth = false,
  className = "",
  children,
  ...rest
}) {
  const classes = [styles.button, styles[variant], fullWidth ? styles.full : "", className]
    .filter(Boolean)
    .join(" ");
  return (
    <button
      type={type}
      className={classes}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...rest}
    >
      {loading && <span className={styles.spinner} aria-hidden="true" />}
      {children}
    </button>
  );
}
