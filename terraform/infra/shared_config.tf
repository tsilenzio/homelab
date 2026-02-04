# Generated artifact consumed by pyinfra. Gitignored.
# Source of truth for these values is terraform.tfvars.
resource "local_file" "shared_config" {
  filename = "${path.module}/../../shared-config.json"
  content = jsonencode({
    public       = var.public
    proxmox_host = var.proxmox_host
  })
  file_permission = "0600"
}
