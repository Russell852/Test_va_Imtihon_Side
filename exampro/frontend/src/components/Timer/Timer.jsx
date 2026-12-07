"use client";

import { useEffect, useRef, useState } from "react";
import Icon from "@/components/Icon/Icon";
import strings from "@/lib/strings.uz";
import styles from "./Timer.module.css";

function secondsLeft(deadlineMs, offsetMs) {
  return Math.max(0, Math.ceil((deadlineMs - (Date.now() + offsetMs)) / 1000));
}

function format(total) {
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  return [h, m, s].map((n) => String(n).padStart(2, "0")).join(":");
}

// Remaining time from the SERVER deadline. offsetMs = server clock - client clock,
// measured when the attempt was loaded, so a wrong PC clock does not matter.
export default function Timer({ deadlineAt, offsetMs = 0, onExpire }) {
  const deadlineMs = new Date(deadlineAt).getTime();
  const [left, setLeft] = useState(() => secondsLeft(deadlineMs, offsetMs));
  const expired = useRef(false);
  const onExpireRef = useRef(onExpire);

  useEffect(() => {
    onExpireRef.current = onExpire;
  }, [onExpire]);

  useEffect(() => {
    expired.current = false;
    const tick = () => {
      const value = secondsLeft(deadlineMs, offsetMs);
      setLeft(value);
      if (value === 0 && !expired.current) {
        expired.current = true;
        onExpireRef.current?.();
      }
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [deadlineMs, offsetMs]);

  const tone = left <= 60 ? styles.danger : left <= 300 ? styles.warning : "";
  return (
    <div className={`${styles.timer} ${tone}`}>
      <span className={styles.icon} aria-hidden="true">
        <Icon name="clock" />
      </span>
      <div>
        <div className={styles.value} role="timer" aria-label={strings.attempt.timeLeft}>
          {format(left)}
        </div>
        <div className={styles.label}>{strings.attempt.timeLeft}</div>
      </div>
    </div>
  );
}
