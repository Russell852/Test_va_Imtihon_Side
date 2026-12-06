import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import ResultView from "./ResultView";

export const metadata = { title: `${strings.result.title} | ${strings.app.name}` };

async function ResultWithId({ params }) {
  const { id } = await params;
  return (
    <RequireAuth>
      <ResultView id={id} />
    </RequireAuth>
  );
}

export default function Page({ params }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <ResultWithId params={params} />
    </Suspense>
  );
}
