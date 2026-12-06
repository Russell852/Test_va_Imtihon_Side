"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import Card from "@/components/Card/Card";
import strings from "@/lib/strings.uz";
import { createExam } from "@/services/api";
import editorStyles from "../../tests/editor.module.css";
import ExamSettingsForm from "../ExamSettingsForm";

export default function NewExamView() {
  const router = useRouter();

  async function create(data) {
    const exam = await createExam({ ...data, is_published: false });
    router.push(`/exams/${exam.id}/edit`);
  }

  return (
    <div className={editorStyles.page}>
      <Link href="/practice#exams" className={editorStyles.back}>
        ← {strings.exams.teacherTitle}
      </Link>
      <h1 className={editorStyles.title}>{strings.exams.newTitle}</h1>
      <Card>
        <ExamSettingsForm submitLabel={strings.exams.form.create} onSubmit={create} />
      </Card>
    </div>
  );
}
