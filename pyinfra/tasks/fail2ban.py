from pathlib import Path

from pyinfra.api.deploy import deploy
from pyinfra.operations import apt, files, systemd

TEMPLATES = Path(__file__).parent.parent / "templates" / "fail2ban"


@deploy("fail2ban")
def fail2ban(jails=None, bantime="1h", findtime="10m", maxretry=5):
    jails = jails or ["sshd"]

    apt.packages(
        name="Install fail2ban",
        packages=["fail2ban"],
    )

    files.template(
        name="fail2ban jail.local",
        src=str(TEMPLATES / "jail.local.j2"),
        dest="/etc/fail2ban/jail.local",
        bantime=bantime,
        findtime=findtime,
        maxretry=maxretry,
    )

    for jail in jails:
        files.put(
            name=f"fail2ban {jail} jail",
            src=str(TEMPLATES / "jails" / f"{jail}.conf"),
            dest=f"/etc/fail2ban/jail.d/{jail}.local",
        )

        filter_src = TEMPLATES / "filters" / f"{jail}.conf"
        if filter_src.exists():
            files.put(
                name=f"fail2ban {jail} filter",
                src=str(filter_src),
                dest=f"/etc/fail2ban/filter.d/{jail}.local",
            )

    systemd.service(
        name="Enable and start fail2ban",
        service="fail2ban",
        running=True,
        enabled=True,
        restarted=True,
    )
