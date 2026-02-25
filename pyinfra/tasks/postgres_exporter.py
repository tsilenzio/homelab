from pathlib import Path

from pyinfra.api.deploy import deploy
from pyinfra.operations import files, postgres, server, systemd

EXPORTER_VERSION = "0.18.0"
EXPORTER_URL = f"https://github.com/prometheus-community/postgres_exporter/releases/download/v{EXPORTER_VERSION}/postgres_exporter-{EXPORTER_VERSION}.linux-amd64.tar.gz"

TEMPLATES = Path(__file__).parent.parent / "templates" / "postgres_exporter"


@deploy("postgres_exporter")
def postgres_exporter(password):
    server.shell(
        name="Install postgres_exporter",
        commands=[f"""
            test -f /usr/local/bin/postgres_exporter || (
                curl -fsSL {EXPORTER_URL} | tar xz -C /tmp &&
                cp /tmp/postgres_exporter-{EXPORTER_VERSION}.linux-amd64/postgres_exporter /usr/local/bin/ &&
                rm -rf /tmp/postgres_exporter-{EXPORTER_VERSION}.linux-amd64
            )
        """.strip()],
    )

    postgres.role(
        name="Create postgres_exporter role",
        role="postgres_exporter",
        password=password,
        login=True,
        _su_user="postgres",
    )

    server.shell(
        name="Grant pg_monitor to postgres_exporter",
        commands=['psql -c "GRANT pg_monitor TO postgres_exporter"'],
        _su_user="postgres",
    )

    files.directory(name="postgres_exporter config dir", path="/etc/postgres_exporter")

    files.template(
        name="postgres_exporter env",
        src=str(TEMPLATES / "postgres_exporter.env.j2"),
        dest="/etc/postgres_exporter/postgres_exporter.env",
        password=password,
    )

    files.put(
        name="postgres_exporter systemd unit",
        src=str(TEMPLATES / "postgres_exporter.service"),
        dest="/etc/systemd/system/postgres_exporter.service",
    )

    systemd.daemon_reload()

    systemd.service(
        name="Enable and start postgres_exporter",
        service="postgres_exporter",
        running=True,
        enabled=True,
    )
