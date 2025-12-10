# 🐳 Docker Deployment - Quick Start Guide

Get the Wistia Analytics Dashboard running with Docker in under 10 minutes!

---

## 🚀 Quick Start (Local Testing)

### Step 1: Prerequisites

- Docker Desktop installed
- Docker Compose installed
- Redshift database credentials

### Step 2: Setup Environment

```bash
cd streamlit_dashboard

# Copy environment files
cp .env.example .env
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
cp .streamlit/credentials.yaml.example .streamlit/credentials.yaml

# Edit with your values
nano .env
nano .streamlit/secrets.toml
```

### Step 3: Generate Self-Signed SSL (for local testing)

```bash
mkdir -p ssl/self-signed
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout ssl/self-signed/key.pem \
    -out ssl/self-signed/cert.pem \
    -subj "/C=US/ST=State/L=City/O=Org/CN=localhost"
```

### Step 4: Configure Authentication

```bash
# Generate password hashes
python3 << EOF
import streamlit_authenticator as stauth
passwords = ['admin123']  # Change to your password
hashed = stauth.Hasher(passwords).generate()
print(hashed[0])
EOF

# Copy the hash and update credentials.yaml
nano .streamlit/credentials.yaml
```

### Step 5: Start Services

```bash
# Build and start
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### Step 6: Access Dashboard

Open your browser:
- **HTTPS**: https://localhost (recommended)
- **HTTP**: http://localhost (will redirect to HTTPS)

Login with credentials from `.streamlit/credentials.yaml`

### Step 7: Stop Services

```bash
docker-compose down
```

---

## 🌐 Production Deployment (AWS EC2)

### Prerequisites

- AWS EC2 instance (t3.medium minimum)
- Domain name pointed to EC2
- SSH access to EC2

### Quick Deploy Script

```bash
# On EC2 instance
git clone https://github.com/your-username/your-repo.git
cd your-repo/streamlit_dashboard

# Configure
cp .env.example .env
nano .env  # Update with production values

# Setup SSL with Let's Encrypt
chmod +x setup_ssl.sh
SSL_DOMAIN=analytics.your-domain.com \
SSL_EMAIL=admin@your-domain.com \
./setup_ssl.sh

# Configure authentication
cp .streamlit/credentials.yaml.example .streamlit/credentials.yaml
# Generate secure password hashes and update credentials.yaml

# Deploy
docker-compose up -d

# Verify
docker-compose ps
curl -k https://localhost/health
```

Access at: **https://analytics.your-domain.com**

---

## 📋 Configuration Files

### Required Files

1. **`.env`** - Environment variables
   ```env
   REDSHIFT_HOST=your-cluster.us-east-1.redshift.amazonaws.com
   REDSHIFT_DATABASE=wistia_dw
   REDSHIFT_USER=admin
   REDSHIFT_PASSWORD=YourPassword
   SSL_DOMAIN=your-domain.com
   SSL_EMAIL=your-email@example.com
   ```

2. **`.streamlit/secrets.toml`** - Redshift credentials
   ```toml
   [redshift]
   host = "your-cluster.us-east-1.redshift.amazonaws.com"
   port = 5439
   database = "wistia_dw"
   user = "admin"
   password = "YourPassword"
   ```

3. **`.streamlit/credentials.yaml`** - User authentication
   ```yaml
   credentials:
     usernames:
       admin:
         name: Admin User
         password: $argon2id$v=19$m=65536,t=3,p=4$...  # Hashed
   cookie:
     name: wistia_auth
     key: random_32_char_key
     expiry_days: 30
   ```

---

## 🔒 SSL Certificate Setup

### Option 1: Let's Encrypt (Production)

```bash
chmod +x setup_ssl.sh
SSL_DOMAIN=analytics.your-domain.com \
SSL_EMAIL=admin@your-domain.com \
./setup_ssl.sh
```

### Option 2: Self-Signed (Testing)

```bash
mkdir -p ssl/self-signed
openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout ssl/self-signed/key.pem \
    -out ssl/self-signed/cert.pem \
    -subj "/CN=localhost"
```

### Option 3: Existing Certificate

```bash
mkdir -p ssl/certbot/conf/live/wistia-analytics
cp fullchain.pem ssl/certbot/conf/live/wistia-analytics/
cp privkey.pem ssl/certbot/conf/live/wistia-analytics/
```

---

## 👥 User Management

### Add New User

1. Generate password hash:
```bash
python3 << EOF
import streamlit_authenticator as stauth
print(stauth.Hasher(['new_user_password']).generate()[0])
EOF
```

2. Edit `.streamlit/credentials.yaml`:
```yaml
credentials:
  usernames:
    newuser:
      email: newuser@example.com
      name: New User
      password: $argon2id$v=19$m=65536,t=3,p=4$PASTE_HASH_HERE
```

3. Restart Streamlit:
```bash
docker-compose restart streamlit
```

### Remove User

Remove the user entry from `.streamlit/credentials.yaml` and restart.

---

## 📊 Monitoring

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f streamlit
docker-compose logs -f nginx

# Last 100 lines
docker-compose logs --tail=100
```

### Check Health

```bash
# Container health
docker-compose ps

# Application health
curl http://localhost:8501/_stcore/health

# Nginx health
curl http://localhost/nginx-health

# Full health check
docker-compose exec streamlit python health_check.py
```

### Resource Usage

```bash
# All containers
docker stats

# Specific container
docker stats wistia-streamlit
```

---

## 🔧 Common Commands

### Start/Stop

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# Restart specific service
docker-compose restart streamlit

# Rebuild and restart
docker-compose up -d --build --force-recreate
```

### Update Deployment

```bash
# Pull latest code
git pull origin main

# Rebuild images
docker-compose build --no-cache

# Deploy updates
docker-compose up -d --force-recreate

# Clean up old images
docker image prune -a
```

### Backup

```bash
# Backup configuration
tar -czf backup-$(date +%Y%m%d).tar.gz \
    .env \
    .streamlit/credentials.yaml \
    .streamlit/secrets.toml \
    ssl/

# Restore
tar -xzf backup-YYYYMMDD.tar.gz
```

---

## 🐛 Troubleshooting

### Cannot Connect to Redshift

**Check credentials:**
```bash
docker-compose exec streamlit env | grep REDSHIFT
```

**Test connection:**
```bash
docker-compose exec streamlit python -c "
import psycopg2, os
conn = psycopg2.connect(
    host=os.getenv('REDSHIFT_HOST'),
    port=5439,
    database=os.getenv('REDSHIFT_DATABASE'),
    user=os.getenv('REDSHIFT_USER'),
    password=os.getenv('REDSHIFT_PASSWORD')
)
print('✅ Connection successful!')
"
```

### SSL Certificate Issues

**Check certificate:**
```bash
ls -la ssl/certbot/conf/live/wistia-analytics/
```

**Renew certificate:**
```bash
docker-compose run --rm certbot renew
docker-compose exec nginx nginx -s reload
```

### Authentication Not Working

**Verify credentials file:**
```bash
docker-compose exec streamlit cat .streamlit/credentials.yaml
```

**Check logs:**
```bash
docker-compose logs streamlit | grep -i auth
```

### Container Won't Start

**Check logs:**
```bash
docker-compose logs streamlit
```

**Common fixes:**
```bash
# Remove and recreate
docker-compose down -v
docker-compose up -d

# Check for port conflicts
sudo lsof -i :80
sudo lsof -i :443
sudo lsof -i :8501
```

---

## 📚 Architecture

### Services

1. **streamlit** - Main application (port 8501)
   - Runs Streamlit dashboard
   - Connects to Redshift
   - Handles authentication

2. **nginx** - Reverse proxy (ports 80, 443)
   - SSL/TLS termination
   - HTTP → HTTPS redirect
   - Proxy to Streamlit

3. **certbot** - SSL certificate management
   - Auto-renews Let's Encrypt certificates
   - Runs every 12 hours

### Network Flow

```
Internet → nginx:443 (HTTPS) → streamlit:8501 → Redshift:5439
                ↓
         SSL Termination
                ↓
         Authentication
                ↓
            Dashboard
```

---

## 🔐 Security Checklist

- [ ] Changed default passwords
- [ ] Using strong passwords (16+ characters)
- [ ] SSL/HTTPS enabled
- [ ] Firewall configured (ports 22, 80, 443 only)
- [ ] Redshift security group allows EC2 only
- [ ] Regular security updates
- [ ] Monitoring enabled
- [ ] Backups configured

---

## 📞 Need Help?

- **Full Documentation**: See [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md)
- **General Dashboard Docs**: See [README_STREAMLIT.md](README_STREAMLIT.md)
- **Deployment Guide**: See [STREAMLIT_DEPLOYMENT.md](STREAMLIT_DEPLOYMENT.md)

---

## 🎯 Quick Reference

| Command | Description |
|---------|-------------|
| `docker-compose up -d` | Start services |
| `docker-compose down` | Stop services |
| `docker-compose logs -f` | View logs |
| `docker-compose ps` | Check status |
| `docker-compose restart streamlit` | Restart app |
| `docker stats` | Resource usage |
| `./setup_ssl.sh` | Setup SSL |

---

**Version:** 1.0.0
**Last Updated:** December 2024
**Docker Compose Version:** 3.8
**Tested On:** Ubuntu 22.04, macOS, Windows 11
