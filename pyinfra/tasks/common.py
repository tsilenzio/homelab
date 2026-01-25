from pyinfra.api.deploy import deploy
from pyinfra.operations import apt, files, server, systemd


@deploy("Install base packages")
def base_packages():
    apt.update(cache_time=3600)
    apt.packages(["curl", "ca-certificates", "gnupg"])


@deploy("Add apt repository")
def add_apt_repo(name, url, key_url, suite, component):
    keyring = f"/usr/share/keyrings/{name}.gpg"
    sources = f"/etc/apt/sources.list.d/{name}.sources"

    server.shell(
        commands=[
            f"test -f {keyring} || curl -fsSL {key_url} | gpg --dearmor -o {keyring}"
        ],
    )

    files.put(
        src=None,
        dest=sources,
        content=(
            f"Types: deb\n"
            f"URIs: {url}\n"
            f"Suites: {suite}\n"
            f"Components: {component}\n"
            f"Signed-By: {keyring}\n"
        ),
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
        src=None,
        dest=f"/etc/systemd/system/{name}",
        content=content,
    )
    systemd.daemon_reload()
