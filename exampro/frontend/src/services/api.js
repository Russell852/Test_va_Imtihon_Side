// The ONLY place that talks to the backend. Components call these functions, never fetch().
import strings from "@/lib/strings.uz";

const LOCAL_API_URL = "http://localhost:8000/api/v1";
const DEV_TUNNEL_HOST = ".devtunnels.ms";
const TOKEN_KEY = "token";

// NEXT_PUBLIC_API_URL wins. Otherwise: opened through VS Code port forwarding
// (https://<id>-3000.<region>.devtunnels.ms) -> the API's tunnel on port 8000; else localhost.
function apiUrl() {
  if (process.env.NEXT_PUBLIC_API_URL) return process.env.NEXT_PUBLIC_API_URL;
  if (typeof window !== "undefined") {
    const { protocol, hostname } = window.location;
    if (hostname.endsWith(DEV_TUNNEL_HOST)) {
      return `${protocol}//${hostname.replace(/-\d+\./, "-8000.")}/api/v1`;
    }
  }
  return LOCAL_API_URL;
}

export class ApiError extends Error {
  constructor(code, status, detail) {
    super(strings.errors[code] || strings.errors.UNKNOWN);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.detail = detail;
  }
}

export function getToken() {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  window.localStorage.removeItem(TOKEN_KEY);
}

async function request(path, { method = "GET", body, signal } = {}) {
  const headers = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  const base = apiUrl();
  // Dev tunnels answer browsers with a warning page first; this header skips it for API calls.
  if (base.includes(DEV_TUNNEL_HOST)) headers["X-Tunnel-Skip-AntiPhishing-Page"] = "true";

  let res;
  try {
    res = await fetch(`${base}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (err) {
    if (err?.name === "AbortError") throw err;
    throw new ApiError("NETWORK_ERROR", 0);
  }

  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    throw new ApiError(data?.code || "UNKNOWN", res.status, data?.detail);
  }
  return data;
}

export const api = {
  get: (path, opts) => request(path, { ...opts, method: "GET" }),
  post: (path, body, opts) => request(path, { ...opts, method: "POST", body }),
  put: (path, body, opts) => request(path, { ...opts, method: "PUT", body }),
  del: (path, opts) => request(path, { ...opts, method: "DELETE" }),
};

export function getHealth(opts) {
  return api.get("/health", opts);
}

// --- auth ---------------------------------------------------------------

// Returns { access_token, token_type, user } and stores the token.
export async function login({ email, password }) {
  const data = await api.post("/auth/login", { email, password });
  setToken(data.access_token);
  return data.user;
}

// teacherCode is optional; with the right code the account becomes a teacher.
// avatar: optional data URL (see lib/avatar.js).
export async function register({ email, password, fullName, teacherCode, avatar }) {
  const data = await api.post("/auth/register", {
    email,
    password,
    full_name: fullName,
    teacher_code: teacherCode || null,
    avatar: avatar || null,
  });
  setToken(data.access_token);
  return data.user;
}

export function getMe(opts) {
  return api.get("/auth/me", opts);
}

// Own profile picture. Both return the updated user.
export function setAvatar(avatar) {
  return api.put("/auth/me/avatar", { avatar });
}

export function deleteAvatar() {
  return api.del("/auth/me/avatar");
}

export function logout() {
  clearToken();
}

// --- groups -------------------------------------------------------------

// Teacher: own groups. Student: joined groups. Returns { items, total }.
export function listGroups({ limit = 50, offset = 0 } = {}, opts) {
  return api.get(`/groups?limit=${limit}&offset=${offset}`, opts);
}

export function createGroup(name) {
  return api.post("/groups", { name });
}

export function getGroup(id, opts) {
  return api.get(`/groups/${encodeURIComponent(id)}`, opts);
}

export function joinGroup(inviteCode) {
  return api.post("/groups/join", { invite_code: inviteCode });
}

export function regenerateInviteCode(id) {
  return api.post(`/groups/${encodeURIComponent(id)}/regenerate-code`);
}

// --- question bank (teacher) -------------------------------------------

function query(params) {
  const q = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") q.set(key, String(value));
  }
  const s = q.toString();
  return s ? `?${s}` : "";
}

// params: { scope: "mine" | "public", topic, difficulty, q, limit, offset }. Returns { items, total }.
export function listQuestions(params = {}, opts) {
  return api.get(`/questions${query(params)}`, opts);
}

export function getQuestion(id, opts) {
  return api.get(`/questions/${encodeURIComponent(id)}`, opts);
}

// data: { text, explanation, topic, difficulty, points, visibility, options: [{ text, is_correct }] }
export function createQuestion(data) {
  return api.post("/questions", data);
}

export function updateQuestion(id, data) {
  return api.put(`/questions/${encodeURIComponent(id)}`, data);
}

export function deleteQuestion(id) {
  return api.del(`/questions/${encodeURIComponent(id)}`);
}

export function copyQuestion(id) {
  return api.post(`/questions/${encodeURIComponent(id)}/copy`);
}

// --- tests --------------------------------------------------------------

// Teacher: own tests (drafts too). Student: published tests open to them. { items, total }
export function listTests(params = {}, opts) {
  return api.get(`/tests${query(params)}`, opts);
}

// Owner teacher gets the questions too; a student gets only the summary.
export function getTest(id, opts) {
  return api.get(`/tests/${encodeURIComponent(id)}`, opts);
}

// data: { title, description, difficulty, duration_minutes, visibility, group_id, is_published }
export function createTest(data) {
  return api.post("/tests", data);
}

export function updateTest(id, data) {
  return api.put(`/tests/${encodeURIComponent(id)}`, data);
}

// Full ordered list of own question ids.
export function setTestQuestions(id, questionIds) {
  return api.put(`/tests/${encodeURIComponent(id)}/questions`, { question_ids: questionIds });
}

export function deleteTest(id) {
  return api.del(`/tests/${encodeURIComponent(id)}`);
}

// Teacher: every attempt on own test. { items, total }
export function listTestResults(testId, params = {}, opts) {
  return api.get(`/tests/${encodeURIComponent(testId)}/results${query(params)}`, opts);
}

// --- attempts -----------------------------------------------------------

// Student: starts a practice attempt or returns the unfinished one (resume).
// -> { id, status, questions (no answers key), answers, deadline_at, server_now, ... }
export function startAttempt(testId) {
  return api.post(`/tests/${encodeURIComponent(testId)}/attempts`);
}

export function getAttempt(id, opts) {
  return api.get(`/attempts/${encodeURIComponent(id)}`, opts);
}

// Autosave one answer; optionId null clears it. -> { question_id, option_id, server_now }
export function saveAnswer(attemptId, questionId, optionId) {
  return api.put(`/attempts/${encodeURIComponent(attemptId)}/answers/${encodeURIComponent(questionId)}`, {
    option_id: optionId,
  });
}

// Idempotent. -> result with score, correct answers and explanations.
export function submitAttempt(id) {
  return api.post(`/attempts/${encodeURIComponent(id)}/submit`);
}

// Student (own) or the teacher who owns the test/exam; only when finished.
// Exams: before ends_at a student gets answers_hidden=true (no is_correct).
export function getAttemptResult(id, opts) {
  return api.get(`/attempts/${encodeURIComponent(id)}/result`, opts);
}

// Student: own attempts, newest first; params { test_id, exam_id, limit, offset }.
export function listMyAttempts(params = {}, opts) {
  return api.get(`/attempts${query(params)}`, opts);
}

// --- exams --------------------------------------------------------------

// Teacher: own exams (drafts too). Student: published exams of own groups,
// each with `my` (attempts used/allowed, open attempt, best result). { items, total }
export function listExams(params = {}, opts) {
  return api.get(`/exams${query(params)}`, opts);
}

// Owner teacher gets items (questions with answers); a student gets only the summary.
export function getExam(id, opts) {
  return api.get(`/exams/${encodeURIComponent(id)}`, opts);
}

// data: { title, description, group_id, starts_at, ends_at (UTC ISO), duration_minutes,
//         pass_percent, shuffle, is_published }
export function createExam(data) {
  return api.post("/exams", data);
}

export function updateExam(id, data) {
  return api.put(`/exams/${encodeURIComponent(id)}`, data);
}

// items: [{ question_id } or { problem_id }, with points (null = own points)], in order.
export function setExamItems(id, items) {
  return api.put(`/exams/${encodeURIComponent(id)}/items`, { items });
}

export function deleteExam(id) {
  return api.del(`/exams/${encodeURIComponent(id)}`);
}

// Student: start an exam attempt or resume the unfinished one. Same shape as startAttempt.
export function startExamAttempt(examId) {
  return api.post(`/exams/${encodeURIComponent(examId)}/attempts`);
}

// Teacher: every student of the group with the best attempt. { items, total }
export function getExamResults(examId, opts) {
  return api.get(`/exams/${encodeURIComponent(examId)}/results`, opts);
}

// Teacher: one student's attempts and anti-cheat event timeline.
export function getExamStudentResult(examId, userId, opts) {
  return api.get(`/exams/${encodeURIComponent(examId)}/results/${encodeURIComponent(userId)}`, opts);
}

// Teacher: set extra attempts (absolute; allowed = 1 + extraCount). -> result row
export function grantExtraAttempts(examId, userId, extraCount) {
  return api.post(`/exams/${encodeURIComponent(examId)}/extra-attempts`, {
    user_id: userId,
    extra_count: extraCount,
  });
}

// Anti-cheat event of a running exam attempt. kind: tab_hidden | window_blur |
// fullscreen_exit | copy | paste | context_menu
export function sendProctorEvent(attemptId, kind) {
  return api.post(`/attempts/${encodeURIComponent(attemptId)}/events`, {
    kind,
    client_at: new Date().toISOString(),
  });
}

// --- C++ problems ---------------------------------------------------------

// Teacher: scope "mine" (own, drafts too) or "public" (bank). Student: problems open
// to them, each with `my` (best score, solved, active submission). { items, total }
export function listProblems(params = {}, opts) {
  return api.get(`/problems${query(params)}`, opts);
}

// Owner teacher gets every test (test_cases); others only the sample tests.
export function getProblem(id, opts) {
  return api.get(`/problems/${encodeURIComponent(id)}`, opts);
}

// data: { title, statement, difficulty, topic, time_limit_ms, memory_limit_mb,
//         starter_code, visibility, group_id, is_published }
export function createProblem(data) {
  return api.post("/problems", data);
}

export function updateProblem(id, data) {
  return api.put(`/problems/${encodeURIComponent(id)}`, data);
}

// testCases: [{ input, expected_output, is_sample, points }], in order (replaces all).
export function setTestCases(id, testCases) {
  return api.put(`/problems/${encodeURIComponent(id)}/test-cases`, { test_cases: testCases });
}

export function deleteProblem(id) {
  return api.del(`/problems/${encodeURIComponent(id)}`);
}

export function copyProblem(id) {
  return api.post(`/problems/${encodeURIComponent(id)}/copy`);
}

// --- submissions ------------------------------------------------------------

// Student: send a solution (attemptId inside an exam). -> submission (status "queued")
export function submitSolution(problemId, sourceCode, attemptId = null) {
  return api.post(`/problems/${encodeURIComponent(problemId)}/submissions`, {
    source_code: sourceCode,
    attempt_id: attemptId,
  });
}

// Poll every 1-2 s until status === "done". Hidden tests: number and verdict only.
export function getSubmission(id, opts) {
  return api.get(`/submissions/${encodeURIComponent(id)}`, opts);
}

// Student: stop own queued/running submission (verdict "cancelled").
export function cancelSubmission(id) {
  return api.post(`/submissions/${encodeURIComponent(id)}/cancel`);
}

// Student: own submissions; owner teacher: everyone's. params: { attempt_id, limit, offset }
export function listSubmissions(problemId, params = {}, opts) {
  return api.get(`/problems/${encodeURIComponent(problemId)}/submissions${query(params)}`, opts);
}

// --- dashboards and analytics ------------------------------------------------

// Student: stats, monthly dynamics, recent results, next exam (+ server_now for the countdown).
export function getStudentDashboard(opts) {
  return api.get("/dashboard/student", opts);
}

// Teacher: total tests / exams / students, active exams.
export function getTeacherDashboard(opts) {
  return api.get("/dashboard/teacher", opts);
}

// Student: finished attempts, newest first; params { kind: "exam" | "test", limit, offset }.
// -> { items, total, stats, dynamics }
export function getMyResults(params = {}, opts) {
  return api.get(`/results/me${query(params)}`, opts);
}

// Teacher (group owner): per-student, per-exam, per-question and per-problem stats.
// params { exam_id } narrows it to one exam.
export function getGroupAnalytics(groupId, params = {}, opts) {
  return api.get(`/groups/${encodeURIComponent(groupId)}/analytics${query(params)}`, opts);
}
