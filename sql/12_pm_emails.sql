-- =====================================================
-- تكامل الإيميل — ربط الإيميلات بالعملاء والمهام
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Emails')
CREATE TABLE PM_Emails (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER REFERENCES PM_Clients(CardGuide),
    TaskGuide UNIQUEIDENTIFIER REFERENCES PM_Tasks(CardGuide),
    EmailFrom NVARCHAR(200),
    EmailTo NVARCHAR(200),
    Subject NVARCHAR(500),
    BodyPreview NVARCHAR(MAX),
    ReceivedAt DATETIME,
    ExternalId NVARCHAR(200),
    IsLinked BIT DEFAULT 0,
    ConvertedToTask BIT DEFAULT 0,
    CreatedAt DATETIME DEFAULT GETDATE()
);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Emails_Client' AND object_id = OBJECT_ID('PM_Emails'))
CREATE INDEX IX_PM_Emails_Client ON PM_Emails(ClientGuide);
