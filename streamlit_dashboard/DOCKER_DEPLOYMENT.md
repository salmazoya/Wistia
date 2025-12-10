# Docker Deployment Guide - Wistia Analytics Dashboard

Complete guide for deploying the Streamlit dashboard with Docker, HTTPS, and authentication.

---

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Local Testing](#local-testing)
3. [Production Deployment on AWS EC2](#production-deployment-on-aws-ec2)
4. [SSL Certificate Setup](#ssl-certificate-setup)
5. [Authentication Configuration](#authentication-configuration)
6. [Health Checks & Monitoring](#health-checks--monitoring)
7. [Troubleshooting](#troubleshooting)
8. [Security Best Practices](#security-best-practices)
9. [Maintenance](#maintenance)

---

## 📋 Prerequisites

### Required Software

- Docker Engine 20.10+ ([Install Docker](https://docs.docker.com/get-docker/))
- Docker Compose 2.0+ ([Install Compose](https://docs.docker.com/compose/install/))
- Git

### Required Services

- AWS Redshift cluster with Wistia analytics data
- Domain name (for HTTPS/SSL)
- AWS EC2 instance (t3.medium minimum for production)

### Required Access

- SSH access to EC2 instance
- Redshift database credentials
- DNS management access (Route 53 or similar)

---

## 🧪 Local Testing

### Step 1: Clone and Setup

```bash
# Navigate to dashboard directory
cd streamlit_dashboard

# Copy environment template
cp .env.example .env

# Edit with your values
nano .env
```

Update these critical values in `.env`:
```env
REDSHIFT_HOST=your-redshift-cluster.us-east-1.redshift.amazonaws.com
REDSHIFT_DATABASE=wistia_dw
REDSHIFT_USER=your_user
REDSHIFT_PASSWORD=your_password
```

### Step 2: Configure Authentication

```bash
# Copy credentials template
cp .streamlit/credentials.yaml.example .streamlit/credentials.yaml

# Generate password hashes
python3 << EOF
import streamlit_authenticator as stauth
passwords = ['admin123', 'analyst456', 'viewer789']
hashed = stauth.Hasher(passwords).generate()
for i, h in enumerate(hashed):
    print(f"Password {i+1}: {h}")
EOF
```

Update `.streamlit/credentials.yaml` with the generated hashes.

### Step 3: Configure Secrets

```bash
# Copy secrets template
cp .streamlit/secrets.toml.example .streamlit/secrets.toml

# Edit with Redshift credentials
nano .streamlit/secrets.toml
```

Add:
```toml
[redshift]
host = "your-redshift.us-east-1.redshift.amazonaws.com"
port = 5439
database = "wistia_dw"
user = "your_user"
password = "your_password"
```

### Step 4: Create Self-Signed SSL (for local testing)

```bash
mkdir -p ssl/self-signed

openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
    -keyout ssl/self-signed/key.pem \
    -out ssl/self-signed/cert.pem \
    -subj "/C=US/ST=State/L=City/O=Organization/CN=localhost"
```

### Step 5: Build and Run

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# Check logs
docker-compose logs -f
```

### Step 6: Access Dashboard

Open: **https://localhost** (or **http://localhost**)

- Expect SSL warning (self-signed cert)
- Login with credentials from `credentials.yaml`
- Verify all dashboard sections load correctly

### Step 7: Stop Services

```bash
docker-compose down
```

---

## 🚀 Production Deployment on AWS EC2

### Step 1: Launch EC2 Instance

#### Instance Specifications

- **AMI**: Ubuntu Server 22.04 LTS
- **Instance Type**: t3.medium (minimum) or t3.large (recommended)
- **Storage**: 30 GB gp3
- **Security Group**:
  - Port 22 (SSH) - Your IP only
  - Port 80 (HTTP) - 0.0.0.0/0
  - Port 443 (HTTPS) - 0.0.0.0/0

#### Launch via AWS CLI

```bash
aws ec2 run-instances \
    --image-id ami-0c7217cdde317cfec \
    --instance-type t3.medium \
    --key-name your-key-pair \
    --security-group-ids sg-xxxxxxxxx \
    --subnet-id subnet-xxxxxxxxx \
    --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=Wistia-Analytics-Dashboard}]'
```

### Step 2: Configure Domain Name

#### Using Route 53

```bash
# Create A record pointing to EC2 public IP
aws route53 change-resource-record-sets \
    --hosted-zone-id Z1234567890ABC \
    --change-batch '{
        "Changes": [{
            "Action": "CREATE",
            "ResourceRecordSet": {
                "Name": "analytics.your-domain.com",
                "Type": "A",
                "TTL": 300,
                "ResourceRecords": [{"Value": "YOUR_EC2_IP"}]
            }
        }]
    }'
```

Wait for DNS propagation (5-30 minutes):
```bash
nslookup analytics.your-domain.com
```

### Step 3: SSH into EC2 and Setup

```bash
# SSH into instance
ssh -i your-key.pem ubuntu@your-ec2-ip

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker ubuntu

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" \
    -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Verify installation
docker --version
docker-compose --version

# Logout and login again for group changes
exit
ssh -i your-key.pem ubuntu@your-ec2-ip
```

### Step 4: Clone Repository

```bash
# Install git
sudo apt install -y git

# Clone your repository
git clone https://github.com/your-username/your-repo.git
cd your-repo/streamlit_dashboard
```

### Step 5: Configure Environment

```bash
# Create .env file
cp .env.example .env
nano .env
```

Update production values:
```env
REDSHIFT_HOST=prod-redshift.abc123.us-east-1.redshift.amazonaws.com
REDSHIFT_DATABASE=wistia_dw
REDSHIFT_USER=streamlit_readonly
REDSHIFT_PASSWORD=ProductionP@ssw0rd!
SSL_DOMAIN=analytics.your-domain.com
SSL_EMAIL=admin@your-domain.com
```

### Step 6: Configure Authentication

```bash
# Setup credentials
cp .streamlit/credentials.yaml.example .streamlit/credentials.yaml

# Generate secure password hashes on local machine, then copy to EC2
# Local machine:
python3 -c "import streamlit_authenticator as stauth; print(stauth.Hasher(['your_secure_password']).generate())"

# Copy output to credentials.yaml on EC2
nano .streamlit/credentials.yaml
```

### Step 7: Configure Secrets

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
nano .streamlit/secrets.toml
```

---

## 🔒 SSL Certificate Setup

### Option 1: Let's Encrypt (Recommended for Production)

```bash
# Make script executable
chmod +x setup_ssl.sh

# Run SSL setup script
SSL_DOMAIN=analytics.your-domain.com \
SSL_EMAIL=admin@your-domain.com \
./setup_ssl.sh
```

The script will:
1. Request certificate from Let's Encrypt
2. Configure auto-renewal
3. Create fallback self-signed cert if needed

### Option 2: Manual Let's Encrypt Setup

```bash
# Create directories
mkdir -p ssl/certbot/conf ssl/certbot/www

# Request certificate
docker run --rm \
    -v "${PWD}/ssl/certbot/conf:/etc/letsencrypt" \
    -v "${PWD}/ssl/certbot/www:/var/www/certbot" \
    -p 80:80 \
    certbot/certbot certonly \
    --standalone \
    --email admin@your-domain.com \
    --agree-tos \
    -d analytics.your-domain.com

# Create symlink for nginx
mkdir -p ssl/certbot/conf/live/wistia-analytics
ln -s ../analytics.your-domain.com/fullchain.pem \
      ssl/certbot/conf/live/wistia-analytics/fullchain.pem
ln -s ../analytics.your-domain.com/privkey.pem \
      ssl/certbot/conf/live/wistia-analytics/privkey.pem
```

### Option 3: Existing Certificates

```bash
# Copy your certificates
mkdir -p ssl/certbot/conf/live/wistia-analytics
cp /path/to/fullchain.pem ssl/certbot/conf/live/wistia-analytics/
cp /path/to/privkey.pem ssl/certbot/conf/live/wistia-analytics/
```

---

## 🔐 Authentication Configuration

### Create User Accounts

Edit `.streamlit/credentials.yaml`:

```yaml
credentials:
  usernames:
    admin:
      email: admin@company.com
      name: Administrator
      password: $argon2id$v=19$m=65536,t=3,p=4$...  # Generated hash
    analyst:
      email: analyst@company.com
      name: Data Analyst
      password: $argon2id$v=19$m=65536,t=3,p=4$...
    viewer:
      email: viewer@company.com
      name: Read Only User
      password: $argon2id$v=19$m=65536,t=3,p=4$...

cookie:
  name: wistia_analytics_auth
  key: YOUR_RANDOM_32_CHAR_KEY_GENERATED_WITH_OPENSSL
  expiry_days: 30
```

### Generate Secure Cookie Key

```bash
openssl rand -base64 32
```

Copy output to `cookie.key` in `credentials.yaml`.

---

## 🚦 Start Production Deployment

### Step 1: Build Images

```bash
docker-compose build --no-cache
```

### Step 2: Start Services

```bash
# Start in detached mode
docker-compose up -d

# Check status
docker-compose ps
```

Expected output:
```
NAME                 STATUS              PORTS
wistia-streamlit     Up (healthy)
wistia-nginx         Up (healthy)        0.0.0.0:80->80/tcp, 0.0.0.0:443->443/tcp
wistia-certbot       Up
```

### Step 3: Verify Deployment

```bash
# Check logs
docker-compose logs -f streamlit
docker-compose logs -f nginx

# Test health endpoint
curl -k https://localhost/health

# Check SSL
curl -I https://analytics.your-domain.com
```

### Step 4: Access Dashboard

Open: **https://analytics.your-domain.com**

- Should redirect HTTP → HTTPS automatically
- No SSL warnings (if using Let's Encrypt)
- Login with credentials
- Verify all features work

---

## 📊 Health Checks & Monitoring

### Built-in Health Checks

Docker Compose includes automatic health checks:

```bash
# Check container health
docker-compose ps

# Manual health check
docker-compose exec streamlit python health_check.py

# Nginx health
curl http://localhost/nginx-health

# Application health
curl http://localhost:8501/_stcore/health
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f streamlit
docker-compose logs -f nginx

# Last 100 lines
docker-compose logs --tail=100 streamlit

# Follow errors only
docker-compose logs -f | grep ERROR
```

### Resource Monitoring

```bash
# Container stats
docker stats

# Disk usage
docker system df

# Specific container
docker stats wistia-streamlit
```

---

## 🔧 Troubleshooting

### Issue 1: Cannot Connect to Redshift

**Symptoms:**
- "Unable to connect to database" error
- Connection timeout

**Solutions:**

1. **Check Redshift security group**:
```bash
aws redshift describe-clusters \
    --cluster-identifier your-cluster \
    --query 'Clusters[0].VpcSecurityGroups'
```

Add EC2 security group to Redshift:
```bash
aws redshift modify-cluster \
    --cluster-identifier your-cluster \
    --vpc-security-group-ids sg-xxxxxxxxx
```

2. **Verify credentials**:
```bash
# Test connection from EC2
docker-compose exec streamlit python -c "
import psycopg2
import os
conn = psycopg2.connect(
    host=os.getenv('REDSHIFT_HOST'),
    port=5439,
    database=os.getenv('REDSHIFT_DATABASE'),
    user=os.getenv('REDSHIFT_USER'),
    password=os.getenv('REDSHIFT_PASSWORD')
)
print('Connection successful!')
conn.close()
"
```

3. **Check network**:
```bash
# Test DNS resolution
nslookup your-redshift-cluster.us-east-1.redshift.amazonaws.com

# Test port connectivity
telnet your-redshift-cluster.us-east-1.redshift.amazonaws.com 5439
```

### Issue 2: SSL Certificate Errors

**Symptoms:**
- Browser shows "Not Secure"
- Certificate errors in logs

**Solutions:**

1. **Verify certificate exists**:
```bash
ls -la ssl/certbot/conf/live/wistia-analytics/
```

2. **Check certificate expiry**:
```bash
openssl x509 -in ssl/certbot/conf/live/wistia-analytics/fullchain.pem -noout -dates
```

3. **Renew certificate**:
```bash
docker-compose run --rm certbot renew
docker-compose exec nginx nginx -s reload
```

4. **Use staging for testing**:
```bash
SSL_STAGING=1 SSL_DOMAIN=your-domain.com ./setup_ssl.sh
```

### Issue 3: Authentication Not Working

**Symptoms:**
- Login form doesn't appear
- "Invalid credentials" for correct password

**Solutions:**

1. **Check credentials file**:
```bash
cat .streamlit/credentials.yaml
```

2. **Verify file is mounted**:
```bash
docker-compose exec streamlit ls -la .streamlit/credentials.yaml
```

3. **Regenerate password hash**:
```python
import streamlit_authenticator as stauth
print(stauth.Hasher(['your_password']).generate()[0])
```

4. **Check logs**:
```bash
docker-compose logs streamlit | grep -i auth
```

### Issue 4: Container Keeps Restarting

**Check logs**:
```bash
docker-compose logs streamlit
```

**Common causes**:
- Missing environment variables
- Invalid credentials
- Port already in use
- Insufficient memory

**Solutions**:
```bash
# Check resource usage
docker stats

# Increase memory limit in docker-compose.yml
# Restart specific service
docker-compose restart streamlit
```

### Issue 5: High Memory Usage

**Monitor**:
```bash
docker stats wistia-streamlit
```

**Solutions**:
1. Reduce cache TTL in streamlit_app.py
2. Increase memory limit in docker-compose.yml
3. Upgrade EC2 instance type
4. Add pagination to queries

---

## 🔒 Security Best Practices

### 1. Redshift Access

- **Create read-only user for dashboard**:
```sql
CREATE USER streamlit_readonly WITH PASSWORD 'SecureP@ssw0rd!';
GRANT SELECT ON ALL TABLES IN SCHEMA public TO streamlit_readonly;
```

- **Use VPC security groups** instead of public access
- **Enable SSL** for database connections
- **Rotate passwords** every 90 days

### 2. Authentication

- **Use strong passwords** (16+ characters)
- **Enable 2FA** if using external auth
- **Rotate cookie keys** periodically
- **Monitor failed login attempts**

### 3. SSL/TLS

- **Use Let's Encrypt** for free certificates
- **Enable HSTS** (already in nginx.conf)
- **Disable TLS 1.0/1.1** (already configured)
- **Setup auto-renewal** for certificates

### 4. Docker Security

- **Don't run as root** (already configured)
- **Scan images** for vulnerabilities:
```bash
docker scan wistia-streamlit
```

- **Limit resources** (configured in docker-compose.yml)
- **Keep images updated**:
```bash
docker-compose pull
docker-compose up -d
```

### 5. Network Security

- **Restrict SSH access** to your IP only
- **Use AWS Security Groups** properly
- **Enable CloudWatch** for monitoring
- **Setup fail2ban**:
```bash
sudo apt install fail2ban
```

---

## 🔄 Maintenance

### Regular Tasks

#### Daily
- Check logs for errors
- Monitor resource usage
- Verify dashboard accessibility

#### Weekly
- Review failed login attempts
- Check certificate expiry
- Update dependencies

#### Monthly
- Rotate credentials
- Review user access
- Update Docker images
- Backup configuration

### Update Deployment

```bash
# Pull latest code
cd streamlit_dashboard
git pull origin main

# Rebuild images
docker-compose build --no-cache

# Restart services (zero-downtime)
docker-compose up -d --force-recreate

# Clean up old images
docker image prune -a
```

### Backup Configuration

```bash
# Create backup directory
mkdir -p ~/backups/$(date +%Y%m%d)

# Backup configuration files
cp .env ~/backups/$(date +%Y%m%d)/
cp .streamlit/credentials.yaml ~/backups/$(date +%Y%m%d)/
cp .streamlit/secrets.toml ~/backups/$(date +%Y%m%d)/

# Backup SSL certificates
tar -czf ~/backups/$(date +%Y%m%d)/ssl-backup.tar.gz ssl/
```

### Certificate Renewal

Auto-renewal is configured, but to manually renew:

```bash
# Renew all certificates
docker-compose run --rm certbot renew

# Reload nginx
docker-compose exec nginx nginx -s reload

# Verify new certificate
openssl x509 -in ssl/certbot/conf/live/wistia-analytics/fullchain.pem -noout -dates
```

### Add New Users

1. Edit `.streamlit/credentials.yaml`
2. Generate password hash
3. Add user entry
4. Restart Streamlit:
```bash
docker-compose restart streamlit
```

No rebuild required!

---

## 📞 Support & Resources

- [Docker Documentation](https://docs.docker.com/)
- [Let's Encrypt Documentation](https://letsencrypt.org/docs/)
- [Streamlit Documentation](https://docs.streamlit.io/)
- [Nginx Documentation](https://nginx.org/en/docs/)
- [AWS Redshift Documentation](https://docs.aws.amazon.com/redshift/)

---

**Last Updated:** December 2024
**Version:** 1.0.0
