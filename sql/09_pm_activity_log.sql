-- =====================================================
-- سجل النشاط — Practice Management
-- Audit Trail / Digital Twin
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_ActivityLog')
CREATE TABLE PM_ActivityLog (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EntityType NVARCHAR(50),
    EntityId UNIQUEIDENTIFIER,
    Action NVARCHAR(50),
    UserId NVARCHAR(100),
    Details NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE()
);
