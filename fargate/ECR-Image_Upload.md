# ECR Image Upload Guide

## Prerequisites

1. **AWS CLI installed and configured**
   ```bash
   aws --version
   aws configure list
   ```

2. **Docker Desktop running**
   ```bash
   docker --version
   docker ps
   ```

3. **AWS credentials configured**
   ```bash
   aws configure
   # Enter: Access Key ID, Secret Access Key, Region (us-east-1), Output format (json)
   ```

## Step 1: Configure AWS Region

```bash
# Set correct region
aws configure set region us-east-1

# Verify configuration
aws configure get region
cat ~/.aws/config
```

## Step 2: Set Environment Variables

```bash
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export AWS_REGION=us-east-1

# Verify
echo "AWS Account ID: $AWS_ACCOUNT_ID"
echo "AWS Region: $AWS_REGION"
```

## Step 3: Create ECR Repositories

```bash
aws ecr create-repository --repository-name webcode-frontend --region $AWS_REGION
aws ecr create-repository --repository-name webcode-backend --region $AWS_REGION
aws ecr create-repository --repository-name webcode-database --region $AWS_REGION
```

## Step 4: Login to ECR

```bash
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com
```

**Expected output**: `Login Succeeded`

## Step 5: Build Docker Images

```bash
cd /Users/priyanka/Desktop/Projects/AWS-3-Tier-Arch/WebCode

docker build -t webcode-frontend ./frontend
docker build -t webcode-backend ./backend
docker build -t webcode-database ./database
```

## Step 6: Tag Images for ECR

```bash
docker tag webcode-frontend:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-frontend:latest
docker tag webcode-backend:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-backend:latest
docker tag webcode-database:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-database:latest
```

## Step 7: Push Images to ECR

```bash
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-frontend:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-backend:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-database:latest
```

## Step 8: Verify Images in ECR

```bash
aws ecr list-images --repository-name webcode-frontend --region $AWS_REGION
aws ecr list-images --repository-name webcode-backend --region $AWS_REGION
aws ecr list-images --repository-name webcode-database --region $AWS_REGION
```

## Step 9: Get Image URIs (for deployment)

```bash
echo "Frontend: $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-frontend:latest"
echo "Backend: $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-backend:latest"
echo "Database: $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-database:latest"
```

## Troubleshooting

### Issue: "Could not connect to the endpoint URL"
**Solution**: Check AWS region configuration
```bash
aws configure get region
aws configure set region us-east-1
```

### Issue: "Cannot perform an interactive login from a non TTY device"
**Solution**: AWS credentials not configured properly
```bash
aws configure
# Re-enter your credentials
```

### Issue: "RepositoryAlreadyExistsException"
**Solution**: Repository already exists, skip Step 3 and continue

### Issue: "denied: Your authorization token has expired"
**Solution**: Re-login to ECR (repeat Step 4)

## Clean Up (Optional)

### Delete ECR Repositories
```bash
aws ecr delete-repository --repository-name webcode-frontend --region $AWS_REGION --force
aws ecr delete-repository --repository-name webcode-backend --region $AWS_REGION --force
aws ecr delete-repository --repository-name webcode-database --region $AWS_REGION --force
```

### Remove Local Images
```bash
docker rmi webcode-frontend:latest
docker rmi webcode-backend:latest
docker rmi webcode-database:latest
docker rmi $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-frontend:latest
docker rmi $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-backend:latest
docker rmi $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-database:latest
```

## Automated Script

Create `push-to-ecr.sh`:
```bash
#!/bin/bash
set -e

export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
export AWS_REGION=us-east-1

echo "Creating ECR repositories..."
aws ecr create-repository --repository-name webcode-frontend --region $AWS_REGION 2>/dev/null || true
aws ecr create-repository --repository-name webcode-backend --region $AWS_REGION 2>/dev/null || true
aws ecr create-repository --repository-name webcode-database --region $AWS_REGION 2>/dev/null || true

echo "Logging into ECR..."
aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

echo "Building images..."
docker build -t webcode-frontend ./frontend
docker build -t webcode-backend ./backend
docker build -t webcode-database ./database

echo "Tagging images..."
docker tag webcode-frontend:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-frontend:latest
docker tag webcode-backend:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-backend:latest
docker tag webcode-database:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-database:latest

echo "Pushing images..."
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-frontend:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-backend:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/webcode-database:latest

echo "Done! Images pushed successfully."
```

Make executable and run:
```bash
chmod +x push-to-ecr.sh
./push-to-ecr.sh
```
