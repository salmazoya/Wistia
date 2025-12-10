#!/bin/bash
###############################################################################
# SSL Certificate Setup Script for Wistia Analytics Dashboard
# Uses Let's Encrypt (certbot) for free SSL certificates
###############################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
DOMAIN="${SSL_DOMAIN:-your-domain.com}"
EMAIL="${SSL_EMAIL:-your-email@example.com}"
STAGING="${SSL_STAGING:-0}"  # Set to 1 for testing
SSL_DIR="./ssl"
CERTBOT_DIR="${SSL_DIR}/certbot"

echo -e "${GREEN}============================================${NC}"
echo -e "${GREEN}SSL Certificate Setup for Wistia Analytics${NC}"
echo -e "${GREEN}============================================${NC}"
echo ""

###############################################################################
# Check prerequisites
###############################################################################
check_prerequisites() {
    echo -e "${YELLOW}Checking prerequisites...${NC}"

    # Check if Docker is installed
    if ! command -v docker &> /dev/null; then
        echo -e "${RED}Error: Docker is not installed${NC}"
        echo "Please install Docker first: https://docs.docker.com/get-docker/"
        exit 1
    fi

    # Check if docker-compose is installed
    if ! command -v docker-compose &> /dev/null; then
        echo -e "${RED}Error: docker-compose is not installed${NC}"
        echo "Please install docker-compose: https://docs.docker.com/compose/install/"
        exit 1
    fi

    echo -e "${GREEN}✓ Prerequisites check passed${NC}"
}

###############################################################################
# Validate configuration
###############################################################################
validate_config() {
    echo -e "${YELLOW}Validating configuration...${NC}"

    if [ "$DOMAIN" == "your-domain.com" ]; then
        echo -e "${RED}Error: Please set your domain name${NC}"
        echo "Usage: SSL_DOMAIN=example.com SSL_EMAIL=admin@example.com ./setup_ssl.sh"
        exit 1
    fi

    if [ "$EMAIL" == "your-email@example.com" ]; then
        echo -e "${RED}Error: Please set your email address${NC}"
        echo "Usage: SSL_DOMAIN=example.com SSL_EMAIL=admin@example.com ./setup_ssl.sh"
        exit 1
    fi

    echo -e "${GREEN}✓ Configuration validated${NC}"
    echo "  Domain: $DOMAIN"
    echo "  Email: $EMAIL"
    echo "  Staging: $STAGING"
}

###############################################################################
# Create directory structure
###############################################################################
create_directories() {
    echo -e "${YELLOW}Creating directory structure...${NC}"

    mkdir -p "${CERTBOT_DIR}/conf"
    mkdir -p "${CERTBOT_DIR}/www"
    mkdir -p "${CERTBOT_DIR}/logs"
    mkdir -p "${SSL_DIR}/self-signed"

    echo -e "${GREEN}✓ Directories created${NC}"
}

###############################################################################
# Generate self-signed certificate (fallback)
###############################################################################
generate_self_signed() {
    echo -e "${YELLOW}Generating self-signed certificate (fallback)...${NC}"

    CERT_DIR="${SSL_DIR}/self-signed"

    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout "${CERT_DIR}/key.pem" \
        -out "${CERT_DIR}/cert.pem" \
        -subj "/C=US/ST=State/L=City/O=Organization/CN=${DOMAIN}"

    echo -e "${GREEN}✓ Self-signed certificate generated${NC}"
    echo "  Location: ${CERT_DIR}"
    echo -e "${YELLOW}  Note: Self-signed certs will show browser warnings${NC}"
}

###############################################################################
# Request Let's Encrypt certificate
###############################################################################
request_letsencrypt() {
    echo -e "${YELLOW}Requesting Let's Encrypt certificate...${NC}"

    # Build staging flag
    STAGING_FLAG=""
    if [ "$STAGING" == "1" ]; then
        STAGING_FLAG="--staging"
        echo -e "${YELLOW}  Using staging environment (testing)${NC}"
    fi

    # Stop nginx if running (port 80 needed)
    echo "Stopping nginx container (if running)..."
    docker-compose stop nginx 2>/dev/null || true

    # Request certificate using certbot standalone mode
    docker run --rm \
        -v "${PWD}/${CERTBOT_DIR}/conf:/etc/letsencrypt" \
        -v "${PWD}/${CERTBOT_DIR}/www:/var/www/certbot" \
        -v "${PWD}/${CERTBOT_DIR}/logs:/var/log/letsencrypt" \
        -p 80:80 \
        certbot/certbot certonly \
        --standalone \
        --email "${EMAIL}" \
        --agree-tos \
        --no-eff-email \
        ${STAGING_FLAG} \
        -d "${DOMAIN}"

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✓ Let's Encrypt certificate obtained successfully${NC}"
        echo "  Location: ${CERTBOT_DIR}/conf/live/${DOMAIN}/"

        # Create symlink for nginx
        mkdir -p "${CERTBOT_DIR}/conf/live/wistia-analytics"
        ln -sf "${PWD}/${CERTBOT_DIR}/conf/live/${DOMAIN}/fullchain.pem" \
               "${CERTBOT_DIR}/conf/live/wistia-analytics/fullchain.pem"
        ln -sf "${PWD}/${CERTBOT_DIR}/conf/live/${DOMAIN}/privkey.pem" \
               "${CERTBOT_DIR}/conf/live/wistia-analytics/privkey.pem"

        return 0
    else
        echo -e "${RED}✗ Failed to obtain Let's Encrypt certificate${NC}"
        echo -e "${YELLOW}  Falling back to self-signed certificate${NC}"
        generate_self_signed
        return 1
    fi
}

###############################################################################
# Setup auto-renewal
###############################################################################
setup_auto_renewal() {
    echo -e "${YELLOW}Setting up auto-renewal...${NC}"

    # Create renewal script
    cat > "${SSL_DIR}/renew-cert.sh" << 'EOF'
#!/bin/bash
# Auto-renewal script for Let's Encrypt certificates
docker-compose run --rm certbot renew
docker-compose exec nginx nginx -s reload
EOF

    chmod +x "${SSL_DIR}/renew-cert.sh"

    echo -e "${GREEN}✓ Auto-renewal script created${NC}"
    echo "  Location: ${SSL_DIR}/renew-cert.sh"
    echo ""
    echo -e "${YELLOW}To setup auto-renewal cron job:${NC}"
    echo "  crontab -e"
    echo "  Add: 0 0 * * * cd ${PWD} && ./ssl/renew-cert.sh"
}

###############################################################################
# Test certificate
###############################################################################
test_certificate() {
    echo -e "${YELLOW}Testing certificate...${NC}"

    CERT_FILE="${CERTBOT_DIR}/conf/live/${DOMAIN}/fullchain.pem"

    if [ -f "$CERT_FILE" ]; then
        echo "Certificate details:"
        openssl x509 -in "$CERT_FILE" -text -noout | grep -E "(Subject:|Issuer:|Not Before|Not After)"
        echo -e "${GREEN}✓ Certificate is valid${NC}"
    else
        echo -e "${YELLOW}! Certificate file not found (using self-signed)${NC}"
    fi
}

###############################################################################
# Display next steps
###############################################################################
display_next_steps() {
    echo ""
    echo -e "${GREEN}============================================${NC}"
    echo -e "${GREEN}SSL Setup Complete!${NC}"
    echo -e "${GREEN}============================================${NC}"
    echo ""
    echo "Next steps:"
    echo ""
    echo "1. Update nginx.conf with your domain:"
    echo "   server_name ${DOMAIN};"
    echo ""
    echo "2. Update .env file:"
    echo "   SSL_DOMAIN=${DOMAIN}"
    echo "   SSL_EMAIL=${EMAIL}"
    echo ""
    echo "3. Start the application:"
    echo "   docker-compose up -d"
    echo ""
    echo "4. Access your dashboard:"
    echo "   https://${DOMAIN}"
    echo ""
    echo "5. Setup auto-renewal (recommended):"
    echo "   ${SSL_DIR}/renew-cert.sh"
    echo ""

    if [ "$STAGING" == "1" ]; then
        echo -e "${YELLOW}Note: You used staging certificates (for testing)${NC}"
        echo "For production, run again without SSL_STAGING=1"
        echo ""
    fi
}

###############################################################################
# Main execution
###############################################################################
main() {
    check_prerequisites
    validate_config
    create_directories

    # Try Let's Encrypt, fallback to self-signed
    if ! request_letsencrypt; then
        echo -e "${YELLOW}Using self-signed certificate${NC}"
    fi

    setup_auto_renewal
    test_certificate
    display_next_steps
}

# Run main function
main
