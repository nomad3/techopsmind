#!/bin/bash

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
DOMAIN="techopsmind.com"
EMAIL="admin@techopsmind.com"  # Change this to your email
COMPOSE_FILE="docker-compose.web.yml"
PROJECT_NAME="opsmind"

# Functions
log_info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_requirements() {
    log_info "Checking requirements..."

    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose is not installed"
        exit 1
    fi

    log_info "Requirements check passed"
}

pull_latest_code() {
    log_info "Pulling latest code..."
    git pull origin main || {
        log_warn "Git pull failed or not in a git repository"
    }
}

setup_environment() {
    log_info "Setting up environment..."

    if [ ! -f .env ]; then
        log_warn ".env file not found"
        if [ -f .env.production.example ]; then
            log_info "Copying .env.production.example to .env"
            cp .env.production.example .env
            log_warn "Please edit .env file with your actual values"
            read -p "Press enter to continue after editing .env..."
        else
            log_error ".env file required. Create one with necessary environment variables."
            exit 1
        fi
    fi
}

setup_ssl() {
    log_info "Setting up SSL certificates..."

    # Check if certificates already exist
    if [ -d "./nginx/ssl/live/$DOMAIN" ] || docker volume inspect ${PROJECT_NAME}_certbot-conf &> /dev/null; then
        log_info "SSL certificates already exist"
        return 0
    fi

    log_info "Requesting new SSL certificates from Let's Encrypt..."

    # Create temporary nginx config for certbot challenge
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME up -d nginx

    # Wait for nginx to start
    sleep 5

    # Request certificate
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME run --rm certbot certonly \
        --webroot \
        --webroot-path=/var/www/certbot \
        --email $EMAIL \
        --agree-tos \
        --no-eff-email \
        -d $DOMAIN \
        -d www.$DOMAIN || {
        log_error "Failed to obtain SSL certificate"
        log_info "Make sure DNS is pointing to this server and port 80 is accessible"
        exit 1
    }

    log_info "SSL certificates obtained successfully"
}

build_images() {
    log_info "Building Docker images..."
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME build --no-cache || {
        log_error "Failed to build Docker images"
        exit 1
    }
    log_info "Docker images built successfully"
}

start_services() {
    log_info "Starting services..."
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME up -d || {
        log_error "Failed to start services"
        exit 1
    }
    log_info "Services started successfully"
}

wait_for_health() {
    log_info "Waiting for services to be healthy..."
    local max_attempts=30
    local attempt=0

    while [ $attempt -lt $max_attempts ]; do
        if docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME ps | grep -q "unhealthy"; then
            log_warn "Some services are unhealthy, waiting..."
            sleep 5
            ((attempt++))
        else
            log_info "All services are healthy"
            return 0
        fi
    done

    log_error "Services failed to become healthy"
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs --tail=50
    return 1
}

run_health_check() {
    log_info "Running health checks..."

    # Check backend
    if curl -f http://localhost:8000/health &> /dev/null; then
        log_info "✓ Backend is healthy"
    else
        log_error "✗ Backend health check failed"
        return 1
    fi

    # Check if SSL is configured
    if [ -d "./nginx/ssl/live/$DOMAIN" ]; then
        # Check HTTPS
        if curl -f https://$DOMAIN/health &> /dev/null; then
            log_info "✓ HTTPS is working"
        else
            log_warn "✗ HTTPS health check failed (this is normal on first deployment before DNS)"
        fi
    fi

    log_info "Health checks completed"
}

show_status() {
    log_info "Deployment Status:"
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME ps

    echo ""
    log_info "Application URLs:"
    echo "  - Frontend: https://$DOMAIN"
    echo "  - Backend API: https://$DOMAIN/api"
    echo "  - API Docs: https://$DOMAIN/docs"
    echo "  - Health Check: https://$DOMAIN/health"
    echo ""
    log_info "To view logs: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs -f"
    log_info "To stop: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down"
}

rollback() {
    log_error "Deployment failed. Rolling back..."
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down
    log_info "Rollback completed"
    exit 1
}

# Main deployment flow
main() {
    log_info "Starting deployment for $DOMAIN..."

    # Set trap for rollback on error
    trap rollback ERR

    check_requirements
    pull_latest_code
    setup_environment
    build_images
    start_services

    # Wait a bit for services to start
    sleep 10

    # Setup SSL (only on first run or if missing)
    setup_ssl

    # Restart nginx with SSL config
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME restart nginx

    wait_for_health || {
        log_warn "Health check timeout, but services may still be starting"
    }

    run_health_check || {
        log_warn "Some health checks failed, but deployment continued"
    }

    show_status

    log_info "Deployment completed successfully! 🚀"
}

# Run main function
main "$@"
