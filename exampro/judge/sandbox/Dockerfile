# Sandbox image for untrusted C++ (built once, tagged JUDGE_IMAGE, e.g. exampro-sandbox:1).
# The judge worker starts one container per submission with: --network none, read-only
# root, tmpfs /work and /tmp, non-root user, --cap-drop ALL, no-new-privileges,
# pids/memory/CPU limits (judge/sandbox.py). Rules: .claude/skills/code-judge-sandbox.
FROM debian:bookworm-slim

# Pinned compiler: GCC 12 from Debian 12 (bookworm). Changing it changes verdicts: new tag.
RUN apt-get update \
    && apt-get install -y --no-install-recommends g++-12 libc6-dev time \
    && ln -s /usr/bin/g++-12 /usr/local/bin/g++ \
    && rm -rf /var/lib/apt/lists/*

COPY run-test /usr/local/bin/run-test
RUN chmod 0555 /usr/local/bin/run-test \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin runner

USER 10001:10001
WORKDIR /work
CMD ["sleep", "infinity"]
