-- =====================================================
-- الموظفون — Practice Management
-- مرتبط بـ HR وCapacity Planning
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Employees')
CREATE TABLE PM_Employees (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EmployeeName NVARCHAR(200) NOT NULL,
    Role NVARCHAR(100),
    CostCenterGuide UNIQUEIDENTIFIER REFERENCES PM_CostCenters(CardGuide),
    Phone NVARCHAR(50),
    Email NVARCHAR(100),
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
);
