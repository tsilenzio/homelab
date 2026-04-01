from io import StringIO
from pathlib import Path

from pyinfra.api.deploy import deploy
from pyinfra.operations import apt, files, server, systemd

from tasks.fail2ban import fail2ban


@deploy("Wait for dpkg lock")
def wait_for_apt_lock(timeout=600):
    server.shell(
        commands=[
            f"timeout {timeout} bash -c 'while fuser /var/lib/dpkg/lock-frontend >/dev/null 2>&1 || fuser /var/lib/dpkg/lock >/dev/null 2>&1; do sleep 5; done'"
        ],
    )


@deploy("Install base packages")
def base_packages():
    wait_for_apt_lock()
    apt.update(cache_time=3600)
    apt.packages(["curl", "ca-certificates", "gnupg", "sudo"])
    fail2ban(jails=["sshd"])


@deploy("Add apt repository")
def add_apt_repo(repo_name, url, key_url, suite, component):
    keyring = f"/usr/share/keyrings/{repo_name}.gpg"
    sources = f"/etc/apt/sources.list.d/{repo_name}.sources"

    server.shell(
        commands=[
            f"test -f {keyring} || curl -fsSL {key_url} | gpg --dearmor -o {keyring}"
        ],
    )

    files.put(
        src=StringIO(
            f"Types: deb\n"
            f"URIs: {url}\n"
            f"Suites: {suite}\n"
            f"Components: {component}\n"
            f"Signed-By: {keyring}\n"
        ),
        dest=sources,
    )

    apt.update(cache_time=0)


@deploy("Install binary from URL")
def install_binary(url, dest, mode="0755"):
    server.shell(
        commands=[
            f"test -f {dest} || (curl -fsSL -o {dest} {url} && chmod {mode} {dest})"
        ],
    )


@deploy("Create systemd unit")
def create_systemd_unit(name, content):
    files.put(
        src=StringIO(content),
        dest=f"/etc/systemd/system/{name}",
    )
    systemd.daemon_reload()


@deploy("Configure public interface routing")
def public_routing(public_ip, gateway, interface="eth1", table=100):
    files.template(
        src=str(Path(__file__).parent.parent / "templates" / "public_routing" / "public-routing.service.j2"),
        dest="/etc/systemd/system/public-routing.service",
        public_ip=public_ip,
        gateway=gateway,
        interface=interface,
        table=table,
    )
    systemd.daemon_reload()
    systemd.service(
        service="public-routing",
        running=True,
        enabled=True,
        restarted=True,
    )
