// Only same-site paths are allowed after login (no open redirect to //evil.com).
export function safeNext(next) {
  return typeof next === "string" && next.startsWith("/") && !next.startsWith("//") ? next : "/";
}
