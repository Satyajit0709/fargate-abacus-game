# Abacus Training System — ECS Fargate Deployment Guide

## Project Overview

This is a 3-tier web application consisting of:
- **Frontend** — Apache HTTP server serving static HTML + proxying API calls
- **Backend** — Python Flask REST API handling game logic and authentication
- **Database** — PostgreSQL storing students, progress, game results and sessions

---

## Architecture Diagram

```
                        INTERNET
                           │
                           │ HTTP :80
                           ▼
                  ┌─────────────────┐
                  │    FRONTEND      │  ECS Fargate Service
                  │  Apache httpd    │  frontend.fargate.local
                  │   Port 80        │
                  └────────┬────────┘
                           │
                           │ HTTP :5000  (Cloud Map DNS)
                           │ backend.fargate.local:5000
                           ▼
                  ┌─────────────────┐
                  │    BACKEND       │  ECS Fargate Service
                  │  Python Flask    │  backend.fargate.local
                  │   Port 5000      │
                  └────────┬────────┘
                           │
                           │ TCP :5432  (Cloud Map DNS)
                           │ database.fargate.local:5432
                           ▼
                  ┌─────────────────┐
                  │    DATABASE      │  ECS Fargate Service
                  │   PostgreSQL     │  database.fargate.local
                  │   Port 5432      │
                  └─────────────────┘
```

---

## Internet Traffic Flow

### Step 1 — User hits the Frontend
- User opens browser and navigates to the frontend public IP/DNS on port 80
- Apache serves `index.html` or `admin.html` directly from the container
- No backend involvement at this stage

### Step 2 — Frontend proxies API calls to Backend
- All JavaScript API calls use the relative path `/api/` (e.g. `/api/login`, `/api/register`)
- Apache intercepts any request matching `/api/` via `ProxyPass`
- Apache forwards the request internally to `http://backend.fargate.local:5000/api/`
- This is a **private VPC-only** call — it never leaves AWS, never touches the internet
- The backend DNS `backend.fargate.local` is resolved by AWS Cloud Map (Service Discovery)
- Cloud Map resolves it to the private IP of the running backend Fargate task

### Step 3 — Backend queries the Database
- Flask receives the API request and opens a PostgreSQL connection
- It connects to `database.fargate.local:5432` using psycopg2
- Cloud Map resolves `database.fargate.local` to the private IP of the database Fargate task
- All DB queries (login, register, game results, progress) happen over this private connection
- Results are returned back up the chain to the user's browser

### Summary
```
Browser → Frontend:80 → (proxy) → Backend:5000 → Database:5432
                    ↑ public         ↑ private VPC only
```

---

## Cloud Map Service Discovery (Namespace: fargate.local)

All 3 services are registered under the private DNS namespace `fargate.local`.
ECS automatically registers each task's private IP when it starts.

| ECS Service Name | Cloud Map DNS              | Port |
|------------------|----------------------------|------|
| frontend         | frontend.fargate.local     | 80   |
| backend          | backend.fargate.local      | 5000 |
| database         | database.fargate.local     | 5432 |

> All services must be in the **same VPC** and the **same Cloud Map private namespace** for DNS resolution to work.

---

## Security Groups

Three separate security groups are required — one per service. Each follows the principle of least privilege: only the exact port and source needed is allowed.

### Frontend Security Group (`sg-frontend`)

| Direction | Protocol | Port | Source          | Purpose                        |
|-----------|----------|------|-----------------|--------------------------------|
| Inbound   | TCP      | 80   | 0.0.0.0/0       | Allow internet users to access the app |
| Outbound  | TCP      | 5000 | sg-backend      | Allow frontend to proxy to backend |
| Outbound  | TCP      | 443  | 0.0.0.0/0       | Allow outbound HTTPS if needed |

### Backend Security Group (`sg-backend`)

| Direction | Protocol | Port | Source          | Purpose                              |
|-----------|----------|------|-----------------|--------------------------------------|
| Inbound   | TCP      | 5000 | sg-frontend     | Only accept requests from frontend   |
| Outbound  | TCP      | 5432 | sg-database     | Allow backend to connect to database |

### Database Security Group (`sg-database`)

| Direction | Protocol | Port | Source          | Purpose                              |
|-----------|----------|------|-----------------|--------------------------------------|
| Inbound   | TCP      | 5432 | sg-backend      | Only accept connections from backend |

> Never open port 5432 to 0.0.0.0/0. Database must only be reachable from the backend security group.

---

## Environment Variables

### Frontend Task Definition

| Variable         | Value                          | Purpose                                              |
|------------------|--------------------------------|------------------------------------------------------|
| `BACKEND_URL`    | `http://backend.fargate.local:5000` | Full URL used by Apache ProxyPass to reach backend |

 `docker-entrypoint.sh` will take value of BACKEND_URL and then add into httpd.conf

so frontend will call backend container using this URL 
```
BACKEND_URL = http://backend.fargate.local:5000
```

### Backend Task Definition

| Variable       | Value                        | Purpose                                      |
|----------------|------------------------------|----------------------------------------------|
| `DB_HOST`      | `database.fargate.local`     | Cloud Map DNS of the database service        |
| `DB_NAME`      | `abacus_game`                | PostgreSQL database name                     |
| `DB_USER`      | `postgres`                   | PostgreSQL username                          |
| `DB_PASSWORD`  | `<your-password>`            | PostgreSQL password                          |
| `DB_PORT`      | `5432`                       | PostgreSQL port                              |

Database ENV variables are stored insider dockerfile 
---

## How the Frontend Proxy Works

The frontend uses a two-step mechanism to avoid hardcoding the backend URL in the Docker image:

**Step 1 — `docker-entrypoint.sh` runs at container startup:**
```sh
BACKEND_URL="${BACKEND_URL:-http://backend.fargate.local:5000}"

cat > /usr/local/apache2/conf/proxy.conf <<EOF
ProxyPreserveHost On
ProxyPass /api/ ${BACKEND_URL}/api/
ProxyPassReverse /api/ ${BACKEND_URL}/api/
EOF

exec httpd-foreground
```

**Step 2 — `httpd.conf` includes the generated file:**
```apache
Include /usr/local/apache2/conf/proxy.conf
```

This means the backend URL is injected at runtime from the ECS task definition environment variable — no image rebuild needed when the URL changes.

---

## Docker Images

| Service  | Base Image         | Exposed Port | Key Files                          |
|----------|--------------------|--------------|------------------------------------|
| Frontend | httpd:2.4-alpine   | 80           | index.html, admin.html, httpd.conf, docker-entrypoint.sh |
| Backend  | python:3.9-slim    | 5000         | backend_app.py, requirements.txt  |
| Database | postgres:15.4      | 5432         | database_schema.sql               |

---

## Database Schema

The PostgreSQL database `abacus_game` contains the following tables:

| Table               | Purpose                                          |
|---------------------|--------------------------------------------------|
| `students`          | Student accounts, credentials, login tracking    |
| `student_progress`  | Per-student level and coin progress              |
| `game_sessions`     | Login/logout session tracking                    |
| `game_results`      | Per-round results, coins earned, correct answers |
| `weekly_rankings`   | Weekly leaderboard data                          |
| `admins`            | Admin accounts for the admin panel               |

Schema is auto-applied on first container start via `/docker-entrypoint-initdb.d/database_schema.sql`.

---

## API Endpoints

All endpoints are prefixed with `/api/` and proxied by Apache from the frontend to the backend.

| Method | Endpoint                    | Auth Required | Purpose                        |
|--------|-----------------------------|---------------|--------------------------------|
| POST   | `/api/register`             | No            | Register new student           |
| POST   | `/api/login`                | No            | Student login                  |
| POST   | `/api/logout`               | Student       | Student logout                 |
| POST   | `/api/start_round`          | Student       | Generate numbers for a round   |
| POST   | `/api/submit_answer`        | Student       | Submit answer, earn coins      |
| POST   | `/api/admin/login`          | No            | Admin login                    |
| GET    | `/api/admin/students`       | Admin         | List all students              |
| POST   | `/api/admin/toggle_student` | Admin         | Lock/unlock a student account  |

---

## Local Development (docker-compose)

use below commands to create docker images and push to ECR 

1. Set environment variables. ( Replace your Account ID and Region Below)
export AWS_ACCOUNT_ID=<Account_ID>
export AWS_REGION=<AWS_REGION>

2. Login to ECR

aws ecr get-login-password --region $AWS_REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com

3. Build the frontend image

cd fargate/frontend
docker build -t fargate-frontend .

4. Tag and push frontend image
docker tag fargate-frontend:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/fargate-frontend:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/fargate-frontend:latest



5. Verify
aws ecr list-images --repository-name fargate-frontend --region $AWS_REGION


6. Build the backend image

cd fargate/backend
docker build -t fargate-backend .

7. Tag and push backend image
docker tag fargate-backend:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/fargate-backend:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/fargate-backend:latest

8. Build the Database image
cd fargate/database
docker build -t fargate-database .


9. Tag and push database images 
docker tag fargate-database:latest $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/fargate-database:latest
docker push $AWS_ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/fargate-database:latest

---

## ECS Exec — Debugging Running Containers

Since Fargate has no host to SSH into, use ECS Exec to debug running tasks.

**Prerequisite — Task IAM role must have:**
```json
{
    "Effect": "Allow",
    "Action": [
        "ssmmessages:CreateControlChannel",
        "ssmmessages:CreateDataChannel",
        "ssmmessages:OpenControlChannel",
        "ssmmessages:OpenDataChannel"
    ],
    "Resource": "*"
}
```

**Enable ECS Exec on a service:**
```bash
aws ecs update-service \
  --cluster <cluster-name> \
  --service <service-name> \
  --enable-execute-command
```

**Get running task ID:**
```bash
aws ecs list-tasks \
  --cluster <cluster-name> \
  --service-name <service-name>
```

**Open a shell:**
```bash
aws ecs execute-command \
  --cluster <cluster-name> \
  --task <task-id> \
  --container <container-name> \
  --interactive \
  --command "/bin/sh"
```

**Useful debug commands inside containers:**

```bash
# Frontend — verify proxy.conf was generated correctly
cat /usr/local/apache2/conf/proxy.conf

# Frontend — check Apache error logs
cat /usr/local/apache2/logs/error_log

# Backend — test database DNS resolution
nslookup database.fargate.local

# Backend — test database port reachability
nc -zv database.fargate.local 5432

# Backend — verify Flask is listening
netstat -tlnp | grep 5000
```

---

## Common Issues

| Symptom | Cause | Fix |
|---------|-------|-----|
| `Unexpected token '<'` in browser | Apache returned HTML instead of JSON — proxy not working | Check `proxy.conf` was generated, verify `BACKEND_URL` is correct |
| `AH00957: connect to backend failed` | Security group blocking port 5000 | Add inbound rule: port 5000 from frontend SG to backend SG |
| Backend crashes on startup | Cannot connect to database | Check `DB_HOST` env var, verify port 5432 open from backend SG to database SG |
| DNS not resolving | Services not in same namespace or Cloud Map not enabled | Ensure all ECS services have Service Discovery enabled under the same namespace `fargate.local` |
| ECS Exec fails | Missing SSM permissions on task role | Attach `ssmmessages:*` permissions to the task IAM role |
