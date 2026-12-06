"use client";

import { useEffect, useState } from "react";
import strings from "@/lib/strings.uz";
import styles from "./Countdown.module.css";

const c = strings.countdown;

function left(targetMs, offsetMs) {
  return Math.max(0, Math.floor((targetMs - (Date.now() + offsetMs)) / 1000));
}

// Time until targetAt by the SERVER clock: offsetMs = server_now - client clock at load
// (see useServerOffset), so a wrong PC clock does not change the countdown.
export default function Countdown({ targetAt, offsetMs = 0, onDone }) {
  const targetMs = new Date(targetAt).getTime();
  const [seconds, setSeconds] = useState(() => left(targetMs, offsetMs));

  useEffect(() => {
    const tick = () => {
      const value = left(targetMs, offsetMs);
      setSeconds(value);
      if (value === 0) onDone?.();
      return value;
    };
    if (tick() === 0) return undefined;
    const id = setInterval(() => {
      if (tick() === 0) clearInterval(id);
    }, 1000);
    return () => clearInterval(id);
  }, [targetMs, offsetMs, onDone]);

  // Like the design: "2 kun : 14 soat : 32 daqiqa"; under a day, hours : minutes : seconds.
  const days = Math.floor(seconds / 86400);
  const hours = Math.floor((seconds % 86400) / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const parts = days
    ? [[days, c.days], [hours, c.hours], [minutes, c.minutes]]
    : [[hours, c.hours], [minutes, c.minutes], [seconds % 60, c.seconds]];

  return (
    <div className={styles.countdown} role="timer" aria-label={c.label}>
      {parts.map(([value, label], i) => (
        <div key={label} className={styles.part}>
          {i > 0 && (
            <span className={styles.sep} aria-hidden="true">
              :
            </span>
          )}
          <div className={styles.cell}>
            <span className={styles.value}>{String(value).padStart(2, "0")}</span>
            <span className={styles.label}>{label}</span>
          </div>
        </div>
      ))}
    </div>
  );
}
