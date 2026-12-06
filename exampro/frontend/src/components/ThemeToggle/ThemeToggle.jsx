"use client";

import { useSyncExternalStore } from "react";
import strings from "@/lib/strings.uz";
import { THEMES, readTheme, saveTheme, subscribeTheme } from "@/lib/theme";
import styles from "./ThemeToggle.module.css";

const ICONS = {
  light: (
    <>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </>
  ),
  dark: <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" />,
  system: (
    <>
      <rect x="3" y="4" width="18" height="12" rx="2" />
      <path d="M8 20h8M12 16v4" />
    </>
  ),
};

// Cycles light -> dark -> system. Server render shows no icon (preference is client-only).
export default function ThemeToggle() {
  const theme = useSyncExternalStore(subscribeTheme, readTheme, () => null);

  const next = theme ? THEMES[(THEMES.indexOf(theme) + 1) % THEMES.length] : null;
  const label = theme ? `${strings.theme.switchTo}: ${strings.theme[theme]}` : strings.theme.switchTo;

  return (
    <button
      type="button"
      className={styles.button}
      onClick={() => next && saveTheme(next)}
      aria-label={label}
      title={label}
    >
      <svg className={styles.icon} viewBox="0 0 24 24" aria-hidden="true">
        {theme && ICONS[theme]}
      </svg>
    </button>
  );
}
