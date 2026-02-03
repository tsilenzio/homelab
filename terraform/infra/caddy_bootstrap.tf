# Caddy's /etc/caddy mount is read-only, so the initial Caddyfile must
# exist on the host before Caddy starts. CI updates it later via the
# github-runner's read-write mount.
resource "terraform_data" "caddy_bootstrap" {
  triggers_replace = [filemd5("${path.module}/../../configs/caddy/Caddyfile")]

  provisioner "file" {
    source      = "${path.module}/../../configs/caddy/Caddyfile"
    destination = "${local.host_mount_base}/caddy/config/Caddyfile"

    connection {
      type = "ssh"
      host = var.proxmox_host
      user = "root"
    }
  }

  provisioner "remote-exec" {
    inline = ["chown 100000:100000 ${local.host_mount_base}/caddy/config/Caddyfile"]

    connection {
      type = "ssh"
      host = var.proxmox_host
      user = "root"
    }
  }

  depends_on = [
    proxmox_virtual_environment_container.lxc,
    zfs_filesystem.dataset,
    terraform_data.mount_ownership,
  ]
}
