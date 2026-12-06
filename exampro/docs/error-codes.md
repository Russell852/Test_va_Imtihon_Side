# API error codes

Every error response: `{"detail": "<English, for developers>", "code": "<CODE>"}`.
The frontend shows `strings.errors[code]` from `frontend/src/lib/strings.uz.js`. Add new codes in both places.

| code | HTTP | when |
|---|---|---|
| `BAD_REQUEST` | 400 | generic bad request |
| `UNAUTHORIZED` | 401 | missing or invalid token |
| `FORBIDDEN` | 403 | wrong role or not the owner |
| `NOT_FOUND` | 404 | unknown route or resource |
| `METHOD_NOT_ALLOWED` | 405 | wrong HTTP method |
| `CONFLICT` | 409 | duplicate or stale data |
| `VALIDATION_ERROR` | 422 | request body/query failed validation |
| `EMAIL_TAKEN` | 409 | register: email already used |
| `INVALID_TEACHER_CODE` | 403 | register: teacher_code is wrong or teacher signup is disabled |
| `INVALID_CREDENTIALS` | 401 | login: wrong email or password |
| `INVALID_INVITE_CODE` | 404 | join group: no group with this invite code |
| `ALREADY_MEMBER` | 409 | join group: student is already in the group |
| `INVALID_OPTIONS` | 400 | question: not exactly one correct option |
| `QUESTION_IN_USE` | 409 | question is used in a test or has answers; copy it to edit |
| `INVALID_GROUP` | 400 | test for a group: group missing or not the teacher's own |
| `INVALID_QUESTIONS` | 400 | test questions: duplicate, unknown or not the teacher's own |
| `TEST_EMPTY` | 409 | publishing a test without questions (or emptying a published one) |
| `INVALID_ANSWER` | 400 | answer: question not in the attempt or option of another question |
| `ATTEMPT_FINISHED` | 409 | writing an answer to a submitted or expired attempt |
| `ATTEMPT_EXPIRED` | 409 | writing an answer after `deadline_at`; the attempt is closed and graded |
| `RESULT_NOT_READY` | 409 | reading the result of an attempt that is still running |
| `EXAM_NOT_OPEN` | 409 | starting an exam before `starts_at` or after `ends_at` |
| `EXAM_LOCKED` | 409 | changing the time, group or questions of a published exam that has started; changing the tests or limits of a problem used by a running exam |
| `EXAM_EMPTY` | 409 | publishing or starting an exam without questions |
| `EXAM_HAS_ATTEMPTS` | 409 | deleting an exam that students already wrote |
| `NO_ATTEMPTS_LEFT` | 409 | starting an exam after using every allowed attempt |
| `INVALID_STUDENT` | 400 | extra attempts: the user is not a student of the exam group |
| `TOO_MANY_EVENTS` | 429 | anti-cheat events: more than 30/min or 500 per attempt |
| `PROBLEM_EMPTY` | 409 | publishing or submitting to a problem without tests; adding such a problem to an exam |
| `PROBLEM_IN_USE` | 409 | deleting a problem that has submissions or is used in an exam |
| `SOURCE_TOO_LARGE` | 400 | submission source code is larger than 64 KB |
| `SUBMISSION_IN_PROGRESS` | 409 | a new submission while the student's previous one is still queued or running |
| `DB_UNAVAILABLE` | 503 | health check could not reach PostgreSQL |
| `HTTP_ERROR` | other | any other HTTP error without a specific code |
| `NETWORK_ERROR` | – | frontend only: the request never reached the API |
