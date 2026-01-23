# AdGuard Home
variable "adguard" {
  type = object({
    url      = string
    username = string
  })
}

variable "adguard_password" {
  type      = string
  sensitive = true
}

# Infisical
variable "infisical" {
  type = object({
    url       = string
    client_id = string
  })
}

variable "infisical_client_secret" {
  type      = string
  sensitive = true
}
