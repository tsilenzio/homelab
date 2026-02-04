import sys
from pathlib import Path

from pyinfra.operations import apt, files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages
from tasks.secrets import get_or_generate, load as load_secrets

SERVICE_META = {
    "service": "woodpecker",
    "version_check": "/usr/bin/woodpecker-server --version",
    "health_check": "curl -sf http://localhost:8000/healthz > /dev/null",
    "health_timeout": 30,
    "allowed_runtime_writes": ["*.sqlite", "*.sqlite-journal", "*.pid"],
}

WOODPECKER_VERSION = "3.13.0"
SERVER_DEB = f"woodpecker-server_{WOODPECKER_VERSION}_amd64.deb"
AGENT_DEB = f"woodpecker-agent_{WOODPECKER_VERSION}_amd64.deb"
RELEASE_BASE = f"https://github.com/woodpecker-ci/woodpecker/releases/download/v{WOODPECKER_VERSION}"
TEMPLATES = Path(__file__).parent.parent / "templates" / "woodpecker"

ADMIN_USER = "tsilenzio"

base_packages()

# Docker is required for the default agent backend. Install from the official
# Docker repo to get a current version (Debian's docker.io lags significantly).
server.shell(
    name="Add Docker apt repo",
    commands=[f"""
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

server.shell(
    name="Install Woodpecker server and agent",
    commands=[f"""
        test -f /usr/bin/woodpecker-server || (
            curl -fsSL -o /tmp/{SERVER_DEB} {RELEASE_BASE}/{SERVER_DEB} &&
            curl -fsSL -o /tmp/{AGENT_DEB} {RELEASE_BASE}/{AGENT_DEB} &&
            apt-get install -y /tmp/{SERVER_DEB} /tmp/{AGENT_DEB} &&
            rm /tmp/{SERVER_DEB} /tmp/{AGENT_DEB}
        )
    """.strip()],
)

# The .deb ships a systemd unit referencing a `woodpecker` user but does not
# create it. Create it manually and fix ownership on the persistent data dir.
server.shell(
    name="Create woodpecker user",
    commands=[
        "id woodpecker || useradd -r -s /usr/sbin/nologin -d /var/lib/woodpecker woodpecker",
        "chown -R woodpecker:woodpecker /var/lib/woodpecker /etc/woodpecker",
    ],
)

agent_secret = get_or_generate("woodpecker_agent_secret")

# OAuth credentials are added manually to homelab.json after creating the
# Forgejo OAuth app, so re-runs preserve them.
secrets = load_secrets()
forgejo_client = secrets.get("woodpecker_forgejo_client", "")
forgejo_secret = secrets.get("woodpecker_forgejo_secret", "")

files.template(
    name="Woodpecker server config",
    src=str(TEMPLATES / "woodpecker-server.env.j2"),
    dest="/etc/woodpecker/woodpecker-server.env",
    admin_user=ADMIN_USER,
    forgejo_client=forgejo_client,
    forgejo_secret=forgejo_secret,
    agent_secret=agent_secret,
)

files.template(
    name="Woodpecker agent config",
    src=str(TEMPLATES / "woodpecker-agent.env.j2"),
    dest="/etc/woodpecker/woodpecker-agent.env",
    agent_secret=agent_secret,
)

systemd.service(
    name="Enable and start Woodpecker server",
    service="woodpecker-server",
    running=True,
    enabled=True,
    restarted=True,
)

systemd.service(
    name="Enable and start Woodpecker agent",
    service="woodpecker-agent",
    running=True,
    enabled=True,
    restarted=True,
)

server.shell(
    name="Check Forgejo OAuth status",
    commands=[
        "grep -q 'WOODPECKER_FORGEJO_CLIENT=$' /etc/woodpecker/woodpecker-server.env && "
        "echo 'MANUAL STEP: Create an OAuth app in Forgejo (Settings > Applications > Create OAuth2 Application). "
        "Redirect URI: http://10.0.1.123:8000/authorize. Then update WOODPECKER_FORGEJO_CLIENT and "
        "WOODPECKER_FORGEJO_SECRET in /etc/woodpecker/woodpecker-server.env and restart woodpecker-server' || "
        "echo 'woodpecker: forgejo oauth configured'"
    ],
)
