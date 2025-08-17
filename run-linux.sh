#!/bin/bash

echo "Starting Masjid ERP System..."
echo

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "ERROR: Docker is not installed"
    echo "Please install Docker from https://docs.docker.com/get-docker/"
    exit 1
fi

# Check if Docker Compose is available
if ! docker compose version &> /dev/null; then
    echo "ERROR: Docker Compose is not available"
    echo "Please make sure Docker is running and Docker Compose is installed"
    exit 1
fi

echo "Building and starting the application..."
docker compose up --build -d

if [ $? -eq 0 ]; then
    echo
    echo "================================"
    echo "Masjid ERP System is starting..."
    echo "================================"
    echo
    echo "The application will be available at:"
    echo "http://localhost:5000"
    echo
    echo "Default login credentials:"
    echo "Username: admin"
    echo "Password: admin123"
    echo
    echo "To stop the application, run: docker compose down"
    echo "To view logs, run: docker compose logs -f"
    echo
else
    echo
    echo "ERROR: Failed to start the application"
    echo "Please check the error messages above"
    exit 1
fi