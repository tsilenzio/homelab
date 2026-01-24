output "container_ips" {
  description = "Internal IP for each container"
  value = {
    for name, ct in local.containers : name => "${local.subnets.homelab}.${ct.ctid}"
  }
}

output "dataset_paths" {
  description = "Host mount paths for each dataset"
  value = {
    for key, ds in zfs_filesystem.dataset : key => ds.mountpoint[0].path
  }
}
