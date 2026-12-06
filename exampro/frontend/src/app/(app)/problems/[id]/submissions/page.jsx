import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import SubmissionsView from "./SubmissionsView";

export const metadata = { title: `${strings.submission.historyTitle} | ${strings.app.name}` };

// ?attempt=<id>: only the submissions of one exam attempt (teacher, from a result page).
async function WithId({ params, searchParams }) {
  const { id } = await params;
  const { attempt } = await searchParams;
  return (
    <RequireAuth>
      <SubmissionsView problemId={id} attemptId={typeof attempt === "string" ? attempt : null} />
    </RequireAuth>
  );
}

export default function Page({ params, searchParams }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <WithId params={params} searchParams={searchParams} />
    </Suspense>
  );
}
