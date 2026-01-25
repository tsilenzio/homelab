# Bootstrap SSH access so pyinfra can connect to containers.
# Uses pct exec/push from the Proxmox host, no SSH to the container needed.
resource "terraform_data" "ssh_keys" {
  for_each = local.containers

  triggers_replace = [each.value.ctid]

  provisioner "remote-exec" {
    inline = [
      "pct exec ${each.value.ctid} -- mkdir -p /root/.ssh",
      "pct push ${each.value.ctid} /root/.ssh/authorized_keys /root/.ssh/authorized_keys",
    ]

    connection {
      type = "ssh"
      host = var.proxmox_host
      user = "root"
    }
  }

  depends_on = [proxmox_virtual_environment_container.lxc]
}
