#!/usr/bin/env python3
"""
إضافة APIs جديدة لنظام المهام v2
"""

# أضف هذا إلى backend/api_pm.py

# ============================================================
# APIs لقوالس المهام (Task Templates)
# ============================================================

@app.get("/api/pm/task-templates")
@require_auth()
async def get_task_templates(current_user=Depends(get_current_user)):
    """احصل على جميع قوالس المهام المتكررة"""
    try:
        conn = get_pm_connection()
        cur = conn.cursor()
        
        cur.execute("""
        SELECT 
            CardGuide as id,
            TemplateName as name,
            Description as description,
            RecurrenceType as recurrence_type,
            RecurrenceDay as recurrence_day,
            IsActive as is_active,
            CreatedAt as created_at
        FROM PM_TaskTemplates
        ORDER BY TemplateName
        """)
        
        templates = []
        for row in cur.fetchall():
            # احصل على خطوات القالب
            cur.execute("""
            SELECT 
                StepNumber as step_number,
                StepDescription as description,
                WeightPercentage as weight
            FROM PM_TaskTemplateSteps
            WHERE TemplateGuide = ?
            ORDER BY StepNumber
            """, (row[0],))
            
            steps = [
                {
                    "step_number": s[0],
                    "description": s[1],
                    "weight": s[2]
                }
                for s in cur.fetchall()
            ]
            
            templates.append({
                "id": row[0],
                "name": row[1],
                "description": row[2],
                "recurrence_type": row[3],
                "recurrence_day": row[4],
                "is_active": row[5],
                "created_at": row[6].isoformat() if row[6] else None,
                "steps": steps
            })
        
        conn.close()
        return {"status": "success", "templates": templates, "count": len(templates)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/api/pm/task-templates")
@require_auth()
@check_permission("manage_tasks")
async def create_task_template(
    name: str,
    description: str,
    recurrence_type: str,
    recurrence_day: int,
    steps: list = None,
    current_user=Depends(get_current_user)
):
    """إنشاء قالس مهمة جديدة"""
    try:
        conn = get_pm_connection()
        cur = conn.cursor()
        
        template_id = str(uuid.uuid4())
        
        cur.execute("""
        INSERT INTO PM_TaskTemplates 
        (CardGuide, TemplateName, Description, RecurrenceType, RecurrenceDay, IsActive, CreatedBy)
        VALUES (?, ?, ?, ?, ?, 1, ?)
        """, (template_id, name, description, recurrence_type, recurrence_day, current_user['username']))
        
        # أضف الخطوات إن وجدت
        if steps:
            for idx, step in enumerate(steps, 1):
                step_id = str(uuid.uuid4())
                cur.execute("""
                INSERT INTO PM_TaskTemplateSteps
                (CardGuide, TemplateGuide, StepNumber, StepDescription, WeightPercentage)
                VALUES (?, ?, ?, ?, ?)
                """, (step_id, template_id, idx, step.get('description'), step.get('weight', 0)))
        
        conn.commit()
        conn.close()
        
        return {"status": "success", "id": template_id, "message": "تم إنشاء القالس بنجاح"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ============================================================
# APIs لطلبات العملاء (Client Requests)
# ============================================================

@app.get("/api/pm/client-requests")
@require_auth()
async def get_client_requests(client_id: str = None, current_user=Depends(get_current_user)):
    """احصل على جميع طلبات العملاء"""
    try:
        conn = get_pm_connection()
        cur = conn.cursor()
        
        if client_id:
            cur.execute("""
            SELECT 
                cr.CardGuide as id,
                cr.ClientGuide as client_id,
                c.ClientName as client_name,
                cr.RequestType as request_type,
                cr.Description as description,
                cr.Status as status,
                cr.Priority as priority,
                cr.CanBeConvertedToTask as can_convert,
                cr.CreatedAt as created_at
            FROM PM_ClientRequests cr
            LEFT JOIN PM_Clients c ON cr.ClientGuide = c.CardGuide
            WHERE cr.ClientGuide = ?
            ORDER BY cr.Priority DESC, cr.CreatedAt DESC
            """, (client_id,))
        else:
            cur.execute("""
            SELECT 
                cr.CardGuide as id,
                cr.ClientGuide as client_id,
                c.ClientName as client_name,
                cr.RequestType as request_type,
                cr.Description as description,
                cr.Status as status,
                cr.Priority as priority,
                cr.CanBeConvertedToTask as can_convert,
                cr.CreatedAt as created_at
            FROM PM_ClientRequests cr
            LEFT JOIN PM_Clients c ON cr.ClientGuide = c.CardGuide
            ORDER BY cr.Priority DESC, cr.CreatedAt DESC
            """)
        
        requests = []
        for row in cur.fetchall():
            requests.append({
                "id": row[0],
                "client_id": row[1],
                "client_name": row[2],
                "request_type": row[3],
                "description": row[4],
                "status": row[5],
                "priority": row[6],
                "can_convert": row[7],
                "created_at": row[8].isoformat() if row[8] else None
            })
        
        conn.close()
        return {"status": "success", "requests": requests, "count": len(requests)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/api/pm/client-requests")
@require_auth()
async def create_client_request(
    client_id: str,
    request_type: str,
    description: str,
    priority: int = 2,
    current_user=Depends(get_current_user)
):
    """إنشاء طلب عميل جديد"""
    try:
        conn = get_pm_connection()
        cur = conn.cursor()
        
        request_id = str(uuid.uuid4())
        
        cur.execute("""
        INSERT INTO PM_ClientRequests
        (CardGuide, ClientGuide, RequestType, Description, Status, Priority, CanBeConvertedToTask, CreatedBy)
        VALUES (?, ?, ?, ?, ?, ?, 1, ?)
        """, (request_id, client_id, request_type, description, 'pending', priority, current_user['username']))
        
        conn.commit()
        conn.close()
        
        return {"status": "success", "id": request_id, "message": "تم إنشاء الطلب بنجاح"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/api/pm/client-requests/{request_id}/convert-to-task")
@require_auth()
@check_permission("manage_tasks")
async def convert_request_to_task(
    request_id: str,
    template_id: str = None,
    current_user=Depends(get_current_user)
):
    """تحويل طلب عميل إلى مهمة"""
    try:
        conn = get_pm_connection()
        cur = conn.cursor()
        
        # احصل على معلومات الطلب
        cur.execute("""
        SELECT ClientGuide, Description FROM PM_ClientRequests
        WHERE CardGuide = ?
        """, (request_id,))
        
        row = cur.fetchone()
        if not row:
            return {"status": "error", "message": "الطلب غير موجود"}
        
        client_id, description = row[0], row[1]
        
        # أنشئ مهمة جديدة
        task_id = str(uuid.uuid4())
        
        cur.execute("""
        INSERT INTO PM_Tasks
        (CardGuide, TaskName, TaskTitle, TaskType, TemplateGuide, ClientGuide, 
         Status, Description, AssignedTo)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (task_id, description, description, 'adhoc', template_id, client_id,
              'pending', f'تم تحويله من طلب عميل: {request_id}', 'system'))
        
        conn.commit()
        conn.close()
        
        return {"status": "success", "task_id": task_id, "message": "تم تحويل الطلب إلى مهمة"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ============================================================
# APIs لخطوات المهام (Task Steps)
# ============================================================

@app.get("/api/pm/tasks/{task_id}/steps")
@require_auth()
async def get_task_steps(task_id: str, current_user=Depends(get_current_user)):
    """احصل على خطوات مهمة محددة"""
    try:
        conn = get_pm_connection()
        cur = conn.cursor()
        
        cur.execute("""
        SELECT 
            CardGuide as id,
            StepNumber as step_number,
            StepDescription as description,
            WeightPercentage as weight,
            IsCompleted as is_completed,
            CompletedAt as completed_at,
            CompletedBy as completed_by
        FROM PM_TaskSteps
        WHERE TaskGuide = ?
        ORDER BY StepNumber
        """, (task_id,))
        
        steps = []
        for row in cur.fetchall():
            steps.append({
                "id": row[0],
                "step_number": row[1],
                "description": row[2],
                "weight": row[3],
                "is_completed": row[4],
                "completed_at": row[5].isoformat() if row[5] else None,
                "completed_by": row[6]
            })
        
        conn.close()
        return {"status": "success", "steps": steps, "count": len(steps)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.post("/api/pm/tasks/{task_id}/steps/{step_id}/complete")
@require_auth()
async def complete_task_step(
    task_id: str,
    step_id: str,
    current_user=Depends(get_current_user)
):
    """اكمل خطوة من خطوات المهمة"""
    try:
        conn = get_pm_connection()
        cur = conn.cursor()
        
        from datetime import datetime
        
        # حدّث الخطوة
        cur.execute("""
        UPDATE PM_TaskSteps
        SET IsCompleted = 1, CompletedAt = ?, CompletedBy = ?
        WHERE CardGuide = ? AND TaskGuide = ?
        """, (datetime.now(), current_user['username'], step_id, task_id))
        
        # احسب النسبة المئوية الجديدة
        cur.execute("""
        SELECT ISNULL(SUM(CASE WHEN IsCompleted = 1 THEN WeightPercentage ELSE 0 END), 0)
        FROM PM_TaskSteps
        WHERE TaskGuide = ?
        """, (task_id,))
        
        total_progress = cur.fetchone()[0]
        
        # حدّث المهمة
        cur.execute("""
        UPDATE PM_Tasks
        SET ProgressPercentage = ?, UpdatedAt = ?
        WHERE CardGuide = ?
        """, (total_progress, datetime.now(), task_id))
        
        conn.commit()
        conn.close()
        
        return {
            "status": "success",
            "message": "تم إكمال الخطوة",
            "task_progress": total_progress
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


# ============================================================
# APIs لإدارة المهام المحسّنة
# ============================================================

@app.get("/api/pm/tasks/recurring")
@require_auth()
async def get_recurring_tasks(current_user=Depends(get_current_user)):
    """احصل على جميع المهام المتكررة"""
    try:
        conn = get_pm_connection()
        cur = conn.cursor()
        
        cur.execute("""
        SELECT 
            t.CardGuide as id,
            t.TaskName as name,
            t.Status as status,
            t.DueDate as due_date,
            t.ProgressPercentage as progress,
            tt.TemplateName as template_name,
            c.ClientName as client_name
        FROM PM_Tasks t
        LEFT JOIN PM_TaskTemplates tt ON t.TemplateGuide = tt.CardGuide
        LEFT JOIN PM_Clients c ON t.ClientGuide = c.CardGuide
        WHERE t.TaskType = 'recurring'
        ORDER BY t.DueDate
        """)
        
        tasks = []
        for row in cur.fetchall():
            tasks.append({
                "id": row[0],
                "name": row[1],
                "status": row[2],
                "due_date": row[3].isoformat() if row[3] else None,
                "progress": row[4],
                "template_name": row[5],
                "client_name": row[6]
            })
        
        conn.close()
        return {"status": "success", "tasks": tasks, "count": len(tasks)}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@app.get("/api/pm/tasks/adhoc")
@require_auth()
async def get_adhoc_tasks(current_user=Depends(get_current_user)):
    """احصل على جميع المهام غير الاعتيادية"""
    try:
        conn = get_pm_connection()
        cur = conn.cursor()
        
        cur.execute("""
        SELECT 
            t.CardGuide as id,
            t.TaskName as name,
            t.Status as status,
            t.DueDate as due_date,
            t.ProgressPercentage as progress,
            c.ClientName as client_name,
            e.EmployeeName as assigned_to
        FROM PM_Tasks t
        LEFT JOIN PM_Clients c ON t.ClientGuide = c.CardGuide
        LEFT JOIN PM_Employees e ON t.AssignedToEmployee = e.CardGuide
        WHERE t.TaskType = 'adhoc'
        ORDER BY t.DueDate
        """)
        
        tasks = []
        for row in cur.fetchall():
            tasks.append({
                "id": row[0],
                "name": row[1],
                "status": row[2],
                "due_date": row[3].isoformat() if row[3] else None,
                "progress": row[4],
                "client_name": row[5],
                "assigned_to": row[6]
            })
        
        conn.close()
        return {"status": "success", "tasks": tasks, "count": len(tasks)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
