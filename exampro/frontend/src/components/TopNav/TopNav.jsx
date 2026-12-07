"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useSession } from "@/components/AuthProvider/AuthProvider";
import Avatar from "@/components/Avatar/Avatar";
import ThemeToggle from "@/components/ThemeToggle/ThemeToggle";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import styles from "./TopNav.module.css";

// role: shown only to that role; no role = everyone. match: other sections that light it up.
const ITEMS = [
  { href: "/dashboard", label: strings.nav.home },
  // Mashg'ulotlar = exams + C++ problems + tests; their detail pages keep their own URLs.
  { href: "/practice", label: strings.nav.practice, match: ["/exams", "/problems", "/tests", "/attempts"] },
  { href: "/questions", label: strings.nav.questions, role: "teacher" },
  { href: "/groups", label: strings.nav.groups },
  { href: "/results", label: strings.nav.results },
  { href: "/profile", label: strings.nav.profile },
];

function isActive(pathname, { href, match = [] }) {
  return [href, ...match].some((prefix) => pathname === prefix || pathname.startsWith(`${prefix}/`));
}

export default function TopNav() {
  const pathname = usePathname();
  const session = useSession();
  // Same as the server HTML (no user) until hydrated: see RequireAuth.
  const hydrated = useHydrated();
  const user = hydrated ? session.user : null;
  const { logout } = session;

  return (
    <header className={styles.bar}>
      <div className={styles.inner}>
        <Link href="/dashboard" className={styles.brand}>
          <svg className={styles.logo} viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 3 1 9l11 6 9-4.9V17h2V9L12 3Z" />
            <path d="M5 13.2V17c0 1.7 3.1 3 7 3s7-1.3 7-3v-3.8l-7 3.8-7-3.8Z" />
          </svg>
          {strings.app.name}
        </Link>

        <nav aria-label={strings.nav.label} className={styles.nav}>
          {ITEMS.filter((item) => !item.role || item.role === user?.role).map((item) => {
            const active = isActive(pathname, item);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={active ? `${styles.link} ${styles.active}` : styles.link}
                aria-current={active ? "page" : undefined}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className={styles.actions}>
          {user && (
            <Link href="/profile" className={styles.userLink}>
              <span className={styles.user}>
                <span className={styles.userName}>{user.full_name}</span>
                <span className={styles.userRole}>{strings.roles[user.role]}</span>
              </span>
              <Avatar name={user.full_name} src={user.avatar} className={styles.avatar} />
            </Link>
          )}
          <ThemeToggle />
          {user && (
            <button type="button" className={styles.logout} onClick={logout}>
              {strings.nav.logout}
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
