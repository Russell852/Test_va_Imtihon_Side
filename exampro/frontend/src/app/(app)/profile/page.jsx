import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import ProfileView from "./ProfileView";

export const metadata = { title: `${strings.pages.profile.title} | ${strings.app.name}` };

export default function Page() {
  return (
    <RequireAuth>
      <ProfileView />
    </RequireAuth>
  );
}
