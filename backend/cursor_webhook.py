"""
Outbound Cursor Automation webhook (server-side only).

Official mechanism (cursor.com/docs/cloud-agent/automations):
- Save a webhook-triggered Automation → Cursor issues URL + API key
- POST JSON with Authorization: Bearer <token>
"""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from typing import Optional

logger = logging.getLogger(__name__)

_MAX_ATTEMPTS = 5
_TIMEOUT_SEC = 15


def _settings_json() -> dict:
    try:
        from config import BASE_DIR
        path = os.path.join(BASE_DIR, "config", "settings.json")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f) or {}
    except Exception:
        pass
    return {}


def get_cursor_webhook_url() -> str:
    return (
        (os.environ.get("CURSOR_AUTOMATION_WEBHOOK_URL") or "").strip()
        or (_settings_json().get("cursor_automation_webhook_url") or "").strip()
    )


def get_cursor_webhook_token() -> str:
    return (
        (os.environ.get("CURSOR_AUTOMATION_AUTH_TOKEN") or "").strip()
        or (_settings_json().get("cursor_automation_auth_token") or "").strip()
    )


def get_problems_api_public_base_url() -> str:
    return (
        (os.environ.get("PROBLEMS_API_PUBLIC_BASE_URL") or "").strip()
        or (_settings_json().get("problems_api_public_base_url") or "").strip()
    )


def _set_notify(conn_factory, problem_id: str, status: str, bump_attempt: bool = False) -> int:
    """Update notify fields. Returns rows affected."""
    conn = conn_factory()
    if not conn:
        return 0
    try:
        cur = conn.cursor()
        if bump_attempt:
            cur.execute(
                """
                UPDATE PM_Problems
                SET CursorNotifyStatus = ?,
                    CursorNotifyAttempts = ISNULL(CursorNotifyAttempts, 0) + 1,
                    UpdatedAt = GETDATE()
                WHERE ProblemId = ?
                  AND CursorNotifyStatus IN (N'Pending', N'Failed')
                  AND ISNULL(CursorNotifyAttempts, 0) < ?
                """,
                (status, problem_id, _MAX_ATTEMPTS),
            )
        elif status == "Sent":
            cur.execute(
                """
                UPDATE PM_Problems
                SET CursorNotifyStatus = N'Sent',
                    CursorNotifyAt = GETDATE(),
                    UpdatedAt = GETDATE()
                WHERE ProblemId = ?
                  AND CursorNotifyStatus = N'Sending'
                """,
                (problem_id,),
            )
        else:
            cur.execute(
                """
                UPDATE PM_Problems
                SET CursorNotifyStatus = ?,
                    UpdatedAt = GETDATE()
                WHERE ProblemId = ?
                """,
                (status, problem_id),
            )
        n = cur.rowcount if cur.rowcount is not None else 0
        conn.commit()
        return int(n)
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        logger.exception("Cursor notify status update failed for %s: %s", problem_id, e)
        return 0
    finally:
        try:
            conn.close()
        except Exception:
            pass


def post_cursor_automation_webhook(problem_id: str) -> bool:
    """
    POST {"problemId": "..."} to the configured Cursor Automation webhook.
    Returns True only on HTTP 2xx.
    """
    url = get_cursor_webhook_url()
    token = get_cursor_webhook_token()
    if not url:
        logger.info("Cursor webhook skipped (no CURSOR_AUTOMATION_WEBHOOK_URL) problemId=%s", problem_id)
        return False
    if not token:
        logger.error("Cursor webhook configured without auth token; refusing to send problemId=%s", problem_id)
        return False

    payload = json.dumps({"problemId": problem_id}, separators=(",", ":")).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "PracticeManagement-Problems/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=_TIMEOUT_SEC) as resp:
            code = getattr(resp, "status", None) or resp.getcode()
            ok = 200 <= int(code) < 300
            if not ok:
                logger.error("Cursor webhook non-2xx %s for problemId=%s", code, problem_id)
            return ok
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")[:500]
        except Exception:
            pass
        logger.error("Cursor webhook HTTPError %s for problemId=%s body=%s", e.code, problem_id, body)
        return False
    except Exception as e:
        logger.exception("Cursor webhook failed for problemId=%s: %s", problem_id, e)
        return False


def dispatch_cursor_notify(problem_id: str, conn_factory) -> None:
    """
    Claim → POST → mark Sent/Failed.
    Never raises to the employee path (runs in BackgroundTasks).
    """
    pid = (problem_id or "").strip()
    if not pid:
        return

    url = get_cursor_webhook_url()
    if not url:
        # Leave Pending so a later config + retry can pick it up
        logger.info("Cursor notify deferred (webhook URL not set) problemId=%s", pid)
        return

    claimed = _set_notify(conn_factory, pid, "Sending", bump_attempt=True)
    if claimed <= 0:
        logger.info("Cursor notify skipped (already claimed/sent or max attempts) problemId=%s", pid)
        return

    ok = post_cursor_automation_webhook(pid)
    if ok:
        _set_notify(conn_factory, pid, "Sent")
        logger.info("Cursor notify Sent problemId=%s", pid)
    else:
        _set_notify(conn_factory, pid, "Failed")
        logger.error("Cursor notify Failed problemId=%s", pid)


# Agent-facing Automation prompt template (placeholders filled when drafting)
AUTOMATION_INSTRUCTIONS = """
You are fixing an employee-reported problem in the OmarNabil05/AUDUITING-OFFICE repository (Practice Management office app: FastAPI + static HTML/JS).

## Input
The webhook payload contains only:
{"problemId":"<uuid>"}

## Step 1 — Load the report
1. Read problemId from the webhook payload.
2. Fetch the full report from the authenticated API:
   GET {PROBLEMS_API_PUBLIC_BASE_URL}/api/pm/problems/{problemId}
   Header: Authorization: Bearer {PROBLEMS_AGENT_TOKEN}
   (Alternatively header X-Problems-Agent-Token: {PROBLEMS_AGENT_TOKEN})
3. If the request fails, stop and report the failure. Do not invent problem details.

## Step 2 — Understand
From the JSON, use: description, problemType, priority, screenshotPath, applicationVersion, contextJson, status, createdAt.
Employee text may be incomplete or inaccurate. Investigate the real codebase; do not blindly implement whatever the employee suggests.

## Step 3 — Investigate and fix
1. Inspect the repository and locate the relevant UI/API/SQL paths.
2. Reproduce when possible (run the app/tests/commands as needed).
3. Implement the smallest appropriate fix.
4. Do not modify unrelated features.
5. Run relevant tests and sensible build/lint/type checks for touched areas.
6. Prefer Arabic employee-facing copy consistency when changing UI strings.

## Step 4 — Deliver for review (no production deploy)
1. Open a pull request with a clear summary of cause + fix.
2. Do NOT merge the PR.
3. Do NOT deploy to production.
4. Leave the change ready for a human developer to review.

## Step 5 — Status note
In the PR description, include the problemId and a short verification checklist.
If you cannot fix safely, open no speculative PR; document findings instead.
""".strip()
