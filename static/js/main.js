// Main JavaScript for Masjid ERP System

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-dismiss alerts after 5 seconds
    setTimeout(function() {
        var alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert) {
            var bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        });
    }, 5000);

    // Form validation
    var forms = document.querySelectorAll('.needs-validation');
    Array.prototype.slice.call(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });

    // Receipt number validation
    var receiptNumberInput = document.getElementById('receipt_number');
    if (receiptNumberInput) {
        receiptNumberInput.addEventListener('change', function() {
            var min = parseInt(this.getAttribute('min'));
            var max = parseInt(this.getAttribute('max'));
            var value = parseInt(this.value);
            
            if (value < min || value > max) {
                this.setCustomValidity('Receipt number must be between ' + min + ' and ' + max);
                this.classList.add('is-invalid');
            } else {
                this.setCustomValidity('');
                this.classList.remove('is-invalid');
                this.classList.add('is-valid');
            }
        });
    }

    // Ending number validation for receipt books
    var startingNumberInput = document.getElementById('starting_number');
    var endingNumberInput = document.getElementById('ending_number');
    
    if (startingNumberInput && endingNumberInput) {
        function validateNumberRange() {
            var start = parseInt(startingNumberInput.value);
            var end = parseInt(endingNumberInput.value);
            
            if (start && end && end <= start) {
                endingNumberInput.setCustomValidity('Ending number must be greater than starting number');
                endingNumberInput.classList.add('is-invalid');
            } else {
                endingNumberInput.setCustomValidity('');
                endingNumberInput.classList.remove('is-invalid');
                if (end > start) {
                    endingNumberInput.classList.add('is-valid');
                }
            }
        }
        
        startingNumberInput.addEventListener('change', validateNumberRange);
        endingNumberInput.addEventListener('change', validateNumberRange);
    }

    // Amount formatting
    var amountInputs = document.querySelectorAll('input[type="number"][step="0.01"]');
    amountInputs.forEach(function(input) {
        input.addEventListener('blur', function() {
            if (this.value) {
                var value = parseFloat(this.value);
                this.value = value.toFixed(2);
            }
        });
    });

    // Search form auto-submit on select change
    var searchSelects = document.querySelectorAll('select[onchange*="submit"]');
    searchSelects.forEach(function(select) {
        select.addEventListener('change', function() {
            // Add a small delay to show the loading state
            this.classList.add('loading');
            setTimeout(() => {
                this.form.submit();
            }, 100);
        });
    });

    // Confirmation dialogs
    var deleteLinks = document.querySelectorAll('a[onclick*="confirm"]');
    deleteLinks.forEach(function(link) {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            var message = this.getAttribute('onclick').match(/confirm\('([^']+)'\)/)[1];
            if (confirm(message)) {
                window.location.href = this.href;
            }
        });
        // Remove the inline onclick handler
        link.removeAttribute('onclick');
    });

    // Print functionality
    function printTable(tableId) {
        var printWindow = window.open('', '_blank');
        var table = document.getElementById(tableId);
        
        if (table) {
            printWindow.document.write('<html><head><title>Print</title>');
            printWindow.document.write('<style>table { border-collapse: collapse; width: 100%; }');
            printWindow.document.write('th, td { border: 1px solid #000; padding: 8px; text-align: left; }');
            printWindow.document.write('th { background-color: #f2f2f2; }</style></head><body>');
            printWindow.document.write(table.outerHTML);
            printWindow.document.write('</body></html>');
            printWindow.document.close();
            printWindow.print();
        }
    }

    // Add print buttons where needed
    var tables = document.querySelectorAll('.table-responsive table');
    tables.forEach(function(table) {
        if (table.id) {
            var printBtn = document.createElement('button');
            printBtn.className = 'btn btn-outline-secondary btn-sm ms-2';
            printBtn.innerHTML = '<i class="fas fa-print"></i> Print';
            printBtn.addEventListener('click', function() {
                printTable(table.id);
            });
            
            var cardHeader = table.closest('.card').querySelector('.card-header');
            if (cardHeader) {
                cardHeader.appendChild(printBtn);
            }
        }
    });

    // Loading state for forms
    var forms = document.querySelectorAll('form');
    forms.forEach(function(form) {
        form.addEventListener('submit', function() {
            var submitBtn = this.querySelector('button[type="submit"]');
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2" role="status"></span>Processing...';
            }
        });
    });

    // Keyboard shortcuts
    document.addEventListener('keydown', function(e) {
        // Ctrl+N for new entries
        if (e.ctrlKey && e.key === 'n') {
            e.preventDefault();
            var addButton = document.querySelector('[data-bs-toggle="modal"]');
            if (addButton) {
                addButton.click();
            }
        }
        
        // Escape to close modals
        if (e.key === 'Escape') {
            var openModal = document.querySelector('.modal.show');
            if (openModal) {
                var modal = bootstrap.Modal.getInstance(openModal);
                if (modal) {
                    modal.hide();
                }
            }
        }
    });

    // Auto-focus first input in modals
    var modals = document.querySelectorAll('.modal');
    modals.forEach(function(modal) {
        modal.addEventListener('shown.bs.modal', function() {
            var firstInput = this.querySelector('input:not([type="hidden"]), select, textarea');
            if (firstInput) {
                firstInput.focus();
            }
        });
    });
});

// Utility functions
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR'
    }).format(amount);
}

function formatDate(date) {
    return new Intl.DateTimeFormat('en-US').format(new Date(date));
}

// Export functionality
function exportToCSV(tableId, filename) {
    var table = document.getElementById(tableId);
    if (!table) return;
    
    var csv = [];
    var rows = table.querySelectorAll('tr');
    
    for (var i = 0; i < rows.length; i++) {
        var row = [];
        var cols = rows[i].querySelectorAll('td, th');
        
        for (var j = 0; j < cols.length - 1; j++) { // Exclude last column (actions)
            var data = cols[j].innerText.replace(/"/g, '""');
            row.push('"' + data + '"');
        }
        csv.push(row.join(','));
    }
    
    var csvString = csv.join('\n');
    var blob = new Blob([csvString], { type: 'text/csv' });
    var url = window.URL.createObjectURL(blob);
    
    var a = document.createElement('a');
    a.setAttribute('hidden', '');
    a.setAttribute('href', url);
    a.setAttribute('download', filename + '.csv');
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
}
