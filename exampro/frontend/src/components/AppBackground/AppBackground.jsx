"use client";

import { usePathname } from "next/navigation";
import CodeRain from "@/components/CodeRain/CodeRain";

// Pages where the student must not be distracted: the background stays still.
// /tests/<id>/take, /exams/<id>/take, /problems/<id> (solving; not /problems/new).
const STILL = [/^\/(tests|exams)\/[^/]+\/take\/?$/, /^\/problems\/(?!new\/?$)[^/]+\/?$/];

// Faint 0/1 background of the pages inside the app. Uses usePathname, so the
// layout renders it inside <Suspense>.
export default function AppBackground() {
  const pathname = usePathname();
  const still = STILL.some((re) => re.test(pathname));
  return <CodeRain mode={still ? "static" : "ambient"} />;
}
