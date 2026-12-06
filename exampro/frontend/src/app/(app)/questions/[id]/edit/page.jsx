import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import QuestionEditor from "../../QuestionEditor";

export const metadata = { title: `${strings.questions.editTitle} | ${strings.app.name}` };

// URL data ([id]) is read inside Suspense so the page shell stays static.
async function EditorWithId({ params }) {
  const { id } = await params;
  return (
    <RequireAuth role="teacher">
      <QuestionEditor id={id} />
    </RequireAuth>
  );
}

export default function Page({ params }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <EditorWithId params={params} />
    </Suspense>
  );
}
