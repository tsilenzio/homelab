locals {
  template = "${var.template_datastore}:vztmpl/${var.debian_template}"

  containers = {

    # Foundation

    infisical-db = {
      ctid    = 100
      cores   = 2
      memory  = 512
      disk_gb = 8

      tags = ["foundation"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "infisical-db/data" = { path = "/var/lib/postgresql" },
      }
    }

    infisical = {
      ctid    = 101
      cores   = 2
      memory  = 1536
      disk_gb = 8

      tags = ["foundation"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "infisical/config" = { path = "/etc/infisical" },
      }
    }

    # Core infrastructure

    adguard = {
      ctid    = 110
      cores   = 1
      memory  = 256
      disk_gb = 4

      tags = ["core"]
      networks = [
        { bridge = local.bridges.internal },
        { bridge = local.bridges.internal, ip = "${local.subnets.network}.3" },
      ]
      mounts = {
        "adguard/conf" = { path = "/opt/AdGuardHome/conf" },
        "adguard/work" = { path = "/opt/AdGuardHome/work" },
      }
    }

    tailscale = {
      ctid    = 111
      cores   = 1
      memory  = 256
      disk_gb = 2

      tags = ["core"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "tailscale/state" = { path = "/var/lib/tailscale" },
      }
    }

    victoriametrics = {
      ctid    = 112
      cores   = 2
      memory  = 2048
      disk_gb = 16

      tags = ["core"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "victoriametrics/data"    = { path = "/var/lib/victoria-metrics-data" },
        "victoriametrics/vmagent" = { path = "/var/lib/vmagent" },
        "alertmanager/data"       = { path = "/var/lib/alertmanager" },
      }
    }

    grafana = {
      ctid    = 113
      cores   = 2
      memory  = 1024
      disk_gb = 8

      tags = ["core"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "grafana/data" = { path = "/var/lib/grafana" },
        "loki/data"    = { path = "/var/lib/loki" },
      }
    }

    uptime-kuma = {
      ctid    = 114
      cores   = 1
      memory  = 512
      disk_gb = 4

      tags = ["core"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "uptime-kuma/data" = { path = "/var/lib/uptime-kuma" },
      }
    }

    # Services

    caddy = {
      ctid    = 120
      cores   = 1
      memory  = 256
      disk_gb = 2

      tags = ["services"]
      networks = [
        { bridge = local.bridges.internal },
        { bridge = local.bridges.public, ip = var.public.caddy },
      ]
      mounts = {
        "caddy/config" = { path = "/etc/caddy", readonly = true },
        "caddy/tls"    = { path = "/var/lib/caddy" },
      }
    }

    forgejo = {
      ctid    = 121
      cores   = 2
      memory  = 2048
      disk_gb = 16

      tags = ["services"]
      networks = [
        { bridge = local.bridges.internal },
        { bridge = local.bridges.public, ip = var.public.forgejo },
      ]
      mounts = {
        "forgejo/data"   = { path = "/data/gitea" },
        "forgejo/config" = { path = "/etc/gitea" },
        "forgejo/db"     = { path = "/var/lib/postgresql" },
      }
    }

    ntfy = {
      ctid    = 122
      cores   = 1
      memory  = 128
      disk_gb = 2

      tags = ["services"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "ntfy/data" = { path = "/var/lib/ntfy" },
      }
    }

    woodpecker = {
      ctid       = 123
      cores      = 2
      memory     = 2048
      disk_gb    = 16
      privileged = true
      keyctl     = true

      tags = ["services"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "woodpecker/data" = { path = "/var/lib/woodpecker" },
      }
    }

    github-runner = {
      ctid       = 124
      cores      = 4
      memory     = 4096
      disk_gb    = 32
      privileged = true
      keyctl     = true
      ccd_pin    = 1

      tags = ["services"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "github-runner/home" = { path = "/home/runner" },
        "caddy/config"       = { path = "/mnt/caddy-config" },
      }
    }

    forgejo-runner = {
      ctid       = 125
      cores      = 2
      memory     = 2048
      disk_gb    = 16
      privileged = true
      keyctl     = true
      ccd_pin    = 1

      tags = ["services"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "forgejo-runner/data" = { path = "/var/lib/forgejo-runner" },
      }
    }

    # Applications

    amp = {
      ctid       = 130
      cores      = 8
      memory     = 65536
      disk_gb    = 64
      privileged = true
      keyctl     = true
      ccd_pin    = 0

      tags = ["applications"]
      networks = [
        { bridge = local.bridges.internal },
        { bridge = local.bridges.public, ip = var.public.amp },
      ]
      mounts = {
        "amp/data" = { path = "/opt/amp" },
      }
    }

    dokploy = {
      ctid       = 131
      cores      = 4
      memory     = 65536
      disk_gb    = 32
      privileged = true
      keyctl     = true
      ccd_pin    = 1
      tags       = ["applications"]
      networks = [
        { bridge = local.bridges.internal },
      ]
      mounts = {
        "dokploy/volumes" = { path = "/opt/storage" },
      }
    }
  }
}

module "containers" {
  source   = "./modules/container"
  for_each = local.containers

  name                = each.key
  config              = each.value
  proxmox_node        = var.proxmox_node
  proxmox_host        = var.proxmox_host
  template            = local.template
  container_datastore = var.container_datastore
  host_mount_base     = local.host_mount_base
  dataset_base        = local.dataset_base
  bridges             = local.bridges
  subnets             = local.subnets
  router              = local.router
  public              = var.public
  ccd_cores           = local.ccd_cores

  depends_on = [
    zfs_filesystem.dataset,
    zfs_filesystem.amp_data,
    zfs_filesystem.infisical_db_data,
    zfs_filesystem.forgejo_data,
    zfs_filesystem.forgejo_db,
  ]
}
