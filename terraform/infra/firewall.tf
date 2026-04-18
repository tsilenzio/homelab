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
# Input policy set to DROP manually via Proxmox UI/API since the provider
# requires container_id or vm_id for firewall_options (no host-level support).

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

resource "proxmox_virtual_environment_firewall_options" "dokploy" {
  node_name    = var.proxmox_node
  container_id = module.containers["dokploy"].lxc.vm_id
  enabled      = true
  input_policy = "DROP"
}

resource "proxmox_virtual_environment_firewall_rules" "dokploy" {
  node_name    = var.proxmox_node
  container_id = module.containers["dokploy"].lxc.vm_id

  rule {
    security_group = proxmox_virtual_environment_cluster_firewall_security_group.web_public.name
    iface          = "net1"
    comment        = "Public web traffic"
  }
}

resource "proxmox_virtual_environment_firewall_options" "forgejo" {
  node_name    = var.proxmox_node
  container_id = module.containers["forgejo"].lxc.vm_id
  enabled      = true
  input_policy = "DROP"
}

resource "proxmox_virtual_environment_firewall_rules" "forgejo" {
  node_name    = var.proxmox_node
  container_id = module.containers["forgejo"].lxc.vm_id

  rule {
    security_group = proxmox_virtual_environment_cluster_firewall_security_group.web_public.name
    iface          = "net1"
    comment        = "Public HTTP/HTTPS"
  }

  rule {
    type    = "in"
    action  = "ACCEPT"
    proto   = "tcp"
    dport   = "22"
    iface   = "net1"
    comment = "Public SSH for git"
  }
}

# AMP port rules in amp_firewall.tf (static until a dynamic lifecycle script replaces it)
resource "proxmox_virtual_environment_firewall_options" "amp" {
  node_name    = var.proxmox_node
  container_id = module.containers["amp"].lxc.vm_id
  enabled      = true
  input_policy = "DROP"
}
