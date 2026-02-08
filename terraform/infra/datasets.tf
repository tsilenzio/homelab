locals {
  # ZFS property overrides per dataset. Anything not listed here
  # inherits defaults from the parent (128K recordsize, lz4, standard sync).
  dataset_properties = {
    "infisical-db/data"  = { recordsize = "8K", primarycache = "metadata" }
    "forgejo/db"         = { recordsize = "8K", primarycache = "metadata" }
    "amp/data"           = { sync = "disabled" }
    "github-runner/home" = { sync = "disabled" }
  }

  # Collect every unique dataset key referenced by container mounts
  all_dataset_keys = toset(flatten([
    for ct in local.containers : keys(ct.mounts)
  ]))

  # Derive service-level parent names (first path segment)
  dataset_parents = toset([for k in local.all_dataset_keys : split("/", k)[0]])
}

# Parent dataset for all LXC persistent state
resource "zfs_filesystem" "lxc_state" {
  name = local.dataset_base

  mountpoint = local.host_mount_base

  property {
    name  = "compression"
    value = "lz4"
  }

  property {
    name  = "atime"
    value = "off"
  }

  # On OpenZFS/Linux, xattr=on is an alias for SA-based xattrs (functionally
  # identical to "sa"), and the kernel normalizes the stored value to "on".
  # Setting "sa" causes terraform to ping-pong forever because the read-back
  # value never matches, so use "on" explicitly.
  property {
    name  = "xattr"
    value = "on"
  }

  property {
    name  = "dnodesize"
    value = "auto"
  }
}

# Per-service parent (organizational, inherits properties from lxc_state)
resource "zfs_filesystem" "service_parent" {
  for_each = local.dataset_parents
  name     = "${zfs_filesystem.lxc_state.name}/${each.key}"
}

# Leaf datasets where actual service data lives
resource "zfs_filesystem" "dataset" {
  for_each = local.all_dataset_keys
  name     = "${zfs_filesystem.service_parent[split("/", each.key)[0]].name}/${split("/", each.key)[1]}"

  mountpoint = "${local.host_mount_base}/${each.key}"

  dynamic "property" {
    for_each = try(local.dataset_properties[each.key], {})
    content {
      name  = property.key
      value = property.value
    }
  }
}
