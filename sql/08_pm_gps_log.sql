-- =====================================================
-- تتبع GPS — Practice Management
-- تسجيل مواقع المندوبين
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_GPS_Log')
CREATE TABLE PM_GPS_Log (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EmployeeGuide UNIQUEIDENTIFIER,
    MissionGuide UNIQUEIDENTIFIER,
    GPS_Lat DECIMAL(18,8) NOT NULL,
    GPS_Long DECIMAL(18,8) NOT NULL,
    LoggedAt DATETIME DEFAULT GETDATE(),
    EventType NVARCHAR(50)
);
