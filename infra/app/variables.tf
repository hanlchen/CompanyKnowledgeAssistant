variable "image_tag" {
  description = "The tag of the image in the registry: the first 12 characters of the commit."
  type        = string

  validation {
    condition     = can(regex("^[0-9a-f]{12}$", var.image_tag))
    error_message = "Use the first 12 characters of the commit."
  }
}

variable "stop_at" {
  description = "When both tasks stop by themselves, in UTC, such as 2026-12-27T02:00:00Z."
  type        = string

  # A time in the past is fine, or destroy would fail after the stop.
  validation {
    condition     = timecmp(var.stop_at, timeadd(plantimestamp(), "12h")) <= 0
    error_message = "Hosting costs money. Choose a time within the next 12 hours."
  }
}
