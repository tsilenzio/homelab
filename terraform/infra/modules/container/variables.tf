variable "name" {
  type        = string
  description = "Container short name, used as hostname and map key."
}

variable "config" {
  type = object({
    ctid       = number
    cores      = number
    memory     = number
    disk_gb    = number
    tags       = list(string)
    networks   = list(any)
    mounts     = map(any)
    privileged = optional(bool, false)
    keyctl     = optional(bool, false)
    ccd_pin    = optional(number)
  })
  description = "Per-container config."
}

variable "proxmox_node" {
  type = string
}

variable "proxmox_host" {
  type = string
}

variable "template" {
  type        = string
  description = "Full template file ID (e.g. local:vztmpl/debian-13.raw.zst)."
}

variable "container_datastore" {
  type = string
}

variable "host_mount_base" {
  type = string
}

variable "dataset_base" {
  type = string
}

variable "bridges" {
  type = object({
    internal = string
    public   = string
  })
}

variable "subnets" {
  type = object({
    network = string
    homelab = string
    mask    = number
  })
}

variable "router" {
  type = string
}

variable "public" {
  type = object({
    gateway = string
    mask    = number
  })
}

variable "ccd_cores" {
  type        = map(string)
  description = "Map of CCD index to cpuset.cpus string."
}
