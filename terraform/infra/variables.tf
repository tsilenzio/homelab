# Proxmox
variable "proxmox_host" {
  type = string
}

variable "proxmox_api_token" {
  type      = string
  sensitive = true
}

variable "proxmox_node" {
  type    = string
  default = "phoenix"
}

# Container defaults
variable "template_datastore" {
  type    = string
  default = "local"
}

variable "container_datastore" {
  type    = string
  default = "local-zfs"
}

variable "debian_template" {
  type    = string
  default = "debian-13-standard_13.1-2_amd64.tar.zst"
}

# Public network
variable "public" {
  type = object({
    caddy   = string
    amp     = string
    gateway = string
    mask    = optional(number, 29)
  })
}
