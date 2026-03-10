#!/bin/bash

# Docker Setup Script for Loan Reminder Voice Agent
# This script helps set up the Docker environment for the voice agent

set -e

echo "🐳 Setting up Docker environment for Loan Reminder Voice Agent..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    print_error "Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    print_error "Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

print_success "Docker and Docker Compose are installed"

# Check if .env file exists
if [ ! -f ".env" ]; then
    print_warning ".env file not found. Creating from template..."
    cp .env.template .env
    print_warning "Please edit .env file with your API keys before running the containers"
    print_warning "Required: LIVEKIT_API_KEY, LIVEKIT_API_SECRET, and at least one AI service API key"
fi

# Function to validate environment variables
validate_env() {
    local missing_vars=()
    
    # Check required LiveKit variables
    if [ -z "$LIVEKIT_API_KEY" ]; then
        missing_vars+=("LIVEKIT_API_KEY")
    fi
    
    if [ -z "$LIVEKIT_API_SECRET" ]; then
        missing_vars+=("LIVEKIT_API_SECRET")
    fi
    
    # Check if at least one AI service is configured
    local ai_services_configured=false
    
    if [ -n "$OPENAI_API_KEY" ]; then
        ai_services_configured=true
    fi
    
    if [ -n "$ANTHROPIC_API_KEY" ]; then
        ai_services_configured=true
    fi
    
    if [ -n "$AZURE_OPENAI_API_KEY" ] && [ -n "$AZURE_OPENAI_ENDPOINT" ]; then
        ai_services_configured=true
    fi
    
    if [ -n "$ELEVENLABS_API_KEY" ]; then
        ai_services_configured=true
    fi
    
    if [ -n "$AZURE_SPEECH_KEY" ] && [ -n "$AZURE_SPEECH_REGION" ]; then
        ai_services_configured=true
    fi
    
    if [ ${#missing_vars[@]} -gt 0 ]; then
        print_error "Missing required environment variables: ${missing_vars[*]}"
        return 1
    fi
    
    if [ "$ai_services_configured" = false ]; then
        print_error "No AI services configured. Please set API keys for at least one STT, LLM, and TTS service."
        return 1
    fi
    
    return 0
}

# Load environment variables for validation
if [ -f ".env" ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Validate environment
print_status "Validating environment configuration..."
if validate_env; then
    print_success "Environment configuration is valid"
else
    print_error "Environment configuration is invalid. Please check your .env file."
    exit 1
fi

# Function to build and start services
start_services() {
    local mode=$1
    
    if [ "$mode" = "dev" ]; then
        print_status "Starting development environment..."
        docker-compose -f docker-compose.dev.yml up --build -d
    else
        print_status "Starting production environment..."
        docker-compose up --build -d
    fi
}

# Function to stop services
stop_services() {
    local mode=$1
    
    if [ "$mode" = "dev" ]; then
        print_status "Stopping development environment..."
        docker-compose -f docker-compose.dev.yml down
    else
        print_status "Stopping production environment..."
        docker-compose down
    fi
}

# Function to show logs
show_logs() {
    local mode=$1
    local service=$2
    
    if [ "$mode" = "dev" ]; then
        if [ -n "$service" ]; then
            docker-compose -f docker-compose.dev.yml logs -f "$service"
        else
            docker-compose -f docker-compose.dev.yml logs -f
        fi
    else
        if [ -n "$service" ]; then
            docker-compose logs -f "$service"
        else
            docker-compose logs -f
        fi
    fi
}

# Function to run tests
run_tests() {
    print_status "Running tests in container..."
    docker-compose -f docker-compose.dev.yml --profile testing run --rm test-runner
}

# Function to show status
show_status() {
    local mode=$1
    
    if [ "$mode" = "dev" ]; then
        docker-compose -f docker-compose.dev.yml ps
    else
        docker-compose ps
    fi
}

# Main script logic
case "${1:-help}" in
    "start")
        start_services "${2:-prod}"
        print_success "Services started successfully!"
        print_status "LiveKit server available at: http://localhost:7880"
        print_status "Use 'docker-setup.sh logs' to view logs"
        ;;
    "stop")
        stop_services "${2:-prod}"
        print_success "Services stopped successfully!"
        ;;
    "restart")
        stop_services "${2:-prod}"
        start_services "${2:-prod}"
        print_success "Services restarted successfully!"
        ;;
    "logs")
        show_logs "${2:-prod}" "${3:-}"
        ;;
    "test")
        run_tests
        ;;
    "status")
        show_status "${2:-prod}"
        ;;
    "clean")
        print_status "Cleaning up Docker resources..."
        docker-compose down -v --remove-orphans
        docker-compose -f docker-compose.dev.yml down -v --remove-orphans
        docker system prune -f
        print_success "Docker cleanup completed!"
        ;;
    "help"|*)
        echo "🐳 Docker Setup Script for Loan Reminder Voice Agent"
        echo ""
        echo "Usage: $0 <command> [options]"
        echo ""
        echo "Commands:"
        echo "  start [dev|prod]    Start the services (default: prod)"
        echo "  stop [dev|prod]     Stop the services (default: prod)"
        echo "  restart [dev|prod]  Restart the services (default: prod)"
        echo "  logs [dev|prod] [service]  Show logs (default: prod, all services)"
        echo "  test                Run tests in container"
        echo "  status [dev|prod]   Show service status (default: prod)"
        echo "  clean               Clean up all Docker resources"
        echo "  help                Show this help message"
        echo ""
        echo "Examples:"
        echo "  $0 start dev        Start development environment"
        echo "  $0 logs dev voice-agent-dev  Show logs for voice agent in dev mode"
        echo "  $0 test             Run the test suite"
        echo ""
        ;;
esac