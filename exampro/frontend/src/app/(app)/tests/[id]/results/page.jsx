import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import TestResultsView from "./TestResultsView";

export const metadata = { title: `${strings.testResults.title} | ${strings.app.name}` };

async function ResultsWithId({ params }) {
  const { id } = await params;
  return (
    <RequireAuth role="teacher">
      <TestResultsView testId={id} />
    </RequireAuth>
  );
}

export default function Page({ params }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <ResultsWithId params={params} />
    </Suspense>
  );
}
