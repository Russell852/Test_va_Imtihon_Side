import strings from "@/lib/strings.uz";
import LandingView from "./LandingView";

export const metadata = { title: `${strings.app.name} | ${strings.pages.landing.title}` };

// "/": intro page for guests. Logged-in users are sent to /dashboard (in LandingView).
// Outside the (app) group on purpose: its layout sends guests to /login.
export default function Page() {
  return <LandingView />;
}
