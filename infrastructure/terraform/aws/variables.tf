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
  description = "Use an x86 type with at least 4 GiB RAM per node; verify account eligibility and pricing."
  type        = string
  default     = "m7i-flex.large"
}

variable "root_volume_gib" {
  type    = number
  default = 30
}

