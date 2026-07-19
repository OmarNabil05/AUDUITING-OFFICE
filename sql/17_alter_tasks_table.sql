-- تعديل جدول PM_Tasks الموجود لإضافة الأعمدة الجديدة
-- والحفاظ على البيانات القديمة

-- ============================================================
-- 1. إضافة الأعمدة الجديدة إلى PM_Tasks
-- ============================================================

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = 'PM_Tasks' AND COLUMN_NAME = 'TaskName')
BEGIN
    ALTER TABLE PM_Tasks ADD TaskName NVARCHAR(255)
    PRINT '✅ تم إضافة عمود TaskName'
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = 'PM_Tasks' AND COLUMN_NAME = 'TaskType')
BEGIN
    ALTER TABLE PM_Tasks ADD TaskType NVARCHAR(50) DEFAULT 'adhoc'
    PRINT '✅ تم إضافة عمود TaskType'
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = 'PM_Tasks' AND COLUMN_NAME = 'TemplateGuide')
BEGIN
    ALTER TABLE PM_Tasks ADD TemplateGuide UNIQUEIDENTIFIER
    PRINT '✅ تم إضافة عمود TemplateGuide'
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = 'PM_Tasks' AND COLUMN_NAME = 'AssignedToEmployee')
BEGIN
    ALTER TABLE PM_Tasks ADD AssignedToEmployee UNIQUEIDENTIFIER
    PRINT '✅ تم إضافة عمود AssignedToEmployee'
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = 'PM_Tasks' AND COLUMN_NAME = 'ProgressPercentage')
BEGIN
    ALTER TABLE PM_Tasks ADD ProgressPercentage DECIMAL(5,2) DEFAULT 0
    PRINT '✅ تم إضافة عمود ProgressPercentage'
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = 'PM_Tasks' AND COLUMN_NAME = 'StartDate')
BEGIN
    ALTER TABLE PM_Tasks ADD StartDate DATETIME
    PRINT '✅ تم إضافة عمود StartDate'
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = 'PM_Tasks' AND COLUMN_NAME = 'CompletedDate')
BEGIN
    ALTER TABLE PM_Tasks ADD CompletedDate DATETIME
    PRINT '✅ تم إضافة عمود CompletedDate'
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = 'PM_Tasks' AND COLUMN_NAME = 'Description')
BEGIN
    ALTER TABLE PM_Tasks ADD Description NVARCHAR(MAX)
    PRINT '✅ تم إضافة عمود Description'
END

IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS 
              WHERE TABLE_NAME = 'PM_Tasks' AND COLUMN_NAME = 'UpdatedAt')
BEGIN
    ALTER TABLE PM_Tasks ADD UpdatedAt DATETIME DEFAULT GETDATE()
    PRINT '✅ تم إضافة عمود UpdatedAt'
END

-- ============================================================
-- 2. نسخ البيانات القديمة إلى الأعمدة الجديدة
-- ============================================================

UPDATE PM_Tasks 
SET 
    TaskName = ISNULL(TaskTitle, 'مهمة بدون عنوان'),
    AssignedToEmployee = (SELECT TOP 1 CardGuide FROM PM_Employees),
    TaskType = 'adhoc',
    Description = ISNULL(Notes, '')
WHERE TaskName IS NULL

PRINT '✅ تم نسخ البيانات القديمة'

-- ============================================================
-- 3. إضافة Foreign Keys
-- ============================================================

IF NOT EXISTS (SELECT * FROM sys.foreign_keys 
               WHERE name = 'FK_Tasks_Template')
BEGIN
    ALTER TABLE PM_Tasks
    ADD CONSTRAINT FK_Tasks_Template 
        FOREIGN KEY (TemplateGuide) REFERENCES PM_TaskTemplates(CardGuide)
    PRINT '✅ تم إضافة Foreign Key للـ TemplateGuide'
END

IF NOT EXISTS (SELECT * FROM sys.foreign_keys 
               WHERE name = 'FK_Tasks_Employee')
BEGIN
    ALTER TABLE PM_Tasks
    ADD CONSTRAINT FK_Tasks_Employee 
        FOREIGN KEY (AssignedToEmployee) REFERENCES PM_Employees(CardGuide)
    PRINT '✅ تم إضافة Foreign Key للـ AssignedToEmployee'
END

PRINT '✅ انتهى التعديل بنجاح'
