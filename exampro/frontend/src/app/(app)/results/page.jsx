import RequireAuth from "@/components/RequireAuth/RequireAuth";
import strings from "@/lib/strings.uz";
import ResultsView from "./ResultsView";

export const metadata = { title: `${strings.pages.results.title} | ${strings.app.name}` };

export default function Page() {
  return (
    <RequireAuth>
      <ResultsView />
    </RequireAuth>
  );
}
