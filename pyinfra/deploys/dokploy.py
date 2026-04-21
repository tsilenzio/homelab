import sys
from io import StringIO
from pathlib import Path

from pyinfra.operations import apt, files, server, systemd

sys.path.insert(0, str(Path(__file__).parent.parent))
from tasks.common import add_apt_repo, base_packages, public_routing
from tasks.config import load_shared_config
from tasks.fail2ban import fail2ban
from tasks.secrets import load as load_secrets

TEMPLATES = Path(__file__).parent.parent / "templates" / "dokploy"

ACME_EMAIL = "tsilenzio@gmail.com"
TRAEFIK_IMAGE = "traefik:v3.6.7"

INTERNAL_SERVICES = {
    "grafana":         "10.0.1.113:3000",
    "adguard":         "10.0.1.110:80",
    "kuma":            "10.0.1.114:3001",
    "alertmanager":    "10.0.1.112:9093",
    "victoriametrics": "10.0.1.112:8428",
    "ntfy":            "10.0.1.122:80",
    "woodpecker":      "10.0.1.123:8000",
    "dokploy":         "dokploy:3000",
}

secrets = load_secrets()

SERVICE_META = {
    "service": "dokploy",
    "version_check": "docker service ls --filter name=dokploy --format '{{.Image}}' | head -1",
    "health_check": "curl -sf http://localhost:3000 > /dev/null",
    "health_timeout": 60,
    "allowed_runtime_writes": ["traefik/*", "*.log"],
}

ADVERTISE_ADDR = "10.0.1.131"

shared = load_shared_config()

base_packages()

public_routing(
    public_ip=shared["public"]["dokploy"],
    gateway=shared["public"]["gateway"],
)

# Dokploy hardcodes /etc/dokploy and stores its Postgres/Redis as docker
# named volumes, so to keep the LXC disposable both have to land on the
# bind-mounted ZFS dataset at /opt/storage. Order matters: the symlink
# must exist before the upstream installer's `mkdir -p /etc/dokploy` runs,
# and daemon.json must be in place before docker starts the first time
# (data-root only takes effect on a fresh data dir).

files.directory(
    name="Dokploy state dir on ZFS",
    path="/opt/storage/dokploy",
)

files.directory(
    name="Docker data-root on ZFS",
    path="/opt/storage/docker",
)

files.link(
    name="Symlink /etc/dokploy to ZFS state dir",
    path="/etc/dokploy",
    target="/opt/storage/dokploy",
    symbolic=True,
)

files.directory(
    name="Docker config dir",
    path="/etc/docker",
)

files.put(
    name="Docker daemon.json",
    src=StringIO(
        '{\n'
        '  "data-root": "/opt/storage/docker",\n'
        '  "default-address-pools": [{"base": "172.30.0.0/16", "size": 24}]\n'
        '}\n'
    ),
    dest="/etc/docker/daemon.json",
)

# Install docker ourselves instead of letting the Dokploy installer do it.
# This gives us control of the boot order: docker starts with daemon.json
# already in place, picks up the redirected data-root, and on a recovery
# run rehydrates the existing swarm + services from the preserved raft
# state before we even get to the install gate below.
add_apt_repo(
    repo_name="docker",
    url="https://download.docker.com/linux/debian",
    key_url="https://download.docker.com/linux/debian/gpg",
    suite="trixie",
    component="stable",
)

apt.packages(
    name="Install Docker",
    packages=[
        "docker-ce",
        "docker-ce-cli",
        "containerd.io",
        "docker-buildx-plugin",
        "docker-compose-plugin",
    ],
)

systemd.service(
    name="Enable and start Docker",
    service="docker",
    running=True,
    enabled=True,
)

# Three cases to handle:
#   1. dokploy services already running. Nothing to do (either recovery
#      rehydrated them, or this is just a re-run on a healthy host).
#   2. swarm is active but dokploy is missing. Bail loudly rather than
#      letting the installer trample partial state.
#   3. clean slate. Run the upstream installer.
server.shell(
    name="Install Dokploy",
    commands=[f"""
        if docker service ls 2>/dev/null | grep -q dokploy; then
            exit 0
        fi
        if docker info 2>/dev/null | grep -q 'Swarm: active'; then
            echo "swarm is active but dokploy services missing, manual recovery needed" >&2
            exit 1
        fi
        ADVERTISE_ADDR={ADVERTISE_ADDR} \\
        DOCKER_SWARM_INIT_ARGS="--default-addr-pool 172.30.0.0/16 --default-addr-pool-mask-length 24" \\
        curl -sSL https://dokploy.com/install.sh | sh
    """.strip()],
)

# Dokploy rewrites traefik.yml on upgrade, so re-run pyinfra after upgrades.
files.template(
    name="Traefik static config",
    src=str(TEMPLATES / "traefik.yml.j2"),
    dest="/etc/dokploy/traefik/traefik.yml",
    acme_email=ACME_EMAIL,
)

files.template(
    name="Internal services routing",
    src=str(TEMPLATES / "internal-services.yml.j2"),
    dest="/etc/dokploy/traefik/dynamic/internal-services.yml",
    services=INTERNAL_SERVICES,
)

# Mirrors dokploy-traefik's docker-run flags with CLOUDFLARE_DNS_API_TOKEN added.
# Re-capture via `docker inspect dokploy-traefik` if Dokploy changes image or flags.
cf_token = secrets["cloudflare_api_token"]
server.shell(
    name="Ensure Traefik has current Cloudflare DNS API token",
    commands=[f"""
        current=$(docker inspect dokploy-traefik --format '{{{{range .Config.Env}}}}{{{{println .}}}}{{{{end}}}}' 2>/dev/null | awk -F= '/^CLOUDFLARE_DNS_API_TOKEN=/{{print $2; exit}}')
        if [ "$current" = "{cf_token}" ]; then
            exit 0
        fi
        docker rm -f dokploy-traefik >/dev/null 2>&1 || true
        docker run -d \\
            --name dokploy-traefik \\
            --restart=always \\
            --network=dokploy-network \\
            -p 80:80 -p 443:443 -p 443:443/udp \\
            -v /etc/dokploy/traefik/traefik.yml:/etc/traefik/traefik.yml \\
            -v /etc/dokploy/traefik/dynamic:/etc/dokploy/traefik/dynamic \\
            -v /var/run/docker.sock:/var/run/docker.sock:ro \\
            -e CLOUDFLARE_DNS_API_TOKEN={cf_token} \\
            {TRAEFIK_IMAGE}
    """.strip()],
)

fail2ban(jails=["sshd", "traefik"])
