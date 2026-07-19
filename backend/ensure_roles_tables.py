"""Create PM_Roles / PM_Users / permissions tables if missing (safe, no DROP)."""
from config import get_connection_string, get_settings
import pyodbc

STATEMENTS = [
    """
    IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
    CREATE TABLE PM_Roles (
        CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        RoleCode NVARCHAR(50) UNIQUE NOT NULL,
        RoleName NVARCHAR(200) NOT NULL,
        RoleNameEn NVARCHAR(100) NULL,
        RoleLevel INT DEFAULT 0,
        SortOrder INT DEFAULT 0,
        IsActive BIT DEFAULT 1,
        CreatedAt DATETIME DEFAULT GETDATE()
    )
    """,
    """
    IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
    AND COL_LENGTH('PM_Roles', 'RoleLevel') IS NULL
    ALTER TABLE PM_Roles ADD RoleLevel INT DEFAULT 0
    """,
    """
    IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
    AND COL_LENGTH('PM_Roles', 'SortOrder') IS NULL
    ALTER TABLE PM_Roles ADD SortOrder INT DEFAULT 0
    """,
    """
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
        CostCenterGuide UNIQUEIDENTIFIER,
        IsActive BIT DEFAULT 1,
        LastLoginAt DATETIME,
        CreatedAt DATETIME DEFAULT GETDATE()
    )
    """,
    """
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
    )
    """,
    """
    IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_UserPermissions')
    CREATE TABLE PM_UserPermissions (
        CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        UserGuide UNIQUEIDENTIFIER NOT NULL REFERENCES PM_Users(CardGuide),
        PermissionCode NVARCHAR(100) NOT NULL,
        Granted BIT DEFAULT 1,
        CreatedAt DATETIME DEFAULT GETDATE()
    )
    """,
    """
    IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
    AND NOT EXISTS (SELECT 1 FROM PM_Roles)
    BEGIN
        INSERT INTO PM_Roles (CardGuide, RoleCode, RoleName, RoleLevel, SortOrder, IsActive) VALUES
            (NEWID(), 'PARTNER', N'شريك', 1, 1, 1),
            (NEWID(), 'DIRECTOR', N'مدير قطاع', 2, 2, 1),
            (NEWID(), 'MANAGER', N'مدير', 3, 3, 1),
            (NEWID(), 'SENIOR', N'أقدم', 4, 4, 1),
            (NEWID(), 'JUNIOR', N'مبتدئ', 5, 5, 1),
            (NEWID(), 'ADMIN', N'مدير نظام', 0, 0, 1);
    END
    """,
]


def main():
    print("settings:", get_settings())
    conn = pyodbc.connect(get_connection_string(), timeout=15)
    cur = conn.cursor()
    for i, sql in enumerate(STATEMENTS, 1):
        try:
            cur.execute(sql)
            conn.commit()
            print(f"[{i}] ok")
        except Exception as e:
            conn.rollback()
            print(f"[{i}] error: {e}")
    cur.execute(
        "SELECT name FROM sys.tables WHERE name IN "
        "('PM_Roles','PM_Users','PM_Permissions','PM_UserPermissions') ORDER BY name"
    )
    print("tables:", [r[0] for r in cur.fetchall()])
    cur.execute("SELECT RoleCode, RoleName, RoleLevel FROM PM_Roles ORDER BY RoleLevel")
    print("roles:", cur.fetchall())
    conn.close()


if __name__ == "__main__":
    main()
