import sys
from pathlib import Path

from pyinfra.operations import files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages

SERVICE_META = {
    "service": "ntfy",
    "version_check": "ntfy --version",
    "health_check": "curl -sf http://localhost/v1/health > /dev/null",
    "health_timeout": 15,
    "allowed_runtime_writes": ["*.db", "*.db-journal"],
}

NTFY_VERSION = "2.21.0"
NTFY_DEB_URL = f"https://github.com/binwiederhier/ntfy/releases/download/v{NTFY_VERSION}/ntfy_{NTFY_VERSION}_linux_amd64.deb"
TEMPLATES = Path(__file__).parent.parent / "templates" / "ntfy"

base_packages()

server.shell(
    name="Install ntfy package",
    commands=[f"""
        dpkg -s ntfy 2>/dev/null | grep -q '^Status: install ok installed' || (
            curl -fsSL -o /tmp/ntfy.deb {NTFY_DEB_URL} &&
            dpkg -i /tmp/ntfy.deb &&
            rm /tmp/ntfy.deb
        )
    """.strip()],
)

files.template(
    name="ntfy server config",
    src=str(TEMPLATES / "server.yml.j2"),
    dest="/etc/ntfy/server.yml",
)

systemd.service(
    name="Enable and start ntfy",
    service="ntfy",
    running=True,
    enabled=True,
    restarted=True,
)
