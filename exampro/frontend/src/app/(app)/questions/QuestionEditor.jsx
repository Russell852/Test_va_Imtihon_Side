"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Card from "@/components/Card/Card";
import QuestionForm from "@/components/QuestionForm/QuestionForm";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { createQuestion, getQuestion, updateQuestion } from "@/services/api";
import styles from "./editor.module.css";

const t = strings.questions;

// New question (no id) or edit an existing one.
export default function QuestionEditor({ id }) {
  const router = useRouter();
  const [state, setState] = useState(id ? { status: "loading" } : { status: "ready", question: null });

  const load = useCallback(() => {
    if (!id) return;
    getQuestion(id)
      .then((question) => setState({ status: "ready", question }))
      .catch((error) => setState({ status: "error", error }));
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  async function save(data) {
    if (id) await updateQuestion(id, data);
    else await createQuestion(data);
    router.push("/questions");
  }

  let body;
  if (state.status === "loading") body = <StateMessage kind="loading" />;
  else if (state.status === "error") body = <StateMessage kind="error" text={state.error.message} onRetry={load} />;
  else
    body = (
      <Card>
        <QuestionForm
          key={state.question?.id ?? "new"}
          question={state.question}
          submitLabel={strings.common.save}
          onSubmit={save}
          onCancel={() => router.push("/questions")}
        />
      </Card>
    );

  return (
    <div className={styles.page}>
      <Link href="/questions" className={styles.back}>
        ← {t.title}
      </Link>
      <h1 className={styles.title}>{id ? t.editTitle : t.newTitle}</h1>
      {body}
    </div>
  );
}
