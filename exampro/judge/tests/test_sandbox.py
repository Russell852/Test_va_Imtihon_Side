"""Real sandbox runs (Docker). Required by the code-judge-sandbox skill: hostile
programs must end with a safe verdict and must not escape the container."""

import time

import pytest
from sandbox import TestData, judge

SUM = """
#include <iostream>
int main() { long long a, b; std::cin >> a >> b; std::cout << a + b << std::endl; }
"""

TESTS = [TestData(1, "1 2\n", "3\n", True), TestData(2, "5 7", "12", False)]


def run(image, source, tests=TESTS, time_limit_ms=1000, memory_limit_mb=64, **kw):
    return judge(source, tests, time_limit_ms, memory_limit_mb, image=image, **kw)


def test_accepted(sandbox_image):
    result = run(sandbox_image, SUM)
    assert result.verdict == "accepted"
    assert [t.verdict for t in result.tests] == ["accepted", "accepted"]
    assert all(t.time_ms is not None and t.memory_kb for t in result.tests)


def test_wrong_answer_on_one_test(sandbox_image):
    tests = [*TESTS, TestData(3, "1 1", "3", False)]
    result = run(sandbox_image, SUM, tests)
    assert result.verdict == "wrong_answer"
    assert [t.verdict for t in result.tests] == ["accepted", "accepted", "wrong_answer"]


def test_compile_error(sandbox_image):
    result = run(sandbox_image, "int main() { return }")
    assert result.verdict == "compile_error"
    assert "error" in result.compile_output
    assert result.tests == []


def test_infinite_loop_is_time_limit(sandbox_image):
    start = time.monotonic()
    result = run(sandbox_image, "int main() { volatile long x = 0; for (;;) x++; }", TESTS[:1])
    assert result.verdict == "time_limit_exceeded"
    assert time.monotonic() - start < 30


def test_sleeping_program_is_stopped_by_wall_clock(sandbox_image):
    src = "#include <unistd.h>\nint main() { sleep(100); }"
    result = run(sandbox_image, src, TESTS[:1])
    assert result.verdict == "time_limit_exceeded"


def test_fork_bomb_is_contained(sandbox_image):
    src = "#include <unistd.h>\nint main() { for (;;) fork(); }"
    result = run(sandbox_image, src, TESTS[:1])
    assert result.verdict in {"time_limit_exceeded", "runtime_error"}
    # The sandbox is still usable for the next submission.
    assert run(sandbox_image, SUM).verdict == "accepted"


def test_huge_output_is_capped(sandbox_image):
    src = '#include <cstdio>\nint main() { for (;;) std::puts("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"); }'
    result = run(sandbox_image, src, TESTS[:1])
    assert result.verdict == "output_limit_exceeded"


def test_memory_limit(sandbox_image):
    src = """
#include <vector>
#include <iostream>
int main() { std::vector<char> v(200 * 1024 * 1024, 1); std::cout << (int)v[12345] << std::endl; }
"""
    result = run(sandbox_image, src, TESTS[:1], memory_limit_mb=64)
    assert result.verdict == "memory_limit_exceeded"


def test_runtime_error(sandbox_image):
    src = "int main() { int *p = nullptr; return *p; }"
    assert run(sandbox_image, src, TESTS[:1]).verdict == "runtime_error"


def test_reading_etc_passwd_shows_only_the_sandbox(sandbox_image):
    # The container has its own /etc/passwd (no host users); the program just gets
    # a wrong answer, it cannot reach the host file system.
    src = """
#include <fstream>
#include <iostream>
#include <string>
int main() {
    std::ifstream f("/etc/passwd"); std::string s, all;
    while (std::getline(f, s)) all += s + "|";
    std::cout << all << std::endl;
}
"""
    tests = [TestData(1, "", "runner", False)]
    result = run(sandbox_image, src, tests)
    assert result.verdict == "wrong_answer"


def test_cannot_write_outside_work_dir(sandbox_image):
    src = """
#include <cstdio>
int main() { FILE *f = std::fopen("/etc/evil", "w"); std::puts(f ? "open" : "denied"); }
"""
    tests = [TestData(1, "", "denied", False)]
    assert run(sandbox_image, src, tests).verdict == "accepted"


def test_network_is_unreachable(sandbox_image):
    src = """
#include <arpa/inet.h>
#include <cstdio>
#include <sys/socket.h>
#include <unistd.h>
int main() {
    int s = socket(AF_INET, SOCK_STREAM, 0);
    sockaddr_in a{}; a.sin_family = AF_INET; a.sin_port = htons(53);
    inet_pton(AF_INET, "1.1.1.1", &a.sin_addr);
    std::puts(connect(s, (sockaddr *)&a, sizeof a) == 0 ? "connected" : "blocked");
}
"""
    tests = [TestData(1, "", "blocked", False)]
    assert run(sandbox_image, src, tests).verdict == "accepted"


def test_cancel_stops_before_next_test(sandbox_image):
    calls = []

    def cancelled():
        calls.append(1)
        return len(calls) > 1

    assert run(sandbox_image, SUM, cancelled=cancelled) is None
    assert len(calls) == 2
