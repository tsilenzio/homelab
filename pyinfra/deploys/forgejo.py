import sys
from io import StringIO
from pathlib import Path

from pyinfra.operations import apt, files, postgres, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages
from tasks.postgres_exporter import postgres_exporter
from tasks.secrets import get_or_generate

SERVICE_META = {
    "service": "forgejo",
    "version_check": "/usr/local/bin/forgejo --version",
    "health_check": "curl -sf http://localhost:3000/api/healthz > /dev/null",
    "health_timeout": 30,
    "allowed_runtime_writes": ["*.pid", "*.lock", "sessions/*"],
}

FORGEJO_VERSION = "14.0.3"
FORGEJO_URL = f"https://codeberg.org/forgejo/forgejo/releases/download/v{FORGEJO_VERSION}/forgejo-{FORGEJO_VERSION}-linux-amd64"
PG_VERSION = "17"
TEMPLATES = Path(__file__).parent.parent / "templates" / "forgejo"

base_packages()

apt.packages(
    name="Install Postgres and git",
    packages=[f"postgresql-{PG_VERSION}", "git"],
)

# /data/gitea is a bind-mounted ZFS dataset that already exists, so use
# --no-create-home and chown the directory after.
server.shell(
    name="Create git user",
    commands=[
        "id git || useradd -r --no-create-home --home /data/gitea --shell /bin/bash git",
    ],
)

# /var/lib/postgresql is a bind mount that may be empty on first boot.
# postgresql-common only auto-creates the cluster during initial package
# install, so we have to create it manually if missing.
server.shell(
    name="Initialize Postgres cluster if missing",
    commands=[
        f"test -d /var/lib/postgresql/{PG_VERSION}/main || pg_createcluster {PG_VERSION} main",
    ],
)

files.put(
    name="Postgres tuning",
    src=StringIO("shared_buffers = 256MB\n"),
    dest=f"/etc/postgresql/{PG_VERSION}/main/conf.d/forgejo.conf",
)

systemd.service(
    name="Enable and start Postgres",
    service="postgresql",
    running=True,
    enabled=True,
    restarted=True,
)

db_password = get_or_generate("forgejo_db_password")

postgres.role(
    name="Create forgejo db user",
    role="forgejo",
    password=db_password,
    login=True,
    _su_user="postgres",
)

postgres.database(
    name="Create forgejo database",
    database="forgejo",
    owner="forgejo",
    _su_user="postgres",
)

postgres_exporter(password=get_or_generate("forgejo_db_exporter_password"))

server.shell(
    name="Install Forgejo binary",
    commands=[f"""
        test -f /usr/local/bin/forgejo || (
            curl -fsSL -o /usr/local/bin/forgejo {FORGEJO_URL} &&
            chmod 755 /usr/local/bin/forgejo
        )
    """.strip()],
)

secret_key = get_or_generate("forgejo_secret_key")
jwt_secret = get_or_generate("forgejo_jwt_secret")

files.template(
    name="Forgejo app.ini",
    src=str(TEMPLATES / "app.ini.j2"),
    dest="/etc/gitea/app.ini",
    db_password=db_password,
    secret_key=secret_key,
    jwt_secret=jwt_secret,
)

server.shell(
    name="Set forgejo config ownership",
    commands=["chown -R git:git /etc/gitea /data/gitea"],
)

files.put(
    name="Forgejo systemd unit",
    src=str(TEMPLATES / "forgejo.service"),
    dest="/etc/systemd/system/forgejo.service",
)

systemd.daemon_reload()

systemd.service(
    name="Enable and start Forgejo",
    service="forgejo",
    running=True,
    enabled=True,
    restarted=True,
)

admin_user = get_or_generate("forgejo_admin_user")
admin_email = get_or_generate("forgejo_admin_email")
admin_password = get_or_generate("forgejo_admin_password")

server.shell(
    name="Create forgejo admin user if missing",
    commands=[
        f"""su - git -c '/usr/local/bin/forgejo admin user list --config /etc/gitea/app.ini --work-path /data/gitea 2>/dev/null' | awk 'NR>1 {{print $2}}' | grep -qx '{admin_user}' || su - git -c '/usr/local/bin/forgejo admin user create --admin --username {admin_user} --email {admin_email} --password "{admin_password}" --config /etc/gitea/app.ini --work-path /data/gitea'"""
    ],
)
