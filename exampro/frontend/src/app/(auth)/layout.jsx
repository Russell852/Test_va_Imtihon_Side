import { Suspense } from "react";
import Link from "next/link";
import CodeRain from "@/components/CodeRain/CodeRain";
import StateMessage from "@/components/StateMessage/StateMessage";
import ThemeToggle from "@/components/ThemeToggle/ThemeToggle";
import strings from "@/lib/strings.uz";
import styles from "./layout.module.css";

export default function AuthLayout({ children }) {
  return (
    <div className={styles.page}>
      {/* Dimmer, slower variant of the intro page rain. */}
      <CodeRain mode="auth" />
      <div className={styles.top}>
        <Link href="/" className={styles.brand}>
          <svg className={styles.logo} viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 3 1 9l11 6 9-4.9V17h2V9L12 3Z" />
            <path d="M5 13.2V17c0 1.7 3.1 3 7 3s7-1.3 7-3v-3.8l-7 3.8-7-3.8Z" />
          </svg>
          {strings.app.name}
        </Link>
        <ThemeToggle />
      </div>
      <main className={styles.main}>
        <Suspense fallback={<StateMessage kind="loading" />}>{children}</Suspense>
      </main>
    </div>
  );
}
