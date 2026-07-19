# Client Portal API Documentation

## Overview
Complete REST API for managing client portal features including requests, notifications, and reports.

## Base URL
```
http://127.0.0.1:3333/api/client-portal
```

## Endpoints

### Client Requests

#### Create Request
```
POST /requests
Content-Type: application/json

{
  "client_id": 1,
  "title": "استفسار بخصوص العقد",
  "description": "أحتاج إلى توضيح بعض البنود",
  "request_type": "inquiry",  // inquiry, support, complaint, other
  "priority": "high"  // low, normal, high
}

Response:
{
  "status": "success",
  "message": "Request created successfully",
  "request_id": 3,
  "timestamp": "2026-07-11T00:04:59.625937"
}
```

#### List Requests
```
GET /requests?client_id=1&status=pending&skip=0&limit=50

Response:
{
  "status": "success",
  "data": [
    {
      "id": 3,
      "client_id": 1,
      "title": "Request title",
      "description": "Request description",
      "priority": "high",
      "status": "pending",
      "created_at": "2026-07-11T00:04:59.577000",
      "due_date": null
    }
  ],
  "count": 1
}
```

#### Get Single Request
```
GET /requests/{request_id}

Response:
{
  "status": "success",
  "data": {
    "id": 3,
    "client_id": 1,
    "title": "Request title",
    "description": "Request description",
    "priority": "high",
    "status": "pending",
    "created_at": "2026-07-11T00:04:59.577000",
    "updated_at": "2026-07-11T00:04:59.577000",
    "due_date": null,
    "response_notes": null
  }
}
```

#### Update Request
```
PUT /requests/{request_id}
Content-Type: application/json

{
  "status": "resolved",
  "response_notes": "تم حل المشكلة",
  "priority": "normal"
}

Response:
{
  "status": "success",
  "message": "Request updated successfully"
}
```

#### Delete Request
```
DELETE /requests/{request_id}

Response:
{
  "status": "success",
  "message": "Request deleted successfully"
}
```

---

### Notifications

#### Create Notification
```
POST /notifications
Content-Type: application/json

{
  "client_user_id": 1,
  "notification_type": "request_received",
  "title": "تم استقبال طلبك",
  "body": "شكرا على تقديمك الطلب. سيتم البت فيه قريبا.",
  "action_url": "/requests/3"
}

Response:
{
  "status": "success",
  "message": "Notification created successfully",
  "notification_id": 1
}
```

#### Get User Notifications
```
GET /notifications/{user_id}?unread_only=false&skip=0&limit=20

Response:
{
  "status": "success",
  "data": [
    {
      "id": 1,
      "type": "request_received",
      "title": "تم استقبال طلبك",
      "body": "شكرا على تقديمك الطلب",
      "action_url": "/requests/3",
      "sent_at": "2026-07-11T00:06:10.377000",
      "is_read": false,
      "created_at": "2026-07-11T00:06:10.377000"
    }
  ],
  "count": 1
}
```

#### Mark Notification as Read
```
PUT /notifications/{notification_id}/mark-read

Response:
{
  "status": "success",
  "message": "Notification marked as read"
}
```

---

### Reports

#### Create Report
```
POST /reports
Content-Type: application/json

{
  "client_id": 1,
  "title": "تقرير الربع الأول 2026",
  "report_type": "financial",
  "file_url": "/files/reports/Q1-2026.pdf",
  "file_size": 2048576,
  "visibility": "private"  // private, public
}

Response:
{
  "status": "success",
  "message": "Report created successfully",
  "report_id": 1
}
```

#### Get Client Reports
```
GET /reports/{client_id}?skip=0&limit=20

Response:
{
  "status": "success",
  "data": [
    {
      "id": 1,
      "title": "تقرير الربع الأول 2026",
      "type": "financial",
      "file_url": "/files/reports/Q1-2026.pdf",
      "file_size": 2048576,
      "visibility": "private",
      "created_at": "2026-07-11T00:07:15.123000",
      "viewed_at": null,
      "downloaded_at": null
    }
  ],
  "count": 1
}
```

#### Track Report Download
```
PUT /reports/{report_id}/track-download

Response:
{
  "status": "success",
  "message": "Download tracked successfully"
}
```

#### Delete Report
```
DELETE /reports/{report_id}

Response:
{
  "status": "success",
  "message": "Report deleted successfully"
}
```

---

### Statistics

#### Get Portal Statistics
```
GET /stats/{client_id}

Response:
{
  "status": "success",
  "data": {
    "total_requests": 5,
    "pending_requests": 1,
    "total_users": 4,
    "total_reports": 3
  }
}
```

---

## Settings API Endpoints

### Create Setting
```
POST /settings/system
Content-Type: application/json

{
  "setting_key": "new_setting",
  "setting_value": "value",
  "setting_type": "string",
  "description": "Setting description"
}
```

### Update Setting (PUT)
```
PUT /settings/system/{setting_key}
Content-Type: application/json

{
  "value": "new_value"
}
```

### Patch Setting
```
PATCH /settings/system/{setting_key}
Content-Type: application/json

{
  "setting_value": "new_value",
  "description": "new description"
}
```

### Delete Setting
```
DELETE /settings/system/{setting_key}
```

### Get All Settings
```
GET /settings/system

Response:
{
  "status": "success",
  "data": {
    "office_name": "مكتب كمال عبود",
    "office_logo_url": "...",
    ...
  },
  "count": 11
}
```

### Batch Update Settings
```
POST /settings/system/batch-update
Content-Type: application/json

{
  "office_name": "new name",
  "email_from_address": "new@email.com",
  "session_timeout_minutes": "60"
}

Response:
{
  "status": "success",
  "message": "Updated 3 settings",
  "updated_count": 3,
  "failed": []
}
```

---

## Status Codes

- `200 OK` - Request successful
- `201 Created` - Resource created
- `400 Bad Request` - Invalid input
- `404 Not Found` - Resource not found
- `409 Conflict` - Resource already exists
- `422 Unprocessable Content` - Validation error
- `500 Internal Server Error` - Server error

---

## Error Response Example

```json
{
  "detail": "Error message describing what went wrong"
}
```
