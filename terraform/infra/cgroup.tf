locals {
  # memory.high: set 16MB below the hard limit so the kernel reclaims
  # pages gracefully before the OOM killer fires. Value is in bytes.
  memory_high = {
    for name, ct in local.containers : name => (ct.memory - 16) * 1024 * 1024
  }
}

# CCD pinning managed dynamically by AMP lifecycle script, not Terraform

resource "terraform_data" "cgroup_config" {
  for_each = local.memory_high

  triggers_replace = [each.value]

  provisioner "remote-exec" {
    inline = [
      "conf=/etc/pve/lxc/${local.containers[each.key].ctid}.conf",
      "sed -i '/^lxc\\.cgroup2\\.memory\\.high/d' \"$conf\"",
      "echo 'lxc.cgroup2.memory.high = ${each.value}' >> \"$conf\"",
    ]

    connection {
      type = "ssh"
      host = var.proxmox_host
      user = "root"
    }
  }

  depends_on = [proxmox_virtual_environment_container.lxc]
}
