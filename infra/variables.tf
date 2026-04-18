variable "aws_region" {
  description = "AWS region for the NRL news app"
  type        = string
  default     = "ap-southeast-2"
}

variable "refresh_interval_seconds" {
  description = "How often the backend refreshes the cached NRL news feed"
  type        = string
  default     = "120"
}
