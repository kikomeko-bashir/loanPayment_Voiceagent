@echo off
REM Docker Setup Script for Loan Reminder Voice Agent (Windows)
REM This script helps set up the Docker environment for the voice agent

setlocal enabledelayedexpansion

echo 🐳 Setting up Docker environment for Loan Reminder Voice Agent...

REM Check if Docker is installed
docker --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not installed. Please install Docker Desktop first.
    exit /b 1
)

REM Check if Docker Compose is installed
docker-compose --version >nul 2>&1
if errorlevel 1 (
    docker compose version >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Docker Compose is not installed. Please install Docker Compose first.
        exit /b 1
    )
)

echo [SUCCESS] Docker and Docker Compose are installed

REM Check if .env file exists
if not exist ".env" (
    echo [WARNING] .env file not found. Creating from template...
    copy .env.template .env
    echo [WARNING] Please edit .env file with your API keys before running the containers
    echo [WARNING] Required: LIVEKIT_API_KEY, LIVEKIT_API_SECRET, and at least one AI service API key
)

REM Main script logic
if "%1"=="start" (
    if "%2"=="dev" (
        echo [INFO] Starting development environment...
        docker-compose -f docker-compose.dev.yml up --build -d
    ) else (
        echo [INFO] Starting production environment...
        docker-compose up --build -d
    )
    echo [SUCCESS] Services started successfully!
    echo [INFO] LiveKit server available at: http://localhost:7880
    echo [INFO] Use 'docker-setup.bat logs' to view logs
) else if "%1"=="stop" (
    if "%2"=="dev" (
        echo [INFO] Stopping development environment...
        docker-compose -f docker-compose.dev.yml down
    ) else (
        echo [INFO] Stopping production environment...
        docker-compose down
    )
    echo [SUCCESS] Services stopped successfully!
) else if "%1"=="restart" (
    if "%2"=="dev" (
        docker-compose -f docker-compose.dev.yml down
        docker-compose -f docker-compose.dev.yml up --build -d
    ) else (
        docker-compose down
        docker-compose up --build -d
    )
    echo [SUCCESS] Services restarted successfully!
) else if "%1"=="logs" (
    if "%2"=="dev" (
        if "%3"=="" (
            docker-compose -f docker-compose.dev.yml logs -f
        ) else (
            docker-compose -f docker-compose.dev.yml logs -f %3
        )
    ) else (
        if "%3"=="" (
            docker-compose logs -f
        ) else (
            docker-compose logs -f %3
        )
    )
) else if "%1"=="test" (
    echo [INFO] Running tests in container...
    docker-compose -f docker-compose.dev.yml --profile testing run --rm test-runner
) else if "%1"=="status" (
    if "%2"=="dev" (
        docker-compose -f docker-compose.dev.yml ps
    ) else (
        docker-compose ps
    )
) else if "%1"=="clean" (
    echo [INFO] Cleaning up Docker resources...
    docker-compose down -v --remove-orphans
    docker-compose -f docker-compose.dev.yml down -v --remove-orphans
    docker system prune -f
    echo [SUCCESS] Docker cleanup completed!
) else (
    echo 🐳 Docker Setup Script for Loan Reminder Voice Agent
    echo.
    echo Usage: %0 ^<command^> [options]
    echo.
    echo Commands:
    echo   start [dev^|prod]    Start the services (default: prod)
    echo   stop [dev^|prod]     Stop the services (default: prod)
    echo   restart [dev^|prod]  Restart the services (default: prod)
    echo   logs [dev^|prod] [service]  Show logs (default: prod, all services)
    echo   test                Run tests in container
    echo   status [dev^|prod]   Show service status (default: prod)
    echo   clean               Clean up all Docker resources
    echo   help                Show this help message
    echo.
    echo Examples:
    echo   %0 start dev        Start development environment
    echo   %0 logs dev voice-agent-dev  Show logs for voice agent in dev mode
    echo   %0 test             Run the test suite
    echo.
)