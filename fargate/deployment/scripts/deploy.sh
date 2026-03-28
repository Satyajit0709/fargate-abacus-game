#!/bin/bash

# 3-Tier Deployment Script for Abacus Game

echo "Starting 3-Tier Deployment..."

# Variables (Update these with your actual values)
PUBLIC_EC2_IP="your-public-ec2-ip"
PRIVATE_EC2_IP="your-private-ec2-ip"
RDS_ENDPOINT="your-rds-endpoint.region.rds.amazonaws.com"
DB_PASSWORD="your-secure-password"
SECRET_KEY="your-secret-key-here"

# Tier 1: Deploy Frontend (Public EC2)
echo "Deploying Tier 1 - Frontend..."
ssh -i your-key.pem ec2-user@$PUBLIC_EC2_IP << 'EOF'
sudo yum update -y
sudo yum install nginx -y
sudo systemctl start nginx
sudo systemctl enable nginx
EOF

# Upload frontend files
scp -i your-key.pem frontend_index.html ec2-user@$PUBLIC_EC2_IP:/tmp/
scp -i your-key.pem admin_panel.html ec2-user@$PUBLIC_EC2_IP:/tmp/
scp -i your-key.pem nginx.conf ec2-user@$PUBLIC_EC2_IP:/tmp/

ssh -i your-key.pem ec2-user@$PUBLIC_EC2_IP << EOF
sudo cp /tmp/frontend_index.html /var/www/html/index.html
sudo cp /tmp/admin_panel.html /var/www/html/admin.html
sudo sed -i 's/BACKEND_SERVER_IP/$PRIVATE_EC2_IP/g' /var/www/html/index.html
sudo sed -i 's/BACKEND_SERVER_IP/$PRIVATE_EC2_IP/g' /var/www/html/admin.html
sudo sed -i 's/PRIVATE_EC2_IP/$PRIVATE_EC2_IP/g' /tmp/nginx.conf
sudo cp /tmp/nginx.conf /etc/nginx/conf.d/abacus.conf
sudo systemctl reload nginx
EOF

# Tier 2: Deploy Backend (Private EC2)
echo "Deploying Tier 2 - Backend..."
scp -i your-key.pem backend_app.py ec2-user@$PRIVATE_EC2_IP:/home/ec2-user/
scp -i your-key.pem requirements.txt ec2-user@$PRIVATE_EC2_IP:/home/ec2-user/
scp -i your-key.pem abacus-backend.service ec2-user@$PRIVATE_EC2_IP:/tmp/

ssh -i your-key.pem ec2-user@$PRIVATE_EC2_IP << EOF
sudo yum update -y
sudo yum install python3 python3-pip -y
pip3 install -r requirements.txt
mkdir -p /home/ec2-user/abacus-backend
mv backend_app.py /home/ec2-user/abacus-backend/
sudo sed -i 's/your-rds-endpoint.region.rds.amazonaws.com/$RDS_ENDPOINT/g' /tmp/abacus-backend.service
sudo sed -i 's/your-secure-password/$DB_PASSWORD/g' /tmp/abacus-backend.service
sudo sed -i 's/your-secret-key-here/$SECRET_KEY/g' /tmp/abacus-backend.service
sudo cp /tmp/abacus-backend.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable abacus-backend
sudo systemctl start abacus-backend
EOF

# Tier 3: Setup Database
echo "Setting up Tier 3 - Database..."
echo "Please manually execute database_schema.sql on your RDS instance:"
echo "psql -h $RDS_ENDPOINT -U postgres -d abacus_game -f database_schema.sql"

echo "Deployment completed!"
echo "Access your application at: http://$PUBLIC_EC2_IP"
echo "Access admin panel at: http://$PUBLIC_EC2_IP/admin"