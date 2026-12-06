import { Suspense } from "react";
import RequireAuth from "@/components/RequireAuth/RequireAuth";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import GroupDetailView from "./GroupDetailView";

export const metadata = { title: `${strings.pages.groups.title} | ${strings.app.name}` };

// URL data ([id]) is read inside Suspense so the page shell stays static.
async function DetailWithId({ params }) {
  const { id } = await params;
  return (
    <RequireAuth>
      <GroupDetailView id={id} />
    </RequireAuth>
  );
}

export default function Page({ params }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <DetailWithId params={params} />
    </Suspense>
  );
}
