import os
import logging
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from sqlalchemy.orm import DeclarativeBase
from werkzeug.middleware.proxy_fix import ProxyFix

# Configure logging
logging.basicConfig(level=logging.DEBUG)

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

# Create the app
app = Flask(__name__)
app.secret_key = os.environ.get("SESSION_SECRET", "dev-secret-change-in-production-replit-env")
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure the database
database_url = os.environ.get("DATABASE_URL")
# Fallback to SQLite if PostgreSQL connection issues
if database_url and database_url.startswith("postgresql://"):
    try:
        # Test the connection
        import psycopg2
        conn = psycopg2.connect(database_url)
        conn.close()
        app.config["SQLALCHEMY_DATABASE_URI"] = database_url
        logging.info("Using PostgreSQL database")
    except Exception as e:
        logging.warning(f"PostgreSQL connection failed: {e}. Falling back to SQLite.")
        app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///masjid_erp.db"
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///masjid_erp.db"
    logging.info("Using SQLite database")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
    "pool_timeout": 20,
    "max_overflow": 0,
}

# Initialize the app with the extension
db.init_app(app)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to access this page.'

@login_manager.user_loader
def load_user(user_id):
    from models import Admin
    return Admin.query.get(int(user_id))

# Register blueprints
from auth import auth
from routes import main
from backup import backup
from export import export

app.register_blueprint(auth)
app.register_blueprint(main)
app.register_blueprint(backup)
app.register_blueprint(export)

with app.app_context():
    # Import models to ensure tables are created
    import models  # noqa: F401
    from sqlalchemy import inspect
    
    # Check if tables exist before creating them
    inspector = inspect(db.engine)
    existing_tables = inspector.get_table_names()
    
    if not existing_tables or 'admin' not in existing_tables:
        try:
            db.create_all()
            logging.info("Database tables created successfully")
        except Exception as e:
            logging.warning(f"Database tables may already exist: {e}")
    else:
        logging.info("Database tables already exist, skipping creation")
    
    # Create default admin user if none exists
    from models import Admin
    from werkzeug.security import generate_password_hash
    
    try:
        if not Admin.query.first():
            admin = Admin(
                username='admin',
                password_hash=generate_password_hash('admin123')
            )
            db.session.add(admin)
            db.session.commit()
            logging.info("Default admin user created: username=admin, password=admin123")
        else:
            logging.info("Admin user already exists, skipping creation")
    except Exception as e:
        logging.warning(f"Error checking/creating admin user: {e}")
        db.session.rollback()
