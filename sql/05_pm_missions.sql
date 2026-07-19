-- =====================================================
-- المأموريات — Practice Management
-- مأموريات ضريبية، جلسات، لجان
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Missions')
CREATE TABLE PM_Missions (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Clients(CardGuide),
    MissionNumber NVARCHAR(50),
    Authority NVARCHAR(200),
    MissionDate DATE,
    AssignedTo NVARCHAR(100),
    Status NVARCHAR(50) DEFAULT N'قيد التنفيذ',
    GPS_Lat DECIMAL(18,8),
    GPS_Long DECIMAL(18,8),
    Protocol NVARCHAR(MAX),
    Notes NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE()
);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Missions_Client' AND object_id = OBJECT_ID('PM_Missions'))
CREATE INDEX IX_PM_Missions_Client ON PM_Missions(ClientGuide);
