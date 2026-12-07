import styles from "./Icon.module.css";

// Small line icons (24x24) drawn with currentColor, so they follow the theme.
// Decorative only: always aria-hidden; the text next to them carries the meaning.
const PATHS = {
  exam: "M9 4h6v3H9zM7 5.5H5V21h14V5.5h-2M8.5 13l2.5 2.5 4.5-5",
  code: "M8 8 4 12l4 4M16 8l4 4-4 4M13.5 5l-3 14",
  test: "M6 3h9l4 4v14H6zM14 3v5h5M9 12h7M9 16h5",
  groups: "M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM2 21a7 7 0 0 1 14 0M17 11a3 3 0 1 0 0-6M19 21a6 6 0 0 0-3-5.2",
  chart: "M4 20V10M10 20V4M16 20v-7M22 20H2",
  user: "M12 12a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9ZM4 21a8 8 0 0 1 16 0",
  clock: "M12 21a8 8 0 1 0 0-16 8 8 0 0 0 0 16ZM12 9v4l2.5 1.5M10 2h4",
  history:"M3 12a9 9 0 1 0 3-6.7M3 4v4.5h4.5M12 7.5V12l3 2",
  key: "M14.5 9.5a4.5 4.5 0 1 1-9 0 4.5 4.5 0 0 1 9 0ZM13.3 12.7 21 20.4M17.5 16.9l2-2M15.5 14.9l1.5-1.5",
};

export default function Icon({ name, className = "" }) {
  return (
    <svg className={`${styles.icon} ${className}`.trim()} viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d={PATHS[name]} />
    </svg>
  );
}
