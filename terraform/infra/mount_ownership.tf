locals {
  # unprivileged LXC UID remapping: container root = host UID 100000
  unprivileged_mounts = flatten([
    for name, ct in local.containers : [
      for mount_key, mount in ct.mounts : "${local.host_mount_base}/${mount_key}"
    ] if !try(ct.privileged, false)
  ])
}

resource "terraform_data" "mount_ownership" {
  triggers_replace = [local.unprivileged_mounts]

  provisioner "remote-exec" {
    inline = [
      for path in local.unprivileged_mounts :
      "chown -R 100000:100000 ${path}"
    ]

    connection {
      type = "ssh"
      host = var.proxmox_host
      user = "root"
    }
  }

  depends_on = [
    proxmox_virtual_environment_container.lxc,
    zfs_filesystem.dataset,
  ]
}
