import sys
from pathlib import Path

from pyinfra import host
from pyinfra.operations import apt, files, postgres, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import base_packages
from tasks.postgres_exporter import postgres_exporter
from tasks.secrets import get_or_generate

SERVICE_META = {
    "service": "infisical-db",
    "version_check": "psql --version",
    "health_check": "pg_isready -h 10.0.1.100",
    "health_timeout": 15,
    "allowed_runtime_writes": ["*.pid", "postmaster.opts"],
}

INFISICAL_APP_IP = "10.0.1.101"
PG_VERSION = "17"
PG_CONF_DIR = f"/etc/postgresql/{PG_VERSION}/main"

base_packages()

apt.packages(
    name="Install PostgreSQL",
    packages=[f"postgresql-{PG_VERSION}"],
)

server.shell(
    name="Initialize Postgres cluster if missing",
    commands=[
        f"test -d /var/lib/postgresql/{PG_VERSION}/main || pg_createcluster {PG_VERSION} main",
    ],
)

db_password = get_or_generate("infisical_db_password")

files.template(
    name="Configure pg_hba.conf",
    src=str(Path(__file__).parent.parent / "templates" / "infisical_db" / "pg_hba.conf.j2"),
    dest=f"{PG_CONF_DIR}/pg_hba.conf",
    infisical_app_ip=INFISICAL_APP_IP,
)

files.template(
    name="Configure postgresql.conf",
    src=str(Path(__file__).parent.parent / "templates" / "infisical_db" / "postgresql.conf.j2"),
    dest=f"{PG_CONF_DIR}/conf.d/listen.conf",
    host_ip=host.name,
)

systemd.service(
    name="Enable and start PostgreSQL",
    service="postgresql",
    running=True,
    enabled=True,
    restarted=True,
)

postgres.role(
    name="Create infisical user",
    role="infisical",
    password=db_password,
    login=True,
    _su_user="postgres",
)

postgres.database(
    name="Create infisical database",
    database="infisical",
    owner="infisical",
    _su_user="postgres",
)

postgres_exporter(password=get_or_generate("infisical_db_exporter_password"))
