"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import FormField from "@/components/FormField/FormField";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import { getToken, login } from "@/services/api";
import { safeNext } from "../safe-next";
import styles from "../AuthForm.module.css";

export default function LoginForm({ next }) {
  const router = useRouter();
  const hydrated = useHydrated();
  const target = safeNext(next);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    if (getToken()) router.replace(target);
  }, [router, target]);

  async function onSubmit(event) {
    event.preventDefault();
    const formEl = event.currentTarget;
    const form = new FormData(formEl);
    setPending(true);
    setError("");
    try {
      await login({ email: form.get("email"), password: form.get("password") });
      formEl.reset(); // the hidden, kept-alive page must not hold the password
      router.replace(target);
    } catch (err) {
      setError(err.message);
    } finally {
      // Always reset: Next.js keeps visited pages alive (hidden), so a stuck
      // "pending" would still be there after logout -> login.
      setPending(false);
    }
  }

  return (
    <Card brackets className={styles.card}>
      <span className="path-label">{strings.paths.login}</span>
      <h1 className={styles.title}>{strings.auth.loginTitle}</h1>
      <p className={styles.subtitle}>{strings.auth.loginSubtitle}</p>
      <form className={styles.form} method="post" onSubmit={onSubmit}>
        <FormField label={strings.auth.email} name="email" type="email" autoComplete="email" required />
        <FormField
          label={strings.auth.password}
          name="password"
          type="password"
          autoComplete="current-password"
          required
        />
        {error && (
          <p className={styles.error} role="alert">
            {error}
          </p>
        )}
        <Button type="submit" loading={pending} disabled={!hydrated} fullWidth>
          {strings.auth.loginButton}
        </Button>
      </form>
      <p className={styles.switch}>
        {strings.auth.noAccount} <Link href="/register">{strings.auth.toRegister}</Link>
      </p>
    </Card>
  );
}
