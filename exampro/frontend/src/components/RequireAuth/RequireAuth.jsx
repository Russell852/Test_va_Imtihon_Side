"use client";

import { useSession } from "@/components/AuthProvider/AuthProvider";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import { useHydrated } from "@/lib/useHydrated";

// Page-level guard: shows the page only for a logged-in user (and the given role).
// Guests see the loading state while GuestRedirect sends them to /login.
// The API checks roles too; this only avoids showing a page that would fail.
// Until this boundary is hydrated it renders what the server rendered (loading):
// dynamic pages stream in Suspense boundaries that may hydrate after the session
// has loaded, and rendering the page then would not match the server HTML.
export default function RequireAuth({ role, children }) {
  const { status, user, error, reload } = useSession();
  const hydrated = useHydrated();
  if (!hydrated) return <StateMessage kind="loading" />;
  if (status === "authenticated") {
    if (role && user.role !== role) return <StateMessage kind="error" text={role === "teacher" ? strings.common.teachersOnly : strings.common.studentsOnly} />;
    return children;
  }
  if (status === "error") return <StateMessage kind="error" text={error.message} onRetry={reload} />;
  return <StateMessage kind="loading" />;
}
