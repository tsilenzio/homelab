import sys
from pathlib import Path

from pyinfra.operations import apt, files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages

SERVICE_META = {
    "service": "github-runner",
    "version_check": "test -f /home/runner/bin/Runner.Listener && echo installed",
    # github runner registration is interactive, no automated health check
    "health_check": None,
    "health_timeout": None,
    "allowed_runtime_writes": ["_diag/*", "_work/*"],
}

RUNNER_VERSION = "2.333.1"
RUNNER_URL = f"https://github.com/actions/runner/releases/download/v{RUNNER_VERSION}/actions-runner-linux-x64-{RUNNER_VERSION}.tar.gz"

base_packages()

apt.packages(
    name="Install runner dependencies",
    packages=["git", "libicu-dev"],
)

# /home/runner is a bind-mounted ZFS dataset, so the directory exists before
# the user is created. useradd -m won't create over an existing directory,
# so use --no-create-home and chown explicitly.
server.shell(
    name="Create runner user",
    commands=[
        "id runner || useradd --no-create-home --home /home/runner --shell /bin/bash runner",
    ],
)

server.shell(
    name="Install runner tarball",
    commands=[f"""
        test -f /home/runner/run.sh || (
            curl -fsSL -o /tmp/runner.tar.gz {RUNNER_URL} &&
            tar xz -C /home/runner -f /tmp/runner.tar.gz &&
            rm /tmp/runner.tar.gz
        )
    """.strip()],
)

server.shell(
    name="Fix runner ownership",
    commands=["chown -R runner:runner /home/runner"],
)

# Registration is a one-time manual step with a token from GitHub.
server.shell(
    name="Check runner registration",
    commands=[
        "test -f /home/runner/.runner && echo 'github-runner: already registered' || "
        "echo 'MANUAL STEP: ssh root@10.0.1.124, su runner, "
        "and run: ./config.sh --url https://github.com/<owner>/<repo> --token <token>'"
    ],
)
