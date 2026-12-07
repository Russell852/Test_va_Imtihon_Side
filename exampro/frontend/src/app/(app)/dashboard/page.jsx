import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import HomeView from "../HomeView";

export const metadata = { title: `${strings.pages.home.title} | ${strings.app.name}` };

// Bosh sahifa (role-based). "/" is the intro page for guests.
export default function Page() {
  return (
    <RequireAuth>
      <HomeView />
    </RequireAuth>
  );
}
