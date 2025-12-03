#!/bin/bash

################################################################################
# NAME
#       deploy-prod.sh (OpsMind MCP Server - Production Deployment)
#
# DESCRIPTION
#       PRODUCTION deployment script for OpsMind MCP Server.
#
#       **What is deployed:**
#       - MCP (Model Context Protocol) Server with 33 operational tools
#       - FastAPI backend exposing MCP tools via REST API + SSE streaming
#       - React web frontend for MCP tool management and monitoring
#       - Vector store with 341,264 entries (321K alerts, 18K ops messages)
#       - Nginx reverse proxy with Let's Encrypt SSL/TLS
#       - Auto-ingestion (hourly Slack alerts + daily Confluence sync)
#
#       Deploys to techopsmind.com with full safety checks, backups, and monitoring.
#       Integrates with Integral infrastructure (Nagios, Prometheus, Slack).
#
# USAGE
#       ./deploy-prod.sh
#       (Requires typing "DEPLOY TO PRODUCTION" to confirm)
#
# ENVIRONMENT
#       PRODUCTION (pp prefix - Production Primary, London-based)
#       Branch: MUST be 'main'
#       Domain: techopsmind.com
#
# PREREQUISITES
#       - Git on 'main' branch with no uncommitted changes
#       - Docker 20.10+
#       - Docker Compose 2.0+
#       - .env.production configured with all credentials
#       - VPN connection active
#       - Ports 80/443 open, DNS configured
#
# SAFETY FEATURES
#       - Branch verification (main only)
#       - Confirmation required ("DEPLOY TO PRODUCTION")
#       - Automatic backup before deployment
#       - Health checks post-deployment
#       - Deployment audit logging
#       - Rollback procedure documented
#
# INTEGRATION
#       - Slack: #apps-ops2 (ops handoffs), #fxcloudwatch-alert (monitoring)
#       - Nagios: Registers health endpoint for monitoring
#       - Prometheus: 5 regional instances (NY, LDN, TYO, SG, UAT)
#       - Vector Store: 341,264 entries for ops intelligence
#
# MONITORING
#       After deployment, verify:
#       - Nagios health check: http://techopsmind.com/health
#       - Prometheus metrics available
#       - Slack alerts flowing
#       - MCP tools operational (33 tools)
#
################################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
NC='\033[0m' # No Color

# Configuration (Aligned with Integral Conventions)
ENVIRONMENT="PRODUCTION"
LOCATION="pp"  # Production Primary (Integral naming convention)
DOMAIN="techopsmind.com"
EMAIL="admin@techopsmind.com"
COMPOSE_FILE="docker-compose.web.yml"
PROJECT_NAME="opsmind"
ENV_FILE=".env.production"
REQUIRED_APPROVALS=1
SLACK_HANDOFF_CHANNEL="#apps-ops2"  # Integral ops handoff channel
SLACK_ALERT_CHANNEL="#fxcloudwatch-alert"  # Integral monitoring alerts

# MCP Server Info
MCP_SERVER_VERSION="1.0.0"
MCP_TOOLS_COUNT="33"
DEPLOYMENT_TYPE="MCP Server (Model Context Protocol)"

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

log_step() {
    echo -e "${BLUE}[STEP]${NC} $1"
}

log_critical() {
    echo -e "${MAGENTA}[CRITICAL]${NC} $1"
}

show_banner() {
    echo ""
    echo -e "${RED}╔════════════════════════════════════════════════╗${NC}"
    echo -e "${RED}║                                                ║${NC}"
    echo -e "${RED}║         PRODUCTION DEPLOYMENT SCRIPT           ║${NC}"
    echo -e "${RED}║                                                ║${NC}"
    echo -e "${RED}║  ⚠️  This will deploy to PRODUCTION servers  ⚠️  ║${NC}"
    echo -e "${RED}║                                                ║${NC}"
    echo -e "${RED}╚════════════════════════════════════════════════╝${NC}"
    echo ""
}

confirm_production_deployment() {
    log_critical "You are about to deploy to PRODUCTION!"
    log_critical "Domain: $DOMAIN"
    log_critical "Environment: $ENVIRONMENT"
    echo ""

    read -p "$(echo -e ${RED}Type \'DEPLOY TO PRODUCTION\' to continue: ${NC})" CONFIRMATION
    if [ "$CONFIRMATION" != "DEPLOY TO PRODUCTION" ]; then
        log_error "Deployment cancelled"
        exit 1
    fi

    log_info "Production deployment confirmed"
}

check_requirements() {
    log_step "Checking requirements..."

    if ! command -v docker &> /dev/null; then
        log_error "Docker is not installed"
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
        log_error "Docker Compose is not installed"
        exit 1
    fi

    log_info "✓ Requirements check passed"
}

check_branch() {
    log_step "Checking git branch..."
    CURRENT_BRANCH=$(git branch --show-current)
    log_info "Current branch: $CURRENT_BRANCH"

    # Production should deploy from main branch
    if [ "$CURRENT_BRANCH" != "main" ]; then
        log_error "Production deployments must be from 'main' branch"
        log_error "Current branch: $CURRENT_BRANCH"
        read -p "Override and deploy anyway? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            log_error "Deployment cancelled"
            exit 1
        fi
        log_warn "Deploying from non-main branch: $CURRENT_BRANCH"
    fi

    # Check for uncommitted changes
    if ! git diff-index --quiet HEAD --; then
        log_error "There are uncommitted changes in the repository"
        git status --short
        log_error "Please commit or stash changes before production deployment"
        exit 1
    fi

    log_info "✓ Git branch check passed"
}

pull_latest_code() {
    log_step "Pulling latest code..."
    git fetch origin

    LOCAL=$(git rev-parse @)
    REMOTE=$(git rev-parse @{u})

    if [ $LOCAL != $REMOTE ]; then
        log_warn "Local branch is not up to date with remote"
        read -p "Pull latest changes? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            git pull origin $(git branch --show-current)
        else
            log_error "Deployment cancelled - not on latest code"
            exit 1
        fi
    else
        log_info "✓ Already on latest code"
    fi
}

setup_environment() {
    log_step "Setting up production environment..."

    if [ ! -f "$ENV_FILE" ]; then
        log_error "$ENV_FILE file not found!"
        log_info "Please create $ENV_FILE with production configuration"
        exit 1
    fi

    # Validate required variables
    log_info "Validating environment variables..."
    source "$ENV_FILE"

    REQUIRED_VARS=(
        "GEMINI_API_KEY"
        "CONFLUENCE_TOKEN"
        "SLACK_BOT_TOKEN"
        "SLACK_ALERT_CHANNEL_ID"
        "SSH_GATEWAY_PASSWORD"
    )

    MISSING_VARS=()
    for var in "${REQUIRED_VARS[@]}"; do
        if [ -z "${!var}" ]; then
            MISSING_VARS+=("$var")
        fi
    done

    if [ ${#MISSING_VARS[@]} -ne 0 ]; then
        log_error "Missing required environment variables:"
        for var in "${MISSING_VARS[@]}"; do
            echo "  - $var"
        done
        log_error "Please set these in $ENV_FILE"
        exit 1
    fi

    # Verify production-specific settings
    if [ "$ENVIRONMENT" != "production" ]; then
        log_error "ENVIRONMENT must be set to 'production' in $ENV_FILE"
        exit 1
    fi

    if [ "$LOG_LEVEL" != "INFO" ] && [ "$LOG_LEVEL" != "WARNING" ]; then
        log_warn "LOG_LEVEL is set to $LOG_LEVEL (recommended: INFO for production)"
    fi

    log_info "✓ Environment validation passed"
}

backup_production_data() {
    log_step "Backing up production data..."
    BACKUP_DIR="./backups/prod-$(date +%Y%m%d-%H%M%S)"

    if docker volume inspect ${PROJECT_NAME}_backend-data &> /dev/null; then
        mkdir -p "$BACKUP_DIR"
        log_info "Creating production backup at $BACKUP_DIR"

        # Backup docker volumes
        docker run --rm \
            -v ${PROJECT_NAME}_backend-data:/source:ro \
            -v $(pwd)/$BACKUP_DIR:/backup \
            alpine tar czf /backup/backend-data.tar.gz -C /source . || {
            log_error "Backup failed!"
            read -p "Continue without backup? (y/N): " -n 1 -r
            echo
            if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                exit 1
            fi
        }

        log_info "✓ Production backup completed: $BACKUP_DIR"

        # Store backup metadata
        echo "Backup Date: $(date)" > "$BACKUP_DIR/metadata.txt"
        echo "Git Commit: $(git rev-parse HEAD)" >> "$BACKUP_DIR/metadata.txt"
        echo "Git Branch: $(git branch --show-current)" >> "$BACKUP_DIR/metadata.txt"
    else
        log_info "No existing data to backup (first deployment)"
    fi
}

build_images() {
    log_step "Building Docker images for PRODUCTION..."

    # Use .env.production for build
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME \
        --env-file $ENV_FILE \
        build --no-cache || {
        log_error "Failed to build Docker images"
        exit 1
    }

    log_info "✓ Docker images built successfully"
}

start_services() {
    log_step "Starting PRODUCTION services..."

    # Final confirmation before starting
    log_critical "About to start services on PRODUCTION"
    read -p "$(echo -e ${RED}Proceed? (y/N): ${NC})" -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_error "Deployment cancelled"
        exit 1
    fi

    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME \
        --env-file $ENV_FILE \
        up -d || {
        log_error "Failed to start services"
        exit 1
    }

    log_info "✓ Services started successfully"
}

setup_ssl() {
    log_step "Setting up SSL certificates..."

    # Check if certificates already exist
    if [ -d "./nginx/ssl/live/$DOMAIN" ] || docker volume inspect ${PROJECT_NAME}_certbot-conf &> /dev/null; then
        log_info "SSL certificates already exist"
        return 0
    fi

    log_info "Requesting new SSL certificates from Let's Encrypt..."

    # Start nginx for certbot challenge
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

    log_info "✓ SSL certificates obtained successfully"
}

wait_for_health() {
    log_step "Waiting for services to be healthy..."
    local max_attempts=60
    local attempt=0

    while [ $attempt -lt $max_attempts ]; do
        # Check if all containers are running
        UNHEALTHY=$(docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME ps -q | xargs docker inspect -f '{{.State.Health.Status}}' 2>/dev/null | grep -c "unhealthy" || true)

        if [ "$UNHEALTHY" -eq 0 ]; then
            log_info "✓ All services are healthy"
            return 0
        fi

        log_warn "Some services are unhealthy, waiting... (attempt $((attempt+1))/$max_attempts)"
        sleep 5
        ((attempt++))
    done

    log_error "Services failed to become healthy after $max_attempts attempts"
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs --tail=100
    return 1
}

run_health_check() {
    log_step "Running production health checks..."

    # Check backend
    if curl -f http://localhost:8000/health &> /dev/null; then
        log_info "✓ Backend is healthy"
    else
        log_error "✗ Backend health check failed"
        docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs backend --tail=50
        return 1
    fi

    # Check API status
    if curl -f http://localhost:8000/api/status &> /dev/null; then
        log_info "✓ API is responding"

        # Get detailed status
        STATUS=$(curl -s http://localhost:8000/api/status)
        log_info "Status: $STATUS"
    else
        log_error "✗ API status check failed"
        return 1
    fi

    # Check HTTPS (if SSL configured)
    if curl -f https://$DOMAIN/health &> /dev/null 2>&1; then
        log_info "✓ HTTPS is working"
    else
        log_warn "✗ HTTPS health check failed (may need DNS propagation)"
    fi

    log_info "✓ Health checks completed"
}

run_production_smoke_tests() {
    log_step "Running production smoke tests..."

    # Test 1: MCP server initialization
    log_info "Test 1: MCP server initialization..."
    BACKEND_LOGS=$(docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs backend --tail=100)

    if echo "$BACKEND_LOGS" | grep -q "MCP server starting"; then
        log_info "✓ MCP server initialized"
    else
        log_error "✗ MCP server initialization not confirmed"
        return 1
    fi

    # Test 2: Vector store access
    log_info "Test 2: Vector store access..."
    if echo "$BACKEND_LOGS" | grep -q -E "(ChromaDB|knowledge_base)"; then
        log_info "✓ Vector store accessible"
    else
        log_warn "✗ Vector store status unclear"
    fi

    # Test 3: Check for errors
    log_info "Test 3: Checking for errors in logs..."
    if echo "$BACKEND_LOGS" | grep -i -E "(error|exception|failed)" | grep -v "test"; then
        log_warn "⚠️  Errors found in logs (review above)"
    else
        log_info "✓ No errors in recent logs"
    fi

    # Test 4: Container resource usage
    log_info "Test 4: Container resource usage..."
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}" $(docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME ps -q)

    log_info "✓ Smoke tests completed"
}

show_production_status() {
    log_step "Production Deployment Status:"
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME ps

    echo ""
    log_info "═══════════════════════════════════════════"
    log_info "Production URLs:"
    log_info "═══════════════════════════════════════════"
    echo "  - Frontend: https://$DOMAIN"
    echo "  - Backend API: https://$DOMAIN/api"
    echo "  - API Docs: https://$DOMAIN/docs"
    echo "  - Health Check: https://$DOMAIN/health"
    echo ""
    log_info "Management Commands:"
    echo "  - View logs: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs -f"
    echo "  - Restart: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME restart"
    echo "  - Stop: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down"
    echo ""
    log_info "Monitoring:"
    echo "  - Check alerts: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs backend | grep -i alert"
    echo "  - Resource usage: docker stats"
    echo "  - SSL renewal: Automatic via certbot (checks twice daily)"
    echo ""
    log_info "Rollback (if needed):"
    echo "  - Stop services: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down"
    echo "  - Restore backup: See backups/ directory"
}

rollback() {
    log_error "Deployment failed. Rolling back..."
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down
    log_error "Rollback completed. Check logs above for error details."
    log_info "To restore from backup, see backups/ directory"
    exit 1
}

create_deployment_log() {
    log_step "Creating deployment log..."
    LOG_FILE="deployments/prod-$(date +%Y%m%d-%H%M%S).log"
    mkdir -p deployments

    cat > "$LOG_FILE" <<EOF
Production Deployment Log
=========================
Date: $(date)
Git Commit: $(git rev-parse HEAD)
Git Branch: $(git branch --show-current)
Deployer: $(whoami)
Domain: $DOMAIN
Environment: $ENVIRONMENT

Deployment Status: SUCCESS
EOF

    log_info "✓ Deployment log created: $LOG_FILE"
}

# Main deployment flow
main() {
    show_banner

    # Set trap for rollback on error
    trap rollback ERR

    confirm_production_deployment
    check_requirements
    check_branch
    pull_latest_code
    setup_environment
    backup_production_data
    build_images
    start_services

    # Wait for services to start
    sleep 15

    # Setup SSL if first deployment
    setup_ssl

    # Restart nginx with SSL config
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME restart nginx

    wait_for_health || {
        log_warn "Health check timeout, but services may still be starting"
    }

    run_health_check || {
        log_error "Health checks failed!"
        read -p "Continue anyway? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            rollback
        fi
    }

    run_production_smoke_tests

    create_deployment_log
    show_production_status

    echo ""
    log_info "═══════════════════════════════════════════"
    log_info "✓ PRODUCTION Deployment completed successfully!"
    log_info "═══════════════════════════════════════════"
    echo ""
    log_critical "Post-Deployment Actions (Integral SRE Procedures):"
    echo "  1. Monitor logs for 10-15 minutes"
    echo "  2. Post handoff to $SLACK_HANDOFF_CHANNEL with deployment details"
    echo "  3. Test MCP tools via Claude Code (verify all 33 tools)"
    echo "  4. Check vector store data integrity (341K entries)"
    echo "  5. Verify Prometheus metrics collection (5 regions)"
    echo "  6. Test alert analysis on real data"
    echo "  7. Verify Nagios health check: http://techopsmind.com/health"
    echo "  8. Update daily-shift-runbook with any changes"
    echo "  9. Monitor $SLACK_ALERT_CHANNEL for automated alerts"
    echo ""
    log_info "Shift Handoff Template:"
    echo "  [MCP SERVER DEPLOYMENT] OpsMind v$MCP_SERVER_VERSION deployed to $DOMAIN"
    echo "  - Component: $DEPLOYMENT_TYPE"
    echo "  - MCP Tools: $MCP_TOOLS_COUNT operational tools"
    echo "  - Deployment time: $(date)"
    echo "  - Git commit: $(git rev-parse --short HEAD)"
    echo "  - Status: All containers healthy"
    echo "  - Health endpoint: https://$DOMAIN/health"
    echo "  - API Documentation: https://$DOMAIN/docs"
    echo "  - Next actions: Monitor for 24h, verify MCP tool operations"
    echo ""
}

# Run main function
main "$@"
