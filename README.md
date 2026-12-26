# Network, TLS & HTTP Synthetic Diagnostic Probe

A lightweight, production-style synthetic monitoring exporter built in Python and deployed on AWS with Terraform, Docker Compose, Prometheus, and Grafana.

It automates the 4-layer network & application triage pathâ€”**DNS â†’ TCP â†’ SSL/TLS â†’ HTTP**â€”and exposes real-time metrics for SLA monitoring and certificate expiry alerting.

## Live AWS Grafana Dashboard

![Network & TLS Synthetic Probe Dashboard](docs/grafana-dashboard.png)

## Architecture

```text
targets.yml (endpoints + optional HTTP proxy)
       â”‚
       â–¼
Python Synthetic Probe (probe.py + exporter.py :8000/metrics)
  â”œâ”€â”€ Layer 1: DNS resolution latency
  â”œâ”€â”€ Layer 2: TCP 3-way handshake reachability & latency
  â”œâ”€â”€ Layer 3: SSL/TLS handshake (SNI) & certificate days remaining
  â””â”€â”€ Layer 4: HTTP/HTTPS status code & response latency
       â”‚
       â–¼ (scraped every 15s)
Prometheus (:9090) â”€â”€â–¶ Grafana (:3000) Auto-Provisioned Dashboard
```

## Key Features
- **Fail-Fast Layered Diagnostics:** Stops early at the failing layer (DNS vs. TCP vs. TLS vs. HTTP) so Root Cause Analysis immediately pinpoints *where* an outage occurred.
- **Certificate Expiry Tracking:** Calculates `probe_tls_cert_expiry_days` via SNI to catch expiring SSL certificates before browser warnings hit users.
- **Infrastructure as Code (Terraform):** Provisions an AWS Ubuntu 24.04 EC2 instance (`ap-south-1`), SSH key pair, and IP-restricted Security Group (`22`, `3000`, `9090`, `8000`).
- **GitOps-Style Observability:** Auto-provisions the Prometheus datasource and Grafana dashboard via YAML/JSONâ€”zero manual UI setup.
- **CI & Security Pipeline:** GitHub Actions runs `pytest` unit tests, `terraform validate`, Docker image build, and Trivy CVE scan on every push.

## Quick Start (Local Docker Compose)

```bash
docker compose up -d --build
```
- Probe metrics: `http://localhost:8000/metrics`
- Prometheus targets: `http://localhost:9090/targets`
- Grafana dashboard: `http://localhost:3000` (`admin` / `admin`)

## Deploy to AWS Free Tier (Terraform)

```bash
cd infra
terraform init
terraform plan
terraform apply
```
Copy the app files to the EC2 instance and start the stack:
```bash
scp -r probe.py exporter.py targets.yml requirements.txt Dockerfile .dockerignore docker-compose.yml prometheus grafana ubuntu@<PUBLIC_IP>:/home/ubuntu/net-tls-synthetic-probe/
ssh ubuntu@<PUBLIC_IP> "cd /home/ubuntu/net-tls-synthetic-probe && docker compose up -d --build"
```
Clean up all AWS resources after testing:
```bash
cd infra
terraform destroy
```

## Running Unit Tests

```bash
pytest -v
```

