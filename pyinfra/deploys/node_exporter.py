import sys
from pathlib import Path

from pyinfra.operations import files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages

SERVICE_META = {
    "service": "node-exporter",
    "version_check": "/usr/local/bin/node_exporter --version",
    "health_check": "curl -sf http://localhost:9100/metrics > /dev/null",
    "health_timeout": 10,
    "allowed_runtime_writes": [],
}

NODE_EXPORTER_VERSION = "1.9.1"
NODE_EXPORTER_URL = f"https://github.com/prometheus/node_exporter/releases/download/v{NODE_EXPORTER_VERSION}/node_exporter-{NODE_EXPORTER_VERSION}.linux-amd64.tar.gz"
TEMPLATES = Path(__file__).parent.parent / "templates" / "node_exporter"

base_packages()

server.shell(
    name="Install node_exporter",
    commands=[f"""
        test -f /usr/local/bin/node_exporter || (
            curl -fsSL {NODE_EXPORTER_URL} | tar xz -C /tmp &&
            cp /tmp/node_exporter-{NODE_EXPORTER_VERSION}.linux-amd64/node_exporter /usr/local/bin/ &&
            rm -rf /tmp/node_exporter-{NODE_EXPORTER_VERSION}.linux-amd64
        )
    """.strip()],
)

files.put(
    name="node_exporter systemd unit",
    src=str(TEMPLATES / "node_exporter.service"),
    dest="/etc/systemd/system/node_exporter.service",
)

systemd.daemon_reload()

systemd.service(
    name="Enable and start node_exporter",
    service="node_exporter",
    running=True,
    enabled=True,
)
