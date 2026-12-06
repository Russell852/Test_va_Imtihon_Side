import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import GroupsView from "./GroupsView";

export const metadata = { title: `${strings.pages.groups.title} | ${strings.app.name}` };

export default function Page() {
  return (
    <RequireAuth>
      <GroupsView />
    </RequireAuth>
  );
}
