from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required
from sqlalchemy import func
from datetime import datetime
from models import IncomeCategory, ExpenseCategory, ReceiptBook, Receipt, Expense
from app import app, db

main = Blueprint('main', __name__)

@main.route('/')
@login_required
def dashboard():
    # Get summary statistics
    total_income = db.session.query(func.sum(Receipt.amount)).scalar() or 0
    total_expenses = db.session.query(func.sum(Expense.amount)).scalar() or 0
    total_receipts = Receipt.query.count()
    active_books = ReceiptBook.query.count()
    
    # Get recent transactions
    recent_receipts = Receipt.query.order_by(Receipt.created_at.desc()).limit(5).all()
    recent_expenses = Expense.query.order_by(Expense.created_at.desc()).limit(5).all()
    
    return render_template('dashboard.html', 
                         total_income=total_income,
                         total_expenses=total_expenses,
                         balance=total_income - total_expenses,
                         total_receipts=total_receipts,
                         active_books=active_books,
                         recent_receipts=recent_receipts,
                         recent_expenses=recent_expenses)

# Income Categories Routes
@main.route('/income-categories')
@login_required
def income_categories():
    categories = IncomeCategory.query.all()
    return render_template('income_categories.html', categories=categories)

@main.route('/income-categories/add', methods=['POST'])
@login_required
def add_income_category():
    name = request.form['name']
    description = request.form.get('description', '')
    
    category = IncomeCategory(name=name, description=description)
    db.session.add(category)
    db.session.commit()
    
    flash('Income category added successfully', 'success')
    return redirect(url_for('main.income_categories'))

@main.route('/income-categories/delete/<int:id>')
@login_required
def delete_income_category(id):
    category = IncomeCategory.query.get_or_404(id)
    
    # Check if category has receipts
    if category.receipts:
        flash('Cannot delete category with existing receipts', 'error')
    else:
        db.session.delete(category)
        db.session.commit()
        flash('Income category deleted successfully', 'success')
    
    return redirect(url_for('main.income_categories'))

# Expense Categories Routes
@main.route('/expense-categories')
@login_required
def expense_categories():
    categories = ExpenseCategory.query.all()
    return render_template('expense_categories.html', categories=categories)

@main.route('/expense-categories/add', methods=['POST'])
@login_required
def add_expense_category():
    name = request.form['name']
    description = request.form.get('description', '')
    
    category = ExpenseCategory(name=name, description=description)
    db.session.add(category)
    db.session.commit()
    
    flash('Expense category added successfully', 'success')
    return redirect(url_for('main.expense_categories'))

@main.route('/expense-categories/delete/<int:id>')
@login_required
def delete_expense_category(id):
    category = ExpenseCategory.query.get_or_404(id)
    
    # Check if category has expenses
    if category.expenses:
        flash('Cannot delete category with existing expenses', 'error')
    else:
        db.session.delete(category)
        db.session.commit()
        flash('Expense category deleted successfully', 'success')
    
    return redirect(url_for('main.expense_categories'))

# Receipt Books Routes
@main.route('/receipt-books')
@login_required
def receipt_books():
    books = ReceiptBook.query.all()
    return render_template('receipt_books.html', books=books)

@main.route('/receipt-books/add', methods=['POST'])
@login_required
def add_receipt_book():
    book_number = request.form['book_number']
    book_name = request.form['book_name']
    starting_number = int(request.form['starting_number'])
    ending_number = int(request.form['ending_number'])
    
    # Check if book number already exists
    existing_book = ReceiptBook.query.filter_by(book_number=book_number).first()
    if existing_book:
        flash('Book number already exists', 'error')
        return redirect(url_for('main.receipt_books'))
    
    book = ReceiptBook(
        book_number=book_number,
        book_name=book_name,
        starting_number=starting_number,
        ending_number=ending_number,
        current_number=starting_number
    )
    db.session.add(book)
    db.session.commit()
    
    flash('Receipt book added successfully', 'success')
    return redirect(url_for('main.receipt_books'))

@main.route('/receipt-books/delete/<int:id>')
@login_required
def delete_receipt_book(id):
    book = ReceiptBook.query.get_or_404(id)
    
    # Check if book has receipts
    if book.receipts:
        flash('Cannot delete book with existing receipts', 'error')
    else:
        db.session.delete(book)
        db.session.commit()
        flash('Receipt book deleted successfully', 'success')
    
    return redirect(url_for('main.receipt_books'))

# Receipts Routes
@main.route('/receipts')
@login_required
def receipts():
    books = ReceiptBook.query.all()
    return render_template('receipts.html', books=books)

@main.route('/receipts/book/<int:book_id>')
@login_required
def receipt_form(book_id):
    book = ReceiptBook.query.get_or_404(book_id)
    categories = IncomeCategory.query.all()
    
    # Get receipts for this book
    book_receipts = Receipt.query.filter_by(book_id=book_id).order_by(Receipt.receipt_number.desc()).all()
    
    return render_template('receipt_form.html', book=book, categories=categories, receipts=book_receipts)

@main.route('/receipts/add', methods=['GET'])
@login_required
def receipts_add_redirect():
    """Redirect to receipt books page for adding receipts"""
    flash('Please select a receipt book first to add receipts', 'info')
    return redirect(url_for('main.receipt_books'))

@main.route('/receipts/add', methods=['POST'])
@login_required
def add_receipt():
    book_id = int(request.form['book_id'])
    receipt_number = int(request.form['receipt_number'])
    amount = float(request.form['amount'])
    category_id = int(request.form['category_id'])
    date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
    description = request.form.get('description', '')
    
    book = ReceiptBook.query.get_or_404(book_id)
    
    # Check if receipt number is within book range
    if receipt_number < book.starting_number or receipt_number > book.ending_number:
        flash(f'Receipt number must be between {book.starting_number} and {book.ending_number}', 'error')
        return redirect(url_for('main.receipt_form', book_id=book_id))
    
    # Check if receipt number already exists for this book
    existing_receipt = Receipt.query.filter_by(book_id=book_id, receipt_number=receipt_number).first()
    if existing_receipt:
        flash('Receipt number already exists for this book', 'error')
        return redirect(url_for('main.receipt_form', book_id=book_id))
    
    receipt = Receipt(
        receipt_number=receipt_number,
        amount=amount,
        category_id=category_id,
        book_id=book_id,
        date=date,
        description=description
    )
    db.session.add(receipt)
    
    # Update book's current number if this receipt number is higher
    if receipt_number >= book.current_number:
        book.current_number = receipt_number + 1
    
    db.session.commit()
    
    flash('Receipt added successfully', 'success')
    return redirect(url_for('main.receipt_form', book_id=book_id))

# Expenses Routes
@main.route('/expenses')
@login_required
def expenses():
    expenses_list = Expense.query.order_by(Expense.date.desc()).all()
    categories = ExpenseCategory.query.all()
    return render_template('expenses.html', expenses=expenses_list, categories=categories)

@main.route('/expenses/add', methods=['POST'])
@login_required
def add_expense():
    amount = float(request.form['amount'])
    category_id = int(request.form['category_id'])
    date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
    description = request.form['description']
    
    expense = Expense(
        amount=amount,
        category_id=category_id,
        date=date,
        description=description
    )
    db.session.add(expense)
    db.session.commit()
    
    flash('Expense added successfully', 'success')
    return redirect(url_for('main.expenses'))

@main.route('/expenses/delete/<int:id>')
@login_required
def delete_expense(id):
    expense = Expense.query.get_or_404(id)
    db.session.delete(expense)
    db.session.commit()
    
    flash('Expense deleted successfully', 'success')
    return redirect(url_for('main.expenses'))

# Information/Search Routes
@main.route('/information')
@login_required
def information():
    search_query = request.args.get('search', '')
    category_filter = request.args.get('category', '')
    transaction_type = request.args.get('type', 'receipts')  # receipts or expenses
    
    if transaction_type == 'receipts':
        query = Receipt.query.join(IncomeCategory).join(ReceiptBook)
        
        if search_query:
            query = query.filter(
                Receipt.description.contains(search_query) |
                IncomeCategory.name.contains(search_query) |
                ReceiptBook.book_number.contains(search_query)
            )
        
        if category_filter:
            query = query.filter(Receipt.category_id == category_filter)
        
        transactions = query.order_by(Receipt.date.desc()).all()
        categories = IncomeCategory.query.all()
        total_amount = sum(t.amount for t in transactions)
        
    else:  # expenses
        query = Expense.query.join(ExpenseCategory)
        
        if search_query:
            query = query.filter(
                Expense.description.contains(search_query) |
                ExpenseCategory.name.contains(search_query)
            )
        
        if category_filter:
            query = query.filter(Expense.category_id == category_filter)
        
        transactions = query.order_by(Expense.date.desc()).all()
        categories = ExpenseCategory.query.all()
        total_amount = sum(t.amount for t in transactions)
    
    return render_template('information.html', 
                         transactions=transactions,
                         categories=categories,
                         total_amount=total_amount,
                         search_query=search_query,
                         category_filter=category_filter,
                         transaction_type=transaction_type)

# Register blueprint
# Note: Blueprint registration moved to app.py
