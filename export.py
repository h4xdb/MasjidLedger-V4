import os
import tempfile
from datetime import datetime, date
from flask import Blueprint, request, send_file, render_template, flash, redirect, url_for
from flask_login import login_required
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import pandas as pd
from models import IncomeCategory, ExpenseCategory, ReceiptBook, Receipt, Expense
from app import db
from sqlalchemy import func

export = Blueprint('export', __name__)

@export.route('/export-data')
@login_required
def export_data_page():
    """Display export options"""
    return render_template('export_data.html')

@export.route('/export-pdf')
@login_required
def export_pdf():
    """Export financial data to PDF"""
    try:
        # Create temporary file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'masjid_financial_report_{timestamp}.pdf'
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, filename)
        
        # Create PDF document
        doc = SimpleDocTemplate(filepath, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=1  # Center alignment
        )
        story.append(Paragraph("Masjid ERP Financial Report", title_style))
        story.append(Paragraph(f"Generated on: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", styles['Normal']))
        story.append(Spacer(1, 20))
        
        # Summary Statistics
        total_income = db.session.query(func.sum(Receipt.amount)).scalar() or 0
        total_expenses = db.session.query(func.sum(Expense.amount)).scalar() or 0
        balance = total_income - total_expenses
        
        summary_data = [
            ['Financial Summary', ''],
            ['Total Income', f'₹{total_income:,.2f}'],
            ['Total Expenses', f'₹{total_expenses:,.2f}'],
            ['Net Balance', f'₹{balance:,.2f}'],
        ]
        
        summary_table = Table(summary_data, colWidths=[3*inch, 2*inch])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        
        story.append(summary_table)
        story.append(Spacer(1, 20))
        
        # Income Categories
        story.append(Paragraph("Income Categories", styles['Heading2']))
        income_categories = IncomeCategory.query.all()
        if income_categories:
            income_data = [['Category', 'Total Receipts', 'Total Amount']]
            for category in income_categories:
                receipt_count = len(category.receipts)
                total_amount = sum(float(receipt.amount) for receipt in category.receipts)
                income_data.append([category.name, str(receipt_count), f'₹{total_amount:,.2f}'])
            
            income_table = Table(income_data, colWidths=[2.5*inch, 1.5*inch, 2*inch])
            income_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(income_table)
        else:
            story.append(Paragraph("No income categories found.", styles['Normal']))
        
        story.append(Spacer(1, 20))
        
        # Expense Categories
        story.append(Paragraph("Expense Categories", styles['Heading2']))
        expense_categories = ExpenseCategory.query.all()
        if expense_categories:
            expense_data = [['Category', 'Total Expenses', 'Total Amount']]
            for category in expense_categories:
                expense_count = len(category.expenses)
                total_amount = sum(float(expense.amount) for expense in category.expenses)
                expense_data.append([category.name, str(expense_count), f'₹{total_amount:,.2f}'])
            
            expense_table = Table(expense_data, colWidths=[2.5*inch, 1.5*inch, 2*inch])
            expense_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            story.append(expense_table)
        else:
            story.append(Paragraph("No expense categories found.", styles['Normal']))
        
        # Build PDF
        doc.build(story)
        
        flash(f'PDF report exported successfully: {filename}', 'success')
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        flash(f'Error exporting PDF: {str(e)}', 'error')
        return redirect(url_for('export.export_data_page'))

@export.route('/export-excel-audit')
@login_required
def export_excel_audit():
    """Export comprehensive audit data to Excel with individual receipt book sheets"""
    try:
        # Create temporary file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'masjid_comprehensive_audit_{timestamp}.xlsx'
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, filename)
        
        # Create Excel writer with multiple sheets
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            
            # 1. Audit Summary Sheet
            total_income = db.session.query(func.sum(Receipt.amount)).scalar() or 0
            total_expenses = db.session.query(func.sum(Expense.amount)).scalar() or 0
            balance = total_income - total_expenses
            receipt_count = Receipt.query.count()
            expense_count = Expense.query.count()
            
            audit_summary = {
                'Audit Report Summary': [''],
                'Generated Date': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
                'Report Period': ['All Time'],
                '': [''],
                'Financial Summary': [''],
                'Total Income (₹)': [float(total_income)],
                'Total Expenses (₹)': [float(total_expenses)],
                'Net Balance (₹)': [float(balance)],
                'Total Receipts Count': [receipt_count],
                'Total Expenses Count': [expense_count],
                'Active Receipt Books': [ReceiptBook.query.count()],
                'Income Categories': [IncomeCategory.query.count()],
                'Expense Categories': [ExpenseCategory.query.count()]
            }
            audit_df = pd.DataFrame(audit_summary)
            audit_df.to_excel(writer, sheet_name='Audit Summary', index=False)
            
            # 2. Complete Receipts Register
            receipts = Receipt.query.order_by(Receipt.date.asc(), Receipt.created_at.asc()).all()
            if receipts:
                receipt_audit_data = []
                running_balance = 0
                for receipt in receipts:
                    amount = float(receipt.amount)
                    running_balance += amount
                    receipt_audit_data.append({
                        'Transaction ID': f'RCP-{receipt.id:06d}',
                        'Date': receipt.date.strftime('%Y-%m-%d') if receipt.date else '',
                        'Receipt Number': receipt.receipt_number,
                        'Amount (₹)': amount,
                        'Running Balance (₹)': running_balance,
                        'Description': receipt.description or '',
                        'Income Category': receipt.income_category.name if receipt.income_category else '',
                        'Receipt Book': receipt.receipt_book.book_name if receipt.receipt_book else '',
                        'Book Number': receipt.receipt_book.book_number if receipt.receipt_book else '',
                        'Entry Created Date': receipt.created_at.strftime('%Y-%m-%d %H:%M:%S') if receipt.created_at else '',
                        'Category ID': receipt.category_id,
                        'Book ID': receipt.book_id,
                        'Verification Status': 'Valid' if receipt.receipt_number and receipt.amount > 0 else 'Review Required'
                    })
                
                receipts_audit_df = pd.DataFrame(receipt_audit_data)
                receipts_audit_df.to_excel(writer, sheet_name='Receipts Register', index=False)
            
            # 3. Complete Expenses Register
            expenses = Expense.query.order_by(Expense.date.asc(), Expense.created_at.asc()).all()
            if expenses:
                expense_audit_data = []
                running_expense_total = 0
                for expense in expenses:
                    amount = float(expense.amount)
                    running_expense_total += amount
                    expense_audit_data.append({
                        'Transaction ID': f'EXP-{expense.id:06d}',
                        'Date': expense.date.strftime('%Y-%m-%d') if expense.date else '',
                        'Amount (₹)': amount,
                        'Running Total (₹)': running_expense_total,
                        'Description': expense.description or '',
                        'Expense Category': expense.expense_category.name if expense.expense_category else '',
                        'Entry Created Date': expense.created_at.strftime('%Y-%m-%d %H:%M:%S') if expense.created_at else '',
                        'Category ID': expense.category_id,
                        'Verification Status': 'Valid' if expense.description and expense.amount > 0 else 'Review Required'
                    })
                
                expenses_audit_df = pd.DataFrame(expense_audit_data)
                expenses_audit_df.to_excel(writer, sheet_name='Expenses Register', index=False)
            
            # 4. Individual Receipt Book Sheets with Complete Details
            receipt_books = ReceiptBook.query.all()
            books_summary_data = []
            
            for book in receipt_books:
                receipts_in_book = Receipt.query.filter_by(book_id=book.id).order_by(Receipt.receipt_number.asc()).all()
                total_amount = sum(float(receipt.amount) for receipt in receipts_in_book)
                used_numbers = [r.receipt_number for r in receipts_in_book if r.receipt_number]
                missing_numbers = []
                
                # Calculate missing numbers in sequence
                if used_numbers:
                    min_used = min(used_numbers)
                    max_used = max(used_numbers)
                    expected_range = set(range(min_used, max_used + 1))
                    missing_numbers = sorted(list(expected_range - set(used_numbers)))
                
                # Create individual sheet for each receipt book
                if receipts_in_book:
                    book_receipts_data = []
                    running_total = 0
                    
                    for receipt in receipts_in_book:
                        amount = float(receipt.amount)
                        running_total += amount
                        book_receipts_data.append({
                            'Receipt Number': receipt.receipt_number,
                            'Date': receipt.date.strftime('%Y-%m-%d') if receipt.date else '',
                            'Amount (₹)': amount,
                            'Running Total (₹)': running_total,
                            'Description': receipt.description or '',
                            'Income Category': receipt.income_category.name if receipt.income_category else '',
                            'Entry Created': receipt.created_at.strftime('%Y-%m-%d %H:%M:%S') if receipt.created_at else '',
                            'Transaction ID': f'RCP-{receipt.id:06d}',
                            'Status': 'Valid' if receipt.receipt_number and receipt.amount > 0 else 'Review Required'
                        })
                    
                    # Create sheet name (limit to 31 characters for Excel)
                    sheet_name = f"Book_{book.book_number}_{book.book_name}"[:31]
                    book_df = pd.DataFrame(book_receipts_data)
                    book_df.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # Add book summary at the top
                    workbook = writer.book
                    worksheet = writer.sheets[sheet_name]
                    
                    # Insert book summary rows at the top
                    worksheet.insert_rows(1, 8)
                    worksheet['A1'] = f'Receipt Book: {book.book_name}'
                    worksheet['A2'] = f'Book Number: {book.book_number}'
                    worksheet['A3'] = f'Range: {book.starting_number} - {book.ending_number}'
                    worksheet['A4'] = f'Current Number: {book.current_number}'
                    worksheet['A5'] = f'Total Receipts: {len(receipts_in_book)}'
                    worksheet['A6'] = f'Total Amount: ₹{total_amount:,.2f}'
                    worksheet['A7'] = f'Missing Numbers: {", ".join(map(str, missing_numbers[:20]))}'
                    worksheet['A8'] = '--- Receipt Details Below ---'
                
                # Add to summary data
                books_summary_data.append({
                    'Book ID': book.id,
                    'Book Number': book.book_number,
                    'Book Name': book.book_name,
                    'Starting Number': book.starting_number,
                    'Ending Number': book.ending_number,
                    'Current Number': book.current_number,
                    'Allocated Range': f'{book.starting_number}-{book.ending_number}',
                    'Total Capacity': book.ending_number - book.starting_number + 1,
                    'Receipts Issued': len(receipts_in_book),
                    'Remaining Capacity': book.ending_number - book.current_number,
                    'Total Amount (₹)': total_amount,
                    'Missing Count': len(missing_numbers),
                    'Missing Numbers (First 10)': ', '.join(map(str, missing_numbers[:10])),
                    'Book Status': 'Active' if book.current_number <= book.ending_number else 'Exhausted',
                    'Created Date': book.created_at.strftime('%Y-%m-%d') if book.created_at else '',
                    'Audit Notes': f'Used: {len(used_numbers)}, Missing: {len(missing_numbers)}, Sheet: Book_{book.book_number}_{book.book_name}'[:100]
                })
            
            if books_summary_data:
                books_summary_df = pd.DataFrame(books_summary_data)
                books_summary_df.to_excel(writer, sheet_name='Receipt Books Summary', index=False)
            
            # 5. Individual Expense Category Sheets with Complete Details
            expense_cats = ExpenseCategory.query.all()
            expense_categories_summary = []
            
            for cat in expense_cats:
                expenses_in_cat = Expense.query.filter_by(category_id=cat.id).order_by(Expense.date.asc()).all()
                total_amount = sum(float(expense.amount) for expense in expenses_in_cat)
                
                # Create individual sheet for each expense category
                if expenses_in_cat:
                    cat_expenses_data = []
                    running_total = 0
                    
                    for expense in expenses_in_cat:
                        amount = float(expense.amount)
                        running_total += amount
                        cat_expenses_data.append({
                            'Date': expense.date.strftime('%Y-%m-%d') if expense.date else '',
                            'Amount (₹)': amount,
                            'Running Total (₹)': running_total,
                            'Description': expense.description or '',
                            'Entry Created': expense.created_at.strftime('%Y-%m-%d %H:%M:%S') if expense.created_at else '',
                            'Transaction ID': f'EXP-{expense.id:06d}',
                            'Status': 'Valid' if expense.description and expense.amount > 0 else 'Review Required'
                        })
                    
                    # Create sheet name for expense category
                    sheet_name = f"Exp_{cat.name.replace(' ', '_')}"[:31]
                    cat_df = pd.DataFrame(cat_expenses_data)
                    cat_df.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # Add category summary at the top
                    workbook = writer.book
                    worksheet = writer.sheets[sheet_name]
                    
                    # Insert category summary rows at the top
                    worksheet.insert_rows(1, 6)
                    worksheet['A1'] = f'Expense Category: {cat.name}'
                    worksheet['A2'] = f'Description: {cat.description or "N/A"}'
                    worksheet['A3'] = f'Total Expenses: {len(expenses_in_cat)}'
                    worksheet['A4'] = f'Total Amount: ₹{total_amount:,.2f}'
                    worksheet['A5'] = f'Average Amount: ₹{total_amount/len(expenses_in_cat):,.2f}' if expenses_in_cat else 'Average Amount: ₹0.00'
                    worksheet['A6'] = '--- Expense Details Below ---'
                
                # Add to expense categories summary
                expense_categories_summary.append({
                    'Category ID': cat.id,
                    'Category Name': cat.name,
                    'Description': cat.description or '',
                    'Expense Count': len(expenses_in_cat),
                    'Total Amount (₹)': total_amount,
                    'Average Amount (₹)': total_amount / len(expenses_in_cat) if expenses_in_cat else 0,
                    'Created Date': cat.created_at.strftime('%Y-%m-%d') if cat.created_at else '',
                    'Status': 'Active' if expenses_in_cat else 'Inactive',
                    'Sheet Reference': f"Exp_{cat.name.replace(' ', '_')}"[:31] if expenses_in_cat else 'No Data'
                })
            
            # 6. Income Categories Analysis with Individual Sheets
            income_cats = IncomeCategory.query.all()
            income_categories_summary = []
            
            for cat in income_cats:
                receipts_in_cat = Receipt.query.filter_by(category_id=cat.id).order_by(Receipt.date.asc()).all()
                total_amount = sum(float(receipt.amount) for receipt in receipts_in_cat)
                
                # Create individual sheet for each income category
                if receipts_in_cat:
                    cat_receipts_data = []
                    running_total = 0
                    
                    for receipt in receipts_in_cat:
                        amount = float(receipt.amount)
                        running_total += amount
                        cat_receipts_data.append({
                            'Receipt Number': receipt.receipt_number,
                            'Date': receipt.date.strftime('%Y-%m-%d') if receipt.date else '',
                            'Amount (₹)': amount,
                            'Running Total (₹)': running_total,
                            'Description': receipt.description or '',
                            'Receipt Book': receipt.receipt_book.book_name if receipt.receipt_book else '',
                            'Entry Created': receipt.created_at.strftime('%Y-%m-%d %H:%M:%S') if receipt.created_at else '',
                            'Transaction ID': f'RCP-{receipt.id:06d}',
                            'Status': 'Valid' if receipt.receipt_number and receipt.amount > 0 else 'Review Required'
                        })
                    
                    # Create sheet name for income category
                    sheet_name = f"Inc_{cat.name.replace(' ', '_')}"[:31]
                    cat_df = pd.DataFrame(cat_receipts_data)
                    cat_df.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # Add category summary at the top
                    workbook = writer.book
                    worksheet = writer.sheets[sheet_name]
                    
                    # Insert category summary rows at the top
                    worksheet.insert_rows(1, 6)
                    worksheet['A1'] = f'Income Category: {cat.name}'
                    worksheet['A2'] = f'Description: {cat.description or "N/A"}'
                    worksheet['A3'] = f'Total Receipts: {len(receipts_in_cat)}'
                    worksheet['A4'] = f'Total Amount: ₹{total_amount:,.2f}'
                    worksheet['A5'] = f'Average Amount: ₹{total_amount/len(receipts_in_cat):,.2f}' if receipts_in_cat else 'Average Amount: ₹0.00'
                    worksheet['A6'] = '--- Receipt Details Below ---'
                
                # Add to income categories summary
                income_categories_summary.append({
                    'Category ID': cat.id,
                    'Category Name': cat.name,
                    'Description': cat.description or '',
                    'Receipt Count': len(receipts_in_cat),
                    'Total Amount (₹)': total_amount,
                    'Average Amount (₹)': total_amount / len(receipts_in_cat) if receipts_in_cat else 0,
                    'Created Date': cat.created_at.strftime('%Y-%m-%d') if cat.created_at else '',
                    'Status': 'Active' if receipts_in_cat else 'Inactive',
                    'Sheet Reference': f"Inc_{cat.name.replace(' ', '_')}"[:31] if receipts_in_cat else 'No Data'
                })
            
            # Create combined categories summary
            if income_categories_summary or expense_categories_summary:
                all_categories_data = []
                
                for cat in income_categories_summary:
                    all_categories_data.append({
                        'Type': 'Income',
                        'Category ID': cat['Category ID'],
                        'Category Name': cat['Category Name'],
                        'Description': cat['Description'],
                        'Transaction Count': cat['Receipt Count'],
                        'Total Amount (₹)': cat['Total Amount (₹)'],
                        'Average Amount (₹)': cat['Average Amount (₹)'],
                        'Status': cat['Status'],
                        'Sheet Reference': cat['Sheet Reference']
                    })
                
                for cat in expense_categories_summary:
                    all_categories_data.append({
                        'Type': 'Expense',
                        'Category ID': cat['Category ID'],
                        'Category Name': cat['Category Name'],
                        'Description': cat['Description'],
                        'Transaction Count': cat['Expense Count'],
                        'Total Amount (₹)': cat['Total Amount (₹)'],
                        'Average Amount (₹)': cat['Average Amount (₹)'],
                        'Status': cat['Status'],
                        'Sheet Reference': cat['Sheet Reference']
                    })
                
                categories_df = pd.DataFrame(all_categories_data)
                categories_df.to_excel(writer, sheet_name='Categories Summary', index=False)
            
            # 7. Monthly Summary for Audit
            monthly_data = []
            
            # Get all receipts and expenses with dates
            receipt_dates = [(r.date, float(r.amount)) for r in receipts if r.date]
            expense_dates = [(e.date, float(e.amount)) for e in expenses if e.date]
            
            # Group by month
            monthly_income = {}
            monthly_expenses = {}
            
            for date_val, amount in receipt_dates:
                month_key = date_val.strftime('%Y-%m')
                monthly_income[month_key] = monthly_income.get(month_key, 0) + amount
            
            for date_val, amount in expense_dates:
                month_key = date_val.strftime('%Y-%m')
                monthly_expenses[month_key] = monthly_expenses.get(month_key, 0) + amount
            
            all_months = set(list(monthly_income.keys()) + list(monthly_expenses.keys()))
            
            for month in sorted(all_months):
                income = monthly_income.get(month, 0)
                expense = monthly_expenses.get(month, 0)
                net = income - expense
                
                monthly_data.append({
                    'Month': month,
                    'Total Income (₹)': income,
                    'Total Expenses (₹)': expense,
                    'Net Amount (₹)': net,
                    'Receipt Count': len([r for r in receipts if r.date and r.date.strftime('%Y-%m') == month]),
                    'Expense Count': len([e for e in expenses if e.date and e.date.strftime('%Y-%m') == month])
                })
            
            if monthly_data:
                monthly_df = pd.DataFrame(monthly_data)
                monthly_df.to_excel(writer, sheet_name='Monthly Analysis', index=False)
            
            # 8. Data Validation & Anomalies
            validation_data = []
            
            # Check for potential issues
            duplicate_receipts = db.session.query(Receipt.receipt_number, Receipt.book_id, func.count(Receipt.id)).group_by(Receipt.receipt_number, Receipt.book_id).having(func.count(Receipt.id) > 1).all()
            
            for dup in duplicate_receipts:
                validation_data.append({
                    'Issue Type': 'Duplicate Receipt Number',
                    'Description': f'Receipt number {dup[0]} appears {dup[2]} times in book ID {dup[1]}',
                    'Severity': 'High',
                    'Recommendation': 'Review and correct duplicate entries'
                })
            
            # Check for missing receipt numbers in sequence
            for book in receipt_books:
                receipts_in_book = Receipt.query.filter_by(book_id=book.id).order_by(Receipt.receipt_number).all()
                if receipts_in_book:
                    numbers = [r.receipt_number for r in receipts_in_book]
                    for i in range(len(numbers) - 1):
                        if numbers[i+1] - numbers[i] > 1:
                            validation_data.append({
                                'Issue Type': 'Missing Receipt Numbers',
                                'Description': f'Gap in receipt sequence in book {book.book_name}: {numbers[i]} to {numbers[i+1]}',
                                'Severity': 'Medium',
                                'Recommendation': 'Verify if receipts were cancelled or investigate missing entries'
                            })
            
            # Check for zero amount transactions
            zero_receipts = Receipt.query.filter_by(amount=0).count()
            zero_expenses = Expense.query.filter_by(amount=0).count()
            
            if zero_receipts > 0:
                validation_data.append({
                    'Issue Type': 'Zero Amount Receipts',
                    'Description': f'{zero_receipts} receipts with zero amount found',
                    'Severity': 'Medium',
                    'Recommendation': 'Review zero amount entries for validity'
                })
            
            if zero_expenses > 0:
                validation_data.append({
                    'Issue Type': 'Zero Amount Expenses',
                    'Description': f'{zero_expenses} expenses with zero amount found',
                    'Severity': 'Medium',
                    'Recommendation': 'Review zero amount entries for validity'
                })
            
            # Add summary if no issues found
            if not validation_data:
                validation_data.append({
                    'Issue Type': 'No Issues Found',
                    'Description': 'All basic validation checks passed',
                    'Severity': 'Info',
                    'Recommendation': 'Continue regular monitoring'
                })
            
            validation_df = pd.DataFrame(validation_data)
            validation_df.to_excel(writer, sheet_name='Data Validation', index=False)
        
        flash(f'Comprehensive audit Excel with individual sheets exported: {filename}', 'success')
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        flash(f'Error exporting audit Excel: {str(e)}', 'error')
        return redirect(url_for('export.export_data_page'))

@export.route('/export-excel')
@login_required
def export_excel():
    """Export financial data to Excel"""
    try:
        # Create temporary file
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'masjid_financial_data_{timestamp}.xlsx'
        temp_dir = tempfile.gettempdir()
        filepath = os.path.join(temp_dir, filename)
        
        # Create Excel writer
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            
            # Summary Sheet
            total_income = db.session.query(func.sum(Receipt.amount)).scalar() or 0
            total_expenses = db.session.query(func.sum(Expense.amount)).scalar() or 0
            balance = total_income - total_expenses
            
            summary_data = {
                'Metric': ['Total Income', 'Total Expenses', 'Net Balance'],
                'Amount (₹)': [float(total_income), float(total_expenses), float(balance)]
            }
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            # Income Categories Sheet
            income_categories = IncomeCategory.query.all()
            if income_categories:
                income_data = []
                for category in income_categories:
                    receipt_count = len(category.receipts)
                    total_amount = sum(float(receipt.amount) for receipt in category.receipts)
                    income_data.append({
                        'Category': category.name,
                        'Description': category.description or '',
                        'Total Receipts': receipt_count,
                        'Total Amount (₹)': total_amount,
                        'Created Date': category.created_at.strftime('%Y-%m-%d') if category.created_at else ''
                    })
                
                income_df = pd.DataFrame(income_data)
                income_df.to_excel(writer, sheet_name='Income Categories', index=False)
            
            # Expense Categories Sheet
            expense_categories = ExpenseCategory.query.all()
            if expense_categories:
                expense_data = []
                for category in expense_categories:
                    expense_count = len(category.expenses)
                    total_amount = sum(float(expense.amount) for expense in category.expenses)
                    expense_data.append({
                        'Category': category.name,
                        'Description': category.description or '',
                        'Total Expenses': expense_count,
                        'Total Amount (₹)': total_amount,
                        'Created Date': category.created_at.strftime('%Y-%m-%d') if category.created_at else ''
                    })
                
                expense_df = pd.DataFrame(expense_data)
                expense_df.to_excel(writer, sheet_name='Expense Categories', index=False)
            
            # Receipt Books Sheet
            receipt_books = ReceiptBook.query.all()
            if receipt_books:
                book_data = []
                for book in receipt_books:
                    total_amount = sum(float(receipt.amount) for receipt in book.receipts)
                    book_data.append({
                        'Book Number': book.book_number,
                        'Book Name': book.book_name,
                        'Starting Number': book.starting_number,
                        'Ending Number': book.ending_number,
                        'Current Number': book.current_number,
                        'Total Receipts': len(book.receipts),
                        'Total Amount (₹)': total_amount,
                        'Created Date': book.created_at.strftime('%Y-%m-%d') if book.created_at else ''
                    })
                
                books_df = pd.DataFrame(book_data)
                books_df.to_excel(writer, sheet_name='Receipt Books', index=False)
            
            # All Receipts Sheet
            receipts = Receipt.query.all()
            if receipts:
                receipt_data = []
                for receipt in receipts:
                    receipt_data.append({
                        'Receipt Number': receipt.receipt_number,
                        'Amount (₹)': float(receipt.amount),
                        'Date': receipt.date.strftime('%Y-%m-%d') if receipt.date else '',
                        'Description': receipt.description or '',
                        'Category': receipt.income_category.name if receipt.income_category else '',
                        'Book': receipt.receipt_book.book_name if receipt.receipt_book else '',
                        'Created Date': receipt.created_at.strftime('%Y-%m-%d') if receipt.created_at else ''
                    })
                
                receipts_df = pd.DataFrame(receipt_data)
                receipts_df.to_excel(writer, sheet_name='All Receipts', index=False)
            
            # All Expenses Sheet
            expenses = Expense.query.all()
            if expenses:
                expense_data = []
                for expense in expenses:
                    expense_data.append({
                        'Amount (₹)': float(expense.amount),
                        'Date': expense.date.strftime('%Y-%m-%d') if expense.date else '',
                        'Description': expense.description or '',
                        'Category': expense.expense_category.name if expense.expense_category else '',
                        'Created Date': expense.created_at.strftime('%Y-%m-%d') if expense.created_at else ''
                    })
                
                expenses_df = pd.DataFrame(expense_data)
                expenses_df.to_excel(writer, sheet_name='All Expenses', index=False)
        
        flash(f'Excel file exported successfully: {filename}', 'success')
        return send_file(filepath, as_attachment=True, download_name=filename)
        
    except Exception as e:
        flash(f'Error exporting Excel: {str(e)}', 'error')
        return redirect(url_for('export.export_data_page'))