import sys
from pathlib import Path

from pyinfra.operations import files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages

SERVICE_META = {
    "service": "victoriametrics",
    "version_check": "/usr/local/bin/victoria-metrics-prod --version",
    "health_check": "curl -sf http://localhost:8428/-/healthy > /dev/null",
    "health_timeout": 15,
    "allowed_runtime_writes": ["*.pid", "*.lock"],
}

VM_VERSION = "1.139.0"
AM_VERSION = "0.31.1"
BB_VERSION = "0.28.0"

VM_URL = f"https://github.com/VictoriaMetrics/VictoriaMetrics/releases/download/v{VM_VERSION}/victoria-metrics-linux-amd64-v{VM_VERSION}.tar.gz"
VMUTILS_URL = f"https://github.com/VictoriaMetrics/VictoriaMetrics/releases/download/v{VM_VERSION}/vmutils-linux-amd64-v{VM_VERSION}.tar.gz"
AM_URL = f"https://github.com/prometheus/alertmanager/releases/download/v{AM_VERSION}/alertmanager-{AM_VERSION}.linux-amd64.tar.gz"
BB_URL = f"https://github.com/prometheus/blackbox_exporter/releases/download/v{BB_VERSION}/blackbox_exporter-{BB_VERSION}.linux-amd64.tar.gz"

TEMPLATES = Path(__file__).parent.parent / "templates" / "victoriametrics"

base_packages()

server.shell(
    name="Install VictoriaMetrics",
    commands=[f"""
        test -f /usr/local/bin/victoria-metrics-prod ||
        curl -fsSL {VM_URL} | tar xz -C /usr/local/bin
    """.strip()],
)

files.put(
    name="VictoriaMetrics systemd unit",
    src=str(TEMPLATES / "victoriametrics.service"),
    dest="/etc/systemd/system/victoriametrics.service",
)

server.shell(
    name="Install vmagent and vmalert",
    commands=[f"""
        (test -f /usr/local/bin/vmagent-prod && test -f /usr/local/bin/vmalert-prod) ||
        curl -fsSL {VMUTILS_URL} | tar xz -C /usr/local/bin vmagent-prod vmalert-prod
    """.strip()],
)

files.template(
    name="vmagent scrape config",
    src=str(TEMPLATES / "scrape.yml.j2"),
    dest="/var/lib/vmagent/scrape.yml",
)

files.put(
    name="vmagent systemd unit",
    src=str(TEMPLATES / "vmagent.service"),
    dest="/etc/systemd/system/vmagent.service",
)

files.put(
    name="vmalert rules",
    src=str(TEMPLATES / "rules.yml"),
    dest="/var/lib/vmalert/rules.yml",
)

files.put(
    name="vmalert systemd unit",
    src=str(TEMPLATES / "vmalert.service"),
    dest="/etc/systemd/system/vmalert.service",
)

server.shell(
    name="Install Alertmanager",
    commands=[f"""
        test -f /usr/local/bin/alertmanager || (
            curl -fsSL {AM_URL} | tar xz -C /tmp &&
            cp /tmp/alertmanager-{AM_VERSION}.linux-amd64/alertmanager /usr/local/bin/ &&
            cp /tmp/alertmanager-{AM_VERSION}.linux-amd64/amtool /usr/local/bin/ &&
            rm -rf /tmp/alertmanager-{AM_VERSION}.linux-amd64
        )
    """.strip()],
)

files.template(
    name="Alertmanager config",
    src=str(TEMPLATES / "alertmanager.yml.j2"),
    dest="/var/lib/alertmanager/alertmanager.yml",
)

files.put(
    name="Alertmanager systemd unit",
    src=str(TEMPLATES / "alertmanager.service"),
    dest="/etc/systemd/system/alertmanager.service",
)

server.shell(
    name="Install blackbox_exporter",
    commands=[f"""
        test -f /usr/local/bin/blackbox_exporter || (
            curl -fsSL {BB_URL} | tar xz -C /tmp &&
            cp /tmp/blackbox_exporter-{BB_VERSION}.linux-amd64/blackbox_exporter /usr/local/bin/ &&
            rm -rf /tmp/blackbox_exporter-{BB_VERSION}.linux-amd64
        )
    """.strip()],
)

files.directory(
    name="blackbox_exporter config dir",
    path="/etc/blackbox_exporter",
)

files.put(
    name="blackbox_exporter config",
    src=str(TEMPLATES / "blackbox.yml"),
    dest="/etc/blackbox_exporter/blackbox.yml",
)

files.put(
    name="blackbox_exporter systemd unit",
    src=str(TEMPLATES / "blackbox_exporter.service"),
    dest="/etc/systemd/system/blackbox_exporter.service",
)

systemd.daemon_reload()

systemd.service(
    name="Enable and start VictoriaMetrics",
    service="victoriametrics",
    running=True,
    enabled=True,
)

systemd.service(
    name="Enable and start vmagent",
    service="vmagent",
    running=True,
    enabled=True,
)

systemd.service(
    name="Enable and start Alertmanager",
    service="alertmanager",
    running=True,
    enabled=True,
)

systemd.service(
    name="Enable and start blackbox_exporter",
    service="blackbox_exporter",
    running=True,
    enabled=True,
)

systemd.service(
    name="Enable and start vmalert",
    service="vmalert",
    running=True,
    enabled=True,
)
