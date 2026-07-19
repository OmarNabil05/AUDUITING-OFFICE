-- =====================================================
-- المستندات — Practice Management
-- أرشفة مع ربط Google Drive
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Documents')
CREATE TABLE PM_Documents (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER REFERENCES PM_Clients(CardGuide),
    MissionGuide UNIQUEIDENTIFIER REFERENCES PM_Missions(CardGuide),
    TaskGuide UNIQUEIDENTIFIER REFERENCES PM_Tasks(CardGuide),
    DocumentName NVARCHAR(300),
    DocumentType NVARCHAR(50),
    DriveFileId NVARCHAR(200),
    DriveWebLink NVARCHAR(500),
    FileSize BIGINT,
    Version INT DEFAULT 1,
    UploadedBy NVARCHAR(100),
    UploadedAt DATETIME DEFAULT GETDATE(),
    GPS_Lat DECIMAL(18,8),
    GPS_Long DECIMAL(18,8)
);
