#!/bin/bash
set -euxo pipefail

apt-get update -y
apt-get install -y docker.io docker-compose-v2

systemctl enable --now docker
usermod -aG docker ubuntu

mkdir -p /home/ubuntu/net-tls-synthetic-probe
chown -R ubuntu:ubuntu /home/ubuntu/net-tls-synthetic-probe
