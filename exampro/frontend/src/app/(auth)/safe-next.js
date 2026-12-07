// After login: Bosh sahifa ("/" is the intro page for guests).
export const HOME_PATH = "/dashboard";

// Only same-site paths are allowed after login (no open redirect to //evil.com).
export function safeNext(next) {
  return typeof next === "string" && next.startsWith("/") && !next.startsWith("//") ? next : HOME_PATH;
}
