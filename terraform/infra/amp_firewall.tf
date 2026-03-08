# Static rule until a future dynamic AMP lifecycle script replaces it.
# Only Minecraft Java (BetterMCBMC401) is exposed for now.
resource "proxmox_virtual_environment_firewall_rules" "amp" {
  node_name    = var.proxmox_node
  container_id = module.containers["amp"].lxc.vm_id

  rule {
    type    = "in"
    action  = "ACCEPT"
    iface   = "net1"
    proto   = "tcp"
    dport   = "25565"
    comment = "Minecraft Java (BetterMCBMC401)"
    enabled = true
  }
}
