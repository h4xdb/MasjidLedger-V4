# Masjid ERP System

A comprehensive ERP (Enterprise Resource Planning) system designed specifically for mosque financial management. This system helps manage income tracking through receipts, expense management, and provides financial reporting capabilities.

## Features

- **Admin Authentication** - Secure login system for administrators
- **Dashboard** - Financial overview with summary cards and recent transactions
- **Income Categories** - Manage different types of income sources
- **Expense Categories** - Organize different expense types (Salary, Electricity, etc.)
- **Receipt Book Management** - Create and manage receipt books with sequential numbering
- **Receipt Generation** - Generate receipts from receipt books with automatic numbering
- **Expense Tracking** - Record and track all masjid expenses
- **Search & Filter** - Advanced search functionality for all transactions
- **Light Theme UI** - Clean and modern user interface
- **Indian Rupee (₹) Currency** - Built-in support for INR currency

## Quick Start with Docker

### Windows Users

1. Make sure Docker Desktop is installed and running
2. Double-click `run-windows.bat` file
3. Wait for the application to start
4. Access the application at `http://localhost:5000`

### Linux/Mac Users

1. Make sure Docker and Docker Compose are installed
2. Run the startup script:
   ```bash
   chmod +x run-linux.sh
   ./run-linux.sh
   ```
3. Access the application at `http://localhost:5000`

### Default Login Credentials

- **Username:** admin
- **Password:** admin123

## Manual Docker Setup

If you prefer to run Docker commands manually:

```bash
# Build and start the application
docker compose up --build -d

# View logs
docker compose logs -f

# Stop the application
docker compose down
```

## System Requirements

- Docker Desktop (Windows/Mac) or Docker + Docker Compose (Linux)
- At least 512MB RAM available
- Port 5000 available on your system

## Application Structure

### Income Management
1. **Income Categories** - Create categories like Donations, Fundraising, etc.
2. **Receipt Books** - Create receipt books with number ranges
3. **Receipts** - Generate individual receipts from books

### Expense Management
1. **Expense Categories** - Create categories like Salary, Electricity, Maintenance
2. **Expenses** - Record expenses with amounts and descriptions

### Reporting
- **Dashboard** - Real-time financial summary
- **Information Page** - Search and filter all transactions
- **Totals** - Automatic calculation of income, expenses, and balance

## Data Persistence

All data is stored in a PostgreSQL database that runs in a Docker container. The database data is persisted in a Docker volume, so your data will remain even if you restart the containers.

## Backup and Restore

To backup your data:
```bash
docker exec -t masjid-erp-db-1 pg_dump -U postgres masjid_erp > backup.sql
```

To restore from backup:
```bash
docker exec -i masjid-erp-db-1 psql -U postgres masjid_erp < backup.sql
```

## Troubleshooting

### Application won't start
- Make sure Docker is running
- Check if port 5000 is available
- Try running `docker compose down` and then `docker compose up --build`

### Can't access the application
- Check if the application is running: `docker compose ps`
- Try accessing `http://127.0.0.1:5000` instead of localhost
- Check firewall settings

### Data is lost
- Data is stored in Docker volumes and should persist
- Check if the postgres_data volume exists: `docker volume ls`

## Support

For support or feature requests, please check the application logs:
```bash
docker compose logs -f web
```

## License

This project is open source and available under the MIT License.