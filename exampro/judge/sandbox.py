"""Compile and run untrusted C++ in a throwaway Docker container.

Security rules: .claude/skills/code-judge-sandbox and docs/architecture.md section 9.
Each submission gets a fresh container: no network, read-only root, tmpfs work dirs,
non-root user, no capabilities, no-new-privileges, pids/memory/CPU limits. Inside it,
judge/sandbox/run-test applies CPU, wall-clock, output-size and stack limits per test.
Data goes in through stdin of `docker exec`, so no host directory is ever mounted.

Never log the submitted source.
"""

import logging
import math
import subprocess
import uuid
from collections.abc import Callable
from dataclasses import dataclass

log = logging.getLogger("judge.sandbox")

SANDBOX_LABEL = "exampro.sandbox=1"
COMPILE_SECONDS = 10
OUTPUT_LIMIT = 1024 * 1024  # bytes, also `ulimit -f 1024` in run-test
PIDS_LIMIT = 64
# Compilers need room even when the problem's limit is small; the program's own
# limit is checked from its measured max RSS.
MIN_CONTAINER_MB = 512
CONTAINER_EXTRA_MB = 64
DOCKER_TIMEOUT = 30  # seconds for docker CLI calls that should be quick


@dataclass
class TestData:
    __test__ = False

    position: int
    input: str
    expected_output: str
    is_sample: bool


@dataclass
class RunResult:
    position: int
    is_sample: bool
    verdict: str
    time_ms: int | None = None
    memory_kb: int | None = None


@dataclass
class JudgeResult:
    verdict: str
    tests: list[RunResult]
    compile_output: str | None = None


class SandboxError(Exception):
    """Docker failed (not the user's fault): verdict internal_error."""


# --- output comparison -------------------------------------------------------------


def normalize(text: str) -> list[str]:
    """Trailing whitespace on each line and trailing blank lines do not matter."""
    lines = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while lines and not lines[-1]:
        lines.pop()
    return lines


def same_output(actual: str, expected: str) -> bool:
    return normalize(actual) == normalize(expected)


# --- verdict of one run -------------------------------------------------------------


def classify(
    stats: str | None,
    output: bytes,
    expected: str,
    time_limit_ms: int,
    memory_limit_mb: int,
) -> tuple[str, int | None, int | None]:
    """-> (verdict, time_ms, memory_kb) from run-test's STATS line (without the prefix) and stdout.
    stats None/empty = killed by the wall-clock limit."""
    if not stats:
        return "time_limit_exceeded", time_limit_ms, None
    try:
        code_s, user_s, sys_s, _wall_s, rss_s = stats.split()[:5]
        code = int(code_s)
        cpu_ms = round((float(user_s) + float(sys_s)) * 1000)
        rss_kb = int(rss_s)
    except ValueError:
        return "internal_error", None, None
    time_ms = min(cpu_ms, time_limit_ms)
    if code == 152 or cpu_ms > time_limit_ms:  # 128 + SIGXCPU
        return "time_limit_exceeded", time_limit_ms, rss_kb
    if rss_kb > memory_limit_mb * 1024 or code == 137:  # 137: killed by the OOM killer
        return "memory_limit_exceeded", time_ms, rss_kb
    if code == 153 or len(output) >= OUTPUT_LIMIT:  # 128 + SIGXFSZ
        return "output_limit_exceeded", time_ms, rss_kb
    if code != 0:
        return "runtime_error", time_ms, rss_kb
    text = output.decode("utf-8", errors="replace")
    return ("accepted" if same_output(text, expected) else "wrong_answer"), time_ms, rss_kb


def overall(results: list[RunResult]) -> str:
    """The first failing test's verdict, in test order."""
    for r in sorted(results, key=lambda r: r.position):
        if r.verdict != "accepted":
            return r.verdict
    return "accepted"


# --- docker --------------------------------------------------------------------------


class Sandbox:
    """One container for one submission. Use as a context manager: always removed."""

    def __init__(self, image: str, memory_limit_mb: int, docker: str = "docker"):
        self.image = image
        self.docker = docker
        self.memory_mb = max(MIN_CONTAINER_MB, memory_limit_mb) + CONTAINER_EXTRA_MB
        self.name = f"exampro-sbx-{uuid.uuid4().hex[:12]}"

    def _docker(self, *args: str, input: bytes | None = None, timeout: float = DOCKER_TIMEOUT):
        try:
            return subprocess.run(
                [self.docker, *args], input=input, capture_output=True, timeout=timeout, check=False
            )
        except subprocess.TimeoutExpired as exc:
            raise SandboxError(f"docker {args[0]} timed out") from exc
        except OSError as exc:
            raise SandboxError(f"docker not available: {exc}") from exc

    def __enter__(self) -> "Sandbox":
        m = f"{self.memory_mb}m"
        res = self._docker(
            "run", "-d",
            "--name", self.name,
            "--label", SANDBOX_LABEL,
            "--network", "none",
            "--read-only",
            "--tmpfs", "/work:rw,exec,nosuid,nodev,size=64m,mode=1777",
            "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=128m,mode=1777",
            "--user", "10001:10001",
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--pids-limit", str(PIDS_LIMIT),
            "--memory", m,
            "--memory-swap", m,
            "--cpus", "1",
            "--ulimit", "nofile=64:64",
            "--ulimit", "core=0:0",
            self.image,
            "sleep", "infinity",
        )  # fmt: skip
        if res.returncode != 0:
            raise SandboxError(f"docker run failed: {res.stderr.decode(errors='replace')[:500]}")
        return self

    def __exit__(self, *exc) -> None:
        self._docker("rm", "-f", self.name)

    def compile(self, source: str) -> tuple[bool, str]:
        """-> (ok, compiler messages)"""
        script = (
            "cat > /work/main.cpp && cd /work && "
            f"timeout -s KILL {COMPILE_SECONDS} g++ -std=c++17 -O2 -pipe -o main main.cpp 2>&1 | head -c 8000; "
            "exit ${PIPESTATUS[0]}"
        )
        res = self._docker(
            "exec", "-i", self.name, "bash", "-c", script,
            input=source.encode("utf-8"), timeout=COMPILE_SECONDS + DOCKER_TIMEOUT,
        )  # fmt: skip
        out = res.stdout.decode("utf-8", errors="replace")
        if res.returncode == 137:
            out = (out + "\nKompilyatsiya vaqti tugadi (10 s).").strip()
        return res.returncode == 0, out

    def run(self, test: TestData, time_limit_ms: int, memory_limit_mb: int) -> RunResult:
        cpu_s = math.ceil(time_limit_ms / 1000) + 1
        wall_s = math.ceil(time_limit_ms * 3 / 1000) + 1
        res = self._docker(
            "exec", "-i", self.name, "/usr/local/bin/run-test", str(cpu_s), str(wall_s),
            input=test.input.encode("utf-8"), timeout=wall_s + DOCKER_TIMEOUT,
        )  # fmt: skip
        if res.returncode != 0:
            raise SandboxError(f"docker exec failed ({res.returncode})")
        # Only the STATS line counts (bash may print job messages like "Killed").
        lines = res.stderr.decode("utf-8", errors="replace").splitlines()
        stats = next((line[6:] for line in reversed(lines) if line.startswith("STATS ")), None)
        verdict, time_ms, memory_kb = classify(stats, res.stdout, test.expected_output, time_limit_ms, memory_limit_mb)
        return RunResult(test.position, test.is_sample, verdict, time_ms, memory_kb)


def judge(
    source: str,
    tests: list[TestData],
    time_limit_ms: int,
    memory_limit_mb: int,
    *,
    image: str,
    docker: str = "docker",
    cancelled: Callable[[], bool] = lambda: False,
) -> JudgeResult | None:
    """Compile once, run every test (all of them: partial points). Returns None if
    `cancelled()` became true (checked before each test); the container is removed."""
    try:
        with Sandbox(image, memory_limit_mb, docker) as box:
            ok, messages = box.compile(source)
            if not ok:
                return JudgeResult("compile_error", [], messages)
            results = []
            for test in sorted(tests, key=lambda t: t.position):
                if cancelled():
                    return None
                results.append(box.run(test, time_limit_ms, memory_limit_mb))
            return JudgeResult(overall(results), results)
    except SandboxError:
        log.exception("sandbox failure")
        return JudgeResult("internal_error", [])


def remove_leftovers(docker: str = "docker") -> None:
    """Containers of a worker that died mid-run."""
    try:
        res = subprocess.run(
            [docker, "ps", "-aq", "--filter", f"label={SANDBOX_LABEL}"],
            capture_output=True, text=True, timeout=DOCKER_TIMEOUT, check=False,
        )  # fmt: skip
        ids = res.stdout.split()
        if ids:
            subprocess.run([docker, "rm", "-f", *ids], capture_output=True, timeout=DOCKER_TIMEOUT, check=False)
    except (OSError, subprocess.TimeoutExpired):
        log.warning("could not clean old sandbox containers")
