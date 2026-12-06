import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import NewExamView from "./NewExamView";

export const metadata = { title: `${strings.exams.newTitle} | ${strings.app.name}` };

export default function Page() {
  return (
    <RequireAuth role="teacher">
      <NewExamView />
    </RequireAuth>
  );
}
