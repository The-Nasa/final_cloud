variable "aws_region" {
  type    = string
  default = "us-east-2"
}

variable "aws_profile" {
  type    = string
  default = "eks-admin"
}

variable "project_name" {
  type    = string
  default = "domusgeo-final"
}

variable "instance_type" {
  type    = string
  default = "t3.small"
}

variable "root_volume_size_gb" {
  type    = number
  default = 20
}

variable "ssh_public_key" {
  type        = string
  description = "SSH public key content for deployment user"
}

variable "allowed_ssh_cidr" {
  type        = string
  description = "Operator public IP /32 CIDR allowed for SSH"
}
