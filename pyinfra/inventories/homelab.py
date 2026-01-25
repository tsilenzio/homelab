SUBNET = "10.0.1"

CONTAINERS = {
    "infisical-db":    (100, "foundation"),
    "infisical":       (101, "foundation"),
    "adguard":         (110, "core"),
    "tailscale":       (111, "core"),
    "victoriametrics": (112, "core"),
    "grafana":         (113, "core"),
    "caddy":           (120, "services"),
    "forgejo":         (121, "services"),
    "github-runner":   (122, "services"),
    "ntfy":            (123, "services"),
    "dokploy":         (130, "applications"),
    "amp":             (131, "applications"),
}


def _hosts_for_tier(tier):
    return [
        (f"{SUBNET}.{ctid}", {"name": name, "ctid": ctid})
        for name, (ctid, t) in CONTAINERS.items()
        if t == tier
    ]


foundation = _hosts_for_tier("foundation")
core = _hosts_for_tier("core")
services = _hosts_for_tier("services")
applications = _hosts_for_tier("applications")
