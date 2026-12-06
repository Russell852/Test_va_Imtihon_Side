import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import StudentExamView from "./StudentExamView";

export const metadata = { title: `${strings.examResults.title} | ${strings.app.name}` };

async function WithIds({ params }) {
  const { id, userId } = await params;
  return (
    <RequireAuth role="teacher">
      <StudentExamView examId={id} userId={userId} />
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
