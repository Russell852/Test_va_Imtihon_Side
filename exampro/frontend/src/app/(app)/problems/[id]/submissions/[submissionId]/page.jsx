import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import SubmissionDetailView from "./SubmissionDetailView";

export const metadata = { title: `${strings.submission.detailTitle} | ${strings.app.name}` };

async function WithIds({ params }) {
  const { id, submissionId } = await params;
  return (
    <RequireAuth>
      <SubmissionDetailView problemId={id} submissionId={submissionId} />
    </RequireAuth>
  );
}

export default function Page({ params }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <WithIds params={params} />
    </Suspense>
  );
}
