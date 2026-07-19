-- SQL migrations للنظام الجديد للمهام
-- قاعدة بيانات SQL Server

-- ============================================================
-- 1. PM_TaskTemplates — قوالب المهام الاعتيادية
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_TaskTemplates')
BEGIN
    CREATE TABLE PM_TaskTemplates (
        CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        TemplateName NVARCHAR(255) NOT NULL,
        Description NVARCHAR(MAX),
        RecurrenceType NVARCHAR(50) NOT NULL, -- 'daily', 'weekly', 'monthly', 'quarterly', 'yearly'
        RecurrenceDay INT, -- 1-31 للأيام الشهرية، 1-7 للأيام الأسبوعية
        RecurrenceDayOfWeek INT, -- 1-7 يوم الأسبوع (للأسبوعية)
        RecurrenceMonth INT, -- الشهر للسنوية
        IsActive BIT DEFAULT 1,
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE(),
        CreatedBy NVARCHAR(255)
    )
    PRINT 'جدول PM_TaskTemplates تم إنشاؤه بنجاح'
END
ELSE
    PRINT 'جدول PM_TaskTemplates موجود بالفعل'
GO

-- ============================================================
-- 2. PM_TaskTemplateSteps — خطوات قوالب المهام
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_TaskTemplateSteps')
BEGIN
    CREATE TABLE PM_TaskTemplateSteps (
        CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        TemplateGuide UNIQUEIDENTIFIER NOT NULL,
        StepNumber INT NOT NULL,
        StepDescription NVARCHAR(MAX) NOT NULL,
        WeightPercentage DECIMAL(5,2) NOT NULL, -- 0-100
        Notes NVARCHAR(MAX),
        CreatedAt DATETIME DEFAULT GETDATE(),
        
        FOREIGN KEY (TemplateGuide) REFERENCES PM_TaskTemplates(CardGuide) ON DELETE CASCADE,
        CONSTRAINT UQ_TemplateStep UNIQUE (TemplateGuide, StepNumber)
    )
    PRINT 'جدول PM_TaskTemplateSteps تم إنشاؤه بنجاح'
END
ELSE
    PRINT 'جدول PM_TaskTemplateSteps موجود بالفعل'
GO

-- ============================================================
-- 3. تحديث PM_Tasks (إذا لم تكن موجودة بالفعل)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
BEGIN
    CREATE TABLE PM_Tasks (
        CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        TaskName NVARCHAR(255) NOT NULL,
        TaskType NVARCHAR(50) NOT NULL, -- 'recurring', 'adhoc'
        TemplateGuide UNIQUEIDENTIFIER, -- لو recurring
        ClientGuide UNIQUEIDENTIFIER, -- اختياري
        AssignedToEmployee UNIQUEIDENTIFIER,
        Status NVARCHAR(50) DEFAULT 'pending', -- 'pending', 'in-progress', 'completed', 'cancelled'
        ProgressPercentage DECIMAL(5,2) DEFAULT 0,
        StartDate DATETIME,
        DueDate DATETIME,
        CompletedDate DATETIME,
        Priority INT DEFAULT 3, -- 1 (عالي), 2 (متوسط), 3 (منخفض)
        Description NVARCHAR(MAX),
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE(),
        
        FOREIGN KEY (TemplateGuide) REFERENCES PM_TaskTemplates(CardGuide),
        FOREIGN KEY (ClientGuide) REFERENCES PM_Clients(CardGuide),
        FOREIGN KEY (AssignedToEmployee) REFERENCES PM_Employees(CardGuide)
    )
    PRINT 'جدول PM_Tasks تم إنشاؤه بنجاح'
END
ELSE
    PRINT 'جدول PM_Tasks موجود بالفعل'
GO

-- ============================================================
-- 4. PM_TaskSteps — خطوات المهام المنفذة (adhoc + recurring)
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_TaskSteps')
BEGIN
    CREATE TABLE PM_TaskSteps (
        CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        TaskGuide UNIQUEIDENTIFIER NOT NULL,
        StepNumber INT NOT NULL,
        StepDescription NVARCHAR(MAX) NOT NULL,
        WeightPercentage DECIMAL(5,2) NOT NULL, -- 0-100
        IsCompleted BIT DEFAULT 0,
        CompletedDate DATETIME,
        CompletedBy NVARCHAR(255),
        Notes NVARCHAR(MAX),
        CreatedAt DATETIME DEFAULT GETDATE(),
        UpdatedAt DATETIME DEFAULT GETDATE(),
        
        FOREIGN KEY (TaskGuide) REFERENCES PM_Tasks(CardGuide) ON DELETE CASCADE,
        CONSTRAINT UQ_TaskStep UNIQUE (TaskGuide, StepNumber)
    )
    PRINT 'جدول PM_TaskSteps تم إنشاؤه بنجاح'
END
ELSE
    PRINT 'جدول PM_TaskSteps موجود بالفعل'
GO

-- ============================================================
-- 5. PM_Reminders — نظام التذكيرات
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Reminders')
BEGIN
    CREATE TABLE PM_Reminders (
        CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        TaskGuide UNIQUEIDENTIFIER NOT NULL,
        ReminderType NVARCHAR(50) NOT NULL, -- 'before_deadline', 'overdue', 'custom', 'milestone'
        ReminderTime DATETIME NOT NULL,
        Message NVARCHAR(MAX) NOT NULL,
        NotifiedEmployee UNIQUEIDENTIFIER,
        IsRead BIT DEFAULT 0,
        ReadAt DATETIME,
        CreatedAt DATETIME DEFAULT GETDATE(),
        
        FOREIGN KEY (TaskGuide) REFERENCES PM_Tasks(CardGuide) ON DELETE CASCADE,
        FOREIGN KEY (NotifiedEmployee) REFERENCES PM_Employees(CardGuide)
    )
    PRINT 'جدول PM_Reminders تم إنشاؤه بنجاح'
END
ELSE
    PRINT 'جدول PM_Reminders موجود بالفعل'
GO

-- ============================================================
-- 6. PM_ClientRequests — طلبات العملاء
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_ClientRequests')
BEGIN
    CREATE TABLE PM_ClientRequests (
        CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        ClientGuide UNIQUEIDENTIFIER NOT NULL,
        RequestType NVARCHAR(50) NOT NULL, -- 'document', 'consultation', 'analysis', 'service', 'other'
        Description NVARCHAR(MAX) NOT NULL,
        Status NVARCHAR(50) DEFAULT 'pending', -- 'pending', 'in-progress', 'completed', 'cancelled'
        CanBeConvertedToTask BIT DEFAULT 1,
        AssignedToEmployee UNIQUEIDENTIFIER,
        Priority INT DEFAULT 3,
        RequestedDate DATETIME DEFAULT GETDATE(),
        DueDate DATETIME,
        CompletedDate DATETIME,
        Notes NVARCHAR(MAX),
        
        FOREIGN KEY (ClientGuide) REFERENCES PM_Clients(CardGuide),
        FOREIGN KEY (AssignedToEmployee) REFERENCES PM_Employees(CardGuide)
    )
    PRINT 'جدول PM_ClientRequests تم إنشاؤه بنجاح'
END
ELSE
    PRINT 'جدول PM_ClientRequests موجود بالفعل'
GO

-- ============================================================
-- إنشاء Indexes للأداء
-- ============================================================
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_TaskTemplates_Active')
BEGIN
    CREATE INDEX IX_TaskTemplates_Active ON PM_TaskTemplates(IsActive)
END

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_Tasks_Type_Status')
BEGIN
    CREATE INDEX IX_Tasks_Type_Status ON PM_Tasks(TaskType, Status)
END

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_Tasks_AssignedTo')
BEGIN
    CREATE INDEX IX_Tasks_AssignedTo ON PM_Tasks(AssignedToEmployee)
END

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_Tasks_Client')
BEGIN
    CREATE INDEX IX_Tasks_Client ON PM_Tasks(ClientGuide)
END

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_ClientRequests_Status')
BEGIN
    CREATE INDEX IX_ClientRequests_Status ON PM_ClientRequests(Status)
END

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_ClientRequests_Client')
BEGIN
    CREATE INDEX IX_ClientRequests_Client ON PM_ClientRequests(ClientGuide)
END

PRINT '✅ جميع الجداول والـ Indexes تم إنشاؤها بنجاح'
