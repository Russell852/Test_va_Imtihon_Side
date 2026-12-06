import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import GroupAnalyticsView from "./GroupAnalyticsView";

export const metadata = { title: `${strings.home.analytics} | ${strings.app.name}` };

// URL data ([id]) is read inside Suspense so the page shell stays static.
async function WithId({ params }) {
  const { id } = await params;
  return (
    <RequireAuth role="teacher">
      <GroupAnalyticsView groupId={id} />
    </RequireAuth>
  );
}

export default function Page({ params }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <WithId params={params} />
    </Suspense>
  );
}
