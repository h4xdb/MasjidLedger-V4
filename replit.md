# Overview

This is a Masjid ERP (Enterprise Resource Planning) System built with Flask to manage financial operations for mosque administration. The system handles income tracking through receipts, expense management, and provides financial reporting capabilities. It features receipt book management for organized donation tracking, categorized income and expense tracking, and a comprehensive dashboard for financial overview.

# User Preferences

Preferred communication style: Simple, everyday language.
Currency: Indian Rupee (INR) - ₹
Theme: Light theme preferred over dark theme
Docker compatibility: Required for easy deployment

# System Architecture

## Backend Framework
- **Flask Web Framework**: Core application framework with modular blueprint structure
- **SQLAlchemy ORM**: Database abstraction layer using DeclarativeBase for model definitions
- **Flask-Login**: Session-based authentication system for admin users

## Authentication & Authorization
- **Admin-only Access**: Single-tier authentication system with username/password login
- **Session Management**: Flask-Login handles user sessions with configurable secret key
- **Password Security**: Werkzeug password hashing for secure credential storage

## Database Design
- **SQLite Default**: File-based database (masjid_erp.db) with PostgreSQL support via DATABASE_URL
- **Core Entities**: 
  - Admin users for system access
  - Income/Expense categories for transaction classification
  - Receipt books for organized donation tracking
  - Receipts and expenses for financial records
- **Relationship Structure**: One-to-many relationships between categories and transactions, receipt books and individual receipts

## Frontend Architecture
- **Server-Side Rendering**: Jinja2 templating with Bootstrap 5 light theme
- **Responsive Design**: Mobile-friendly interface using Bootstrap grid system
- **Icon Integration**: Font Awesome icons for consistent visual elements
- **Progressive Enhancement**: Basic JavaScript for form validation and UI interactions
- **Currency Support**: Indian Rupee (₹) formatting throughout the application

## Application Structure
- **Blueprint Organization**: Separate modules for authentication (auth.py) and main functionality (routes.py)
- **Configuration Management**: Environment-based configuration for database URLs and session secrets
- **Error Handling**: Flash message system for user feedback and form validation

## Financial Management Features
- **Receipt Book System**: Sequential numbering system for donation tracking with progress monitoring
- **Category Management**: Flexible income and expense categorization system
- **Dashboard Analytics**: Real-time financial summaries and recent transaction displays
- **Search & Filter**: Transaction lookup capabilities with category and text-based filtering
- **Data Backup & Restore**: Complete backup system with .erpbkp files for data protection and migration
- **Data Export System**: Professional PDF reports and detailed Excel exports for external analysis and reporting

# External Dependencies

## Frontend Libraries
- **Bootstrap 5**: CSS framework for responsive design and UI components
- **Font Awesome 6**: Icon library for consistent visual elements
- **Bootstrap JavaScript**: Interactive components (modals, dropdowns, tooltips)

## Python Packages
- **Flask**: Web application framework
- **Flask-SQLAlchemy**: Database ORM integration
- **Flask-Login**: User session management
- **Werkzeug**: Password hashing and WSGI utilities

## Infrastructure
- **PostgreSQL**: Production database with Docker containerization
- **Docker Support**: Complete containerization with docker-compose.yml
- **Cross-Platform**: Windows batch file and Linux shell script for easy deployment
- **Werkzeug ProxyFix**: WSGI middleware for proper request handling behind proxies

## Recent Changes (August 2025)
- Switched from dark theme to light theme for better readability
- Changed currency from USD ($) to Indian Rupee (₹) throughout the application
- Added complete Docker containerization support
- Created Windows (.bat) and Linux (.sh) startup scripts
- Fixed template errors and total calculation issues
- Updated all financial displays to use INR formatting
- **Migration to Replit Environment**: Successfully migrated from Replit Agent to Replit environment with PostgreSQL database and SQLite fallback
- **Data Backup & Restore System**: Added comprehensive backup and restore functionality with .erpbkp file format for complete data protection
- **PDF & Excel Export System**: Added professional reporting capabilities with PDF summaries and detailed Excel exports including multiple worksheets for comprehensive data analysis
- **Admin Security Enhancement**: Fixed backup/restore to preserve current admin credentials and never overwrite passwords during restore operations