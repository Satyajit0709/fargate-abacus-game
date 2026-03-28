# Docker Deployment Guide

## Local Testing

### Prerequisites
- Docker Desktop installed and **RUNNING**
- Docker Compose installed

### Step 0: Start Docker Desktop
**IMPORTANT**: Docker Desktop is NOT running on your Mac.

**Fix Steps**:

1. **Install Docker Desktop** (if not installed):
   - Download from: https://www.docker.com/products/docker-desktop
   - Install the .dmg file

2. **Start Docker Desktop**:
   - Open **Finder** → **Applications** → **Docker**
   - Double-click **Docker.app**
   - Accept any permissions if prompted
   - Wait 1-2 minutes for Docker to start
   - Look for the whale icon (🐳) in your Mac menu bar (top right)
   - Click the whale icon - it should say "Docker Desktop is running"

3. **Verify Docker is running**:
```bash
docker ps
```

You should see an empty table (not an error). If you still see "Cannot connect to Docker daemon", restart Docker Desktop.

**Alternative**: Start Docker from terminal:
```bash
open -a Docker
```

Wait until Docker Desktop shows "running" status before proceeding.

### Step 1: Navigate to WebCode Directory
```bash
cd /Users/priyanka/Desktop/Projects/AWS-3-Tier-Arch/WebCode
```

### Step 2: Build and Run All Services
```bash
docker-compose up --build
```

Or run in detached mode:
```bash
docker-compose up -d --build
```

### Step 3: Verify Containers are Running
```bash
docker-compose ps
```

You should see 3 containers:
- abacus-frontend (port 80)
- abacus-backend (port 5000)
- abacus-database (port 5432)

### Step 4: Access Application
- **Frontend**: http://localhost
- **Admin Panel**: http://localhost/admin.html
- **Backend API**: http://localhost:5001/api (Note: Port 5001, not 5000 due to macOS AirPlay conflict)
- **Default Admin**: username: `admin`, password: `password`

**Note**: Port 5000 is used by macOS Control Center (AirPlay), so backend runs on port 5001.

### Step 5: View Logs (Real-time)
```bash
docker-compose logs -f
```

View specific service logs:
```bash
docker-compose logs -f backend
docker-compose logs -f database
docker-compose logs -f frontend
```

### Step 6: Stop Services
```bash
docker-compose down
```

### Step 7: Clean Up (Remove Volumes)
```bash
docker-compose down -v
```

## Testing Individual Services

### Test Database Connection
```bash
docker exec -it abacus-database psql -U postgres -d abacus_game -c "\dt"
```

### Test Backend API
```bash
curl http://localhost:5000/api/admin/students
```

### Check Frontend Files
```bash
docker exec -it abacus-frontend ls -la /usr/local/apache2/htdocs/
```

## Build Individual Images (Optional)

### Frontend Only
```bash
cd frontend
docker build -t abacus-frontend .
```

### Backend Only
```bash
cd backend
docker build -t abacus-backend .
```

### Database Only
```bash
cd database
docker build -t abacus-database .
```

## Environment Variables

### Backend
- `DB_HOST`: Database hostname (default: database)
- `DB_NAME`: Database name (default: abacus_game)
- `DB_USER`: Database user (default: postgres)
- `DB_PASSWORD`: Database password (default: password123)
- `DB_PORT`: Database port (default: 5432)
- `SECRET_KEY`: Flask secret key

## Production Deployment

### Push to Docker Hub
```bash
docker tag abacus-frontend:latest yourusername/abacus-frontend:latest
docker tag abacus-backend:latest yourusername/abacus-backend:latest
docker tag abacus-database:latest yourusername/abacus-database:latest

docker push yourusername/abacus-frontend:latest
docker push yourusername/abacus-backend:latest
docker push yourusername/abacus-database:latest
```

### Deploy to AWS ECS/EKS
Use the docker-compose.yml as reference for container orchestration.

## Troubleshooting

### Common Issues and Resolutions

#### Issue 1: Docker Daemon Not Running
**Error**: `Cannot connect to the Docker daemon at unix:///Users/priyanka/.docker/run/docker.sock`

**Reason**: Docker Desktop application is not running on your system.

**Resolution**:
```bash
open -a Docker
```
Wait for Docker Desktop to fully start (whale icon in menu bar shows "running").

---

#### Issue 2: Database Container Permission Denied
**Error**: `psql: error: /docker-entrypoint-initdb.d/database_schema.sql: Permission denied`

**Reason**: SQL schema file copied into container had incorrect ownership/permissions, preventing PostgreSQL from reading it.

**Resolution**: Updated `database/Dockerfile` to set proper ownership:
```dockerfile
COPY --chown=postgres:postgres schema/database_schema.sql /docker-entrypoint-initdb.d/
```

---

#### Issue 3: Port 5000 Already in Use
**Error**: `bind: address already in use` on port 5000

**Reason**: macOS uses port 5000 for AirPlay Receiver (Control Center service).

**Resolution**: Changed backend external port mapping in `docker-compose.yml`:
```yaml
ports:
  - "5001:5000"  # External:Internal
```
Backend now accessible at `http://localhost:5001/api`

---

#### Issue 4: Frontend Shows "Forbidden" Error
**Error**: `403 Forbidden - You don't have permission to access this resource`

**Reason**: HTML files copied into Apache container had restrictive permissions (700), making them unreadable by Apache web server.

**Resolution**: Updated `frontend/Dockerfile` to set proper file permissions:
```dockerfile
COPY --chmod=644 index.html /usr/local/apache2/htdocs/
COPY --chmod=644 admin.html /usr/local/apache2/htdocs/
```

---

#### Issue 5: API Calls Fail with "Failed to Fetch"
**Error**: `Registration failed: Failed to fetch`

**Reason**: Frontend HTML files had hardcoded backend URL (`http://BACKEND_SERVER_IP:5000/api`) instead of using Apache proxy.

**Resolution**: Updated API endpoint in both `index.html` and `admin.html`:
```javascript
const API_BASE = '/api'; // Proxied through Apache
```
Apache now proxies `/api/` requests to backend container.

---

#### Issue 6: Changes Not Reflecting in Browser
**Error**: Old API endpoint still being used after updates

**Reason**: Browser cached the old HTML files with incorrect API configuration.

**Resolution**: 
- **Hard Refresh**: `Cmd + Shift + R` (Mac) or `Ctrl + Shift + R` (Windows)
- **Incognito Window**: Open http://localhost in private/incognito mode
- **Clear Cache**: Browser Settings → Clear browsing data

---

### Verification Commands

#### Check Container Status
```bash
docker-compose ps
```

#### Test Backend API Directly
```bash
curl http://localhost:5001/api/admin/students
```

#### Test API Through Frontend Proxy
```bash
curl http://localhost/api/admin/students
```

#### Check File Permissions in Frontend
```bash
docker exec abacus-frontend ls -la /usr/local/apache2/htdocs/
```
Should show: `-rw-r--r--` (644 permissions)

#### Verify API Endpoint in HTML
```bash
docker exec abacus-frontend grep "API_BASE" /usr/local/apache2/htdocs/index.html
```
Should show: `const API_BASE = '/api';`

---

### View Logs
```bash
docker-compose logs -f
docker-compose logs backend
docker-compose logs database
docker-compose logs frontend
```

### Restart Services
```bash
docker-compose restart backend
```

### Access Database
```bash
docker exec abacus-database psql -U postgres -d abacus_game
```
