"""End-to-end check of C++ judging: API -> submissions queue -> judge worker -> sandbox.

Needs the API (uvicorn) and the judge worker running against the same database.
Creates a throwaway teacher, student and public problem (unpublished and made private at the
end), submits a correct, a wrong and a non-compiling program, and expects accepted, wrong_answer and compile_error.

    cd backend && .venv/bin/python ../judge/smoke.py [http://localhost:8000/api/v1]

Exit code 0 = all good. Uses only the standard library and backend settings
(TEACHER_SIGNUP_CODE from .env).
"""

import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.core.config import settings  # noqa: E402

API = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000/api/v1"
QUEUED_HINT_SECONDS = 15  # nobody picked it up by then: the worker is not running
DONE_TIMEOUT_SECONDS = 90

GOOD = "#include <iostream>\nint main() { long long a, b; std::cin >> a >> b; std::cout << a + b << '\\n'; }\n"
WRONG = "#include <iostream>\nint main() { long long a, b; std::cin >> a >> b; std::cout << a - b << '\\n'; }\n"
BROKEN = "#include <iostream>\nint main() { std::cout << undefined_name; }\n"


def call(method: str, path: str, body=None, token: str | None = None):
    req = urllib.request.Request(API + path, method=method, headers={"Content-Type": "application/json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data, timeout=15) as res:
            raw = res.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as exc:
        sys.exit(f"FAIL {method} {path} -> {exc.code} {exc.read().decode(errors='replace')}")
    except urllib.error.URLError as exc:
        sys.exit(f"FAIL cannot reach the API at {API}: {exc.reason}. Is uvicorn running?")


def register(name: str, teacher: bool = False) -> str:
    tag = uuid.uuid4().hex[:10]
    body = {"email": f"judge-smoke-{tag}@example.com", "password": "smoke-pass-123", "full_name": name}
    if teacher:
        if not settings.teacher_signup_code:
            sys.exit("FAIL TEACHER_SIGNUP_CODE is empty in .env: cannot create the smoke-test teacher")
        body["teacher_code"] = settings.teacher_signup_code
    return call("POST", "/auth/register", body)["access_token"]


def wait_done(sub_id: str, token: str) -> dict:
    started = time.monotonic()
    while True:
        sub = call("GET", f"/submissions/{sub_id}", token=token)
        if sub["status"] == "done":
            return sub
        waited = time.monotonic() - started
        if sub["status"] == "queued" and waited > QUEUED_HINT_SECONDS:
            call("POST", f"/submissions/{sub_id}/cancel", token=token)
            sys.exit(
                f"FAIL submission still 'queued' after {QUEUED_HINT_SECONDS} s: the judge worker is not running "
                "or uses another database. Start it: docker compose up -d judge (log: docker compose logs judge)"
            )
        if waited > DONE_TIMEOUT_SECONDS:
            sys.exit(f"FAIL submission still '{sub['status']}' after {DONE_TIMEOUT_SECONDS} s (see the worker log)")
        time.sleep(1)


def main() -> None:
    teacher = register("Judge Smoke Teacher", teacher=True)
    student = register("Judge Smoke Student")

    problem_body = {
        "title": f"Judge smoke A+B {uuid.uuid4().hex[:6]}",
        "statement": "Ikki sonning yig'indisi.",
        "difficulty": "easy",
        "visibility": "public",
    }
    problem = call("POST", "/problems", {**problem_body, "is_published": False}, teacher)
    cases = [
        {"input": "2 3\n", "expected_output": "5\n", "is_sample": True, "points": 1},
        {"input": "-7 10\r\n", "expected_output": "3", "is_sample": False, "points": 1},
        {"input": "1000000000 1000000000\n", "expected_output": "2000000000\n", "is_sample": False, "points": 1},
    ]
    call("PUT", f"/problems/{problem['id']}/test-cases", {"test_cases": cases}, teacher)
    call("PUT", f"/problems/{problem['id']}", {**problem_body, "is_published": True}, teacher)

    failures = []
    # One active submission per student: send them one after another.
    programs = (("correct", GOOD, "accepted"), ("wrong", WRONG, "wrong_answer"), ("broken", BROKEN, "compile_error"))
    for name, source, want in programs:
        sub = call("POST", f"/problems/{problem['id']}/submissions", {"source_code": source}, student)
        sub = wait_done(sub["id"], student)
        line = f"{name:8} -> {sub['verdict']} ({sub['passed_count']}/{sub['total_count']})"
        ok = sub["verdict"] == want
        if want == "accepted":
            ok = ok and sub["passed_count"] == sub["total_count"] == len(cases)
        if want == "compile_error":
            ok = ok and "undefined_name" in (sub["compile_output"] or "")
        else:
            ok = ok and len(sub["results"]) == len(cases)
        # Students never get test data back, not even for samples.
        leaked = [k for r in sub["results"] for k in ("input", "expected_output", "output") if k in r]
        ok = ok and not leaked
        print(("OK   " if ok else "FAIL ") + line + (f", expected {want}" if not ok else ""))
        if not ok:
            failures.append(name)

    # A problem with submissions cannot be deleted (PROBLEM_IN_USE): hide it from the bank instead.
    call("PUT", f"/problems/{problem['id']}", {**problem_body, "visibility": "private", "is_published": False}, teacher)
    if failures:
        sys.exit(f"FAIL: {', '.join(failures)}")
    print("judge smoke test passed")


if __name__ == "__main__":
    main()
