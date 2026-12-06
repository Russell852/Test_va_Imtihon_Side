import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import NewTestView from "./NewTestView";

export const metadata = { title: `${strings.tests.newTitle} | ${strings.app.name}` };

export default function Page() {
  return (
    <RequireAuth role="teacher">
      <NewTestView />
    </RequireAuth>
  );
}
