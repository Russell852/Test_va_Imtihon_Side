"use client";

import { useId, useState } from "react";
import Avatar from "@/components/Avatar/Avatar";
import { AvatarError, fileToAvatar } from "@/lib/avatar";
import strings from "@/lib/strings.uz";
import styles from "./AvatarPicker.module.css";

const t = strings.avatar;

// Pick / change / remove a profile picture. value: data URL or null.
// onChange(dataUrl | null) may return a promise (the profile page saves right away).
// preview=false when the page already shows the avatar big.
export default function AvatarPicker({
  name = "",
  value = null,
  onChange,
  busy = false,
  disabled = false,
  preview = true,
  label,
}) {
  const inputId = useId();
  const [error, setError] = useState("");

  async function onFile(event) {
    const file = event.target.files?.[0];
    event.target.value = ""; // picking the same file again must fire onChange
    if (!file) return;
    setError("");
    try {
      await onChange(await fileToAvatar(file));
    } catch (err) {
      setError(err instanceof AvatarError ? t[err.kind] : err.message);
    }
  }

  async function onRemove() {
    setError("");
    try {
      await onChange(null);
    } catch (err) {
      setError(err.message);
    }
  }

  const off = disabled || busy;
  return (
    <div className={styles.picker}>
      {preview && <Avatar name={name} src={value} className={styles.preview} />}
      <div className={styles.side}>
        {label !== null && (
          <span className={styles.label}>
            {label ?? t.label} <span className={styles.optional}>({t.optional})</span>
          </span>
        )}
        <div className={styles.actions}>
          <label htmlFor={inputId} className={`${styles.button} ${off ? styles.disabled : ""}`}>
            {busy ? t.saving : value ? t.change : t.choose}
          </label>
          <input
            id={inputId}
            className="sr-only"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={onFile}
            disabled={off}
          />
          {value && (
            <button type="button" className={styles.remove} onClick={onRemove} disabled={off}>
              {t.remove}
            </button>
          )}
        </div>
        {error ? (
          <p className={styles.error} role="alert">
            {error}
          </p>
        ) : (
          <p className={styles.hint}>{t.hint}</p>
        )}
      </div>
    </div>
  );
}
