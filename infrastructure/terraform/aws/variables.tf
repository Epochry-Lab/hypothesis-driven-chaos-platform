variable "aws_region" {
  description = "AWS region containing at least two availability zones."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  type    = string
  default = "chaos-platform"
}

variable "key_name" {
  description = "Name of an existing EC2 key pair."
  type        = string
}

variable "allowed_cidr" {
  description = "Operator public IP in CIDR notation, for example 203.0.113.10/32."
  type        = string
}

variable "instance_type" {
  description = "t3.medium is the minimum recommended size for each short-lived campaign node."
  type        = string
  default     = "t3.medium"
}

variable "root_volume_gib" {
  type    = number
  default = 30
}

