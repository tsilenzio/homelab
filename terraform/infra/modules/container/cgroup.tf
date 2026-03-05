locals {
  # memory.high: 16MB below the hard limit so the kernel reclaims pages
  # gracefully before the OOM killer fires. Value in bytes.
  memory_high = (var.config.memory - 16) * 1024 * 1024
  ccd_cpus    = var.config.ccd_pin == null ? null : var.ccd_cores[var.config.ccd_pin]
}

resource "terraform_data" "cgroup" {
  triggers_replace = [local.memory_high, local.ccd_cpus]

  provisioner "remote-exec" {
    inline = concat(
      [
        "conf=/etc/pve/lxc/${var.config.ctid}.conf",
        "sed -i '/^lxc\\.cgroup2\\.memory\\.high/d' \"$conf\"",
        "sed -i '/^lxc\\.cgroup2\\.cpuset\\.cpus/d' \"$conf\"",
        "echo 'lxc.cgroup2.memory.high = ${local.memory_high}' >> \"$conf\"",
      ],
      local.ccd_cpus == null ? [] : [
        "echo 'lxc.cgroup2.cpuset.cpus = ${local.ccd_cpus}' >> \"$conf\"",
      ],
    )

    connection {
      type = "ssh"
      host = var.proxmox_host
      user = "root"
    }
  }

  depends_on = [proxmox_virtual_environment_container.this]
}
