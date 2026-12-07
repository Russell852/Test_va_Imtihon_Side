"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { ApiError, getMe, getToken, logout as clearSession } from "@/services/api";

const AuthContext = createContext(null);

async function loadSession() {
  if (!getToken()) return { status: "anonymous", user: null };
  try {
    return { status: "authenticated", user: await getMe() };
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      clearSession(); // expired or invalid token
      return { status: "anonymous", user: null };
    }
    return { status: "error", user: null, error: err };
  }
}

// Loads the current user once. Always renders {children} (Next.js validates every
// route segment); pages decide what to show with <RequireAuth>.
export default function AuthProvider({ children }) {
  const router = useRouter();
  const [session, setSession] = useState({ status: "loading", user: null });

  const reload = useCallback(() => {
    loadSession().then(setSession);
  }, []);

  useEffect(() => {
    reload();
  }, [reload]);

  const logout = useCallback(() => {
    clearSession();
    router.replace("/login");
  }, [router]);

  // After the user changes own data (e.g. the profile picture) the API returns the new user.
  const updateUser = useCallback((user) => {
    setSession((prev) => (prev.status === "authenticated" ? { ...prev, user } : prev));
  }, []);

  const value = useMemo(
    () => ({ ...session, reload, logout, updateUser }),
    [session, reload, logout, updateUser],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// Sends guests to /login?next=<current page>. Reads the URL, so the layout
// renders it inside its own <Suspense>.
export function GuestRedirect() {
  const { status } = useSession();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (status === "anonymous") {
      router.replace(`/login?next=${encodeURIComponent(pathname)}`);
    }
  }, [status, router, pathname]);

  return null;
}

// { status: "loading" | "authenticated" | "anonymous" | "error", user, error, reload, logout, updateUser }
export function useSession() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useSession must be used inside <AuthProvider>");
  return ctx;
}

// For components rendered inside <RequireAuth>: the user is guaranteed.
export function useAuth() {
  const { user, logout, updateUser } = useSession();
  if (!user) throw new Error("useAuth must be used inside <RequireAuth>");
  return { user, logout, updateUser };
}
