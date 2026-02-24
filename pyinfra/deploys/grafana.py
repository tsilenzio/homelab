import sys
from pathlib import Path

from pyinfra.operations import apt, files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages
from tasks.secrets import get_or_generate

SERVICE_META = {
    "service": "grafana",
    "version_check": "grafana-server -v",
    "health_check": "curl -sf http://localhost:3000/api/health > /dev/null",
    "health_timeout": 30,
    "allowed_runtime_writes": ["*.pid", "*.lock", "*.db"],
}

LOKI_VERSION = "3.7.1"
LOKI_URL = f"https://github.com/grafana/loki/releases/download/v{LOKI_VERSION}/loki-linux-amd64.zip"

TEMPLATES = Path(__file__).parent.parent / "templates" / "grafana"

base_packages()
apt.packages(name="Install unzip", packages=["unzip"])

server.shell(
    name="Add Grafana apt repo",
    commands=[
        """
        test -f /etc/apt/keyrings/grafana.gpg || (
            mkdir -p /etc/apt/keyrings &&
            curl -fsSL https://apt.grafana.com/gpg.key | gpg --dearmor -o /etc/apt/keyrings/grafana.gpg
        )
        """.strip(),
        "test -f /etc/apt/sources.list.d/grafana.list || echo 'deb [signed-by=/etc/apt/keyrings/grafana.gpg] https://apt.grafana.com stable main' > /etc/apt/sources.list.d/grafana.list",
    ],
)

server.shell(
    name="Refresh apt after adding Grafana repo",
    commands=["apt-get update"],
)

apt.packages(
    name="Install Grafana",
    packages=["grafana"],
)

grafana_secret_key = get_or_generate("grafana_secret_key")

files.template(
    name="Grafana config",
    src=str(TEMPLATES / "grafana.ini.j2"),
    dest="/etc/grafana/grafana.ini",
    secret_key=grafana_secret_key,
)

files.template(
    name="Grafana datasource provisioning",
    src=str(TEMPLATES / "datasources.yml.j2"),
    dest="/etc/grafana/provisioning/datasources/homelab.yml",
)

systemd.service(
    name="Enable and start Grafana",
    service="grafana-server",
    running=True,
    enabled=True,
)

server.shell(
    name="Install Loki",
    commands=[f"""
        test -f /usr/local/bin/loki || (
            curl -fsSL -o /tmp/loki.zip {LOKI_URL} &&
            unzip -o /tmp/loki.zip -d /usr/local/bin &&
            chmod 755 /usr/local/bin/loki-linux-amd64 &&
            mv /usr/local/bin/loki-linux-amd64 /usr/local/bin/loki &&
            rm /tmp/loki.zip
        )
    """.strip()],
)

files.template(
    name="Loki config",
    src=str(TEMPLATES / "loki.yml.j2"),
    dest="/var/lib/loki/loki.yml",
)

files.put(
    name="Loki systemd unit",
    src=str(TEMPLATES / "loki.service"),
    dest="/etc/systemd/system/loki.service",
)

systemd.daemon_reload()

systemd.service(
    name="Enable and start Loki",
    service="loki",
    running=True,
    enabled=True,
)
