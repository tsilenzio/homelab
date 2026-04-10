import sys
from pathlib import Path

from pyinfra.operations import apt, files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages, public_routing
from tasks.config import load_shared_config
from tasks.fail2ban import fail2ban
from tasks.secrets import get_or_generate

TEMPLATES = Path(__file__).parent.parent / "templates" / "amp"

SERVICE_META = {
    "service": "amp",
    "version_check": "ampinstmgr --version",
    "health_check": "curl -sf http://localhost:8080 > /dev/null",
    "health_timeout": 30,
    "allowed_runtime_writes": ["*.lock", "*.log", "*.pid"],
}

shared = load_shared_config()

base_packages()

public_routing(
    public_ip=shared["public"]["amp"],
    gateway=shared["public"]["gateway"],
)

apt.packages(
    name="Install locales",
    packages=["locales"],
)

# AMP installer refuses to run without a UTF-8 locale
server.shell(
    name="Generate en_US.UTF-8 locale",
    commands=[
        "locale -a | grep -qi 'en_US.utf8' || (sed -i 's/^# en_US.UTF-8/en_US.UTF-8/' /etc/locale.gen && locale-gen)",
        "update-locale LANG=en_US.UTF-8",
    ],
)

# Pre-update apt to avoid the known Debian 13 install script hang
apt.update(cache_time=0)

# Reserve AMP secrets so scripts/install-amp.sh finds them
get_or_generate("amp_admin_password")
get_or_generate("amp_sys_password")

# Pre-create the amp user so /home/amp has correct ownership before the
# AMP installer's .NET bundle tries to extract into it.
server.shell(
    name="Create amp system user",
    commands=[
        "id amp || useradd -r -m -s /bin/bash -d /home/amp amp",
    ],
)

files.directory(
    name="AMP data dir on ZFS",
    path="/opt/amp/.ampdata",
    user="amp",
    group="amp",
)

files.directory(
    name="AMP datastores convention dir",
    path="/opt/amp/datastores",
    user="amp",
    group="amp",
)

files.link(
    name="Symlink ~/.ampdata to ZFS",
    path="/home/amp/.ampdata",
    target="/opt/amp/.ampdata",
    symbolic=True,
    user="amp",
    group="amp",
)

# AMP install itself happens out-of-band via scripts/install-amp.sh because
# getamp.sh holds open a PTY that pyinfra can't reliably reap. This gate
# fails loudly with actionable instructions the first time through.
server.shell(
    name="Verify AMP installed",
    commands=[
        """if ! command -v ampinstmgr >/dev/null; then
    echo "" >&2
    echo "AMP not installed yet. Run this from your Mac, then re-run the deploy:" >&2
    echo "  ./scripts/install-amp.sh 10.0.1.130" >&2
    exit 1
fi"""
    ],
)

server.shell(
    name="Fix AMP data ownership after install",
    commands=["chown -R amp:amp /opt/amp/.ampdata /opt/amp/datastores"],
)

# Stops all running game instances cleanly when the container reboots, so
# AMP can save world state before systemd kills processes. Visible in the
# AMP web UI as normal stop events.
files.put(
    name="AMP graceful shutdown unit",
    src=str(TEMPLATES / "amp-graceful-shutdown.service"),
    dest="/etc/systemd/system/amp-graceful-shutdown.service",
)

# Work around AMP 2.7 CLOSE-WAIT leak on :8080 (fixed in 2.7.2, kept in
# case it regresses). No-op when there's nothing to clean up.
files.put(
    name="AMP CLOSE-WAIT cleanup service",
    src=str(TEMPLATES / "amp-close-wait-cleanup.service"),
    dest="/etc/systemd/system/amp-close-wait-cleanup.service",
)

files.put(
    name="AMP CLOSE-WAIT cleanup timer",
    src=str(TEMPLATES / "amp-close-wait-cleanup.timer"),
    dest="/etc/systemd/system/amp-close-wait-cleanup.timer",
)

systemd.daemon_reload()

systemd.service(
    name="Enable AMP graceful shutdown",
    service="amp-graceful-shutdown",
    running=True,
    enabled=True,
)

systemd.service(
    name="Enable AMP CLOSE-WAIT cleanup timer",
    service="amp-close-wait-cleanup.timer",
    running=True,
    enabled=True,
)

fail2ban(jails=["sshd", "amp-nginx"])
