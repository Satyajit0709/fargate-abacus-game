# 3-Tier Architecture Deployment Guide

## Architecture Overview
- **Tier 1 (Presentation)**: Public Subnet EC2 - Web Server (Nginx)
- **Tier 2 (Application)**: Private Subnet EC2 - Flask Backend
- **Tier 3 (Database)**: Private Subnet RDS - PostgreSQL

## Prerequisites
- AWS Account with VPC, Subnets, Security Groups configured
- 2 EC2 instances (1 public, 1 private)
- 1 RDS PostgreSQL instance (private)

## Tier 1: Presentation Layer (Public Subnet EC2)

### 1. Install Nginx
```bash
sudo yum update -y
sudo yum install nginx -y
sudo systemctl start nginx
sudo systemctl enable nginx
```

### 2. Configure Nginx
```bash
sudo nano /etc/nginx/nginx.conf
```

### 3. Upload HTML files
```bash
sudo cp frontend_index.html /var/www/html/index.html
sudo cp admin_panel.html /var/www/html/admin.html
sudo chown nginx:nginx /var/www/html/*
```

### 4. Update API endpoints in HTML files
Replace `BACKEND_SERVER_IP` with private EC2 IP address

## Tier 2: Application Layer (Private Subnet EC2)

### 1. Install Python and dependencies
```bash
sudo yum update -y
sudo yum install python3 python3-pip -y
pip3 install -r requirements.txt
```

### 2. Set environment variables
```bash
export DB_HOST=your-rds-endpoint
export DB_NAME=abacus_game
export DB_USER=postgres
export DB_PASSWORD=your-password
export SECRET_KEY=your-secret-key
```

### 3. Run Flask application
```bash
python3 backend_app.py
```

### 4. Setup as systemd service
```bash
sudo nano /etc/systemd/system/abacus-backend.service
```

## Tier 3: Database Layer (Private Subnet RDS)

### 1. Create RDS PostgreSQL instance
- Engine: PostgreSQL 14+
- Instance class: db.t3.micro (for testing)
- Storage: 20GB
- VPC: Private subnet
- Security group: Allow port 5432 from application tier

### 2. Execute database schema
```bash
psql -h your-rds-endpoint -U postgres -d abacus_game -f database_schema.sql
```

## Security Groups Configuration

### Public Subnet Security Group (Web Tier)
- Inbound: HTTP (80), HTTPS (443), SSH (22)
- Outbound: All traffic

### Private Subnet Security Group (App Tier)
- Inbound: Port 5000 from Web Tier SG, SSH from Bastion
- Outbound: All traffic

### Database Security Group
- Inbound: Port 5432 from App Tier SG only
- Outbound: None

## Load Balancer (Optional)
- Application Load Balancer in public subnets
- Target group pointing to web servers
- Health checks on port 80

## Auto Scaling (Optional)
- Launch template for web servers
- Auto Scaling Group with min/max instances
- CloudWatch alarms for scaling triggers