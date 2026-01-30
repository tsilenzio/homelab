import sys
from pathlib import Path

from pyinfra.operations import files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages

SERVICE_META = {
    "service": "adguard-home",
    "version_check": "/opt/AdGuardHome/AdGuardHome --version",
    "health_check": "curl -sf http://localhost:3000 > /dev/null",
    "health_timeout": 15,
    "allowed_runtime_writes": ["*.pid", "*.lock"],
}

ADGUARD_VERSION = "0.107.73"
ADGUARD_URL = f"https://github.com/AdguardTeam/AdGuardHome/releases/download/v{ADGUARD_VERSION}/AdGuardHome_linux_amd64.tar.gz"
TEMPLATES = Path(__file__).parent.parent / "templates" / "adguard"

base_packages()

server.shell(
    name="Download and install AdGuard Home",
    commands=[f"""
        test -f /opt/AdGuardHome/AdGuardHome || (
            curl -fsSL {ADGUARD_URL} | tar xz -C /tmp &&
            cp /tmp/AdGuardHome/AdGuardHome /opt/AdGuardHome/ &&
            rm -rf /tmp/AdGuardHome
        )
    """.strip()],
)

files.put(
    name="Create systemd unit",
    src=str(TEMPLATES / "adguardhome.service"),
    dest="/etc/systemd/system/adguardhome.service",
)

systemd.daemon_reload()

systemd.service(
    name="Enable and start AdGuard Home",
    service="adguardhome",
    running=True,
    enabled=True,
)
