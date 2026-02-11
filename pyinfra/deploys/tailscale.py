import sys
from io import StringIO
from pathlib import Path

from pyinfra.operations import apt, files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages

SERVICE_META = {
    "service": "tailscale",
    "version_check": "tailscale version",
    "health_check": "tailscale status --json | grep -q '\"BackendState\":\"Running\"'",
    "health_timeout": 15,
    "allowed_runtime_writes": ["*.lock"],
}

base_packages()

server.shell(
    name="Add Tailscale apt repo",
    commands=[
        "test -f /usr/share/keyrings/tailscale-archive-keyring.gpg || "
        "curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.noarmor.gpg "
        "> /usr/share/keyrings/tailscale-archive-keyring.gpg",
        "test -f /etc/apt/sources.list.d/tailscale.list || "
        "curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.tailscale-keyring.list "
        "> /etc/apt/sources.list.d/tailscale.list",
    ],
)

apt.update(cache_time=0)

apt.packages(
    name="Install Tailscale and ethtool",
    packages=["tailscale", "ethtool"],
)

TEMPLATES = Path(__file__).parent.parent / "templates" / "tailscale"

files.put(
    name="ethtool tuning systemd unit",
    src=str(TEMPLATES / "tailscale-ethtool.service"),
    dest="/etc/systemd/system/tailscale-ethtool.service",
)

systemd.daemon_reload()

systemd.service(
    name="Enable ethtool tuning",
    service="tailscale-ethtool",
    running=True,
    enabled=True,
)

# Required for subnet routing to forward traffic between tailnet and LAN
files.put(
    name="Enable IP forwarding",
    src=StringIO("net.ipv4.ip_forward=1\nnet.ipv6.conf.all.forwarding=1\n"),
    dest="/etc/sysctl.d/99-tailscale.conf",
)

server.shell(
    name="Apply sysctl",
    commands=["sysctl -p /etc/sysctl.d/99-tailscale.conf"],
)

systemd.service(
    name="Enable tailscaled",
    service="tailscaled",
    running=True,
    enabled=True,
)

# First run requires interactive auth: ssh in and run tailscale up.
# Once authenticated, tailscale set applies config changes idempotently
# without re-prompting for login.
server.shell(
    name="Configure Tailscale subnet routing",
    commands=[
        "tailscale status --json 2>/dev/null | grep -q '\"BackendState\":\"Running\"' && "
        "tailscale set --advertise-routes=10.0.0.0/16 --accept-routes || "
        "echo 'NOT AUTHENTICATED: ssh root@10.0.1.111 and run: "
        "tailscale up --advertise-routes=10.0.0.0/16 --accept-routes'"
    ],
)
