import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import QuestionEditor from "../QuestionEditor";

export const metadata = { title: `${strings.questions.newTitle} | ${strings.app.name}` };

export default function Page() {
  return (
    <RequireAuth role="teacher">
      <QuestionEditor />
    </RequireAuth>
  );
}
