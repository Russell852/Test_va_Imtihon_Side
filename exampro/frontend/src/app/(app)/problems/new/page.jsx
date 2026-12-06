import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import NewProblemView from "./NewProblemView";

export const metadata = { title: `${strings.problems.newTitle} | ${strings.app.name}` };

export default function Page() {
  return (
    <RequireAuth role="teacher">
      <NewProblemView />
    </RequireAuth>
  );
}
