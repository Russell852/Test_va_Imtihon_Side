import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import ProblemEditor from "./ProblemEditor";

export const metadata = { title: `${strings.problems.editor.title} | ${strings.app.name}` };

async function WithId({ params }) {
  const { id } = await params;
  return (
    <RequireAuth role="teacher">
      <ProblemEditor id={id} />
    </RequireAuth>
  );
}

export default function Page({ params }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <WithId params={params} />
    </Suspense>
  );
}
