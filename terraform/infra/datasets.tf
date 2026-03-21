locals {
  # ZFS property overrides per dataset. Anything not listed here
  # inherits defaults from the parent (128K recordsize, lz4, standard sync).
  dataset_properties = {
    "infisical-db/data"  = { recordsize = "8K", primarycache = "metadata" }
    "forgejo/db"         = { recordsize = "8K", primarycache = "metadata" }
    "amp/data"           = { sync = "disabled" }
    "github-runner/home" = { sync = "disabled" }
  }

  # Datasets that should never be destroyed by a terraform destroy.
  # Handled as their own resource blocks below so each can set a
  # prevent_destroy lifecycle directive. During a deliberate rebuild
  # those directives have to be commented out temporarily.
  protected_dataset_keys = toset([
    "amp/data",
    "infisical-db/data",
    "forgejo/data",
    "forgejo/db",
  ])

  # Every unique dataset key referenced by container mounts
  all_dataset_keys = toset(flatten([
    for ct in local.containers : keys(ct.mounts)
  ]))

  regular_dataset_keys = setsubtract(local.all_dataset_keys, local.protected_dataset_keys)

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

  # NOTE: "on" not "sa". On OpenZFS/Linux, xattr=on is an alias for SA-based
  # xattrs (functionally identical to "sa"), and the kernel normalizes the
  # stored value to "on". Setting "sa" causes terraform to ping-pong forever
  # because the read-back value never matches.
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

# Regular leaf datasets (everything except the protected ones below)
resource "zfs_filesystem" "dataset" {
  for_each = local.regular_dataset_keys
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

# Protected datasets: same shape as above but with prevent_destroy.
# Kept as individual resources so lifecycle can be set per-dataset.

resource "zfs_filesystem" "amp_data" {
  name       = "${zfs_filesystem.service_parent["amp"].name}/data"
  mountpoint = "${local.host_mount_base}/amp/data"

  property {
    name  = "sync"
    value = "disabled"
  }

  # TODO: re-enable after rebuild apply
  # lifecycle {
  #   prevent_destroy = true
  # }
}

resource "zfs_filesystem" "infisical_db_data" {
  name       = "${zfs_filesystem.service_parent["infisical-db"].name}/data"
  mountpoint = "${local.host_mount_base}/infisical-db/data"

  property {
    name  = "recordsize"
    value = "8K"
  }

  property {
    name  = "primarycache"
    value = "metadata"
  }

  # TODO: re-enable after rebuild apply
  # lifecycle {
  #   prevent_destroy = true
  # }
}

resource "zfs_filesystem" "forgejo_data" {
  name       = "${zfs_filesystem.service_parent["forgejo"].name}/data"
  mountpoint = "${local.host_mount_base}/forgejo/data"

  # TODO: re-enable after rebuild apply
  # lifecycle {
  #   prevent_destroy = true
  # }
}

resource "zfs_filesystem" "forgejo_db" {
  name       = "${zfs_filesystem.service_parent["forgejo"].name}/db"
  mountpoint = "${local.host_mount_base}/forgejo/db"

  property {
    name  = "recordsize"
    value = "8K"
  }

  property {
    name  = "primarycache"
    value = "metadata"
  }

  # TODO: re-enable after rebuild apply
  # lifecycle {
  #   prevent_destroy = true
  # }
}
