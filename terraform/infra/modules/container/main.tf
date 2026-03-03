terraform {
  required_providers {
    proxmox = {
      source = "bpg/proxmox"
    }
  }
}

resource "proxmox_virtual_environment_container" "this" {
  node_name    = var.proxmox_node
  vm_id        = var.config.ctid
  unprivileged = !var.config.privileged
  tags         = sort(var.config.tags)

  start_on_boot = true
  started       = true

  operating_system {
    template_file_id = var.template
    type             = "debian"
  }

  cpu {
    cores = var.config.cores
  }

  memory {
    dedicated = var.config.memory
    swap      = var.config.memory # 1:1 ratio, backed by host zram
  }

  disk {
    datastore_id = var.container_datastore
    size         = var.config.disk_gb
  }

  features {
    nesting = true
    keyctl  = var.config.keyctl
  }

  dynamic "network_interface" {
    for_each = var.config.networks
    content {
      name     = "eth${network_interface.key}"
      bridge   = network_interface.value.bridge
      firewall = network_interface.value.bridge == var.bridges.public
    }
  }

  dynamic "mount_point" {
    for_each = var.config.mounts
    content {
      volume    = "${var.host_mount_base}/${mount_point.key}"
      path      = mount_point.value.path
      read_only = try(mount_point.value.readonly, false)
    }
  }

  initialization {
    hostname = var.name

    dynamic "ip_config" {
      for_each = var.config.networks
      content {
        ipv4 {
          address = ip_config.value.bridge == var.bridges.public ? (
            "${ip_config.value.ip}/${var.public.mask}"
          ) : "${try(ip_config.value.ip, "${var.subnets.homelab}.${var.config.ctid}")}/${var.subnets.mask}"
          gateway = ip_config.value.bridge == var.bridges.public ? var.public.gateway : (
            ip_config.key == 0 ? var.router : null
          )
        }
      }
    }

    dns {
      servers = [var.router]
    }
  }
}
