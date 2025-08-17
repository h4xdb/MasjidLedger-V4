@echo off
echo Starting Masjid ERP System...
echo.

REM Check if Docker is installed
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker is not installed or not in PATH
    echo Please install Docker Desktop from https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

REM Check if Docker Compose is available
docker compose version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker Compose is not available
    echo Please make sure Docker Desktop is running
    pause
    exit /b 1
)

echo Building and starting the application...
docker compose up --build -d

if %errorlevel% equ 0 (
    echo.
    echo ================================
    echo Masjid ERP System is starting...
    echo ================================
    echo.
    echo The application will be available at:
    echo http://localhost:5000
    echo.
    echo Default login credentials:
    echo Username: admin
    echo Password: admin123
    echo.
    echo To stop the application, run: docker compose down
    echo To view logs, run: docker compose logs -f
    echo.
    pause
) else (
    echo.
    echo ERROR: Failed to start the application
    echo Please check the error messages above
    pause
    exit /b 1
)