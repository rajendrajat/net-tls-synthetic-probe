variable "aws_region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "ap-south-1"
}

variable "instance_type" {
  description = "Free-tier eligible EC2 instance type"
  type        = string
  default     = "t3.micro"
}

variable "ssh_public_key_path" {
  description = "Path to your local SSH public key"
  type        = string
  default     = "~/.ssh/id_ed25519.pub"
}

variable "allowed_ip_cidr" {
  description = "Optional override CIDR (e.g. 1.2.3.4/32). Leave empty to auto-detect your current public IP."
  type        = string
  default     = ""
}
