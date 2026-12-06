"use client";

import { useAuth } from "@/components/AuthProvider/AuthProvider";
import StudentHome from "./StudentHome";
import TeacherHome from "./TeacherHome";

// Bosh sahifa: different dashboards per role (the API checks the role too).
export default function HomeView() {
  const { user } = useAuth();
  return user.role === "teacher" ? <TeacherHome user={user} /> : <StudentHome user={user} />;
}
