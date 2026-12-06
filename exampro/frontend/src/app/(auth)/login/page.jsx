import { Suspense } from "react";
import StateMessage from "@/components/StateMessage/StateMessage";
import strings from "@/lib/strings.uz";
import LoginForm from "./LoginForm";

export const metadata = { title: `${strings.pages.login.title} | ${strings.app.name}` };

// URL data (?next=) is read inside Suspense so the page shell stays static.
async function LoginWithNext({ searchParams }) {
  const { next } = await searchParams;
  return <LoginForm next={next} />;
}

export default function Page({ searchParams }) {
  return (
    <Suspense fallback={<StateMessage kind="loading" />}>
      <LoginWithNext searchParams={searchParams} />
    </Suspense>
  );
}
