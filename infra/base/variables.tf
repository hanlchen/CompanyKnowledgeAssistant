variable "alert_email" {
  description = "Where budget alerts go. Set it in terraform.tfvars, which is not committed."
  type        = string

  validation {
    condition     = can(regex("^[^@ ]+@[^@ ]+$", var.alert_email))
    error_message = "This must be an email address."
  }
}

variable "indexes" {
  description = "Search indexes. Each one gets its own stack, so adding one never replaces another."
  type        = map(object({ search_title = optional(bool, false) }))
  default     = { contract-test = {} }
}
