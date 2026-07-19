-- =====================================================
-- جداول إعدادات النظام والبورتال
-- Practice Management v2
-- =====================================================

-- =====================================================
-- 1. جدول إعدادات النظام العام
-- =====================================================
CREATE TABLE sys_settings (
    id INT PRIMARY KEY IDENTITY(1,1),
    setting_key NVARCHAR(100) UNIQUE NOT NULL,
    setting_value NVARCHAR(MAX),
    setting_type NVARCHAR(50), -- 'string', 'number', 'boolean', 'file'
    description NVARCHAR(500),
    is_sensitive BIT DEFAULT 0, -- للبيانات الحساسة (مثل API keys)
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE(),
    updated_by INT, -- user_id من يحدّثها
    CONSTRAINT FK_sys_settings_user FOREIGN KEY (updated_by) REFERENCES pm_users(id) ON DELETE SET NULL
);

-- =====================================================
-- 2. جدول مستخدمي البورتال (العملاء)
-- =====================================================
CREATE TABLE client_users (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_id INT NOT NULL,
    username NVARCHAR(100) NOT NULL,
    email NVARCHAR(255),
    password_hash NVARCHAR(500), -- bcrypt hash
    full_name NVARCHAR(200),
    phone NVARCHAR(20),
    
    -- الصلاحيات
    role NVARCHAR(50) DEFAULT 'client', -- 'client', 'manager', 'developer'
    is_active BIT DEFAULT 1,
    
    -- التتبع
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE(),
    last_login DATETIME,
    login_attempts INT DEFAULT 0,
    locked_until DATETIME,
    
    -- ربط بالمستخدم الإداري
    created_by INT,
    
    CONSTRAINT UK_client_users_username UNIQUE (username),
    CONSTRAINT UK_client_users_email UNIQUE (email),
    CONSTRAINT FK_client_users_client FOREIGN KEY (client_id) REFERENCES pm_clients(id) ON DELETE CASCADE,
    CONSTRAINT FK_client_users_creator FOREIGN KEY (created_by) REFERENCES pm_users(id) ON DELETE SET NULL
);

-- =====================================================
-- 3. جدول طلبات العملاء
-- =====================================================
CREATE TABLE client_requests (
    id INT PRIMARY KEY IDENTITY(1,1),
    
    -- الربط والتصنيف
    client_id INT NOT NULL,
    submitted_by INT NOT NULL, -- client_user_id
    request_type NVARCHAR(50), -- 'inquiry', 'report', 'issue', 'service'
    
    -- البيانات
    title NVARCHAR(300) NOT NULL,
    description NVARCHAR(MAX),
    priority NVARCHAR(20) DEFAULT 'normal', -- 'low', 'normal', 'high', 'urgent'
    
    -- الملفات المرفقة
    attachment_url NVARCHAR(500),
    
    -- الحالة والمعالجة
    status NVARCHAR(50) DEFAULT 'pending', -- 'pending', 'in_progress', 'completed', 'rejected'
    assigned_to INT, -- pm_user_id (الموظف المسؤول)
    response_notes NVARCHAR(MAX),
    responded_at DATETIME,
    
    -- التتبع
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE(),
    due_date DATETIME,
    
    CONSTRAINT FK_client_requests_client FOREIGN KEY (client_id) REFERENCES pm_clients(id) ON DELETE CASCADE,
    CONSTRAINT FK_client_requests_submitter FOREIGN KEY (submitted_by) REFERENCES client_users(id) ON DELETE CASCADE,
    CONSTRAINT FK_client_requests_assigned FOREIGN KEY (assigned_to) REFERENCES pm_users(id) ON DELETE SET NULL
);

-- =====================================================
-- 4. جدول التنبيهات والإشعارات
-- =====================================================
CREATE TABLE client_notifications (
    id INT PRIMARY KEY IDENTITY(1,1),
    
    client_user_id INT NOT NULL,
    notification_type NVARCHAR(50), -- 'report', 'request_update', 'approval', 'message'
    title NVARCHAR(300),
    body NVARCHAR(MAX),
    
    -- الإجراء (CTA - Call to Action)
    action_type NVARCHAR(50), -- 'view', 'approve', 'reject', 'download'
    action_url NVARCHAR(500),
    action_token NVARCHAR(500), -- للـ one-click actions في الإيميل
    
    -- قنوات التوصيل
    sent_via NVARCHAR(50), -- 'email', 'in_app', 'sms'
    sent_at DATETIME DEFAULT GETDATE(),
    read_at DATETIME,
    is_read BIT DEFAULT 0,
    clicked_at DATETIME, -- متى اضغط على الزر
    
    -- المصدر
    related_request_id INT,
    related_report_id INT,
    created_by INT, -- موظف أرسلها
    
    CONSTRAINT FK_client_notifications_user FOREIGN KEY (client_user_id) REFERENCES client_users(id) ON DELETE CASCADE,
    CONSTRAINT FK_client_notifications_request FOREIGN KEY (related_request_id) REFERENCES client_requests(id) ON DELETE SET NULL,
    CONSTRAINT FK_client_notifications_creator FOREIGN KEY (created_by) REFERENCES pm_users(id) ON DELETE SET NULL
);

-- =====================================================
-- 5. جدول التقارير المرسلة للعملاء
-- =====================================================
CREATE TABLE client_reports (
    id INT PRIMARY KEY IDENTITY(1,1),
    
    client_id INT NOT NULL,
    title NVARCHAR(300) NOT NULL,
    description NVARCHAR(MAX),
    report_type NVARCHAR(50), -- 'audit', 'analysis', 'invoice', 'performance'
    
    -- الملف
    file_url NVARCHAR(500),
    file_size INT, -- بالـ bytes
    file_format NVARCHAR(20), -- 'pdf', 'excel', 'docx'
    
    -- الصلاحيات
    visibility NVARCHAR(50) DEFAULT 'private', -- 'private', 'shared'
    can_download BIT DEFAULT 1,
    can_share BIT DEFAULT 0,
    
    -- التتبع
    created_at DATETIME DEFAULT GETDATE(),
    sent_at DATETIME,
    viewed_at DATETIME,
    downloaded_at DATETIME,
    expires_at DATETIME,
    
    created_by INT NOT NULL,
    
    CONSTRAINT FK_client_reports_client FOREIGN KEY (client_id) REFERENCES pm_clients(id) ON DELETE CASCADE,
    CONSTRAINT FK_client_reports_creator FOREIGN KEY (created_by) REFERENCES pm_users(id) ON DELETE NO ACTION
);

-- =====================================================
-- 6. جدول Email Templates (القوالب)
-- =====================================================
CREATE TABLE email_templates (
    id INT PRIMARY KEY IDENTITY(1,1),
    
    template_name NVARCHAR(100) UNIQUE NOT NULL,
    subject_template NVARCHAR(500),
    body_template NVARCHAR(MAX),
    
    -- المتغيرات المدعومة: {{client_name}}, {{report_title}}, {{action_url}}, إلخ
    variables_json NVARCHAR(MAX), -- JSON list
    
    is_active BIT DEFAULT 1,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE(),
    
    CONSTRAINT UK_email_templates_name UNIQUE (template_name)
);

-- =====================================================
-- الفهارس لتحسين الأداء
-- =====================================================
CREATE INDEX IDX_client_users_client ON client_users(client_id);
CREATE INDEX IDX_client_users_username ON client_users(username);
CREATE INDEX IDX_client_requests_client ON client_requests(client_id);
CREATE INDEX IDX_client_requests_status ON client_requests(status);
CREATE INDEX IDX_client_requests_created ON client_requests(created_at);
CREATE INDEX IDX_client_notifications_user ON client_notifications(client_user_id);
CREATE INDEX IDX_client_notifications_read ON client_notifications(is_read);
CREATE INDEX IDX_client_reports_client ON client_reports(client_id);
CREATE INDEX IDX_client_reports_created ON client_reports(created_at);

-- =====================================================
-- البيانات الأولية الافتراضية
-- =====================================================

-- إعدادات النظام الأساسية
INSERT INTO sys_settings (setting_key, setting_value, setting_type, description) VALUES
    ('office_name', 'مكتب كمال عبود للمحاسبة والمراجعة', 'string', 'اسم المكتب'),
    ('office_logo_url', '/static/assets/sir_consult_logo.jpg', 'string', 'URL شعار المكتب'),
    ('background_image_url', '/static/assets/kamalPhoto.jpeg', 'string', 'صورة الخلفية'),
    ('background_opacity', '0.95', 'number', 'درجة شفافية الخلفية (0.0 - 1.0)'),
    ('background_position', 'center right', 'string', 'موضع الخلفية (CSS)'),
    ('primary_color', '#7c4dff', 'string', 'اللون الأساسي'),
    ('secondary_color', '#38bdf8', 'string', 'اللون الثانوي'),
    ('email_from_address', 'noreply@kamalaboud.com', 'string', 'بريد الإرسال'),
    ('email_from_name', 'مكتب كمال عبود', 'string', 'اسم المرسل'),
    ('enable_client_portal', '1', 'boolean', 'تفعيل بورتال العملاء'),
    ('enable_email_notifications', '1', 'boolean', 'تفعيل إشعارات الإيميل'),
    ('session_timeout_minutes', '30', 'number', 'مدة انتهاء الجلسة');

-- قوالب الإيميل
INSERT INTO email_templates (template_name, subject_template, body_template) VALUES
    (
        'request_received',
        'تم استقبال طلبك - {{request_title}}',
        '<h2>يا {{client_name}}</h2><p>تم استقبال طلبك بنجاح برقم {{request_id}}</p><p>سنقوم بمعالجته قريباً</p><a href="{{action_url}}">عرض التفاصيل</a>'
    ),
    (
        'report_ready',
        'تقريرك جاهز - {{report_title}}',
        '<h2>يا {{client_name}}</h2><p>التقرير الذي طلبته جاهز الآن</p><a href="{{download_url}}" style="background: green; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">تنزيل التقرير</a>'
    ),
    (
        'approval_needed',
        'نحتاج موافقتك - {{request_title}}',
        '<h2>يا {{client_name}}</h2><p>نحتاج موافقتك على الإجراء التالي</p><a href="{{action_url}}?action=approve" style="background: green; padding: 10px 20px; color: white; text-decoration: none; border-radius: 5px;">✅ وافق</a> <a href="{{action_url}}?action=reject" style="background: red; padding: 10px 20px; color: white; text-decoration: none; border-radius: 5px; margin-left: 10px;">❌ رفض</a>'
    );

-- =====================================================
-- إجراء مخزن: لتهيئة جميع الجداول (مع drop للاختبار)
-- =====================================================
CREATE PROCEDURE sp_initialize_portal_tables
    @Drop_Existing BIT = 0
AS
BEGIN
    SET NOCOUNT ON;
    
    IF @Drop_Existing = 1
    BEGIN
        IF EXISTS (SELECT * FROM sys.tables WHERE name = 'client_notifications')
            DROP TABLE client_notifications;
        IF EXISTS (SELECT * FROM sys.tables WHERE name = 'client_reports')
            DROP TABLE client_reports;
        IF EXISTS (SELECT * FROM sys.tables WHERE name = 'client_requests')
            DROP TABLE client_requests;
        IF EXISTS (SELECT * FROM sys.tables WHERE name = 'client_users')
            DROP TABLE client_users;
        IF EXISTS (SELECT * FROM sys.tables WHERE name = 'email_templates')
            DROP TABLE email_templates;
        IF EXISTS (SELECT * FROM sys.tables WHERE name = 'sys_settings')
            DROP TABLE sys_settings;
            
        PRINT 'تم حذف الجداول القديمة';
    END
    
    -- تنفيذ CREATE TABLE statements هنا
    PRINT 'تم تهيئة جداول البورتال بنجاح ✅';
END;
GO

-- =====================================================
-- عرض معلومات الإعدادات (View)
-- =====================================================
CREATE VIEW v_system_settings AS
SELECT 
    id,
    setting_key,
    setting_value,
    setting_type,
    description,
    updated_at,
    (SELECT name FROM pm_users WHERE id = sys_settings.updated_by) as updated_by_name
FROM sys_settings
WHERE is_sensitive = 0; -- لا نعرض البيانات الحساسة

GO

-- =====================================================
-- View لطلبات العميل الحالية
-- =====================================================
CREATE VIEW v_client_requests_summary AS
SELECT 
    cr.id,
    cr.title,
    c.name as client_name,
    cu.full_name as submitted_by_name,
    cr.status,
    cr.priority,
    cr.created_at,
    cr.due_date,
    pu.name as assigned_to_name
FROM client_requests cr
JOIN pm_clients c ON cr.client_id = c.id
JOIN client_users cu ON cr.submitted_by = cu.id
LEFT JOIN pm_users pu ON cr.assigned_to = pu.id;

GO

PRINT '✅ تم إنشاء جميع جداول البورتال والإعدادات بنجاح!';
PRINT '';
PRINT 'الجداول المُنشأة:';
PRINT '  • sys_settings (إعدادات النظام)';
PRINT '  • client_users (مستخدمو العملاء)';
PRINT '  • client_requests (طلبات العملاء)';
PRINT '  • client_notifications (التنبيهات)';
PRINT '  • client_reports (التقارير المرسلة)';
PRINT '  • email_templates (قوالب الإيميلات)';
