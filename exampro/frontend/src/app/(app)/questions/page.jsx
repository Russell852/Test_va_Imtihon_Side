import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import QuestionsView from "./QuestionsView";

export const metadata = { title: `${strings.pages.questions.title} | ${strings.app.name}` };

export default function Page() {
  return (
    <RequireAuth role="teacher">
      <QuestionsView />
    </RequireAuth>
  );
}
