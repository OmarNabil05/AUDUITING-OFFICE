"""
Safe IF NOT EXISTS schema for Practice Management tables.
Used by /api/settings/initialize-tables and one-off setup scripts.
Does NOT drop tables or delete data. Skips PM_Approvals (not a real table).
"""
from datetime import datetime

# Order matters for FKs. FK constraints that depend on optional tables are omitted
# where the original SQL also used soft references, to keep init robust.

STATEMENTS = [
    # ----- Core -----
    ("PM_CostCenters", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_CostCenters')
CREATE TABLE PM_CostCenters (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    CostCenterCode NVARCHAR(20) NOT NULL,
    CostCenterName NVARCHAR(150) NOT NULL,
    CostCenterNameEn NVARCHAR(150) NULL,
    ParentGuide UNIQUEIDENTIFIER NULL,
    IsActive BIT DEFAULT 1,
    SortOrder INT DEFAULT 0,
    Notes NVARCHAR(500) NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Clients", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Clients')
CREATE TABLE PM_Clients (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientName NVARCHAR(200) NOT NULL,
    CardNumber NVARCHAR(50) NULL,
    TaxCode NVARCHAR(50) NULL,
    Phone NVARCHAR(50) NULL,
    Mobile NVARCHAR(50) NULL,
    Email NVARCHAR(100) NULL,
    Address NVARCHAR(500) NULL,
    RiskScore INT DEFAULT 0,
    SLA_Days INT DEFAULT 7,
    ETA_Status NVARCHAR(50) NULL,
    CostCenterGuide UNIQUEIDENTIFIER NULL,
    AgentGuide UNIQUEIDENTIFIER NULL,
    Notes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Employees", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Employees')
CREATE TABLE PM_Employees (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EmployeeName NVARCHAR(200) NOT NULL,
    Role NVARCHAR(100) NULL,
    CostCenterGuide UNIQUEIDENTIFIER NULL,
    Phone NVARCHAR(50) NULL,
    Email NVARCHAR(100) NULL,
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Tasks", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
CREATE TABLE PM_Tasks (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NULL,
    TaskTitle NVARCHAR(300) NULL,
    TaskName NVARCHAR(255) NULL,
    TaskType NVARCHAR(50) NULL,
    TemplateGuide UNIQUEIDENTIFIER NULL,
    Status NVARCHAR(50) DEFAULT N'مفتوحة',
    Priority INT DEFAULT 0,
    AssignedTo NVARCHAR(100) NULL,
    AssignedToEmployee UNIQUEIDENTIFIER NULL,
    DueDate DATETIME NULL,
    StartDate DATETIME NULL,
    CompletedAt DATETIME NULL,
    CompletedDate DATETIME NULL,
    ProgressPercentage DECIMAL(5,2) DEFAULT 0,
    SLA_Days INT NULL,
    Notes NVARCHAR(MAX) NULL,
    Description NVARCHAR(MAX) NULL,
    WorkflowTemplateId UNIQUEIDENTIFIER NULL,
    ApprovalStatus NVARCHAR(50) NULL,
    ApprovedBy NVARCHAR(200) NULL,
    ApprovedAt DATETIME NULL,
    RejectionNote NVARCHAR(500) NULL,
    TaskSource NVARCHAR(30) NULL,
    SourceReference NVARCHAR(100) NULL,
    CreatedByEmployee UNIQUEIDENTIFIER NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Contracts", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Contracts')
CREATE TABLE PM_Contracts (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NULL,
    ContractNumber NVARCHAR(50) NULL,
    StartDate DATE NULL,
    EndDate DATE NULL,
    ServiceType NVARCHAR(100) NULL,
    Amount DECIMAL(18,2) NULL,
    CurrencyCode NVARCHAR(10) DEFAULT N'EGP',
    Notes NVARCHAR(MAX) NULL,
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_ContractServices", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_ContractServices')
CREATE TABLE PM_ContractServices (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ContractGuide UNIQUEIDENTIFIER NOT NULL,
    ServiceName NVARCHAR(300) NOT NULL,
    CostCenterGuide UNIQUEIDENTIFIER NULL,
    AssigneeEmployeeGuide UNIQUEIDENTIFIER NULL,
    Status NVARCHAR(50) DEFAULT N'open',
    TaskGuide UNIQUEIDENTIFIER NULL,
    Notes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE(),
    CompletedAt DATETIME NULL
)
"""),
    ("PM_Missions", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Missions')
CREATE TABLE PM_Missions (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NULL,
    MissionNumber NVARCHAR(50) NULL,
    Authority NVARCHAR(200) NULL,
    MissionDate DATE NULL,
    AssignedTo NVARCHAR(100) NULL,
    Status NVARCHAR(50) DEFAULT N'قيد التنفيذ',
    GPS_Lat DECIMAL(18,8) NULL,
    GPS_Long DECIMAL(18,8) NULL,
    Protocol NVARCHAR(MAX) NULL,
    Notes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Documents", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Documents')
CREATE TABLE PM_Documents (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NULL,
    MissionGuide UNIQUEIDENTIFIER NULL,
    TaskGuide UNIQUEIDENTIFIER NULL,
    DocumentName NVARCHAR(300) NULL,
    DocumentType NVARCHAR(50) NULL,
    DriveFileId NVARCHAR(200) NULL,
    DriveWebLink NVARCHAR(500) NULL,
    FileSize BIGINT NULL,
    Version INT DEFAULT 1,
    UploadedBy NVARCHAR(100) NULL,
    UploadedAt DATETIME DEFAULT GETDATE(),
    GPS_Lat DECIMAL(18,8) NULL,
    GPS_Long DECIMAL(18,8) NULL,
    Notes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Emails", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Emails')
CREATE TABLE PM_Emails (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NULL,
    TaskGuide UNIQUEIDENTIFIER NULL,
    EmailFrom NVARCHAR(200) NULL,
    EmailTo NVARCHAR(200) NULL,
    Subject NVARCHAR(500) NULL,
    BodyPreview NVARCHAR(MAX) NULL,
    ReceivedAt DATETIME NULL,
    ExternalId NVARCHAR(200) NULL,
    IsLinked BIT DEFAULT 0,
    ConvertedToTask BIT DEFAULT 0,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_GPS_Log", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_GPS_Log')
CREATE TABLE PM_GPS_Log (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EmployeeGuide UNIQUEIDENTIFIER NULL,
    MissionGuide UNIQUEIDENTIFIER NULL,
    GPS_Lat DECIMAL(18,8) NOT NULL,
    GPS_Long DECIMAL(18,8) NOT NULL,
    LoggedAt DATETIME DEFAULT GETDATE(),
    EventType NVARCHAR(50) NULL
)
"""),
    ("PM_ActivityLog", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_ActivityLog')
CREATE TABLE PM_ActivityLog (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EntityType NVARCHAR(50) NULL,
    EntityId UNIQUEIDENTIFIER NULL,
    Action NVARCHAR(50) NULL,
    UserId NVARCHAR(100) NULL,
    Details NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    # ----- Users / roles (may already exist) -----
    ("PM_Roles", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
CREATE TABLE PM_Roles (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleCode NVARCHAR(50) UNIQUE NOT NULL,
    RoleName NVARCHAR(200) NOT NULL,
    RoleNameEn NVARCHAR(100) NULL,
    RoleLevel INT DEFAULT 0,
    SortOrder INT DEFAULT 0,
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Users", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Users')
CREATE TABLE PM_Users (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    UserName NVARCHAR(100) NOT NULL,
    PasswordHash NVARCHAR(255) NULL,
    FullName NVARCHAR(200) NULL,
    Email NVARCHAR(100) NULL,
    Phone NVARCHAR(50) NULL,
    RoleGuide UNIQUEIDENTIFIER NULL,
    EmployeeGuide UNIQUEIDENTIFIER NULL,
    CostCenterGuide UNIQUEIDENTIFIER NULL,
    IsActive BIT DEFAULT 1,
    LastLoginAt DATETIME NULL,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Permissions", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Permissions')
CREATE TABLE PM_Permissions (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleGuide UNIQUEIDENTIFIER NOT NULL,
    PermissionCode NVARCHAR(100) NOT NULL,
    PermissionName NVARCHAR(150) NULL,
    CanView BIT DEFAULT 1,
    CanCreate BIT DEFAULT 0,
    CanEdit BIT DEFAULT 0,
    CanDelete BIT DEFAULT 0,
    CanApprove BIT DEFAULT 0,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_UserPermissions", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_UserPermissions')
CREATE TABLE PM_UserPermissions (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    UserGuide UNIQUEIDENTIFIER NOT NULL,
    PermissionCode NVARCHAR(100) NOT NULL,
    Granted BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    # ----- Workflow / cases -----
    ("PM_Cases", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Cases')
CREATE TABLE PM_Cases (
    CaseGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NOT NULL,
    CaseCode NVARCHAR(50) NULL,
    CaseName NVARCHAR(300) NOT NULL,
    CaseType NVARCHAR(100) NULL,
    Status NVARCHAR(50) DEFAULT N'مفتوحة',
    RiskLevel INT DEFAULT 1,
    OwnerGuide UNIQUEIDENTIFIER NULL,
    ManagerGuide UNIQUEIDENTIFIER NULL,
    SLADays INT DEFAULT 0,
    StartDate DATETIME DEFAULT GETDATE(),
    DueDate DATETIME NULL,
    ApprovedAt DATETIME NULL,
    ApprovedBy UNIQUEIDENTIFIER NULL,
    ClosedAt DATETIME NULL,
    Budget DECIMAL(18,2) NULL,
    ActualCost DECIMAL(18,2) NULL,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_WorkflowTasks", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_WorkflowTasks')
CREATE TABLE PM_WorkflowTasks (
    TaskGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    CaseGuide UNIQUEIDENTIFIER NOT NULL,
    ClientGuide UNIQUEIDENTIFIER NULL,
    TaskCode NVARCHAR(50) NULL,
    TaskName NVARCHAR(300) NOT NULL,
    TaskType NVARCHAR(100) NULL,
    Sequence INT DEFAULT 0,
    Status NVARCHAR(50) DEFAULT N'مفتوحة',
    Priority INT DEFAULT 3,
    AssignedToGuide UNIQUEIDENTIFIER NULL,
    ReviewedByGuide UNIQUEIDENTIFIER NULL,
    StartDate DATETIME NULL,
    DueDate DATETIME NULL,
    ActualDuration INT NULL,
    EstimatedDuration INT NULL,
    CompletedAt DATETIME NULL,
    Notes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Hierarchy", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Hierarchy')
CREATE TABLE PM_Hierarchy (
    HierarchyGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EmployeeGuide UNIQUEIDENTIFIER NOT NULL,
    ManagerGuide UNIQUEIDENTIFIER NULL,
    DepartmentGuide UNIQUEIDENTIFIER NULL,
    ReportingLevel INT DEFAULT 0,
    EffectiveDate DATE DEFAULT CAST(GETDATE() AS DATE),
    EndDate DATE NULL,
    IsActive BIT DEFAULT 1
)
"""),
    # ----- Tasks v2 -----
    ("PM_TaskTemplates", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_TaskTemplates')
CREATE TABLE PM_TaskTemplates (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    TemplateName NVARCHAR(255) NOT NULL,
    Description NVARCHAR(MAX) NULL,
    RecurrenceType NVARCHAR(50) NOT NULL,
    RecurrenceDay INT NULL,
    RecurrenceDayOfWeek INT NULL,
    RecurrenceMonth INT NULL,
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE(),
    CreatedBy NVARCHAR(255) NULL,
    OwnerEmployeeGuide UNIQUEIDENTIFIER NULL
)
"""),
    ("PM_TaskTemplateSteps", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_TaskTemplateSteps')
CREATE TABLE PM_TaskTemplateSteps (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    TemplateGuide UNIQUEIDENTIFIER NOT NULL,
    StepNumber INT NOT NULL,
    StepDescription NVARCHAR(MAX) NOT NULL,
    WeightPercentage DECIMAL(5,2) NOT NULL,
    Notes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_TaskSteps", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_TaskSteps')
CREATE TABLE PM_TaskSteps (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    TaskGuide UNIQUEIDENTIFIER NOT NULL,
    StepNumber INT NOT NULL,
    StepDescription NVARCHAR(MAX) NOT NULL,
    WeightPercentage DECIMAL(5,2) NOT NULL,
    IsCompleted BIT DEFAULT 0,
    CompletedDate DATETIME NULL,
    CompletedAt DATETIME NULL,
    CompletedBy NVARCHAR(255) NULL,
    Notes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_Reminders", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Reminders')
CREATE TABLE PM_Reminders (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    TaskGuide UNIQUEIDENTIFIER NOT NULL,
    ReminderType NVARCHAR(50) NOT NULL,
    ReminderTime DATETIME NOT NULL,
    Message NVARCHAR(MAX) NOT NULL,
    NotifiedEmployee UNIQUEIDENTIFIER NULL,
    IsRead BIT DEFAULT 0,
    ReadAt DATETIME NULL,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_ClientRequests", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_ClientRequests')
CREATE TABLE PM_ClientRequests (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NOT NULL,
    RequestType NVARCHAR(50) NOT NULL,
    Description NVARCHAR(MAX) NOT NULL,
    Status NVARCHAR(50) DEFAULT 'pending',
    CanBeConvertedToTask BIT DEFAULT 1,
    AssignedToEmployee UNIQUEIDENTIFIER NULL,
    Priority INT DEFAULT 3,
    RequestedDate DATETIME DEFAULT GETDATE(),
    CreatedAt DATETIME DEFAULT GETDATE(),
    DueDate DATETIME NULL,
    CompletedDate DATETIME NULL,
    Notes NVARCHAR(MAX) NULL
)
"""),
    # ----- Portal -----
    ("sys_settings", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'sys_settings')
CREATE TABLE sys_settings (
    id INT PRIMARY KEY IDENTITY(1,1),
    setting_key NVARCHAR(100) UNIQUE NOT NULL,
    setting_value NVARCHAR(MAX) NULL,
    setting_type NVARCHAR(50) NULL,
    description NVARCHAR(500) NULL,
    is_sensitive BIT DEFAULT 0,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE()
)
"""),
    ("client_users", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'client_users')
CREATE TABLE client_users (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_id INT NOT NULL,
    username NVARCHAR(100) UNIQUE NOT NULL,
    email NVARCHAR(255) NULL,
    password_hash NVARCHAR(500) NULL,
    full_name NVARCHAR(200) NULL,
    phone NVARCHAR(20) NULL,
    role NVARCHAR(50) DEFAULT 'client',
    is_active BIT DEFAULT 1,
    pm_client_guide NVARCHAR(50) NULL,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE(),
    last_login DATETIME NULL,
    login_attempts INT DEFAULT 0,
    locked_until DATETIME NULL
)
"""),
    ("client_requests", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'client_requests')
CREATE TABLE client_requests (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_id INT NOT NULL,
    submitted_by INT NULL,
    request_type NVARCHAR(50) NULL,
    title NVARCHAR(300) NOT NULL,
    description NVARCHAR(MAX) NULL,
    priority NVARCHAR(20) DEFAULT 'normal',
    attachment_url NVARCHAR(500) NULL,
    status NVARCHAR(50) DEFAULT 'pending',
    assigned_to INT NULL,
    response_notes NVARCHAR(MAX) NULL,
    responded_at DATETIME NULL,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE(),
    due_date DATETIME NULL
)
"""),
    ("client_notifications", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'client_notifications')
CREATE TABLE client_notifications (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_user_id INT NULL,
    notification_type NVARCHAR(50) NULL,
    title NVARCHAR(300) NULL,
    body NVARCHAR(MAX) NULL,
    action_type NVARCHAR(50) NULL,
    action_url NVARCHAR(500) NULL,
    action_token NVARCHAR(500) NULL,
    sent_via NVARCHAR(50) NULL,
    sent_at DATETIME NULL,
    read_at DATETIME NULL,
    is_read BIT DEFAULT 0,
    clicked_at DATETIME NULL,
    created_at DATETIME DEFAULT GETDATE()
)
"""),
    ("client_reports", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'client_reports')
CREATE TABLE client_reports (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_id INT NULL,
    title NVARCHAR(300) NULL,
    description NVARCHAR(MAX) NULL,
    report_type NVARCHAR(50) NULL,
    file_url NVARCHAR(500) NULL,
    file_size INT NULL,
    file_format NVARCHAR(50) NULL,
    visibility NVARCHAR(50) NULL,
    can_download BIT DEFAULT 1,
    can_share BIT DEFAULT 0,
    created_at DATETIME DEFAULT GETDATE(),
    sent_at DATETIME NULL,
    viewed_at DATETIME NULL,
    downloaded_at DATETIME NULL,
    expires_at DATETIME NULL
)
"""),
    ("email_templates", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'email_templates')
CREATE TABLE email_templates (
    id INT PRIMARY KEY IDENTITY(1,1),
    template_name NVARCHAR(100) UNIQUE NOT NULL,
    subject_template NVARCHAR(300) NULL,
    body_template NVARCHAR(MAX) NULL,
    is_active BIT DEFAULT 1,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE()
)
"""),
    # ----- Invoicing / expenses -----
    ("invoices", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'invoices')
CREATE TABLE invoices (
    id INT PRIMARY KEY IDENTITY(1,1),
    client_id INT NOT NULL,
    invoice_number NVARCHAR(50) UNIQUE NOT NULL,
    issue_date DATETIME NULL,
    due_date DATETIME NULL,
    subtotal DECIMAL(15, 2) DEFAULT 0,
    tax_percentage DECIMAL(5, 2) DEFAULT 0,
    tax_amount DECIMAL(15, 2) DEFAULT 0,
    total_amount DECIMAL(15, 2) NOT NULL,
    paid_amount DECIMAL(15, 2) DEFAULT 0,
    description NVARCHAR(MAX) NULL,
    notes NVARCHAR(MAX) NULL,
    status NVARCHAR(50) DEFAULT 'draft',
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE()
)
"""),
    ("invoice_items", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'invoice_items')
CREATE TABLE invoice_items (
    id INT PRIMARY KEY IDENTITY(1,1),
    invoice_id INT NOT NULL,
    description NVARCHAR(300) NOT NULL,
    quantity DECIMAL(10, 2) NOT NULL,
    unit_price DECIMAL(15, 2) NOT NULL,
    line_total DECIMAL(15, 2) NOT NULL
)
"""),
    ("payments", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'payments')
CREATE TABLE payments (
    id INT PRIMARY KEY IDENTITY(1,1),
    invoice_id INT NOT NULL,
    amount DECIMAL(15, 2) NOT NULL,
    payment_date DATETIME NULL,
    payment_method NVARCHAR(50) NULL,
    reference_number NVARCHAR(100) NULL,
    notes NVARCHAR(MAX) NULL,
    status NVARCHAR(50) DEFAULT 'completed',
    created_at DATETIME DEFAULT GETDATE()
)
"""),
    ("expenses", """
IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'expenses')
CREATE TABLE expenses (
    id INT PRIMARY KEY IDENTITY(1,1),
    employee_id INT NOT NULL,
    category NVARCHAR(50) NULL,
    amount DECIMAL(15, 2) NOT NULL,
    expense_date DATETIME NULL,
    description NVARCHAR(300) NULL,
    receipt_url NVARCHAR(500) NULL,
    project_id INT NULL,
    notes NVARCHAR(MAX) NULL,
    status NVARCHAR(50) DEFAULT 'draft',
    approved_by INT NULL,
    approval_date DATETIME NULL,
    approval_notes NVARCHAR(MAX) NULL,
    created_at DATETIME DEFAULT GETDATE(),
    updated_at DATETIME DEFAULT GETDATE()
)
"""),
    # ----- Correspondence / CS routing -----
    ("PM_Correspondence", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Correspondence')
CREATE TABLE PM_Correspondence (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    Direction NVARCHAR(20) NOT NULL,
    SourceType NVARCHAR(50) DEFAULT 'portal_request',
    PortalRequestId INT NULL,
    PortalClientId INT NULL,
    ClientGuide UNIQUEIDENTIFIER NULL,
    Subject NVARCHAR(500) NOT NULL,
    Body NVARCHAR(MAX) NULL,
    Priority NVARCHAR(20) DEFAULT 'normal',
    Status NVARCHAR(50) DEFAULT 'new',
    Desk NVARCHAR(50) DEFAULT 'CS',
    RelatedInGuide UNIQUEIDENTIFIER NULL,
    CreatedBy UNIQUEIDENTIFIER NULL,
    RoutedBy UNIQUEIDENTIFIER NULL,
    ClosedBy UNIQUEIDENTIFIER NULL,
    ReplyNotes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE(),
    ClosedAt DATETIME NULL
)
"""),
    ("PM_RoutingPackages", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_RoutingPackages')
CREATE TABLE PM_RoutingPackages (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    CorrespondenceGuide UNIQUEIDENTIFIER NOT NULL,
    Mode NVARCHAR(20) NOT NULL,
    Title NVARCHAR(300) NULL,
    Notes NVARCHAR(MAX) NULL,
    Status NVARCHAR(50) DEFAULT 'open',
    CreatedBy UNIQUEIDENTIFIER NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE(),
    CompletedAt DATETIME NULL
)
"""),
    ("PM_RoutingAssignments", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_RoutingAssignments')
CREATE TABLE PM_RoutingAssignments (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    PackageGuide UNIQUEIDENTIFIER NOT NULL,
    EmployeeGuide UNIQUEIDENTIFIER NOT NULL,
    SequenceNo INT DEFAULT 1,
    TaskGuide UNIQUEIDENTIFIER NULL,
    Title NVARCHAR(300) NOT NULL,
    Status NVARCHAR(50) DEFAULT 'pending',
    Notes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    ActivatedAt DATETIME NULL,
    CompletedAt DATETIME NULL
)
"""),
    ("PM_DeskNotifications", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_DeskNotifications')
CREATE TABLE PM_DeskNotifications (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    Desk NVARCHAR(50) DEFAULT 'CS',
    NotificationType NVARCHAR(50) DEFAULT 'info',
    Title NVARCHAR(300) NOT NULL,
    Body NVARCHAR(MAX) NULL,
    CorrespondenceGuide UNIQUEIDENTIFIER NULL,
    IsRead BIT DEFAULT 0,
    CreatedAt DATETIME DEFAULT GETDATE(),
    ReadAt DATETIME NULL
)
"""),
    ("PM_UserNotifications", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_UserNotifications')
CREATE TABLE PM_UserNotifications (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    UserGuide UNIQUEIDENTIFIER NULL,
    EmployeeGuide UNIQUEIDENTIFIER NULL,
    NotificationType NVARCHAR(50) DEFAULT 'info',
    Title NVARCHAR(300) NOT NULL,
    Body NVARCHAR(MAX) NULL,
    RelatedRequestGuide UNIQUEIDENTIFIER NULL,
    RelatedDocumentGuide UNIQUEIDENTIFIER NULL,
    RelatedCirculationGuide UNIQUEIDENTIFIER NULL,
    IsRead BIT DEFAULT 0,
    CreatedAt DATETIME DEFAULT GETDATE(),
    ReadAt DATETIME NULL
)
"""),
    ("PM_DocumentRequests", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_DocumentRequests')
CREATE TABLE PM_DocumentRequests (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    DocumentGuide UNIQUEIDENTIFIER NOT NULL,
    RequesterUserGuide UNIQUEIDENTIFIER NULL,
    RequesterEmployeeGuide UNIQUEIDENTIFIER NULL,
    RequestType NVARCHAR(50) NOT NULL,
    Reason NVARCHAR(MAX) NOT NULL,
    SuggestedDepartment NVARCHAR(200) NULL,
    Status NVARCHAR(50) DEFAULT 'pending',
    ManagerNote NVARCHAR(MAX) NULL,
    ReviewedByUserGuide UNIQUEIDENTIFIER NULL,
    ReviewedAt DATETIME NULL,
    CirculationGuide UNIQUEIDENTIFIER NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
)
"""),
    ("PM_DocumentCirculation", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_DocumentCirculation')
CREATE TABLE PM_DocumentCirculation (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    Direction NVARCHAR(10) NOT NULL,
    DocumentGuide UNIQUEIDENTIFIER NULL,
    Subject NVARCHAR(300) NULL,
    Body NVARCHAR(MAX) NULL,
    FromParty NVARCHAR(200) NULL,
    ToParty NVARCHAR(200) NULL,
    SourceType NVARCHAR(50) NULL,
    RelatedRequestGuide UNIQUEIDENTIFIER NULL,
    Status NVARCHAR(50) DEFAULT 'open',
    Notes NVARCHAR(MAX) NULL,
    CreatedByUserGuide UNIQUEIDENTIFIER NULL,
    CreatedByName NVARCHAR(200) NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    ClosedAt DATETIME NULL
)
"""),
    # Employee problem reports (soft UUID refs to PM_Users / PM_Employees — no hard FKs)
    ("PM_Problems", """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
CREATE TABLE PM_Problems (
    ProblemId UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    UserGuide UNIQUEIDENTIFIER NOT NULL,
    EmployeeGuide UNIQUEIDENTIFIER NULL,
    Description NVARCHAR(MAX) NOT NULL,
    ProblemType NVARCHAR(50) NOT NULL,
    Priority NVARCHAR(50) NOT NULL,
    ScreenshotPath NVARCHAR(500) NULL,
    ApplicationVersion NVARCHAR(50) NULL,
    ContextJson NVARCHAR(MAX) NULL,
    Status NVARCHAR(50) NOT NULL DEFAULT N'New',
    CreatedAt DATETIME NOT NULL DEFAULT GETDATE(),
    UpdatedAt DATETIME NULL,
    CursorNotifyStatus NVARCHAR(50) NOT NULL DEFAULT N'Pending',
    CursorNotifyAt DATETIME NULL,
    CursorNotifyAttempts INT NOT NULL DEFAULT 0
)
"""),
]

# Extra columns if an older PM_Tasks already exists without v2/approval fields
ALTERS = [
    ("PM_Tasks.TaskName", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'TaskName') IS NULL
ALTER TABLE PM_Tasks ADD TaskName NVARCHAR(255)
"""),
    ("PM_Tasks.TemplateGuide", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'TemplateGuide') IS NULL
ALTER TABLE PM_Tasks ADD TemplateGuide UNIQUEIDENTIFIER NULL
"""),
    ("PM_Tasks.AssignedToEmployee", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'AssignedToEmployee') IS NULL
ALTER TABLE PM_Tasks ADD AssignedToEmployee UNIQUEIDENTIFIER NULL
"""),
    ("PM_Tasks.ProgressPercentage", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'ProgressPercentage') IS NULL
ALTER TABLE PM_Tasks ADD ProgressPercentage DECIMAL(5,2) DEFAULT 0
"""),
    ("PM_Tasks.StartDate", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'StartDate') IS NULL
ALTER TABLE PM_Tasks ADD StartDate DATETIME NULL
"""),
    ("PM_Tasks.CompletedDate", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'CompletedDate') IS NULL
ALTER TABLE PM_Tasks ADD CompletedDate DATETIME NULL
"""),
    ("PM_Tasks.Description", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'Description') IS NULL
ALTER TABLE PM_Tasks ADD Description NVARCHAR(MAX) NULL
"""),
    ("PM_Tasks.UpdatedAt", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'UpdatedAt') IS NULL
ALTER TABLE PM_Tasks ADD UpdatedAt DATETIME DEFAULT GETDATE()
"""),
    ("PM_Tasks.ApprovalStatus", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'ApprovalStatus') IS NULL
ALTER TABLE PM_Tasks ADD ApprovalStatus NVARCHAR(50) NULL
"""),
    ("PM_Tasks.ApprovedBy", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'ApprovedBy') IS NULL
ALTER TABLE PM_Tasks ADD ApprovedBy NVARCHAR(200) NULL
"""),
    ("PM_Tasks.ApprovedAt", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'ApprovedAt') IS NULL
ALTER TABLE PM_Tasks ADD ApprovedAt DATETIME NULL
"""),
    ("PM_Tasks.RejectionNote", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'RejectionNote') IS NULL
ALTER TABLE PM_Tasks ADD RejectionNote NVARCHAR(500) NULL
"""),
    ("PM_Tasks.TaskSource", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'TaskSource') IS NULL
ALTER TABLE PM_Tasks ADD TaskSource NVARCHAR(30) NULL
"""),
    ("PM_Tasks.SourceReference", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'SourceReference') IS NULL
ALTER TABLE PM_Tasks ADD SourceReference NVARCHAR(100) NULL
"""),
    ("PM_Tasks.CreatedByEmployee", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'CreatedByEmployee') IS NULL
ALTER TABLE PM_Tasks ADD CreatedByEmployee UNIQUEIDENTIFIER NULL
"""),
    ("PM_Roles.RoleLevel", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
AND COL_LENGTH('PM_Roles', 'RoleLevel') IS NULL
ALTER TABLE PM_Roles ADD RoleLevel INT DEFAULT 0
"""),
    ("PM_ClientRequests.CreatedAt", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_ClientRequests')
AND COL_LENGTH('PM_ClientRequests', 'CreatedAt') IS NULL
ALTER TABLE PM_ClientRequests ADD CreatedAt DATETIME NULL
"""),
    ("PM_TaskSteps.CompletedAt", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_TaskSteps')
AND COL_LENGTH('PM_TaskSteps', 'CompletedAt') IS NULL
ALTER TABLE PM_TaskSteps ADD CompletedAt DATETIME NULL
"""),
    ("client_users.pm_client_guide", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'client_users')
AND COL_LENGTH('client_users', 'pm_client_guide') IS NULL
ALTER TABLE client_users ADD pm_client_guide NVARCHAR(50) NULL
"""),
    ("IX_PM_Problems_Status", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
AND NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Problems_Status' AND object_id = OBJECT_ID('PM_Problems'))
CREATE INDEX IX_PM_Problems_Status ON PM_Problems(Status)
"""),
    ("IX_PM_Problems_CreatedAt", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
AND NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Problems_CreatedAt' AND object_id = OBJECT_ID('PM_Problems'))
CREATE INDEX IX_PM_Problems_CreatedAt ON PM_Problems(CreatedAt)
"""),
    ("IX_PM_Problems_Status_CreatedAt", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
AND NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Problems_Status_CreatedAt' AND object_id = OBJECT_ID('PM_Problems'))
CREATE INDEX IX_PM_Problems_Status_CreatedAt ON PM_Problems(Status, CreatedAt)
"""),
    ("IX_PM_Problems_UserGuide", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
AND NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Problems_UserGuide' AND object_id = OBJECT_ID('PM_Problems'))
CREATE INDEX IX_PM_Problems_UserGuide ON PM_Problems(UserGuide)
"""),
    ("IX_PM_Problems_EmployeeGuide", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
AND NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Problems_EmployeeGuide' AND object_id = OBJECT_ID('PM_Problems'))
CREATE INDEX IX_PM_Problems_EmployeeGuide ON PM_Problems(EmployeeGuide)
"""),
    ("PM_Problems.CursorNotifyStatus", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
AND COL_LENGTH('PM_Problems', 'CursorNotifyStatus') IS NULL
ALTER TABLE PM_Problems ADD CursorNotifyStatus NVARCHAR(50) NOT NULL CONSTRAINT DF_PM_Problems_CursorNotifyStatus DEFAULT N'Pending'
"""),
    ("PM_Problems.CursorNotifyAt", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
AND COL_LENGTH('PM_Problems', 'CursorNotifyAt') IS NULL
ALTER TABLE PM_Problems ADD CursorNotifyAt DATETIME NULL
"""),
    ("PM_Problems.CursorNotifyAttempts", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
AND COL_LENGTH('PM_Problems', 'CursorNotifyAttempts') IS NULL
ALTER TABLE PM_Problems ADD CursorNotifyAttempts INT NOT NULL CONSTRAINT DF_PM_Problems_CursorNotifyAttempts DEFAULT 0
"""),
    ("IX_PM_Problems_CursorNotifyStatus", """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Problems')
AND NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Problems_CursorNotifyStatus' AND object_id = OBJECT_ID('PM_Problems'))
CREATE INDEX IX_PM_Problems_CursorNotifyStatus ON PM_Problems(CursorNotifyStatus)
"""),
]


def ensure_task_templates_owner(conn) -> None:
    """Add per-employee ownership column on PM_TaskTemplates."""
    cur = conn.cursor()
    try:
        cur.execute("""
IF COL_LENGTH('PM_TaskTemplates', 'OwnerEmployeeGuide') IS NULL
    ALTER TABLE PM_TaskTemplates ADD OwnerEmployeeGuide UNIQUEIDENTIFIER NULL;
""")
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


def ensure_contract_services(conn) -> None:
    """Idempotent create + migrate for PM_ContractServices (safe on startup / first API hit)."""
    cur = conn.cursor()
    try:
        cur.execute("""
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_ContractServices')
CREATE TABLE PM_ContractServices (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ContractGuide UNIQUEIDENTIFIER NOT NULL,
    ServiceName NVARCHAR(300) NOT NULL,
    CostCenterGuide UNIQUEIDENTIFIER NULL,
    AssigneeEmployeeGuide UNIQUEIDENTIFIER NULL,
    Status NVARCHAR(50) DEFAULT N'open',
    TaskGuide UNIQUEIDENTIFIER NULL,
    Notes NVARCHAR(MAX) NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE(),
    CompletedAt DATETIME NULL
)
""")
        # Migrate older minimal schema (EmployeeGuide-only) → full columns
        cur.execute("""
IF COL_LENGTH('PM_ContractServices', 'CostCenterGuide') IS NULL
    ALTER TABLE PM_ContractServices ADD CostCenterGuide UNIQUEIDENTIFIER NULL;
IF COL_LENGTH('PM_ContractServices', 'AssigneeEmployeeGuide') IS NULL
    ALTER TABLE PM_ContractServices ADD AssigneeEmployeeGuide UNIQUEIDENTIFIER NULL;
IF COL_LENGTH('PM_ContractServices', 'Status') IS NULL
    ALTER TABLE PM_ContractServices ADD Status NVARCHAR(50) NULL;
IF COL_LENGTH('PM_ContractServices', 'TaskGuide') IS NULL
    ALTER TABLE PM_ContractServices ADD TaskGuide UNIQUEIDENTIFIER NULL;
IF COL_LENGTH('PM_ContractServices', 'Notes') IS NULL
    ALTER TABLE PM_ContractServices ADD Notes NVARCHAR(MAX) NULL;
IF COL_LENGTH('PM_ContractServices', 'UpdatedAt') IS NULL
    ALTER TABLE PM_ContractServices ADD UpdatedAt DATETIME NULL;
IF COL_LENGTH('PM_ContractServices', 'CompletedAt') IS NULL
    ALTER TABLE PM_ContractServices ADD CompletedAt DATETIME NULL;
""")
        cur.execute("""
IF COL_LENGTH('PM_ContractServices', 'EmployeeGuide') IS NOT NULL
AND COL_LENGTH('PM_ContractServices', 'AssigneeEmployeeGuide') IS NOT NULL
BEGIN
    UPDATE PM_ContractServices
    SET AssigneeEmployeeGuide = EmployeeGuide
    WHERE AssigneeEmployeeGuide IS NULL AND EmployeeGuide IS NOT NULL;
END
""")
        # Relax legacy NOT NULL on EmployeeGuide so new inserts can omit it
        try:
            cur.execute("""
IF EXISTS (
    SELECT 1 FROM sys.columns
    WHERE object_id = OBJECT_ID(N'PM_ContractServices')
      AND name = N'EmployeeGuide' AND is_nullable = 0
)
    ALTER TABLE PM_ContractServices ALTER COLUMN EmployeeGuide UNIQUEIDENTIFIER NULL;
""")
        except Exception:
            pass
        cur.execute("""
IF COL_LENGTH('PM_ContractServices', 'Status') IS NOT NULL
    UPDATE PM_ContractServices SET Status = N'open' WHERE Status IS NULL;
IF COL_LENGTH('PM_ContractServices', 'UpdatedAt') IS NOT NULL
    UPDATE PM_ContractServices SET UpdatedAt = ISNULL(UpdatedAt, GETDATE()) WHERE UpdatedAt IS NULL;
""")
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


SEED_ROLES = """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
AND NOT EXISTS (SELECT 1 FROM PM_Roles)
BEGIN
    INSERT INTO PM_Roles (CardGuide, RoleCode, RoleName, RoleLevel, SortOrder, IsActive) VALUES
        (NEWID(), 'PARTNER', N'شريك', 1, 1, 1),
        (NEWID(), 'DIRECTOR', N'مدير قطاع', 2, 2, 1),
        (NEWID(), 'MANAGER', N'مدير', 3, 3, 1),
        (NEWID(), 'SENIOR', N'أقدم', 4, 4, 1),
        (NEWID(), 'JUNIOR', N'مبتدئ', 5, 5, 1),
        (NEWID(), 'ADMIN', N'مدير نظام', 0, 0, 1),
        (NEWID(), 'CS', N'خدمة العملاء', 3, 6, 1);
END
"""

SEED_CS_DESK = """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_CostCenters')
AND NOT EXISTS (SELECT 1 FROM PM_CostCenters WHERE CostCenterCode = 'CC-CS')
INSERT INTO PM_CostCenters (CardGuide, CostCenterCode, CostCenterName, CostCenterNameEn, SortOrder, IsActive)
VALUES (NEWID(), 'CC-CS', N'خدمة العملاء', 'Customer Service', 0, 1);

IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
AND NOT EXISTS (SELECT 1 FROM PM_Roles WHERE RoleCode = 'CS')
INSERT INTO PM_Roles (CardGuide, RoleCode, RoleName, RoleLevel, SortOrder, IsActive)
VALUES (NEWID(), 'CS', N'خدمة العملاء', 3, 6, 1);
"""


def ensure_all_tables(conn):
    """
    Create missing tables / columns. Returns dict with created, altered, errors.
    """
    cursor = conn.cursor()
    created = []
    altered = []
    errors = []
    skipped = []

    for name, sql in STATEMENTS:
        try:
            cursor.execute(
                "SELECT 1 FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = ?",
                (name,),
            )
            existed = cursor.fetchone() is not None
            cursor.execute(sql)
            conn.commit()
            if existed:
                skipped.append(name)
            else:
                # re-check
                cursor.execute(
                    "SELECT 1 FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = ?",
                    (name,),
                )
                if cursor.fetchone():
                    created.append(name)
                else:
                    skipped.append(name)
        except Exception as e:
            try:
                conn.rollback()
            except Exception:
                pass
            errors.append(f"{name}: {e}")

    for label, sql in ALTERS:
        try:
            cursor.execute(sql)
            conn.commit()
            altered.append(label)
        except Exception as e:
            try:
                conn.rollback()
            except Exception:
                pass
            errors.append(f"{label}: {e}")

    try:
        cursor.execute(SEED_ROLES)
        conn.commit()
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        errors.append(f"seed_roles: {e}")

    try:
        for stmt in SEED_CS_DESK.strip().split(";"):
            s = stmt.strip()
            if s:
                cursor.execute(s)
        conn.commit()
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        errors.append(f"seed_cs_desk: {e}")

    # Extra ensures previously only on API startup
    extras = []
    try:
        ensure_task_templates_owner(conn)
        extras.append("PM_TaskTemplates.OwnerEmployeeGuide")
    except Exception as e:
        errors.append(f"task_templates_owner: {e}")

    try:
        ensure_contract_services(conn)
        extras.append("PM_ContractServices(migrate)")
    except Exception as e:
        errors.append(f"contract_services: {e}")

    try:
        from role_pages import ensure_role_pages_table
        rp = ensure_role_pages_table(conn)
        extras.append("PM_RolePages")
        if rp.get("seeded_roles"):
            extras.append("PM_RolePages.seed:" + ",".join(rp["seeded_roles"]))
    except Exception as e:
        errors.append(f"role_pages: {e}")

    try:
        from document_workflow import ensure_document_workflow_tables
        ensure_document_workflow_tables(conn)
        extras.append("PM_DocumentRequests/Circulation(+ResponseLink)")
    except Exception as e:
        errors.append(f"document_workflow: {e}")

    try:
        from phase2_identity import run_phase2_identity_migration
        run_phase2_identity_migration(conn)
        extras.append("phase2_identity")
    except Exception as e:
        errors.append(f"phase2: {e}")

    try:
        from phase3_task_sources import run_phase3_task_source_migration
        p3 = run_phase3_task_source_migration(conn)
        extras.append("phase3_task_sources")
        if p3.get("columns_ensured"):
            altered.extend(["phase3:" + c for c in p3["columns_ensured"]])
    except Exception as e:
        errors.append(f"phase3: {e}")

    return {
        "status": "success" if not errors else "partial",
        "message": "تم تهيئة الجداول الناقصة فقط (بدون حذف بيانات)",
        "created": created,
        "already_existed": skipped,
        "altered": altered,
        "extras": extras,
        "errors": errors or None,
        "timestamp": datetime.now().isoformat(),
    }


if __name__ == "__main__":
    from config import get_connection_string, get_settings
    import pyodbc

    print("settings:", get_settings())
    conn = pyodbc.connect(get_connection_string(), timeout=15)
    result = ensure_all_tables(conn)
    conn.close()
    print("created:", result["created"])
    print("already:", result["already_existed"])
    print("errors:", result["errors"])
