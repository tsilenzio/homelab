import sys
from pathlib import Path

from pyinfra import host
from pyinfra.operations import apt, files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages
from tasks.secrets import get_or_generate

SERVICE_META = {
    "service": "infisical",
    "version_check": "infisical-ctl version",
    "health_check": "curl -sf http://localhost:8080 > /dev/null",
    "health_timeout": 30,
    "allowed_runtime_writes": ["*.pid", "*.lock", "*.log"],
}

DB_HOST = "10.0.1.100"
DB_PORT = "5432"
DB_NAME = "infisical"
DB_USER = "infisical"

base_packages()

# Redis (colocated, localhost only)
apt.packages(
    name="Install Redis",
    packages=["redis-server"],
)

systemd.service(
    name="Enable and start Redis",
    service="redis-server",
    running=True,
    enabled=True,
)

# infisical-core from official apt repo
server.shell(
    name="Add infisical-core apt repo",
    commands=[
        "test -f /etc/apt/sources.list.d/infisical-core.list || "
        "curl -1sLf 'https://artifacts-infisical-core.infisical.com/setup.deb.sh' | bash"
    ],
)

apt.update(
    name="Update apt after adding infisical repo",
    cache_time=0,
)

apt.packages(
    name="Install infisical-core",
    packages=["infisical-core"],
)

# Generate bootstrap secrets
db_password = get_or_generate("infisical_db_password")
encryption_key = get_or_generate("infisical_encryption_key", generator="hex16")
auth_secret = get_or_generate("infisical_auth_secret", generator="base64")

# /etc/infisical is bind-mounted from the host ZFS dataset,
# so this config survives container rebuilds
files.template(
    name="Configure infisical",
    src=str(Path(__file__).parent.parent / "templates" / "infisical" / "infisical.rb.j2"),
    dest="/etc/infisical/infisical.rb",
    db_host=DB_HOST,
    db_port=DB_PORT,
    db_name=DB_NAME,
    db_user=DB_USER,
    db_password=db_password,
    encryption_key=encryption_key,
    auth_secret=auth_secret,
    site_url=f"http://{host.name}:8080",
)

server.shell(
    name="Apply infisical configuration",
    commands=["infisical-ctl reconfigure"],
)
