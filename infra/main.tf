terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    http = {
      source  = "hashicorp/http"
      version = "~> 3.4"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# Auto-detect your current public IP so SSH & Grafana stay locked down to you only
data "http" "my_ip" {
  url = "https://checkip.amazonaws.com"
}

locals {
  my_cidr = var.allowed_ip_cidr != "" ? var.allowed_ip_cidr : "${chomp(data.http.my_ip.response_body)}/32"
}

# Always fetch the latest official Canonical Ubuntu 24.04 LTS AMI in the chosen region
data "aws_ami" "ubuntu_24_04" {
  most_recent = true
  owners      = ["099720109477"] # Canonical

  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}

data "aws_vpc" "default" {
  default = true
}

resource "aws_key_pair" "probe_key" {
  key_name   = "net-tls-probe-key"
  public_key = file(pathexpand(var.ssh_public_key_path))
}

resource "aws_security_group" "probe_sg" {
  name        = "net-tls-probe-sg"
  description = "Allow SSH, Grafana, Prometheus, and Probe metrics only from my IP"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description = "SSH from my IP"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [local.my_cidr]
  }

  ingress {
    description = "Grafana UI from my IP"
    from_port   = 3000
    to_port     = 3000
    protocol    = "tcp"
    cidr_blocks = [local.my_cidr]
  }

  ingress {
    description = "Prometheus UI from my IP"
    from_port   = 9090
    to_port     = 9090
    protocol    = "tcp"
    cidr_blocks = [local.my_cidr]
  }

  ingress {
    description = "Probe exporter /metrics from my IP"
    from_port   = 8000
    to_port     = 8000
    protocol    = "tcp"
    cidr_blocks = [local.my_cidr]
  }

  egress {
    description = "Allow all outbound traffic for apt, Docker pulls, and HTTP/TLS probes"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name    = "net-tls-probe-sg"
    Project = "net-tls-synthetic-probe"
  }
}

resource "aws_instance" "probe_host" {
  ami                         = data.aws_ami.ubuntu_24_04.id
  instance_type               = var.instance_type
  key_name                    = aws_key_pair.probe_key.key_name
  vpc_security_group_ids      = [aws_security_group.probe_sg.id]
  associate_public_ip_address = true
  user_data                   = file("${path.module}/user_data.sh")

  root_block_device {
    volume_size = 20
    volume_type = "gp3"
  }

  tags = {
    Name      = "net-tls-probe-host"
    Project   = "net-tls-synthetic-probe"
    ManagedBy = "Terraform"
  }
}
