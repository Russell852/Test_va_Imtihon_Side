import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import PracticeView from "./PracticeView";

export const metadata = { title: `${strings.pages.practice.title} | ${strings.app.name}` };

export default function Page() {
  return (
    <RequireAuth>
      <PracticeView />
    </RequireAuth>
  );
}
