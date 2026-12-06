"use client";

import { useAuth } from "@/components/AuthProvider/AuthProvider";
import StudentResults from "./StudentResults";
import TeacherResults from "./TeacherResults";

// Natijalar: a student's own history; a teacher's entry to group analytics and exam results.
export default function ResultsView() {
  const { user } = useAuth();
  return user.role === "teacher" ? <TeacherResults /> : <StudentResults />;
}
