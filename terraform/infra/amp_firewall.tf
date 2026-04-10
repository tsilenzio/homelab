# Static rule until a future dynamic AMP lifecycle script replaces it.
# Only Minecraft Java (BetterMCBMC401) is exposed for game ports; HTTP/S
# are exposed for AMP's web UI served by vendor-installed nginx.
resource "proxmox_virtual_environment_firewall_rules" "amp" {
  node_name    = var.proxmox_node
  container_id = module.containers["amp"].lxc.vm_id

  rule {
    security_group = proxmox_virtual_environment_cluster_firewall_security_group.web_public.name
    iface          = "net1"
    comment        = "Public HTTP/HTTPS for AMP web UI"
  }

  rule {
    type    = "in"
    action  = "ACCEPT"
    iface   = "net1"
    proto   = "tcp"
    dport   = "25565"
    comment = "Minecraft Java (BetterMCBMC401)"
    enabled = true
  }

  rule {
    type    = "in"
    action  = "ACCEPT"
    iface   = "net1"
    proto   = "tcp"
    dport   = "2224:2250"
    comment = "AMP FileManagerPlugin SFTP (ADS + instances)"
    enabled = true
  }
}
