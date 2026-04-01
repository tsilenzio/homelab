import sys
from pathlib import Path

from pyinfra.operations import apt, files, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import add_apt_repo, base_packages

SERVICE_META = {
    "service": "uptime-kuma",
    "version_check": "docker image inspect louislam/uptime-kuma:1 --format '{{.Config.Labels.version}}'",
    "health_check": "curl -sf http://localhost:3001 > /dev/null",
    "health_timeout": 30,
    "allowed_runtime_writes": ["*.db*", "*.log"],
}

TEMPLATES = Path(__file__).parent.parent / "templates" / "uptime_kuma"

base_packages()

add_apt_repo(
    repo_name="docker",
    url="https://download.docker.com/linux/debian",
    key_url="https://download.docker.com/linux/debian/gpg",
    suite="trixie",
    component="stable",
)

apt.packages(
    name="Install Docker",
    packages=[
        "docker-ce",
        "docker-ce-cli",
        "containerd.io",
    ],
)

systemd.service(
    name="Enable and start Docker",
    service="docker",
    running=True,
    enabled=True,
)

files.put(
    name="Uptime Kuma systemd unit",
    src=str(TEMPLATES / "uptime-kuma.service"),
    dest="/etc/systemd/system/uptime-kuma.service",
)

systemd.daemon_reload()

systemd.service(
    name="Enable and start Uptime Kuma",
    service="uptime-kuma",
    running=True,
    enabled=True,
)
