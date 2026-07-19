-- Invoicing and Expenses System Tables

-- ============= INVOICES =============
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'invoices')
CREATE TABLE invoices (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_id INT NOT NULL,
    invoice_number NVARCHAR(50) UNIQUE NOT NULL,
    issue_date DATETIME,
    due_date DATETIME,
    subtotal DECIMAL(15, 2) DEFAULT 0,
    tax_percentage DECIMAL(5, 2) DEFAULT 0,
    tax_amount DECIMAL(15, 2) DEFAULT 0,
    total_amount DECIMAL(15, 2) NOT NULL,
    paid_amount DECIMAL(15, 2) DEFAULT 0,
    description NVARCHAR(MAX),
    notes NVARCHAR(MAX),
    status NVARCHAR(50) DEFAULT 'draft',  -- draft, issued, sent, partially_paid, paid, overdue, cancelled
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE()
);

-- Invoice Items
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'invoice_items')
CREATE TABLE invoice_items (
    id INT PRIMARY KEY IDENTITY(1,1),
    invoice_id INT NOT NULL,
    description NVARCHAR(300) NOT NULL,
    quantity DECIMAL(10, 2) NOT NULL,
    unit_price DECIMAL(15, 2) NOT NULL,
    line_total DECIMAL(15, 2) NOT NULL,
    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
);

-- Payments/Collection
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'payments')
CREATE TABLE payments (
    id INT PRIMARY KEY IDENTITY(1,1),
    invoice_id INT NOT NULL,
    amount DECIMAL(15, 2) NOT NULL,
    payment_date DATETIME,
    payment_method NVARCHAR(50),  -- bank_transfer, cash, check, card
    reference_number NVARCHAR(100),
    notes NVARCHAR(MAX),
    status NVARCHAR(50) DEFAULT 'completed',  -- pending, completed, failed, refunded
    created_at DATETIME DEFAULT GETDATE(),
    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
);

-- ============= EXPENSES =============
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'expenses')
CREATE TABLE expenses (
    id INT PRIMARY KEY IDENTITY(1,1),
    employee_id INT NOT NULL,
    category NVARCHAR(50),  -- office_supplies, utilities, salaries, rent, travel, meals, training, maintenance, insurance, other
    amount DECIMAL(15, 2) NOT NULL,
    expense_date DATETIME,
    description NVARCHAR(300),
    receipt_url NVARCHAR(500),
    project_id INT,
    notes NVARCHAR(MAX),
    status NVARCHAR(50) DEFAULT 'draft',  -- draft, submitted, approved, rejected, paid
    approved_by INT,
    approval_date DATETIME,
    approval_notes NVARCHAR(MAX),
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE()
);

-- ============= INDEXES =============
CREATE INDEX idx_invoices_client ON invoices(client_id);
CREATE INDEX idx_invoices_status ON invoices(status);
CREATE INDEX idx_invoices_issue_date ON invoices(issue_date);
CREATE INDEX idx_invoice_items_invoice ON invoice_items(invoice_id);
CREATE INDEX idx_payments_invoice ON payments(invoice_id);
CREATE INDEX idx_expenses_employee ON expenses(employee_id);
CREATE INDEX idx_expenses_category ON expenses(category);
CREATE INDEX idx_expenses_status ON expenses(status);
