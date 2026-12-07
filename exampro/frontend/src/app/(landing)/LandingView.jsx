"use client";

import { useEffect } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Card from "@/components/Card/Card";
import CodeRain from "@/components/CodeRain/CodeRain";
import ThemeToggle from "@/components/ThemeToggle/ThemeToggle";
import strings from "@/lib/strings.uz";
import { getToken } from "@/services/api";
import { HOME_PATH } from "../(auth)/safe-next";
import styles from "./landing.module.css";

const l = strings.landing;

// Simple line icons for the three feature cards (24x24, currentColor).
const ICONS = {
  exam: "M12 3 4 6v6c0 4.5 3.4 8.3 8 9 4.6-.7 8-4.5 8-9V6l-8-3ZM8.5 12l2.5 2.5 4.5-5",
  practice: "M8 8 4 12l4 4M16 8l4 4-4 4M13.5 5l-3 14",
  analytics: "M4 20V10M10 20V4M16 20v-7M22 20H2",
};

function Logo({ className }) {
  return (
    <svg className={className} viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3 1 9l11 6 9-4.9V17h2V9L12 3Z" />
      <path d="M5 13.2V17c0 1.7 3.1 3 7 3s7-1.3 7-3v-3.8l-7 3.8-7-3.8Z" />
    </svg>
  );
}

export default function LandingView() {
  const router = useRouter();

  // Logged in: straight to Bosh sahifa (the token lives only in the browser).
  useEffect(() => {
    if (getToken()) router.replace(HOME_PATH);
  }, [router]);

  return (
    <div className={styles.page}>
      <CodeRain mode="landing" />

      <header className={styles.top}>
        <span className={styles.brand}>
          <Logo className={styles.brandLogo} />
          {strings.app.name}
        </span>
        <ThemeToggle />
      </header>

      <main className={styles.main}>
        <section className={`${styles.panel} corner-brackets`} aria-labelledby="landing-title">
          <span className="path-label">{l.path}</span>
          <div className={styles.titleRow}>
            <Logo className={styles.heroLogo} />
            <h1 id="landing-title" className={styles.title}>
              {strings.app.name}
            </h1>
          </div>
          <p className={styles.heading}>{l.heading}</p>
          <p className={styles.lead}>{l.lead}</p>
          <Link href="/login" className={styles.start}>
            {l.start} →
          </Link>
        </section>

        <section className={styles.features} aria-labelledby="landing-features">
          <h2 id="landing-features" className="sr-only">
            {l.featuresLabel}
          </h2>
          <ul className={styles.featureList}>
            {l.features.map((f) => (
              <Card as="li" key={f.key} className={styles.feature}>
                <span className={styles.featureIcon} aria-hidden="true">
                  <svg viewBox="0 0 24 24">
                    <path d={ICONS[f.key]} />
                  </svg>
                </span>
                <h3 className={styles.featureTitle}>{f.title}</h3>
                <p className={styles.featureText}>{f.text}</p>
              </Card>
            ))}
          </ul>
        </section>
      </main>
    </div>
  );
}
