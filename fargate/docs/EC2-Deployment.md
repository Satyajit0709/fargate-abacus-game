# EC2 Deployment Guide - Docker Compose

## Prerequisites
- AWS Account
- Key pair for SSH access
- Security group configured

## Step 1: Launch EC2 Instance

### AWS Console:
1. Go to **EC2** → **Instances** → **Launch Instance**
2. **Name**: `webcode-server`
3. **AMI**: Amazon Linux 2023 (or Ubuntu 22.04)
4. **Instance type**: t2.medium (minimum for 3 containers)
5. **Key pair**: Select or create new
6. **Network settings**:
   - Auto-assign public IP: **Enable**
   - Security group: Create new
     - SSH (22): Your IP
     - HTTP (80): 0.0.0.0/0
     - Custom TCP (5001): 0.0.0.0/0
7. **Storage**: 20 GB gp3
8. Click **Launch Instance**

## Step 2: Connect to EC2

```bash
chmod 400 your-key.pem
ssh -i your-key.pem ec2-user@<public-ip>
```

## Step 3: Install Docker

### For Amazon Linux 2023:
```bash
sudo yum update -y
sudo yum install -y docker
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -a -G docker ec2-user
```

### For Ubuntu:
```bash
sudo apt update
sudo apt install -y docker.io docker-compose
sudo systemctl start docker
sudo systemctl enable docker
sudo usermod -a -G docker ubuntu
```

**Logout and login again** for group changes to take effect:
```bash
exit
ssh -i your-key.pem ec2-user@<public-ip>
```

## Step 4: Install Docker Compose

```bash
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
docker-compose --version
```

## Step 5: Transfer Project Files

### Option A: From Local Machine
```bash
# On your local machine
cd /Users/priyanka/Desktop/Projects/AWS-3-Tier-Arch
scp -i your-key.pem -r WebCode ec2-user@<public-ip>:~/
```

### Option B: From GitHub
```bash
# On EC2 instance
git clone https://github.com/your-username/your-repo.git
cd your-repo/WebCode
```

### Option C: Manual Upload
1. Zip the WebCode folder
2. Use FileZilla or WinSCP to upload
3. Unzip on EC2

## Step 6: Pull Images from ECR (Optional)

If using ECR images:

```bash
# Install AWS CLI
sudo yum install -y aws-cli

# Configure AWS credentials
aws configure

# Login to ECR
aws ecr get-login-password --region ap-southeast-1 | docker login --username AWS --password-stdin 758374974726.dkr.ecr.ap-southeast-1.amazonaws.com

# Pull images
docker pull 758374974726.dkr.ecr.ap-southeast-1.amazonaws.com/webcode-frontend:latest
docker pull 758374974726.dkr.ecr.ap-southeast-1.amazonaws.com/webcode-backend:latest
docker pull 758374974726.dkr.ecr.ap-southeast-1.amazonaws.com/webcode-database:latest

# Tag for local use
docker tag 758374974726.dkr.ecr.ap-southeast-1.amazonaws.com/webcode-frontend:latest webcode-frontend:latest
docker tag 758374974726.dkr.ecr.ap-southeast-1.amazonaws.com/webcode-backend:latest webcode-backend:latest
docker tag 758374974726.dkr.ecr.ap-southeast-1.amazonaws.com/webcode-database:latest webcode-database:latest
```

## Step 7: Update docker-compose.yml

```bash
cd ~/WebCode
nano docker-compose.yml
```

Change image names if using ECR:
```yaml
services:
  database:
    image: webcode-database:latest  # or build: ./database
    
  backend:
    image: webcode-backend:latest   # or build: ./backend
    
  frontend:
    image: webcode-frontend:latest  # or build: ./frontend
```

## Step 8: Start Application

```bash
cd ~/WebCode
docker-compose up -d
```

## Step 9: Verify Deployment

```bash
# Check containers
docker-compose ps

# Check logs
docker-compose logs -f

# Test backend
curl http://localhost:5001/api/admin/students
```

## Step 10: Access Application

Open browser:
```
http://<ec2-public-ip>
```

## Useful Commands

### View Logs
```bash
docker-compose logs -f
docker-compose logs backend
docker-compose logs database
docker-compose logs frontend
```

### Restart Services
```bash
docker-compose restart
docker-compose restart backend
```

### Stop Services
```bash
docker-compose down
```

### Rebuild and Restart
```bash
docker-compose down
docker-compose up -d --build
```

### Update Application
```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose down
docker-compose up -d --build
```

## Troubleshooting

### Issue: Port 80 already in use
```bash
sudo netstat -tulpn | grep :80
sudo systemctl stop httpd  # If Apache is running
```

### Issue: Permission denied
```bash
sudo chmod 666 /var/run/docker.sock
```

### Issue: Out of disk space
```bash
docker system prune -a
```

### Issue: Container keeps restarting
```bash
docker-compose logs <container-name>
```

## Security Hardening

### 1. Update Security Group
- Remove port 5001 access (only needed for testing)
- Restrict SSH to your IP only

### 2. Enable HTTPS
```bash
sudo yum install -y certbot
sudo certbot certonly --standalone -d yourdomain.com
```

### 3. Set Strong Passwords
Update in docker-compose.yml:
```yaml
environment:
  POSTGRES_PASSWORD: <strong-password>
  SECRET_KEY: <random-secret-key>
```

### 4. Enable Firewall
```bash
sudo yum install -y firewalld
sudo systemctl start firewalld
sudo firewall-cmd --permanent --add-service=http
sudo firewall-cmd --permanent --add-service=https
sudo firewall-cmd --reload
```

## Auto-start on Reboot

```bash
# Create systemd service
sudo nano /etc/systemd/system/webcode.service
```

Add:
```ini
[Unit]
Description=WebCode Docker Compose
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/ec2-user/WebCode
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
User=ec2-user

[Install]
WantedBy=multi-user.target
```

Enable:
```bash
sudo systemctl enable webcode
sudo systemctl start webcode
```

## Monitoring

### Check Resource Usage
```bash
docker stats
htop
df -h
```

### Set up CloudWatch
```bash
sudo yum install -y amazon-cloudwatch-agent
```

## Backup Database

```bash
# Backup
docker exec webcode-database pg_dump -U postgres abacus_game > backup.sql

# Restore
docker exec -i webcode-database psql -U postgres abacus_game < backup.sql
```

## Cost Optimization

- Use t2.micro for testing (free tier)
- Use t2.medium for production
- Stop instance when not in use
- Use Reserved Instances for long-term
