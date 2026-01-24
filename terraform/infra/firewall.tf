# Aliases

resource "proxmox_virtual_environment_firewall_alias" "internal" {
  name    = "internal"
  cidr    = "${local.subnets.network}.0/${local.subnets.mask}"
  comment = "Internal LAN"
}

resource "proxmox_virtual_environment_firewall_alias" "tailscale" {
  name    = "tailscale"
  cidr    = "100.64.0.0/10"
  comment = "Tailscale CGNAT range"
}

# Security groups

resource "proxmox_virtual_environment_cluster_firewall_security_group" "web_public" {
  name    = "web-public"
  comment = "Public HTTP/HTTPS ingress"

  rule {
    type    = "in"
    action  = "ACCEPT"
    proto   = "tcp"
    dport   = "80"
    comment = "HTTP"
  }

  rule {
    type    = "in"
    action  = "ACCEPT"
    proto   = "tcp"
    dport   = "443"
    comment = "HTTPS"
  }
}

# Datacenter level: enable the firewall globally.
# Without this, no rules anywhere take effect.

resource "proxmox_virtual_environment_cluster_firewall" "enabled" {
  enabled = true
}

resource "proxmox_virtual_environment_firewall_rules" "datacenter" {
  depends_on = [proxmox_virtual_environment_cluster_firewall.enabled]

  rule {
    type    = "in"
    action  = "ACCEPT"
    proto   = "tcp"
    dport   = "8006"
    source  = proxmox_virtual_environment_firewall_alias.internal.name
    comment = "Proxmox web UI from internal (lockout prevention)"
  }
}

# Host level: protect the Proxmox node itself.
# Default DROP, only allow management access from internal + Tailscale.

resource "proxmox_virtual_environment_firewall_options" "host" {
  node_name    = var.proxmox_node
  enabled      = true
  input_policy = "DROP"
}

resource "proxmox_virtual_environment_firewall_rules" "host" {
  node_name  = var.proxmox_node
  depends_on = [proxmox_virtual_environment_firewall_rules.datacenter]

  rule {
    type    = "in"
    action  = "ACCEPT"
    proto   = "tcp"
    dport   = "8006"
    source  = proxmox_virtual_environment_firewall_alias.internal.name
    comment = "Web UI from internal"
  }

  rule {
    type    = "in"
    action  = "ACCEPT"
    proto   = "tcp"
    dport   = "8006"
    source  = proxmox_virtual_environment_firewall_alias.tailscale.name
    comment = "Web UI via Tailscale"
  }

  rule {
    type    = "in"
    action  = "ACCEPT"
    proto   = "tcp"
    dport   = "22"
    source  = proxmox_virtual_environment_firewall_alias.internal.name
    comment = "SSH from internal"
  }

  rule {
    type    = "in"
    action  = "ACCEPT"
    proto   = "tcp"
    dport   = "22"
    source  = proxmox_virtual_environment_firewall_alias.tailscale.name
    comment = "SSH via Tailscale"
  }
}

# Per-container: only containers with vmbr1 (public) interfaces need rules.
# vmbr0 interfaces have firewall disabled in the container config.

resource "proxmox_virtual_environment_firewall_options" "caddy" {
  node_name    = var.proxmox_node
  container_id = proxmox_virtual_environment_container.lxc["caddy"].vm_id
  enabled      = true
  input_policy = "DROP"
}

resource "proxmox_virtual_environment_firewall_rules" "caddy" {
  node_name    = var.proxmox_node
  container_id = proxmox_virtual_environment_container.lxc["caddy"].vm_id

  rule {
    security_group = proxmox_virtual_environment_cluster_firewall_security_group.web_public.name
    iface          = "net1"
    comment        = "Public web traffic"
  }
}

# AMP port rules managed dynamically by lifecycle script, not Terraform
resource "proxmox_virtual_environment_firewall_options" "amp" {
  node_name    = var.proxmox_node
  container_id = proxmox_virtual_environment_container.lxc["amp"].vm_id
  enabled      = true
  input_policy = "DROP"
}
