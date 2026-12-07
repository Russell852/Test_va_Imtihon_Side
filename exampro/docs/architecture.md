# ExamPro: architecture and database design (v0.1)

## 1. System overview

```mermaid
flowchart LR
  B[Browser<br/>Next.js] -->|HTTPS /api/v1, JWT| API[FastAPI]
  API --> DB[(PostgreSQL)]
  W[Judge worker<br/>Python] -->|poll submissions<br/>FOR UPDATE SKIP LOCKED| DB
  W -->|docker run, no network| S[C++ sandbox containers]
```

- **Frontend**: Next.js (JS), talks only to the API.
- **API**: FastAPI, layers routers -> services -> models. Owns all rules, timing and grading.
- **Judge worker**: separate container with Docker access; the API never runs user code.
- **DB**: PostgreSQL, migrations by Alembic.
- Docker Compose services: `db`, `db_test`, `api`, `judge`, `web`.

## 2. Entity-relationship diagram

```mermaid
erDiagram
  users ||--o{ groups : owns
  users ||--o{ group_members : joins
  groups ||--o{ group_members : has
  users ||--o{ questions : owns
  questions ||--|{ question_options : has
  users ||--o{ tests : owns
  tests ||--o{ test_questions : contains
  questions ||--o{ test_questions : used_in
  groups ||--o{ exams : assigned
  exams ||--|{ exam_items : contains
  questions ||--o{ exam_items : question
  problems ||--o{ exam_items : problem
  users ||--o{ attempts : takes
  exams ||--o{ attempts : has
  tests ||--o{ attempts : has
  attempts ||--o{ attempt_answers : saves
  attempts ||--o{ proctor_events : logs
  users ||--o{ problems : owns
  problems ||--|{ test_cases : has
  users ||--o{ submissions : makes
  problems ||--o{ submissions : receives
  attempts ||--o{ submissions : includes
  submissions ||--o{ submission_results : per_case
  test_cases ||--o{ submission_results : checked
```

## 3. Tables

Conventions: `id uuid pk default gen_random_uuid()`, `created_at timestamptz default now()`, all times UTC.

### Identity and groups
| table | columns |
|---|---|
| **users** | email (unique, lowercase), password_hash, full_name, role (`teacher`/`student`), is_active |
| **groups** | owner_id -> users, name, invite_code (unique, 8 chars), is_archived |
| **group_members** | group_id, user_id, joined_at. PK (group_id, user_id). Students only |

### Question bank and practice tests
| table | columns |
|---|---|
| **questions** | owner_id, type (`mcq_single`), text, explanation, topic, difficulty (`easy`/`medium`/`hard`), points (default 1), visibility (`private`/`public`) |
| **question_options** | question_id, text, is_correct, position. Rule: exactly one `is_correct` per question (service-level check + partial unique index) |
| **tests** | owner_id, title, description, difficulty, duration_minutes (nullable = untimed), visibility (`private`/`group`/`public`), group_id (required when `group`), is_published |
| **test_questions** | test_id, question_id, position. PK (test_id, question_id) |

`tests` are practice: unlimited attempts, instant feedback, never affect exam grades.

### Exams
| table | columns |
|---|---|
| **exams** | owner_id, group_id, title, description, starts_at, ends_at, duration_minutes, pass_percent (default 60), is_published, shuffle (bool default true) |
| **exam_items** | exam_id, position, points, question_id (nullable), problem_id (nullable). CHECK exactly one of question_id/problem_id is set. An exam can mix MCQ and C++ problems |

### Attempts (exam and practice)
| table | columns |
|---|---|
| **attempts** | user_id, exam_id (nullable), test_id (nullable), seed (int), started_at, deadline_at (nullable for untimed practice), submitted_at, status (`in_progress`/`submitted`/`expired`), score, max_score. attempt_no (int, default 1). CHECK exactly one of exam_id/test_id. Partial UNIQUE (exam_id, user_id, attempt_no) where exam_id is not null |
| **attempt_answers** | attempt_id, question_id, selected_option_id, answered_at, is_correct (filled at grading). PK (attempt_id, question_id) |
| **exam_extra_attempts** | exam_id, user_id, extra_count (default 1), granted_by -> users, granted_at. PK (exam_id, user_id). Allowed exam attempts for a student = 1 + extra_count |
| **proctor_events** | attempt_id, kind (`tab_hidden`/`window_blur`/`fullscreen_exit`/`copy`/`paste`/`context_menu`), client_at, at (server) |

### C++ problems and judging
| table | columns |
|---|---|
| **problems** | owner_id, title, statement_md, difficulty, topic, time_limit_ms (default 1000), memory_limit_mb (default 256), starter_code, visibility (`private`/`group`/`public`), group_id |
| **test_cases** | problem_id, position, input, expected_output, is_sample, points (default 1) |
| **submissions** | user_id, problem_id, attempt_id (nullable), source_code, status (`queued`/`running`/`done`), verdict, passed_count, total_count, score, time_ms, memory_kb, compile_output, finished_at |
| **submission_results** | submission_id, test_case_id, verdict, time_ms, memory_kb. PK (submission_id, test_case_id) |

In an exam, the score of a problem = best `score` among the student's submissions for that attempt (counted only if created before `deadline_at`).

### Indexes (beyond PKs and uniques)
`group_members(user_id)`, `questions(owner_id)`, `questions(visibility, topic)`, `tests(owner_id)`, `exams(group_id, starts_at)`, `attempts(user_id, submitted_at)`, `attempts(exam_id)`, `proctor_events(attempt_id)`, `submissions(status, created_at)` where status = 'queued' (worker queue), `submissions(user_id, problem_id)`.

## 4. Access rules (summary)
| resource | teacher | student |
|---|---|---|
| group | CRUD own; sees members | join by code; sees own groups |
| question / test / problem | CRUD own; read `public` of others (copy to edit) | read `public`, or `group` ones of own groups; never `is_correct`/hidden cases before finish |
| exam | CRUD own (for own group) | sees exams of own groups; starts attempt only while open |
| attempt / submission | read all of own exams' attempts | own only |
| proctor events | read for own exams | write own (during attempt) |
| results | any attempt on any test/exam the teacher created | own attempts only |

## 5. API surface (`/api/v1`)

**Auth**: `POST /auth/register`, `POST /auth/login`, `GET /me`
**Groups**: `POST /groups`, `GET /groups`, `GET /groups/{id}` (+ members), `POST /groups/join` {code}, `DELETE /groups/{id}/members/{user_id}`, `POST /groups/{id}/regenerate-code`
**Questions**: `POST|GET /questions`, `GET|PUT|DELETE /questions/{id}`, `POST /questions/{id}/copy`
**Tests**: `GET /tests/{id}/results` (teacher: all attempts on own test, including students outside the group), `POST|GET /tests`, `GET|PUT|DELETE /tests/{id}`, `PUT /tests/{id}/questions`, `POST /tests/{id}/attempts`
**Exams**: `POST|GET /exams`, `GET|PUT|DELETE /exams/{id}`, `PUT /exams/{id}/items`, `POST /exams/{id}/attempts` (start/resume), `GET /exams/{id}/results` (teacher), `GET /exams/{id}/results/{user_id}`, `POST /exams/{id}/extra-attempts` {user_id} (teacher grants one more attempt)
**Attempts**: `GET /attempts/{id}`, `PUT /attempts/{id}/answers/{question_id}`, `POST /attempts/{id}/events`, `POST /attempts/{id}/submit`
**Problems**: `POST|GET /problems`, `GET|PUT|DELETE /problems/{id}`, `PUT /problems/{id}/test-cases`, `POST /problems/{id}/submissions`, `GET /submissions/{id}`, `POST /submissions/{id}/cancel`
**Dashboards**: `GET /dashboard/student`, `GET /dashboard/teacher`, `GET /results/me` (history + dynamics), `GET /groups/{id}/analytics`

## 6. Key flow: taking an exam
```mermaid
sequenceDiagram
  participant S as Student UI
  participant A as API
  participant D as DB
  S->>A: POST /exams/{id}/attempts
  A->>D: check group, window, existing attempt
  A->>D: insert attempt (seed, deadline_at)
  A-->>S: attempt, server_now, shuffled questions (no is_correct)
  loop each answer change
    S->>A: PUT /attempts/{id}/answers/{qid}
    A->>D: upsert (reject if now > deadline_at)
    A-->>S: saved, server_now
  end
  S->>A: POST /attempts/{id}/submit
  A->>D: grade, set score, status=submitted
  A-->>S: result
```

## 7. Dashboard metrics (from the design)
- **Student**: completed count = submitted attempts; average = mean percent; "O'tganlar" = share with percent >= pass_percent; best = max percent; dynamics = percent by month; recent results list.
- **Teacher**: total tests, total exams, total students (distinct members of own groups), active exams (published and now between starts_at and ends_at).
- **Next exam countdown**: nearest published exam of the student's groups with `starts_at` in the future.

Implementation notes (stage 5, `services/dashboard.py`):
- "Finished" = status `submitted` or `expired` (time ran out: graded at `deadline_at`). Both exams and practice tests count.
- Practice tests have no pass mark: "O'tganlar" uses 60% for them (`DEFAULT_PASS_PERCENT`), the exam's own `pass_percent` for exams.
- Percents come from `attempts.score / max_score`, which already include C++ problem points (best counted submission, created before `deadline_at`; regraded when a late verdict arrives).
- Months for dynamics are calendar months in Asia/Tashkent (UTC+5), last 6 months.
- Group analytics use the counted (best) attempt per student and exam; students who left the group but wrote its exam are still listed (decision 3).
- The countdown uses `server_now` from the API (offset to the client clock), never the client clock alone.

## 8. Decisions (confirmed by the team lead, 2026-12-05)
1. **Practice tests**: correct answers and explanations are shown only after the test is finished.
2. **Retakes**: a teacher can grant a student an extra exam attempt (`exam_extra_attempts`). Grade used for the exam result: the **best** attempt by default (change in one place: `services/exams.final_attempt`). Extra attempts are still bound by the exam window and `ends_at`.
3. **Teacher visibility**: a teacher sees results of every test, exam and problem they created, including attempts by students outside their groups (via the public bank).
4. **Judge hosting**: the judge worker runs on the **same server** as the API. See section 9 for the required hardening.
5. **Dark mode**: required, light and dark themes (see `frontend/CLAUDE.md`).

Stage 4 (C++ problems), confirmed by the team lead on 2026-12-06:
6. **Exam end**: at `deadline_at` saved answers and submissions stay as they are and the result is computed; nothing new is accepted after it. A submission created before `deadline_at` that is still being judged is finished and then counted (the result shows "tekshirilmoqda" until then).
7. **Changing answers**: MCQ answers can change until the attempt is submitted or time runs out. Every problem submission is judged; the student may resubmit any number of times, after both an accepted and a failed verdict. Problem score = best submission.
8. **One active submission per student**: a new submission is refused while the student's previous one is `queued`/`running` (`SUBMISSION_IN_PROGRESS`). The judge stops a run at the time limit; the student can also cancel their own running submission (`POST /submissions/{id}/cancel`, verdict `cancelled`, not scored) and submit a fixed version.
9. **OOP problems are postponed to v2**: stage 4 is plain stdin/stdout C++ only; no `main()` harness templates and no `docs/problem-format.md`.

## 9. Same-server judge: hardening checklist
Running untrusted C++ next to the API and DB is acceptable for an MVP only with these measures:
- Only the `judge` container can reach Docker; the `api` container never mounts the Docker socket. Prefer **rootless Docker** (or a socket proxy that allows only `create/start/wait/kill/rm` of the sandbox image) because access to the Docker socket is effectively root on the host.
- Sandboxes run with `--network none`, read-only FS, non-root, `--cap-drop ALL`, no-new-privileges, pids/memory/CPU limits (see skill `code-judge-sandbox`).
- Limit judge concurrency (e.g. 2 parallel runs) and give the `judge` service a CPU/memory cap in Compose so a busy exam cannot starve the API or the DB.
- The DB is not reachable from sandbox containers (separate Docker network, no shared volumes).
- Later, if load grows: move `judge` to its own VM; nothing else changes because it only talks to PostgreSQL.

Status (verified 2026-12-06 with `docker inspect` on a live sandbox and the judge tests):
- OK: `api` has no Docker socket and runs as non-root; sandboxes run with `--network none`, read-only root, uid 10001, `--cap-drop ALL`, `no-new-privileges`, pids 64, memory = max(512, limit)+64 MB with no swap, 1 CPU, no mounts (tmpfs only); `judge` service capped at 1 CPU / 512 MB.
- Fixed: `JUDGE_CONCURRENCY` is validated to 1..4; in `docker-compose.prod.yml` the `db` port is no longer published on the host.
- Open: the worker still mounts the root Docker socket (rootless Docker on the server is the recommended fix); sandboxes run outside the `judge` service's cgroup, so the host must have room for `JUDGE_CONCURRENCY` x (1 CPU, 576 MB) on top of `judge`.

## 10. Implementation order (matches MVP stages)
1. `users`, `groups`, `group_members` + auth
2. `questions`, `question_options`, `tests`, `test_questions`, practice `attempts`/`attempt_answers`
3. `exams`, `exam_items`, exam `attempts`, `proctor_events`
4. `problems`, `test_cases`, `submissions`, `submission_results` + judge worker
5. dashboard and analytics endpoints
