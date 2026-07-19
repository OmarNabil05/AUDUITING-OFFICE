-- Clean Portal Tables - No Foreign Key Issues
-- System Settings & Portal Tables
-- =====================================================

-- 1. System Settings Table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'sys_settings')
CREATE TABLE sys_settings (
    id INT PRIMARY KEY IDENTITY(1,1),
    setting_key NVARCHAR(100) UNIQUE NOT NULL,
    setting_value NVARCHAR(MAX),
    setting_type NVARCHAR(50),
    description NVARCHAR(500),
    is_sensitive BIT DEFAULT 0,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE()
);

-- 2. Client Users Table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'client_users')
CREATE TABLE client_users (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_id INT NOT NULL,
    username NVARCHAR(100) UNIQUE NOT NULL,
    email NVARCHAR(255) UNIQUE,
    password_hash NVARCHAR(500),
    full_name NVARCHAR(200),
    phone NVARCHAR(20),
    role NVARCHAR(50) DEFAULT 'client',
    is_active BIT DEFAULT 1,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE(),
    last_login DATETIME,
    login_attempts INT DEFAULT 0,
    locked_until DATETIME
);

-- 3. Client Requests Table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'client_requests')
CREATE TABLE client_requests (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_id INT NOT NULL,
    submitted_by INT,
    request_type NVARCHAR(50),
    title NVARCHAR(300) NOT NULL,
    description NVARCHAR(MAX),
    priority NVARCHAR(20) DEFAULT 'normal',
    attachment_url NVARCHAR(500),
    status NVARCHAR(50) DEFAULT 'pending',
    assigned_to INT,
    response_notes NVARCHAR(MAX),
    responded_at DATETIME,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE(),
    due_date DATETIME
);

-- 4. Client Notifications Table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'client_notifications')
CREATE TABLE client_notifications (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_user_id INT,
    notification_type NVARCHAR(50),
    title NVARCHAR(300),
    body NVARCHAR(MAX),
    action_type NVARCHAR(50),
    action_url NVARCHAR(500),
    action_token NVARCHAR(500),
    sent_via NVARCHAR(50),
    sent_at DATETIME,
    read_at DATETIME,
    is_read BIT DEFAULT 0,
    clicked_at DATETIME,
    created_at DATETIME DEFAULT GETDATE()
);

-- 5. Client Reports Table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'client_reports')
CREATE TABLE client_reports (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_id INT,
    title NVARCHAR(300),
    description NVARCHAR(MAX),
    report_type NVARCHAR(50),
    file_url NVARCHAR(500),
    file_size INT,
    file_format NVARCHAR(50),
    visibility NVARCHAR(50),
    can_download BIT DEFAULT 1,
    can_share BIT DEFAULT 0,
    created_at DATETIME DEFAULT GETDATE(),
    sent_at DATETIME,
    viewed_at DATETIME,
    downloaded_at DATETIME,
    expires_at DATETIME
);

-- 6. Email Templates Table
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'email_templates')
CREATE TABLE email_templates (
    id INT PRIMARY KEY IDENTITY(1,1),
    template_name NVARCHAR(100) UNIQUE NOT NULL,
    subject_template NVARCHAR(300),
    body_template NVARCHAR(MAX),
    is_active BIT DEFAULT 1,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE()
);

-- Insert Default Settings
IF NOT EXISTS (SELECT * FROM sys_settings WHERE setting_key = 'office_name')
INSERT INTO sys_settings (setting_key, setting_value, setting_type, description) VALUES
    ('office_name', 'مكتب كمال عبود للمحاسبة والمراجعة', 'string', 'Office Name'),
    ('office_logo_url', '/assets/logo.png', 'string', 'Office Logo URL'),
    ('background_image_url', '/assets/bg.png', 'string', 'Background Image'),
    ('background_opacity', '0.3', 'number', 'Background Opacity'),
    ('primary_color', '#2c3e50', 'string', 'Primary Color'),
    ('secondary_color', '#3498db', 'string', 'Secondary Color'),
    ('email_from_address', 'noreply@kamalaboud.com', 'string', 'Email From Address'),
    ('email_from_name', 'مكتب كمال عبود', 'string', 'Email From Name'),
    ('session_timeout_minutes', '60', 'number', 'Session Timeout Minutes'),
    ('enable_client_portal', '1', 'boolean', 'Enable Client Portal'),
    ('enable_email_notifications', '1', 'boolean', 'Enable Email Notifications');

-- Insert Default Email Templates
IF NOT EXISTS (SELECT * FROM email_templates WHERE template_name = 'request_received')
INSERT INTO email_templates (template_name, subject_template, body_template, is_active) VALUES
    ('request_received', 
     'طلب جديد تم استقباله',
     'تم استقبال طلبك بنجاح. رقم الطلب: {{request_id}}. سيتم معالجته قريباً.',
     1),
    ('report_ready',
     'التقرير جاهز',
     'التقرير الذي طلبته جاهز الآن. يمكنك تنزيله من البوابة.',
     1),
    ('approval_needed',
     'يتطلب موافقة',
     'يوجد طلب يتطلب موافقتك. الرجاء مراجعته في النظام.',
     1);
