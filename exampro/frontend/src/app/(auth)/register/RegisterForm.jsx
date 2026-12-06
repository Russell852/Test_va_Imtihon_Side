"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Button from "@/components/Button/Button";
import Card from "@/components/Card/Card";
import FormField from "@/components/FormField/FormField";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";
import { getToken, register } from "@/services/api";
import styles from "../AuthForm.module.css";

export default function RegisterForm() {
  const router = useRouter();
  const hydrated = useHydrated();
  const [isTeacher, setIsTeacher] = useState(false);
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  useEffect(() => {
    if (getToken()) router.replace("/");
  }, [router]);

  async function onSubmit(event) {
    event.preventDefault();
    const formEl = event.currentTarget;
    const form = new FormData(formEl);
    setPending(true);
    setError("");
    try {
      await register({
        fullName: form.get("fullName"),
        email: form.get("email"),
        password: form.get("password"),
        teacherCode: isTeacher ? form.get("teacherCode") : null,
      });
      formEl.reset(); // the hidden, kept-alive page must not hold the password
      setIsTeacher(false);
      router.replace("/");
    } catch (err) {
      setError(err.message);
    } finally {
      // Always reset: Next.js keeps visited pages alive (hidden), so a stuck
      // "pending" would still be there after logout -> login.
      setPending(false);
    }
  }

  return (
    <Card className={styles.card}>
      <h1 className={styles.title}>{strings.auth.registerTitle}</h1>
      <p className={styles.subtitle}>{strings.auth.registerSubtitle}</p>
      <form className={styles.form} method="post" onSubmit={onSubmit}>
        <FormField
          label={strings.auth.fullName}
          name="fullName"
          autoComplete="name"
          maxLength={100}
          required
        />
        <FormField label={strings.auth.email} name="email" type="email" autoComplete="email" required />
        <FormField
          label={strings.auth.password}
          hint={strings.auth.passwordHint}
          name="password"
          type="password"
          autoComplete="new-password"
          minLength={8}
          maxLength={128}
          required
        />
        <label className={styles.check}>
          <input
            type="checkbox"
            checked={isTeacher}
            onChange={(e) => setIsTeacher(e.target.checked)}
            // A click before hydration would tick the box without showing the code field.
            disabled={!hydrated}
          />
          {strings.auth.isTeacher}
        </label>
        {isTeacher && (
          <FormField
            label={strings.auth.teacherCode}
            hint={strings.auth.teacherCodeHint}
            name="teacherCode"
            autoComplete="off"
            required
          />
        )}
        {error && (
          <p className={styles.error} role="alert">
            {error}
          </p>
        )}
        <Button type="submit" loading={pending} disabled={!hydrated} fullWidth>
          {strings.auth.registerButton}
        </Button>
      </form>
      <p className={styles.switch}>
        {strings.auth.hasAccount} <Link href="/login">{strings.auth.toLogin}</Link>
      </p>
    </Card>
  );
}
