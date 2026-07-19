-- =====================================================
-- العقود — Practice Management
-- عقود الخدمات مع العملاء
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Contracts')
CREATE TABLE PM_Contracts (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NOT NULL,
    ContractNumber NVARCHAR(50),
    StartDate DATE,
    EndDate DATE,
    ServiceType NVARCHAR(100),
    Amount DECIMAL(18,2),
    CurrencyCode NVARCHAR(10) DEFAULT N'EGP',
    Notes NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE(),
    CONSTRAINT FK_PM_Contracts_Client FOREIGN KEY (ClientGuide) REFERENCES PM_Clients(CardGuide)
);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Contracts_Client' AND object_id = OBJECT_ID('PM_Contracts'))
CREATE INDEX IX_PM_Contracts_Client ON PM_Contracts(ClientGuide);
