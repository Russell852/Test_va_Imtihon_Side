import { splitDuration } from "@/lib/format";
import strings from "@/lib/strings.uz";

const x = strings.exams;

export const STATUS_TONE = { scheduled: "warning", open: "success", closed: "neutral" };

// Status as the server computed it, re-checked against the server clock
// (offsetMs = server_now - local time when the data was loaded) so a list left open updates.
export function liveStatus(exam, offsetMs) {
  const now = Date.now() + offsetMs;
  if (now < new Date(exam.starts_at).getTime()) return "scheduled";
  if (now < new Date(exam.ends_at).getTime()) return "open";
  return "closed";
}

// "Boshlanishiga: 2 soat 5 daqiqa" / "Tugashiga: ..." / "" when closed.
export function countdownText(exam, offsetMs) {
  const now = Date.now() + offsetMs;
  const status = liveStatus(exam, offsetMs);
  if (status === "closed") return "";
  const target = new Date(status === "scheduled" ? exam.starts_at : exam.ends_at).getTime();
  const { d, h, m } = splitDuration((target - now) / 1000);
  const text = x.duration(d, h, m);
  return status === "scheduled" ? x.startsIn(text) : x.endsIn(text);
}
