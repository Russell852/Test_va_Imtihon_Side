import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import ProblemView from "./ProblemView";

export const metadata = { title: `${strings.problems.studentTitle} | ${strings.app.name}` };

async function WithId({ params }) {
  const { id } = await params;
  return (
    <RequireAuth>
      <ProblemView id={id} />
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
