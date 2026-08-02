"""
Phase 3 — Non-destructive TaskSource migration.

Adds TaskSource / SourceReference / CreatedByEmployee and backfills:
- CS routing tasks → CUSTOMER_SERVICE (+ assignment id when known)
- Remaining null sources → SELF

Does not drop columns or rewrite TaskType.
"""
from __future__ import annotations

from typing import Any, Dict


TASK_SOURCE_ALTERS = [
    (
        "TaskSource",
        """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'TaskSource') IS NULL
ALTER TABLE PM_Tasks ADD TaskSource NVARCHAR(30) NULL
""",
    ),
    (
        "SourceReference",
        """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'SourceReference') IS NULL
ALTER TABLE PM_Tasks ADD SourceReference NVARCHAR(100) NULL
""",
    ),
    (
        "CreatedByEmployee",
        """
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND COL_LENGTH('PM_Tasks', 'CreatedByEmployee') IS NULL
ALTER TABLE PM_Tasks ADD CreatedByEmployee UNIQUEIDENTIFIER NULL
""",
    ),
]


def ensure_task_source_columns(cur) -> list:
    applied = []
    for name, sql in TASK_SOURCE_ALTERS:
        cur.execute(sql)
        applied.append(name)
    return applied


def run_phase3_task_source_migration(conn) -> Dict[str, Any]:
    cur = conn.cursor()
    report: Dict[str, Any] = {
        "columns_ensured": [],
        "routing_mapped": 0,
        "self_defaulted": 0,
        "already_set": 0,
        "errors": [],
    }
    try:
        report["columns_ensured"] = ensure_task_source_columns(cur)

        # Via RoutingAssignments.TaskGuide (authoritative)
        cur.execute(
            """
            UPDATE t
            SET t.TaskSource = N'CUSTOMER_SERVICE',
                t.SourceReference = COALESCE(t.SourceReference, CAST(a.CardGuide AS NVARCHAR(100)))
            FROM PM_Tasks t
            INNER JOIN PM_RoutingAssignments a ON a.TaskGuide = t.CardGuide
            WHERE t.TaskSource IS NULL OR t.TaskSource = N''
            """
        )
        report["routing_mapped"] += cur.rowcount or 0

        # Via TaskType / Notes heuristic for orphans
        cur.execute(
            """
            UPDATE PM_Tasks
            SET TaskSource = N'CUSTOMER_SERVICE'
            WHERE (TaskSource IS NULL OR TaskSource = N'')
              AND (
                    TaskType = N'routing'
                 OR Notes LIKE N'مراسلة:%'
              )
            """
        )
        report["routing_mapped"] += cur.rowcount or 0

        cur.execute(
            """
            SELECT COUNT(*) FROM PM_Tasks
            WHERE TaskSource IS NOT NULL AND TaskSource <> N''
            """
        )
        already = cur.fetchone()[0] or 0

        cur.execute(
            """
            UPDATE PM_Tasks
            SET TaskSource = N'SELF'
            WHERE TaskSource IS NULL OR TaskSource = N''
            """
        )
        report["self_defaulted"] = cur.rowcount or 0
        report["already_set"] = max(0, already - report["routing_mapped"])

        conn.commit()
    except Exception as ex:
        try:
            conn.rollback()
        except Exception:
            pass
        report["errors"].append(str(ex))
        raise
    return report
