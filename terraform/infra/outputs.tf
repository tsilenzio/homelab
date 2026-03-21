output "container_ips" {
  description = "Internal IP for each container"
  value = {
    for name, ct in local.containers : name => "${local.subnets.homelab}.${ct.ctid}"
  }
}

output "dataset_paths" {
  description = "Host mount paths for each dataset"
  value = merge(
    { for key, ds in zfs_filesystem.dataset : key => ds.mountpoint },
    {
      "amp/data"          = zfs_filesystem.amp_data.mountpoint
      "infisical-db/data" = zfs_filesystem.infisical_db_data.mountpoint
      "forgejo/data"      = zfs_filesystem.forgejo_data.mountpoint
      "forgejo/db"        = zfs_filesystem.forgejo_db.mountpoint
    },
  )
}
