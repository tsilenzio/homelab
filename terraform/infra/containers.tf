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
        "victoriametrics/data"   = { path = "/var/lib/victoria-metrics-data" },
        "victoriametrics/vmagent" = { path = "/var/lib/vmagent" },
        "alertmanager/data"      = { path = "/var/lib/alertmanager" },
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

resource "proxmox_virtual_environment_container" "lxc" {
  for_each = local.containers

  node_name    = var.proxmox_node
  vm_id        = each.value.ctid
  unprivileged = !try(each.value.privileged, false)
  tags         = sort(each.value.tags)

  start_on_boot = true
  started       = true

  operating_system {
    template_file_id = local.template
    type             = "debian"
  }

  cpu {
    cores = each.value.cores
  }

  memory {
    dedicated = each.value.memory
    swap      = each.value.memory # 1:1 ratio, backed by host zram
  }

  disk {
    datastore_id = var.container_datastore
    size         = each.value.disk_gb
  }

  features {
    nesting = true
    keyctl  = try(each.value.keyctl, false)
  }

  dynamic "network_interface" {
    for_each = each.value.networks
    content {
      name     = "eth${network_interface.key}"
      bridge   = network_interface.value.bridge
      firewall = network_interface.value.bridge == local.bridges.public
    }
  }

  dynamic "mount_point" {
    for_each = each.value.mounts
    content {
      volume    = "${local.host_mount_base}/${mount_point.key}"
      path      = mount_point.value.path
      read_only = try(mount_point.value.readonly, false)
    }
  }

  initialization {
    hostname = each.key

    dynamic "ip_config" {
      for_each = each.value.networks
      content {
        ipv4 {
          address = ip_config.value.bridge == local.bridges.public ? (
            "${ip_config.value.ip}/${var.public.mask}"
          ) : "${try(ip_config.value.ip, "${local.subnets.homelab}.${each.value.ctid}")}/${local.subnets.mask}"
          gateway = ip_config.value.bridge == local.bridges.public ? var.public.gateway : (
            ip_config.key == 0 ? local.router : null
          )
        }
      }
    }

    dns {
      servers = [local.router]
    }
  }

  depends_on = [zfs_filesystem.dataset]
}
