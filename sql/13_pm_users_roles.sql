-- =====================================================
-- المستخدمون والصلاحيات — Practice Management
-- مرجع: TBL013 في إكسترا (مجموعات المستخدمين/أدوار)
-- =====================================================

-- الأدوار (Partner, Manager, Senior, Junior, ...)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
CREATE TABLE PM_Roles (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleCode NVARCHAR(50) NOT NULL,
    RoleName NVARCHAR(100) NOT NULL,
    RoleNameEn NVARCHAR(100),
    SortOrder INT DEFAULT 0,
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
);

-- المستخدمون
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Users')
CREATE TABLE PM_Users (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    UserName NVARCHAR(100) NOT NULL,
    PasswordHash NVARCHAR(255),
    FullName NVARCHAR(200),
    Email NVARCHAR(100),
    Phone NVARCHAR(50),
    RoleGuide UNIQUEIDENTIFIER REFERENCES PM_Roles(CardGuide),
    EmployeeGuide UNIQUEIDENTIFIER,
    CostCenterGuide UNIQUEIDENTIFIER REFERENCES PM_CostCenters(CardGuide),
    IsActive BIT DEFAULT 1,
    LastLoginAt DATETIME,
    CreatedAt DATETIME DEFAULT GETDATE()
);

-- الصلاحيات (ربط دور بصلاحية)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Permissions')
CREATE TABLE PM_Permissions (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Roles(CardGuide),
    PermissionCode NVARCHAR(100) NOT NULL,
    PermissionName NVARCHAR(150),
    CanView BIT DEFAULT 1,
    CanCreate BIT DEFAULT 0,
    CanEdit BIT DEFAULT 0,
    CanDelete BIT DEFAULT 0,
    CanApprove BIT DEFAULT 0,
    CreatedAt DATETIME DEFAULT GETDATE()
);

-- صلاحيات إضافية للمستخدم (تجاوز دور)
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_UserPermissions')
CREATE TABLE PM_UserPermissions (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    UserGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Users(CardGuide),
    PermissionCode NVARCHAR(100) NOT NULL,
    Granted BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Users_UserName' AND object_id = OBJECT_ID('PM_Users'))
CREATE UNIQUE INDEX IX_PM_Users_UserName ON PM_Users(UserName);
