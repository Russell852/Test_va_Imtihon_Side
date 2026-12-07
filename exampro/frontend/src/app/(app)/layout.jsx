import { Suspense } from "react";
import AppBackground from "@/components/AppBackground/AppBackground";
import AuthProvider, { GuestRedirect } from "@/components/AuthProvider/AuthProvider";
import TopNav from "@/components/TopNav/TopNav";
import styles from "./layout.module.css";

// Everything under (app) needs a logged-in user. GuestRedirect sends guests to
// /login; each page wraps its content in <RequireAuth>. The layout always renders
// {children} (Next.js validates every segment for instant navigation).
export default function AppLayout({ children }) {
  return (
    <AuthProvider>
      <Suspense fallback={null}>
        <AppBackground />
        <GuestRedirect />
        <TopNav />
      </Suspense>
      <main className={styles.main}>{children}</main>
    </AuthProvider>
  );
}
