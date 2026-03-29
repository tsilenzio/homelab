import sys
from pathlib import Path

from pyinfra.operations import apt, files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import wait_for_apt_lock
from tasks.fail2ban import fail2ban

PYINFRA_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = PYINFRA_DIR.parent

TEMPLATES = PYINFRA_DIR / "templates" / "proxmox"
AUTHORIZED_KEYS_SOURCE = PROJECT_ROOT / "homelab" / "proxmox" / "authorized_keys"

files.put(
    name="Authorized keys on Proxmox host",
    src=str(AUTHORIZED_KEYS_SOURCE),
    dest="/root/.ssh/authorized_keys",
    mode="0600",
)

files.put(
    name="ssh-keys-reconcile script",
    src=str(TEMPLATES / "ssh-keys-reconcile.sh"),
    dest="/usr/local/bin/ssh-keys-reconcile.sh",
    mode="0755",
)

files.put(
    name="ssh-keys-reconcile systemd path unit",
    src=str(TEMPLATES / "ssh-keys-reconcile.path"),
    dest="/etc/systemd/system/ssh-keys-reconcile.path",
)

files.put(
    name="ssh-keys-reconcile systemd service unit",
    src=str(TEMPLATES / "ssh-keys-reconcile.service"),
    dest="/etc/systemd/system/ssh-keys-reconcile.service",
)

systemd.daemon_reload()

server.shell(
    name="Baseline ssh-keys-reconcile digest",
    commands=[
        "sha256sum /root/.ssh/authorized_keys | cut -d' ' -f1 > /etc/ssh-keys-reconcile.expected-digest",
    ],
)

server.shell(
    name="Initial ssh-keys-reconcile run",
    commands=["/usr/local/bin/ssh-keys-reconcile.sh"],
)

systemd.service(
    name="Enable and start ssh-keys-reconcile path watcher",
    service="ssh-keys-reconcile.path",
    running=True,
    enabled=True,
)

wait_for_apt_lock()

apt.packages(
    name="Install host packages",
    packages=["sanoid", "pv", "sudo"],
)

files.put(
    name="Sanoid config",
    src=str(TEMPLATES / "sanoid.conf"),
    dest="/etc/sanoid/sanoid.conf",
)

systemd.service(
    name="Enable and start Sanoid timer",
    service="sanoid.timer",
    running=True,
    enabled=True,
)

files.put(
    name="syncoid-replicate systemd service unit",
    src=str(TEMPLATES / "syncoid-replicate.service"),
    dest="/etc/systemd/system/syncoid-replicate.service",
)

files.put(
    name="syncoid-replicate systemd timer unit",
    src=str(TEMPLATES / "syncoid-replicate.timer"),
    dest="/etc/systemd/system/syncoid-replicate.timer",
)

systemd.daemon_reload(name="Reload systemd for syncoid units")

systemd.service(
    name="Enable and start syncoid-replicate timer",
    service="syncoid-replicate.timer",
    running=True,
    enabled=True,
)

files.put(
    name="Proxmox vzdump daily backup job",
    src=str(TEMPLATES / "vzdump-jobs.cfg"),
    dest="/etc/pve/jobs.cfg",
)

files.directory(
    name="AMP datastores convention dir on host",
    path="/mnt/lxc-state/amp/data/datastores",
)

fail2ban(jails=["sshd", "proxmox"])
