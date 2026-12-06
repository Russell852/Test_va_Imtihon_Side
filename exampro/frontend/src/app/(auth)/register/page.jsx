import strings from "@/lib/strings.uz";
import RegisterForm from "./RegisterForm";

export const metadata = { title: `${strings.pages.register.title} | ${strings.app.name}` };

export default function Page() {
  return <RegisterForm />;
}
