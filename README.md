# Homelab

Infrastructure as code for a single node Proxmox VE homelab running on a 7950X3D with 256GB RAM.

Everything lives in LXC containers provisioned by Terraform. Secrets are managed by Infisical. Persistent state sits on ZFS datasets that outlive the containers they're mounted into.

## What's Here

```
terraform/       Proxmox LXC definitions, ZFS datasets, firewall rules
pyinfra/         Service provisioning and configuration (pyinfra deploys)
configs/         Service configs (Caddyfile, etc.) that get bind mounted into containers
scripts/         Operational scripts (LXC upgrades, IRQ affinity, etc.)
services/        Per service upgrade.yaml files used by the upgrade orchestrator
```

## Stack

| Role | Tool |
|---|---|
| Hypervisor | Proxmox VE 9.1 |
| IaC | Terraform (bpg/proxmox provider) |
| Config mgmt | pyinfra |
| Secrets | Infisical (self hosted) |
| Reverse proxy | Caddy |
| DNS / ad blocking | AdGuard Home |
| VPN | Tailscale (subnet router) |
| Metrics | VictoriaMetrics + vmagent |
| Logs | Loki + Promtail |
| Dashboards | Grafana |
| Alerting | Alertmanager → ntfy + email |
| Git | Forgejo (private) + GitHub (public mirror) |
| CI | GitHub Actions (self hosted runner) |
| Deployments | Dokploy |
| Game servers | AMP (CubeCoders) |

## Hardware

| Component | Spec |
|---|---|
| CPU | AMD Ryzen 9 7950X3D (16C/32T) |
| RAM | 256GB DDR5 (4x64GB Crucial Pro) |
| Primary storage | 4TB WD SN850X NVMe (ZFS) |
| Backup storage | 4TB WD SN850X NVMe (ZFS, vzdump target) |
| Motherboard | MSI MEG X870E GODLIKE |
| Network | Marvell 10GbE (internal) + Realtek 5GbE (public facing) |
| Router | ASUS GT-BE98 Pro (WiFi 7, AiMesh) |
| UPS | CyberPower CP1500PFCLCD |

## Containers

| CTID | Name | Purpose |
|---|---|---|
| 100 | infisical-db | Postgres for secret management |
| 101 | infisical | Secret management (app + Redis) |
| 110 | adguard | DNS + ad blocking |
| 111 | tailscale | VPN subnet router |
| 112 | victoriametrics | Metrics storage + alerting |
| 113 | grafana | Dashboards + log aggregation |
| 120 | caddy | Reverse proxy (public) |
| 121 | forgejo | Private git server |
| 122 | github-runner | Self hosted CI |
| 123 | ntfy | Push notifications |
| 130 | dokploy | App deployment platform |
| 131 | amp | Game servers (public) |

All containers run Debian 13 (Trixie). Persistent state lives on per service ZFS datasets, not inside container rootfs.
