"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import Card from "@/components/Card/Card";
import strings from "@/lib/strings.uz";
import { createTest } from "@/services/api";
import TestSettingsForm from "../TestSettingsForm";
import styles from "../editor.module.css";

export default function NewTestView() {
  const router = useRouter();

  async function create(data) {
    const test = await createTest({ ...data, is_published: false });
    router.push(`/tests/${test.id}/edit`);
  }

  return (
    <div className={styles.page}>
      <Link href="/practice#tests" className={styles.back}>
        ← {strings.tests.teacherTitle}
      </Link>
      <h1 className={styles.title}>{strings.tests.newTitle}</h1>
      <Card>
        <TestSettingsForm submitLabel={strings.tests.form.create} onSubmit={create} />
      </Card>
    </div>
  );
}
