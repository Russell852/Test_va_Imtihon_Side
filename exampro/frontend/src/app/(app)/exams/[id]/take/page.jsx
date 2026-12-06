import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import ExamTakeView from "./ExamTakeView";

export const metadata = { title: `${strings.exams.studentTitle} | ${strings.app.name}` };

async function TakeWithId({ params }) {
  const { id } = await params;
  return (
    <RequireAuth role="student">
      <ExamTakeView examId={id} />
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
