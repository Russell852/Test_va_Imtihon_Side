import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import TakeView from "./TakeView";

export const metadata = { title: `${strings.tests.studentTitle} | ${strings.app.name}` };

async function TakeWithId({ params }) {
  const { id } = await params;
  return (
    <RequireAuth role="student">
      <TakeView testId={id} />
    </RequireAuth>
  );
}

export default function Page({ params }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <TakeWithId params={params} />
    </Suspense>
  );
}
