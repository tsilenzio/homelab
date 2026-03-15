import sys
from pathlib import Path

from pyinfra.operations import files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages, public_routing
from tasks.config import load_shared_config
from tasks.fail2ban import fail2ban

SERVICE_META = {
    "service": "caddy",
    "version_check": "caddy version",
    "health_check": "curl -sf http://localhost:2019/config/ > /dev/null",
    "health_timeout": 15,
    "allowed_runtime_writes": ["*.pid", "*.lock"],
}

CADDY_VERSION = "2.11.2"
CADDY_URL = f"https://github.com/caddyserver/caddy/releases/download/v{CADDY_VERSION}/caddy_{CADDY_VERSION}_linux_amd64.tar.gz"
TEMPLATES = Path(__file__).parent.parent / "templates" / "caddy"

shared = load_shared_config()

base_packages()

public_routing(
    public_ip=shared["public"]["caddy"],
    gateway=shared["public"]["gateway"],
)

server.shell(
    name="Install Caddy",
    commands=[f"""
        test -f /usr/bin/caddy || (
            curl -fsSL {CADDY_URL} | tar xz -C /tmp caddy &&
            mv /tmp/caddy /usr/bin/caddy &&
            chmod 755 /usr/bin/caddy
        )
    """.strip()],
)

files.put(
    name="Caddy systemd unit",
    src=str(TEMPLATES / "caddy.service"),
    dest="/etc/systemd/system/caddy.service",
)

# Path watcher reloads Caddy when the Caddyfile is updated by CI via the
# shared bind mount, no SSH into this container needed.
files.put(
    name="Caddy reload path watcher",
    src=str(TEMPLATES / "caddy-reload.path"),
    dest="/etc/systemd/system/caddy-reload.path",
)

files.put(
    name="Caddy reload trigger service",
    src=str(TEMPLATES / "caddy-reload.service"),
    dest="/etc/systemd/system/caddy-reload.service",
)

systemd.daemon_reload()

systemd.service(
    name="Enable and start Caddy",
    service="caddy",
    running=True,
    enabled=True,
)

systemd.service(
    name="Enable Caddy reload watcher",
    service="caddy-reload.path",
    running=True,
    enabled=True,
)

files.directory(
    name="Caddy log dir",
    path="/var/log/caddy",
)

fail2ban(jails=["sshd", "caddy-web"])
