locals {
  # unprivileged LXC UID remapping: container root = host UID 100000
  unprivileged_mount_paths = var.config.privileged ? [] : [
    for mount_key, _ in var.config.mounts : "${var.host_mount_base}/${mount_key}"
  ]
}

resource "terraform_data" "mount_ownership" {
  count = length(local.unprivileged_mount_paths) > 0 ? 1 : 0

  triggers_replace = [local.unprivileged_mount_paths]

  provisioner "remote-exec" {
    inline = [
      for path in local.unprivileged_mount_paths :
      "chown -R 100000:100000 ${path}"
    ]

    connection {
      type = "ssh"
      host = var.proxmox_host
      user = "root"
    }
  }

  depends_on = [proxmox_virtual_environment_container.this]
}
