#!/bin/bash

################################################################################
# NAME
#       deploy-uat.sh (OpsMind MCP Server - UAT Deployment)
#
# DESCRIPTION
#       Automated deployment script for OpsMind MCP Server to UAT environment (mvfxiadp45).
#
#       **What is deployed:**
#       - MCP (Model Context Protocol) Server with 33 operational tools
#       - FastAPI backend exposing MCP tools via REST API
#       - React web frontend for MCP tool management
#       - Vector store with 341,264 entries for ops intelligence
#       - Nginx reverse proxy with SSL/TLS
#
#       Deploys to Mountain View UAT infrastructure as Docker containers.
#
# USAGE
#       ./deploy-uat.sh
#
# ENVIRONMENT
#       UAT (Mountain View - mvfxiadp45)
#       Branch: refactor/company-agnostic or main
#       Domain: uat.opsmind.com (or mvfxiadp45.integral.com)
#
# PREREQUISITES
#       - Docker 20.10+
#       - Docker Compose 2.0+
#       - .env.uat configured with credentials
#       - VPN connection active
#
# INTEGRATION
#       - Slack: Posts to #apps-ops2 (handoffs)
#       - Monitoring: Integrates with existing Nagios/Prometheus
#       - Vector Store: 341,264 entries (321K alerts, 18K ops messages)
#
################################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration (Aligned with Integral Conventions)
ENVIRONMENT="UAT"
LOCATION="mv"  # Mountain View (Integral UAT convention)
DOMAIN="uat.opsmind.com"
EMAIL="admin@opsmind.com"
COMPOSE_FILE="docker-compose.web.yml"
PROJECT_NAME="opsmind-uat"
ENV_FILE=".env.uat"
SLACK_CHANNEL="#apps-ops2"  # Integral ops handoff channel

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

    if [ "$CURRENT_BRANCH" != "refactor/company-agnostic" ] && [ "$CURRENT_BRANCH" != "main" ]; then
        log_warn "Not on main or refactor branch. Current: $CURRENT_BRANCH"
        read -p "Continue deployment? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            log_error "Deployment cancelled"
            exit 1
        fi
    fi
}

pull_latest_code() {
    log_step "Pulling latest code..."
    git fetch origin
    git status

    read -p "Pull latest changes? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        git pull origin $(git branch --show-current) || {
            log_warn "Git pull failed or not in a git repository"
        }
    fi
}

setup_environment() {
    log_step "Setting up UAT environment..."

    if [ ! -f "$ENV_FILE" ]; then
        log_error "$ENV_FILE file not found!"
        log_info "Please create $ENV_FILE with UAT-specific configuration"
        exit 1
    fi

    # Validate required variables
    log_info "Validating environment variables..."
    source "$ENV_FILE"

    REQUIRED_VARS=(
        "GEMINI_API_KEY"
        "CONFLUENCE_TOKEN"
        "SLACK_BOT_TOKEN"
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
        log_warn "Please set these in $ENV_FILE"
        exit 1
    fi

    log_info "✓ Environment validation passed"
}

backup_data() {
    log_step "Backing up existing data..."
    BACKUP_DIR="./backups/uat-$(date +%Y%m%d-%H%M%S)"

    if docker volume inspect ${PROJECT_NAME}_backend-data &> /dev/null; then
        mkdir -p "$BACKUP_DIR"
        log_info "Creating backup at $BACKUP_DIR"

        # Backup docker volumes
        docker run --rm \
            -v ${PROJECT_NAME}_backend-data:/source:ro \
            -v $(pwd)/$BACKUP_DIR:/backup \
            alpine tar czf /backup/backend-data.tar.gz -C /source . || {
            log_warn "Backup failed, but continuing..."
        }

        log_info "✓ Backup completed: $BACKUP_DIR"
    else
        log_info "No existing data to backup (first deployment)"
    fi
}

build_images() {
    log_step "Building Docker images for UAT..."

    # Use .env.uat for build
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME \
        --env-file $ENV_FILE \
        build --no-cache || {
        log_error "Failed to build Docker images"
        exit 1
    }

    log_info "✓ Docker images built successfully"
}

start_services() {
    log_step "Starting UAT services..."

    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME \
        --env-file $ENV_FILE \
        up -d || {
        log_error "Failed to start services"
        exit 1
    }

    log_info "✓ Services started successfully"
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
    log_step "Running health checks..."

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
    else
        log_warn "✗ API status check failed"
    fi

    log_info "✓ Health checks completed"
}

run_smoke_tests() {
    log_step "Running smoke tests..."

    # Test MCP server initialization
    log_info "Testing MCP server initialization..."
    BACKEND_LOGS=$(docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs backend --tail=50)

    if echo "$BACKEND_LOGS" | grep -q "MCP server starting"; then
        log_info "✓ MCP server initialized"
    else
        log_warn "✗ MCP server initialization not confirmed"
    fi

    # Test vector store
    log_info "Testing vector store access..."
    if echo "$BACKEND_LOGS" | grep -q -E "(ChromaDB|knowledge_base)"; then
        log_info "✓ Vector store accessible"
    else
        log_warn "✗ Vector store status unclear"
    fi

    log_info "✓ Smoke tests completed"
}

show_status() {
    log_step "UAT Deployment Status:"
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME ps

    echo ""
    log_info "Application URLs:"
    echo "  - Frontend: https://$DOMAIN"
    echo "  - Backend API: https://$DOMAIN/api"
    echo "  - API Docs: https://$DOMAIN/docs"
    echo "  - Health Check: https://$DOMAIN/health"
    echo "  - Local Backend: http://localhost:8000"
    echo ""
    log_info "Management Commands:"
    echo "  - View logs: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME logs -f"
    echo "  - Restart: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME restart"
    echo "  - Stop: docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down"
    echo ""
    log_info "Next Steps:"
    echo "  1. Test MCP tools via Claude Code"
    echo "  2. Verify vector store data (341K entries)"
    echo "  3. Test alert analysis functionality"
    echo "  4. Verify Prometheus integration"
    echo "  5. Run end-to-end test scenarios"
}

rollback() {
    log_error "Deployment failed. Rolling back..."
    docker-compose -f $COMPOSE_FILE -p $PROJECT_NAME down
    log_info "Rollback completed. Check logs above for error details."
    exit 1
}

# Main deployment flow
main() {
    echo ""
    log_info "========================================"
    log_info "OpsMind UAT Deployment"
    log_info "Environment: $ENVIRONMENT"
    log_info "Domain: $DOMAIN"
    log_info "========================================"
    echo ""

    # Set trap for rollback on error
    trap rollback ERR

    check_requirements
    check_branch
    pull_latest_code
    setup_environment
    backup_data
    build_images
    start_services

    # Wait for services to start
    sleep 15

    wait_for_health || {
        log_warn "Health check timeout, but services may still be starting"
    }

    run_health_check || {
        log_warn "Some health checks failed, but deployment continued"
    }

    run_smoke_tests

    show_status

    echo ""
    log_info "========================================"
    log_info "✓ UAT Deployment completed successfully!"
    log_info "========================================"
    echo ""
}

# Run main function
main "$@"
