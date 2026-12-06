"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import Card from "@/components/Card/Card";
import strings from "@/lib/strings.uz";
import { createProblem } from "@/services/api";
import ProblemSettingsForm from "../ProblemSettingsForm";
import styles from "../problems.module.css";

export default function NewProblemView() {
  const router = useRouter();

  async function create(data) {
    const problem = await createProblem({ ...data, is_published: false });
    router.push(`/problems/${problem.id}/edit`);
  }

  return (
    <div className={`${styles.page} ${styles.narrow}`}>
      <Link href="/practice#problems" className={styles.back}>
        ← {strings.problems.teacherTitle}
      </Link>
      <h1 className={styles.title}>{strings.problems.newTitle}</h1>
      <Card>
        <ProblemSettingsForm submitLabel={strings.problems.form.create} onSubmit={create} />
      </Card>
    </div>
  );
}
