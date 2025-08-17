import json
import os
from datetime import datetime, date
from flask import Blueprint, request, flash, redirect, url_for, send_file, render_template
from flask_login import login_required
from werkzeug.utils import secure_filename
from models import Admin, IncomeCategory, ExpenseCategory, ReceiptBook, Receipt, Expense
from app import db
from db_utils import safe_db_operation, batch_insert, clear_table_safe
import tempfile
import logging
from sqlalchemy import text

backup = Blueprint('backup', __name__)

def serialize_model(obj):
    """Convert SQLAlchemy model to dictionary"""
    result = {}
    for column in obj.__table__.columns:
        value = getattr(obj, column.name)
        if isinstance(value, datetime):
            result[column.name] = value.isoformat()
        elif isinstance(value, date):
            result[column.name] = value.isoformat()
        elif hasattr(value, '__float__'):
            result[column.name] = float(value)
        else:
            result[column.name] = value
    return result

@backup.route('/backup-restore')
@login_required
def backup_restore_page():
    """Display backup and restore options"""
    return render_template('backup_restore.html')

@backup.route('/create-backup')
@login_required
def create_backup():
    """Create a backup file of all data"""
    try:
        # Collect all data
        backup_data = {
            'timestamp': datetime.now().isoformat(),
            'version': '1.0',
            'data': {
                'admins': [serialize_model(admin) for admin in Admin.query.all()],
                'income_categories': [serialize_model(cat) for cat in IncomeCategory.query.all()],
                'expense_categories': [serialize_model(cat) for cat in ExpenseCategory.query.all()],
                'receipt_books': [serialize_model(book) for book in ReceiptBook.query.all()],
                'receipts': [serialize_model(receipt) for receipt in Receipt.query.all()],
                'expenses': [serialize_model(expense) for expense in Expense.query.all()]
            }
        }
        
        # Create temporary file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'masjid_backup_{timestamp}.erpbkp'
        
        # Create temp directory if it doesn't exist
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, filename)
        
        # Write backup data to file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(backup_data, f, indent=2, ensure_ascii=False)
        
        flash(f'Backup created successfully: {filename}', 'success')
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        flash(f'Error creating backup: {str(e)}', 'error')
        return redirect(url_for('backup.backup_restore_page'))

@backup.route('/restore-backup', methods=['POST'])
@login_required
def restore_backup():
    """Restore data from backup file"""
    try:
        if 'backup_file' not in request.files:
            flash('No file selected', 'error')
            return redirect(url_for('backup.backup_restore_page'))
        
        file = request.files['backup_file']
        if not file or file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('backup.backup_restore_page'))
        
        if not file.filename or not file.filename.endswith('.erpbkp'):
            flash('Invalid file format. Please select a .erpbkp file', 'error')
            return redirect(url_for('backup.backup_restore_page'))
        
        # Read and parse backup file
        file_content = file.read().decode('utf-8')
        backup_data = json.loads(file_content)
        
        # Validate backup structure
        if 'data' not in backup_data:
            flash('Invalid backup file format', 'error')
            return redirect(url_for('backup.backup_restore_page'))
        
        # Preserve current admin credentials (NEVER restore admin passwords)
        current_admin_data = None
        
        def get_current_admin():
            if Admin.query.count() > 0:
                current_admin = Admin.query.first()
                if current_admin:
                    return {
                        'id': current_admin.id,
                        'username': current_admin.username,
                        'password_hash': current_admin.password_hash
                    }
            return None
        
        current_admin_data = safe_db_operation(get_current_admin)
        
        # Clear tables in correct order (respecting foreign keys)
        logging.info("Clearing existing data (preserving current admin credentials)...")
        clear_table_safe(Receipt)
        clear_table_safe(Expense)
        clear_table_safe(ReceiptBook)
        clear_table_safe(IncomeCategory)
        clear_table_safe(ExpenseCategory)
        
        # Clear ALL admins (we'll restore current admin properly later)
        clear_table_safe(Admin)
        
        def commit_and_reset_sequences():
            db.session.commit()
            # Reset PostgreSQL sequences to avoid ID conflicts
            try:
                if 'postgresql' in str(db.engine.url):
                    # Reset sequences for all tables
                    sequence_reset_queries = [
                        "SELECT setval('admin_id_seq', 1, false);",
                        "SELECT setval('income_category_id_seq', 1, false);", 
                        "SELECT setval('expense_category_id_seq', 1, false);",
                        "SELECT setval('receipt_book_id_seq', 1, false);",
                        "SELECT setval('receipt_id_seq', 1, false);",
                        "SELECT setval('expense_id_seq', 1, false);"
                    ]
                    for query in sequence_reset_queries:
                        try:
                            db.session.execute(text(query))
                        except Exception as seq_error:
                            # Some sequences might not exist, continue with others
                            logging.warning(f"Could not reset sequence: {seq_error}")
                    db.session.commit()
                    logging.info("PostgreSQL sequences reset successfully")
            except Exception as e:
                logging.warning(f"Could not reset sequences: {e}")
            
        safe_db_operation(commit_and_reset_sequences)
        
        data = backup_data['data']
        
        # Restore data with robust error handling
        logging.info("Starting data restoration...")
        
        def process_income_categories():
            cat_data_list = []
            for cat_data in data.get('income_categories', []):
                processed_data = {}
                for key, value in cat_data.items():
                    if key == 'created_at' and value:
                        processed_data[key] = datetime.fromisoformat(value)
                    else:
                        processed_data[key] = value
                cat_data_list.append(processed_data)
            return cat_data_list
        
        def process_expense_categories():
            cat_data_list = []
            for cat_data in data.get('expense_categories', []):
                processed_data = {}
                for key, value in cat_data.items():
                    if key == 'created_at' and value:
                        processed_data[key] = datetime.fromisoformat(value)
                    else:
                        processed_data[key] = value
                cat_data_list.append(processed_data)
            return cat_data_list
        
        def process_receipt_books():
            book_data_list = []
            for book_data in data.get('receipt_books', []):
                processed_data = {}
                for key, value in book_data.items():
                    if key == 'created_at' and value:
                        processed_data[key] = datetime.fromisoformat(value)
                    else:
                        processed_data[key] = value
                book_data_list.append(processed_data)
            return book_data_list
        
        def process_receipts():
            receipt_data_list = []
            for receipt_data in data.get('receipts', []):
                processed_data = {}
                for key, value in receipt_data.items():
                    if key == 'created_at' and value:
                        processed_data[key] = datetime.fromisoformat(value)
                    elif key == 'date' and value:
                        processed_data[key] = datetime.fromisoformat(value).date()
                    else:
                        processed_data[key] = value
                receipt_data_list.append(processed_data)
            return receipt_data_list
        
        def process_expenses():
            expense_data_list = []
            for expense_data in data.get('expenses', []):
                processed_data = {}
                for key, value in expense_data.items():
                    if key == 'created_at' and value:
                        processed_data[key] = datetime.fromisoformat(value)
                    elif key == 'date' and value:
                        processed_data[key] = datetime.fromisoformat(value).date()
                    else:
                        processed_data[key] = value
                expense_data_list.append(processed_data)
            return expense_data_list
        
        # Process and restore data in batches
        income_cats = process_income_categories()
        if income_cats:
            batch_insert(IncomeCategory, income_cats)
            
        expense_cats = process_expense_categories()
        if expense_cats:
            batch_insert(ExpenseCategory, expense_cats)
            
        receipt_books = process_receipt_books()
        if receipt_books:
            batch_insert(ReceiptBook, receipt_books)
            
        receipts = process_receipts()
        if receipts:
            batch_insert(Receipt, receipts)
            
        expenses = process_expenses()
        if expenses:
            batch_insert(Expense, expenses)
        
        # Restore current admin with preserved credentials (NEVER change password)
        if current_admin_data:
            def restore_current_admin():
                current_admin = Admin()
                current_admin.id = current_admin_data['id']
                current_admin.username = current_admin_data['username']
                current_admin.password_hash = current_admin_data['password_hash']
                db.session.add(current_admin)
                db.session.flush()
                logging.info(f"Preserved current admin: {current_admin_data['username']}")
            
            safe_db_operation(restore_current_admin)
        
        # Final commit
        def final_commit():
            db.session.commit()
            logging.info("Data restoration completed successfully - admin credentials preserved")
            
        safe_db_operation(final_commit)
        
        flash('Backup restored successfully!', 'success')
        return redirect(url_for('main.dashboard'))
        
    except json.JSONDecodeError:
        flash('Invalid backup file format', 'error')
    except Exception as e:
        flash(f'Error restoring backup: {str(e)}', 'error')
        try:
            db.session.rollback()
        except:
            pass
        try:
            db.session.close()
        except:
            pass
    
    return redirect(url_for('backup.backup_restore_page'))