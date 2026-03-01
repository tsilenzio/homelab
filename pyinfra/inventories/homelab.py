SUBNET = "10.0.1"

CONTAINERS = {
    "infisical-db":    (100, "foundation"),
    "infisical":       (101, "foundation"),
    "adguard":         (110, "core"),
    "tailscale":       (111, "core"),
    "victoriametrics": (112, "core"),
    "grafana":         (113, "core"),
    "uptime-kuma":     (114, "core"),
    "caddy":           (120, "services"),
    "forgejo":         (121, "services"),
    "ntfy":            (122, "services"),
    "woodpecker":      (123, "services"),
    "github-runner":   (124, "services"),
    "forgejo-runner":  (125, "services"),
    "amp":             (130, "applications"),
    "dokploy":         (131, "applications"),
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

proxmox_host = [
    ("10.0.1.1", {"name": "phoenix"}),
]
