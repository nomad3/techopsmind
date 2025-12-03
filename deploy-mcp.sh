#!/bin/bash
#
# OpsMind MCP Server - Production Deployment Script
# Target: mvfxiadp45 (UAT) and production servers
#
# Usage: ./deploy-mcp.sh
#

set -e  # Exit on error

COMPOSE_FILE="docker-compose.mcp.yml"
COMPOSE_PROJECT="opsmind-mcp"
DEPLOY_PATH="/integral/apps/opsmind"
DATA_ARCHIVE="opsmind-data-*.tar.gz"

echo "=========================================================================="
echo "OpsMind MCP Server - Production Deployment"
echo "=========================================================================="
echo ""

# Check if running on target server
if [[ ! -d "/integral/apps" ]]; then
    echo "⚠️  WARNING: /integral/apps directory not found"
    echo "   This script should run on mvfxiadp45 or production server"
    echo ""
    read -p "Continue anyway? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Function: Check requirements
check_requirements() {
    echo "📋 Checking requirements..."

    # Check Docker
    if ! command -v docker &> /dev/null; then
        echo "❌ Docker not found. Please install Docker first."
        exit 1
    fi
    echo "✅ Docker: $(docker --version)"

    # Check Docker Compose
    if ! docker compose version &> /dev/null; then
        echo "❌ Docker Compose not found. Please install Docker Compose v2+."
        exit 1
    fi
    echo "✅ Docker Compose: $(docker compose version)"

    # Check if running as root or in docker group
    if ! docker ps &> /dev/null; then
        echo "❌ Cannot access Docker. Run with sudo or add user to docker group."
        exit 1
    fi

    echo ""
}

# Function: Setup environment
setup_environment() {
    echo "🔧 Setting up environment..."

    # Check for .env file
    if [[ ! -f .env ]]; then
        if [[ -f .env.example ]]; then
            echo "⚠️  No .env file found. Copying from .env.example..."
            cp .env.example .env
            echo "📝 Please edit .env with your actual credentials:"
            echo "   - GEMINI_API_KEY"
            echo "   - SSH_GATEWAY_PASSWORD"
            echo "   - SLACK_BOT_TOKEN"
            echo "   - CONFLUENCE_TOKEN"
            echo ""
            read -p "Press Enter after editing .env file..."
        else
            echo "❌ No .env or .env.example file found."
            exit 1
        fi
    fi

    # Validate critical environment variables
    source .env

    if [[ -z "$GEMINI_API_KEY" ]]; then
        echo "❌ GEMINI_API_KEY not set in .env"
        exit 1
    fi

    echo "✅ Environment configured"
    echo ""
}

# Function: Check data directory
check_data() {
    echo "📊 Checking data directory..."

    DATA_DIR="${DEPLOY_PATH}/data"

    if [[ ! -d "$DATA_DIR/knowledge_base" ]]; then
        echo "⚠️  Vector store not found at $DATA_DIR/knowledge_base"
        echo ""
        echo "Options:"
        echo "  A) Extract from backup archive"
        echo "  B) Run sync script after deployment"
        echo "  C) Cancel deployment"
        echo ""

        # Check for backup archive
        ARCHIVE=$(ls ${DATA_ARCHIVE} 2>/dev/null | head -1)
        if [[ -n "$ARCHIVE" ]]; then
            echo "📦 Found backup: $ARCHIVE"
            read -p "Extract backup to $DATA_DIR? (Y/n) " -n 1 -r
            echo
            if [[ $REPLY =~ ^[Yy]$ ]] || [[ -z $REPLY ]]; then
                echo "Extracting $ARCHIVE..."
                mkdir -p "$DATA_DIR"
                tar -xzf "$ARCHIVE" -C "$DATA_DIR"
                echo "✅ Data extracted"
            else
                echo "⚠️  Deploying without data. Run sync script after deployment."
            fi
        else
            echo "⚠️  No backup archive found (${DATA_ARCHIVE})"
            echo "   Deploy will start with empty vector store."
            echo "   Run: poetry run python scripts/sync_historical_simple.py"
        fi
    else
        echo "✅ Vector store found: $DATA_DIR/knowledge_base"

        # Show stats if possible
        if command -v du &> /dev/null; then
            SIZE=$(du -sh "$DATA_DIR/knowledge_base" | cut -f1)
            echo "   Size: $SIZE"
        fi
    fi

    echo ""
}

# Function: Build Docker image
build_image() {
    echo "🏗️  Building Docker image..."

    docker compose -f $COMPOSE_FILE build --no-cache

    echo "✅ Docker image built"
    echo ""
}

# Function: Start services
start_services() {
    echo "🚀 Starting MCP server..."

    docker compose -f $COMPOSE_FILE -p $COMPOSE_PROJECT up -d

    echo "✅ MCP server started"
    echo ""
}

# Function: Health check
health_check() {
    echo "❤️  Running health checks..."

    # Wait for container to be healthy
    echo "Waiting for container to be ready (max 2 minutes)..."

    TIMEOUT=120
    ELAPSED=0

    while [[ $ELAPSED -lt $TIMEOUT ]]; do
        if docker ps --filter "name=opsmind-mcp" --filter "health=healthy" | grep -q opsmind-mcp; then
            echo "✅ Container is healthy"
            return 0
        fi

        sleep 5
        ELAPSED=$((ELAPSED + 5))
        echo -n "."
    done

    echo ""
    echo "⚠️  Health check timeout. Checking logs..."
    docker logs opsmind-mcp --tail 20
    echo ""
    echo "⚠️  Container may still be initializing. Check: docker logs opsmind-mcp"
}

# Function: Show status
show_status() {
    echo ""
    echo "=========================================================================="
    echo "📊 Deployment Status"
    echo "=========================================================================="
    echo ""

    # Show running containers
    docker compose -f $COMPOSE_FILE -p $COMPOSE_PROJECT ps

    echo ""
    echo "=========================================================================="
    echo "✅ Deployment Complete!"
    echo "=========================================================================="
    echo ""
    echo "Next Steps:"
    echo ""
    echo "1. Configure Gemini CLI:"
    echo "   See: docs/plans/2025-11-19-mvfxiadp45-mcp-deployment-design.md"
    echo ""
    echo "2. Test MCP connection:"
    echo "   docker exec -it opsmind-mcp poetry run opsmind-server --help"
    echo ""
    echo "3. View logs:"
    echo "   docker logs opsmind-mcp -f"
    echo ""
    echo "4. Check resource usage:"
    echo "   docker stats opsmind-mcp"
    echo ""
    echo "5. Manage services:"
    echo "   docker compose -f $COMPOSE_FILE -p $COMPOSE_PROJECT stop"
    echo "   docker compose -f $COMPOSE_FILE -p $COMPOSE_PROJECT restart"
    echo "   docker compose -f $COMPOSE_FILE -p $COMPOSE_PROJECT down"
    echo ""
    echo "=========================================================================="
}

# Main deployment flow
main() {
    check_requirements
    setup_environment
    check_data
    build_image
    start_services
    health_check
    show_status
}

# Run main
main
