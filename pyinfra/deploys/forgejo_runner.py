import sys
from pathlib import Path

from pyinfra.operations import apt, files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages

SERVICE_META = {
    "service": "forgejo-runner",
    "version_check": "/usr/local/bin/forgejo-runner --version",
    # registration is interactive, no automated health check until then
    "health_check": None,
    "health_timeout": None,
    "allowed_runtime_writes": [".runner", "*.log", "cache/*"],
}

RUNNER_VERSION = "12.8.1"
RUNNER_URL = f"https://code.forgejo.org/forgejo/runner/releases/download/v{RUNNER_VERSION}/forgejo-runner-{RUNNER_VERSION}-linux-amd64"
TEMPLATES = Path(__file__).parent.parent / "templates" / "forgejo_runner"

base_packages()

server.shell(
    name="Add Docker apt repo",
    commands=[
        """
        test -f /etc/apt/keyrings/docker.gpg || (
            mkdir -p /etc/apt/keyrings &&
            curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
        )
        """.strip(),
        "test -f /etc/apt/sources.list.d/docker.list || echo 'deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian trixie stable' > /etc/apt/sources.list.d/docker.list",
    ],
)

server.shell(
    name="Refresh apt after Docker repo",
    commands=["apt-get update"],
)

apt.packages(
    name="Install Docker",
    packages=["docker-ce", "docker-ce-cli", "containerd.io"],
)

systemd.service(
    name="Enable and start Docker",
    service="docker",
    running=True,
    enabled=True,
)

# /var/lib/forgejo-runner is a bind-mounted ZFS dataset that already exists.
server.shell(
    name="Create runner user",
    commands=[
        "id runner || useradd -r --no-create-home --home /var/lib/forgejo-runner --shell /bin/bash runner",
        "usermod -aG docker runner",
        "chown -R runner:runner /var/lib/forgejo-runner",
    ],
)

server.shell(
    name="Install forgejo-runner binary",
    commands=[f"""
        test -f /usr/local/bin/forgejo-runner || (
            curl -fsSL -o /usr/local/bin/forgejo-runner {RUNNER_URL} &&
            chmod 755 /usr/local/bin/forgejo-runner
        )
    """.strip()],
)

server.shell(
    name="Generate forgejo-runner config",
    commands=[
        "test -f /var/lib/forgejo-runner/config.yml || "
        "(cd /var/lib/forgejo-runner && su -s /bin/bash runner -c '/usr/local/bin/forgejo-runner generate-config > config.yml')"
    ],
)

files.put(
    name="forgejo-runner systemd unit",
    src=str(TEMPLATES / "forgejo-runner.service"),
    dest="/etc/systemd/system/forgejo-runner.service",
)

systemd.daemon_reload()

# Registration is a one-time manual step with a token from Forgejo.
server.shell(
    name="Check runner registration",
    commands=[
        "test -f /var/lib/forgejo-runner/.runner && systemctl enable --now forgejo-runner && "
        "echo 'forgejo-runner: registered and running' || "
        "echo 'MANUAL STEP: get a token from http://10.0.1.121:3000/-/admin/actions/runners "
        "then on 10.0.1.125 run: cd /var/lib/forgejo-runner && "
        "su -s /bin/bash runner -c \"/usr/local/bin/forgejo-runner register --no-interactive "
        "--instance http://10.0.1.121:3000 --token <token> --name forgejo-runner-lxc\" "
        "then: systemctl enable --now forgejo-runner'"
    ],
)
