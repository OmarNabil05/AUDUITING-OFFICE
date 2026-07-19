from config import get_connection_string
import pyodbc

conn = pyodbc.connect(get_connection_string(), timeout=15)
cur = conn.cursor()
stmts = [
    """
    IF COL_LENGTH('PM_ClientRequests', 'CreatedAt') IS NULL
    ALTER TABLE PM_ClientRequests ADD CreatedAt DATETIME NULL
    """,
    """
    UPDATE PM_ClientRequests
    SET CreatedAt = ISNULL(CreatedAt, RequestedDate)
    WHERE CreatedAt IS NULL
    """,
    """
    IF COL_LENGTH('PM_TaskSteps', 'CompletedAt') IS NULL
    ALTER TABLE PM_TaskSteps ADD CompletedAt DATETIME NULL
    """,
    """
    UPDATE PM_TaskSteps
    SET CompletedAt = ISNULL(CompletedAt, CompletedDate)
    WHERE CompletedAt IS NULL
    """,
]
for i, sql in enumerate(stmts, 1):
    try:
        cur.execute(sql)
        conn.commit()
        print(i, "ok")
    except Exception as e:
        conn.rollback()
        print(i, "err", e)
conn.close()
