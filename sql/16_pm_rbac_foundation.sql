-- =====================================================
-- RBAC Foundation — نظام الصلاحيات Enterprise
-- =====================================================

-- الأدوار (Roles)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles_Full')
CREATE TABLE PM_Roles_Full (
    RoleGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleCode NVARCHAR(50) UNIQUE NOT NULL,
    RoleName NVARCHAR(200) NOT NULL,
    RoleLevel INT DEFAULT 0, -- 1=Partner, 2=Director, 3=Manager, 4=Senior, 5=Junior, 6=Support
    Description NVARCHAR(MAX),
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
);

-- Permissions (ما يمكن لكل role أن يفعله)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Permissions_Full')
CREATE TABLE PM_Permissions_Full (
    PermGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Roles_Full(RoleGuide),
    Module NVARCHAR(50), -- 'clients', 'tasks', 'cases', 'billing', 'reports', 'admin'
    Action NVARCHAR(50), -- 'view', 'create', 'edit', 'delete', 'approve', 'submit'
    CanDo BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
);

-- Assign Users to Roles
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_UserRoles')
CREATE TABLE PM_UserRoles (
    UserGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Users(CardGuide),
    RoleGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Roles_Full(RoleGuide),
    AssignedAt DATETIME DEFAULT GETDATE(),
    PRIMARY KEY (UserGuide, RoleGuide)
);

-- التسلسل الهرمي (Hierarchy for Approvals)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Hierarchy')
CREATE TABLE PM_Hierarchy (
    HierarchyGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EmployeeGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Employees(CardGuide),
    ManagerGuide UNIQUEIDENTIFIER REFERENCES PM_Employees(CardGuide),
    DepartmentGuide UNIQUEIDENTIFIER,
    ReportingLevel INT DEFAULT 0, -- عمق التسلسل
    EffectiveDate DATE DEFAULT CAST(GETDATE() AS DATE),
    EndDate DATE,
    IsActive BIT DEFAULT 1,
    CONSTRAINT FK_Hierarchy_Manager FOREIGN KEY (ManagerGuide) REFERENCES PM_Employees(CardGuide)
);

-- Seed Roles
INSERT INTO PM_Roles_Full (RoleCode, RoleName, RoleLevel, Description) VALUES
(N'PARTNER', N'شريك/صاحب المكتب', 1, N'رؤية استراتيجية، اعتماد نهائي'),
(N'DIRECTOR', N'مدير قطاع', 2, N'إدارة قطاع كامل (ضرائب/مراجعة/محاسبة)'),
(N'MANAGER', N'مدير', 3, N'إدارة يومية للفريق والمهام'),
(N'SENIOR', N'محاسب/مراجع أول', 4, N'تنفيذ مهام معقدة، مراجعة juniors'),
(N'JUNIOR', N'محاسب/مراجع مبتدئ', 5, N'تنفيذ مهام موكلة، إدخال بيانات'),
(N'BILLING', N'قسم المحاسبة', 6, N'فواتير وتحصيل'),
(N'HR', N'موارد بشرية', 6, N'إدارة الموظفين'),
(N'IT_ADMIN', N'مسؤول IT', 6, N'إدارة النظام والصلاحيات');

-- =====================================================
-- Cases System (المشاريع / الملفات)
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Cases')
CREATE TABLE PM_Cases (
    CaseGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Clients(CardGuide),
    CaseCode NVARCHAR(50),
    CaseName NVARCHAR(300) NOT NULL,
    CaseType NVARCHAR(100), -- 'VAT Declaration', 'Audit', 'Tax Consultation', 'Accounting', 'Court', 'Mission'
    Status NVARCHAR(50) DEFAULT N'مفتوحة', -- Open, In Progress, Pending Review, Approved, Closed, On Hold
    RiskLevel INT DEFAULT 1, -- 1=Low, 2=Medium, 3=High
    OwnerGuide UNIQUEIDENTIFIER REFERENCES PM_Employees(CardGuide),
    ManagerGuide UNIQUEIDENTIFIER REFERENCES PM_Employees(CardGuide),
    SLADays INT DEFAULT 0,
    StartDate DATETIME DEFAULT GETDATE(),
    DueDate DATETIME,
    ApprovedAt DATETIME,
    ApprovedBy UNIQUEIDENTIFIER,
    ClosedAt DATETIME,
    Budget DECIMAL(18,2),
    ActualCost DECIMAL(18,2),
    CreatedAt DATETIME DEFAULT GETDATE(),
    INDEX IX_Cases_Client (ClientGuide),
    INDEX IX_Cases_Owner (OwnerGuide),
    INDEX IX_Cases_Status (Status)
);

-- =====================================================
-- Workflow Tasks (المهام - تحت ملف/Case)
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_WorkflowTasks')
CREATE TABLE PM_WorkflowTasks (
    TaskGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    CaseGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Cases(CaseGuide),
    ClientGuide UNIQUEIDENTIFIER REFERENCES PM_Clients(CardGuide),
    TaskCode NVARCHAR(50),
    TaskName NVARCHAR(300) NOT NULL,
    TaskType NVARCHAR(100), -- 'Data Entry', 'Review', 'Document Preparation', 'Meeting', 'Approval'
    Sequence INT DEFAULT 0, -- ترتيب التنفيذ
    Status NVARCHAR(50) DEFAULT N'مفتوحة', -- Open, In Progress, Pending Review, Done, Rejected, Blocked
    Priority INT DEFAULT 3, -- 1=Critical, 2=High, 3=Normal, 4=Low
    AssignedToGuide UNIQUEIDENTIFIER REFERENCES PM_Employees(CardGuide),
    ReviewedByGuide UNIQUEIDENTIFIER REFERENCES PM_Employees(CardGuide),
    StartDate DATETIME,
    DueDate DATETIME,
    ActualDuration INT, -- بالساعات
    EstimatedDuration INT,
    CompletedAt DATETIME,
    Notes NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE(),
    INDEX IX_Tasks_Case (CaseGuide),
    INDEX IX_Tasks_Assigned (AssignedToGuide),
    INDEX IX_Tasks_Status (Status)
);

-- =====================================================
-- Document Management
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_DocumentsMeta')
CREATE TABLE PM_DocumentsMeta (
    DocGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    CaseGuide UNIQUEIDENTIFIER REFERENCES PM_Cases(CaseGuide),
    ClientGuide UNIQUEIDENTIFIER REFERENCES PM_Clients(CardGuide),
    DocName NVARCHAR(300) NOT NULL,
    DocType NVARCHAR(100), -- Invoice, Receipt, Declaration, Report, Contract
    Classification NVARCHAR(100), -- Public, Confidential, Internal
    DriveFileId NVARCHAR(200),
    DriveLink NVARCHAR(500),
    OCRText NVARCHAR(MAX),
    IsProcessed BIT DEFAULT 0,
    UploadedByGuide UNIQUEIDENTIFIER,
    UploadedAt DATETIME DEFAULT GETDATE(),
    Version INT DEFAULT 1,
    INDEX IX_Docs_Case (CaseGuide),
    INDEX IX_Docs_Client (ClientGuide)
);

-- =====================================================
-- Audit Trail (تتبع كل حركة)
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_AuditLog')
CREATE TABLE PM_AuditLog (
    LogGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EntityType NVARCHAR(100), -- 'Case', 'Task', 'Document', 'Client', 'User'
    EntityGuide UNIQUEIDENTIFIER,
    Action NVARCHAR(50), -- 'Create', 'Update', 'Delete', 'Approve', 'Submit'
    ChangedByGuide UNIQUEIDENTIFIER REFERENCES PM_Users(CardGuide),
    OldValue NVARCHAR(MAX),
    NewValue NVARCHAR(MAX),
    Reason NVARCHAR(500),
    IPAddress NVARCHAR(50),
    Timestamp DATETIME DEFAULT GETDATE(),
    INDEX IX_Audit_Entity (EntityType, EntityGuide),
    INDEX IX_Audit_User (ChangedByGuide),
    INDEX IX_Audit_Time (Timestamp)
);
