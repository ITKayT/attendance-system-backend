# 📝 API Documentation — Face Recognition Attendance System

This document provides a comprehensive list of all API endpoints of the system, including request/response structures, authorization requirements (RBAC), and specific parameter details for each feature, synchronized with the current backend codebase.

---

## 🔒 General Instructions & Authentication

*   **Base URL**: `http://localhost:8000/api`
*   **Public System Health**: `http://localhost:8000/health`
*   **Public Images/Media**: `http://localhost:8000/media/<path>`
*   **Authentication Method**: 
    Use the header `Authorization: Bearer <access_token>` for all protected routes.
*   **Role-Based Access Control (RBAC)**:
    *   `admin`: Full access to all APIs (including camera configurations, employee CRUD, system settings, exports, and manual cleanup).
    *   `reviewer`: Accesses endpoints related to the unrecognized face queue (`unknown-queue`), recognition logs (`recognition-logs`), viewing events, viewing meetings (read-only), and personal self-service endpoints (`me`).
    *   `employee`: Accesses personal self-service endpoints (`me` profile, password, notifications, meeting check-in/out, and viewing their own attendance history).

---

## 📑 API Categories

0. [System & Health](#0-system--health)
1. [Auth](#1-auth)
2. [Recognition](#2-recognition)
3. [Me (Personal Profile & Self-Service)](#3-me-personal-profile--self-service)
4. [Attendance](#4-attendance)
5. [Meetings (Meeting Management)](#5-meetings-meeting-management)
6. [Notifications](#6-notifications)
7. [Unknown Queue (Unrecognized Face Queue)](#7-unknown-queue-unrecognized-face-queue)
8. [Employees (Employee Management)](#8-employees-employee-management)
9. [Users / Accounts](#9-users--accounts)
10. [Recognition Logs](#10-recognition-logs)
11. [Settings (System Configurations)](#11-settings)
12. [Cleanup (Manual Image Cleanup)](#12-cleanup)
13. [Dashboard (Overview Statistics)](#13-dashboard)
14. [Export (CSV Report Export)](#14-export)
15. [Cameras (Camera Configurations)](#15-cameras)
16. [Events (Event Management)](#16-events)

---

## 0. System & Health

### `GET /health`
*   **Description**: Retrieve the health status of the backend server.
*   **Authorization**: Public
*   **Response (200 OK)**:
    ```json
    {
      "status": "ok"
    }
    ```

---

## 1. Auth

### `POST /api/auth/login`
*   **Description**: Log in to the system to retrieve a JWT access and refresh token.
*   **Authorization**: Public
*   **Request Body (JSON)**:
    ```json
    {
      "username": "admin",
      "password": "password123"
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "bearer"
    }
    ```
*   **Error Responses**:
    *   `401 Unauthorized`: Incorrect username or password.
    *   `403 Forbidden`: Account is currently disabled.

### `POST /api/auth/refresh`
*   **Description**: Refresh an expired JWT access token using a valid refresh token.
*   **Authorization**: Public
*   **Request Body (JSON)**:
    ```json
    {
      "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
      "token_type": "bearer"
    }
    ```
*   **Error Responses**:
    *   `401 Unauthorized`: Invalid or expired refresh token.
    *   `403 Forbidden`: Account is currently disabled.

---

## 2. Recognition

### `POST /api/recognition`
*   **Description**: Send an image frame captured by a camera for face recognition, unknown-queue creation, and auto-actions (like daily attendance check-in or meeting check-in).
*   **Authorization**: Public
*   **Request Type**: `multipart/form-data`
*   **Parameters**:
    *   `image` (File, Required): The captured camera frame.
    *   `camera_id` (String/Integer, Optional): ID of the capturing camera.
    *   `meeting_id` (String/Integer, Optional): Selected meeting ID from the client.
    *   `event_id` / `eventId` (String/Integer, Optional): Event ID context for grouping.
*   **Behavior Rules**:
    *   **Auto-Meeting Participant Addition**: If a recognized employee (label `"sure"`) is check-in target for a meeting, but is not currently in that meeting's participant list, the backend automatically adds them as a participant before checking them in.
    *   **Cooldown**: Confirmed recognitions trigger a camera-specific cooldown configured by `recognition_log_cooldown_minutes`. During cooldown, new recognition requests return match details but do not save duplicate log rows or repeat auto-actions.
*   **Response (200 OK)**:
    ```json
    {
      "label": "sure",
      "recognition_log_id": 102,
      "employee": {
        "id": 5,
        "full_name": "Nguyen Van A"
      },
      "score": 0.89,
      "candidates": null,
      "auto_attendance": true,
      "auto_meeting_checkin": 1,
      "event_id": 2,
      "event": {
        "id": 2,
        "title": "Morning Check-In"
      },
      "meeting_id": 1,
      "meeting": {
        "id": 1,
        "title": "Weekly Status Meeting"
      },
      "log_saved": true
    }
    ```
    *   *Note*: `label` can be `"sure"`, `"review"`, `"unknown"`, or `"no_face"`. Response elements like `auto_attendance`, `auto_meeting_checkin`, `event`, and `meeting` will be `null` if not applicable.

### `POST /api/recognition/confirm`
*   **Description**: Finalize or adjust a recognition result (used on the review screen).
*   **Authorization**: Public
*   **Request Body (JSON)**:
    ```json
    {
      "recognition_log_id": 103,
      "action": "review_choose",
      "employee_id": 8,
      "meeting_id": 1,
      "event_id": 2
    }
    ```
    *   Valid `action` values: `sure_ok`, `sure_wrong_choose`, `sure_wrong_no_match`, `review_correct`, `review_choose`, `review_no_match`.
    *   If `meeting_id` is sent (or if it is omitted but already stored within the recognition log's `meeting_id` field), it triggers check-in for that meeting and automatically adds the employee as a participant if they are not in the list.
    *   If `event_id` is sent (or if it is omitted but already stored within the recognition log's `event_id` field), the confirmed log is attached to that event. Event attendance is derived from confirmed recognition logs.
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Confirmation successful"
    }
    ```

---

## 3. Me (Personal Profile & Self-Service)

### `GET /api/me/profile`
*   **Description**: Retrieve the profile metadata of the currently authenticated user.
*   **Authorization**: Any logged-in user
*   **Response (200 OK)**:
    ```json
    {
      "id": 3,
      "username": "employee_01",
      "email": "employee@company.com",
      "role": "employee",
      "is_active": true,
      "employee_id": 5,
      "employee_name": "Nguyen Van A",
      "avatar_url": "http://localhost:8000/media/avatars/5.jpg"
    }
    ```

### `PATCH /api/me/profile`
*   **Description**: Self-update profile properties (full name, email, and avatar image).
*   **Authorization**: Any logged-in user
*   **Request Type**: `multipart/form-data`
*   **Parameters**:
    *   `full_name` (String, Optional)
    *   `email` (String, Optional)
    *   `avatar` (File, Optional)
*   **Response (200 OK)**: Returns updated profile structure (identical to `GET /api/me/profile`).

### `PATCH /api/me/password`
*   **Description**: Update login password for the logged-in user.
*   **Authorization**: Any logged-in user
*   **Request Body (JSON)**:
    ```json
    {
      "current_password": "old_password123",
      "new_password": "new_password456"
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Password updated successfully"
    }
    ```

### `GET /api/me/recognition-logs/today`
*   **Description**: View today's recognition logs for the logged-in employee.
*   **Authorization**: Any logged-in user (linked to an employee)
*   **Query Parameters**:
    *   `limit` (Integer, Optional, default 100)
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 501,
        "camera_id": 1,
        "captured_at": "2026-05-26T08:00:15Z",
        "face_image_url": "http://localhost:8000/media/logs/501.jpg",
        "result_label": "sure",
        "top_score": 0.92,
        "final_label": "sure"
      }
    ]
    ```

### `GET /api/me/attendance`
*   **Description**: Retrieve personal attendance history.
*   **Authorization**: Any logged-in user (linked to an employee)
*   **Query Parameters**:
    *   `date_from` (Date, Optional, format: `YYYY-MM-DD`)
    *   `date_to` (Date, Optional, format: `YYYY-MM-DD`)
    *   `status` (String, Optional): filter by `on_time`, `late`, `absent`, `half_day`, `early_leave`, `excused`
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 12,
        "employee_id": 5,
        "employee_name": "Nguyen Van A",
        "date": "2026-05-26",
        "check_in_time": "2026-05-26T08:05:00Z",
        "check_out_time": null,
        "status": "on_time",
        "work_hours": 8.5,
        "note": null,
        "meetings": [
          {
            "id": 1,
            "title": "Daily Meeting",
            "check_in_time": "2026-05-26T09:00:00Z",
            "check_out_time": "2026-05-26T09:30:00Z",
            "status": "present"
          }
        ],
        "events": [
          {
            "id": 1,
            "title": "Company Event",
            "check_in_time": "2026-05-26T10:00:00Z"
          }
        ]
      }
    ]
    ```

### `POST /api/me/attendance/absence-request`
*   **Description**: Submit a daily attendance excused absence request for a target date (self-service leave reporting).
*   **Authorization**: Any logged-in user (linked to an employee)
*   **Request Body (JSON)**:
    ```json
    {
      "date": "2026-06-10",
      "reason": "Sick leave"
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "id": 45,
      "employee_id": 5,
      "employee_name": "Nguyen Van A",
      "date": "2026-06-10",
      "check_in_time": null,
      "check_out_time": null,
      "status": "excused",
      "work_hours": 0.0,
      "note": "Sick leave"
    }
    ```

### `POST /api/me/meetings/{meeting_id}/checkin`
*   **Description**: Self-service manual check-in to a scheduled/in-progress meeting.
*   **Authorization**: Any logged-in employee (must be an invited meeting participant)
*   **Request Body (JSON, Optional)**:
    ```json
    {
      "note": "Arrived late due to rain"
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Meeting check-in successful"
    }
    ```

### `POST /api/me/meetings/{meeting_id}/checkout`
*   **Description**: Self-service manual check-out from an in-progress/completed meeting.
*   **Authorization**: Any logged-in employee (must be checked-in participant)
*   **Request Body (JSON, Optional)**:
    ```json
    {
      "note": "Left early"
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Meeting check-out successful"
    }
    ```

### `POST /api/me/meetings/{meeting_id}/absence-request`
*   **Description**: Request excused absence for an upcoming meeting. Must be submitted at least 30 minutes before `scheduled_start`.
*   **Authorization**: Any logged-in employee (must be participant)
*   **Request Body (JSON, Optional)**:
    ```json
    {
      "note": "Doctor appointment"
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Da ghi nhan vang mat co phep"
    }
    ```

---

## 4. Attendance

### `GET /api/attendance`
*   **Description**: List and filter all employee daily attendance records.
*   **Authorization**: `admin`
*   **Query Parameters**:
    *   `date_from` (Date, Optional, format: `YYYY-MM-DD`)
    *   `date_to` (Date, Optional, format: `YYYY-MM-DD`)
    *   `employee_id` (Integer, Optional)
    *   `status` (String, Optional)
*   **Response (200 OK)**: Array of attendance records (similar to `GET /api/me/attendance`).

### `GET /api/attendance/today`
*   **Description**: Retrieve status breakdown summaries of today's attendance.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    {
      "date": "2026-05-26",
      "stats": {
        "total_employees": 50,
        "present_count": 42,
        "late_count": 5,
        "absent_count": 8,
        "on_time_count": 37,
        "early_leave_count": 1,
        "half_day_count": 0
      }
    }
    ```

### `GET /api/attendance/report`
*   **Description**: Retrieve summary statistics report along with detailed attendance rows within a date range.
*   **Authorization**: `admin`
*   **Query Parameters**:
    *   `date_from` (Date, **Required**, format: `YYYY-MM-DD`)
    *   `date_to` (Date, **Required**, format: `YYYY-MM-DD`)
    *   `employee_id` (Integer, Optional)
    *   `status` (String, Optional)
*   **Response (200 OK)**:
    ```json
    {
      "date_from": "2026-05-01",
      "date_to": "2026-05-26",
      "stats": {
        "total_employees": 50,
        "present_count": 1200,
        "late_count": 120,
        "absent_count": 80,
        "on_time_count": 1080,
        "early_leave_count": 15,
        "half_day_count": 5
      },
      "records": [
        {
          "id": 1,
          "employee_id": 5,
          "employee_name": "Nguyen Van A",
          "date": "2026-05-02",
          "check_in_time": "2026-05-02T08:02:10Z",
          "check_out_time": null,
          "status": "on_time",
          "work_hours": 8.0,
          "note": null
        }
      ]
    }
    ```

### `POST /api/attendance/export`
*   **Description**: Export filtered daily attendance records as a downloadable CSV.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "date_from": "2026-05-01",
      "date_to": "2026-05-26",
      "employee_id": null,
      "status": null,
      "format": "csv"
    }
    ```
*   **Response (200 OK)**: File download stream with CSV header values.

### `PATCH /api/attendance/{record_id}`
*   **Description**: Admin updates the status or notes of a daily attendance record.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "status": "excused",
      "note": "Approved annual leave request"
    }
    ```
*   **Response (200 OK)**: Returns updated attendance record structure.

---

## 5. Meetings (Meeting Management)

### `POST /api/meetings`
*   **Description**: Register a new meeting and optionally assign participants.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "title": "Weekly Status Meeting",
      "description": "Progress updates on the new project",
      "scheduled_start": "2026-05-27T09:00:00Z",
      "scheduled_end": "2026-05-27T10:00:00Z",
      "location": "Main Conference Room",
      "camera_id": 2,
      "employee_ids": [5, 6, 7]
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "id": 1,
      "title": "Weekly Status Meeting",
      "description": "Progress updates on the new project",
      "scheduled_start": "2026-05-27T09:00:00Z",
      "scheduled_end": "2026-05-27T10:00:00Z",
      "actual_start": null,
      "actual_end": null,
      "location": "Main Conference Room",
      "camera_id": 2,
      "status": "scheduled",
      "created_by": 1,
      "created_at": "2026-05-26T07:10:00Z",
      "updated_at": "2026-05-26T07:10:00Z",
      "participants": [
        {
          "id": 101,
          "employee_id": 5,
          "employee_name": "Nguyen Van A",
          "status": "invited",
          "check_in_time": null,
          "check_out_time": null,
          "note": null
        }
      ]
    }
    ```

### `GET /api/meetings`
*   **Description**: List scheduled/running/completed meetings.
*   **Authorization**: `admin`, `reviewer`
*   **Query Parameters**:
    *   `date_from` (Date, Optional)
    *   `date_to` (Date, Optional)
    *   `status` (String, Optional): filter by `scheduled`, `in_progress`, `completed`, `cancelled`
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 1,
        "title": "Weekly Status Meeting",
        "scheduled_start": "2026-05-27T09:00:00Z",
        "scheduled_end": "2026-05-27T10:00:00Z",
        "location": "Main Conference Room",
        "camera_id": 2,
        "status": "scheduled",
        "participant_count": 3,
        "created_by": 1,
        "created_at": "2026-05-26T07:10:00Z",
        "updated_at": "2026-05-26T07:10:00Z"
      }
    ]
    ```

### `GET /api/meetings/list-public`
*   **Description**: List active public meetings (scheduled or in progress) for kiosk/tablet check-in screens.
*   **Authorization**: Public
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 1,
        "title": "Weekly Status Meeting",
        "scheduled_start": "2026-05-27T09:00:00Z",
        "scheduled_end": "2026-05-27T10:00:00Z"
      }
    ]
    ```

### `GET /api/meetings/{meeting_id}`
*   **Description**: Get detailed info and participant list of a meeting.
*   **Authorization**: `admin`, `reviewer`
*   **Response (200 OK)**: Returns detailed meeting structure (identical to `POST /api/meetings`).

### `PATCH /api/meetings/{meeting_id}`
*   **Description**: Update meeting properties (title, scheduled window, camera, location, or status).
*   **Authorization**: `admin`
*   **Request Body (JSON)**: any subset of fields.
*   **Response (200 OK)**: Returns updated detailed meeting structure.

### `DELETE /api/meetings/{meeting_id}`
*   **Description**: Cancel a meeting (changes status to `cancelled`).
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Da huy cuoc hop"
    }
    ```

### `POST /api/meetings/{meeting_id}/complete`
*   **Description**: Admin completes a meeting, sets `actual_end` timestamp, and automatically marks all unchecked invitees as `absent`.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Da ket thuc cuoc hop, danh dau 1 nguoi vang mat"
    }
    ```

### `POST /api/meetings/{meeting_id}/participants`
*   **Description**: Bulk add employees as participants to an existing meeting.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "employee_ids": [5, 6, 7]
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Da cap nhat danh sach tham gia"
    }
    ```

### `DELETE /api/meetings/{meeting_id}/participants/{emp_id}`
*   **Description**: Remove an employee from a meeting's participant list.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Da xoa nguoi tham gia"
    }
    ```

### `GET /api/meetings/{meeting_id}/attendance`
*   **Description**: Get live attendance summary stats and participant status detail list.
*   **Authorization**: `admin`, `reviewer`
*   **Response (200 OK)**:
    ```json
    {
      "meeting_id": 1,
      "total_participants": 3,
      "present_count": 2,
      "late_count": 0,
      "absent_count": 1,
      "excused_count": 0,
      "invited_count": 3,
      "participants": [
        {
          "id": 101,
          "employee_id": 5,
          "employee_name": "Nguyen Van A",
          "status": "present",
          "check_in_time": "2026-05-27T09:05:12Z",
          "check_in_log_id": 345,
          "check_out_time": null,
          "check_out_log_id": null,
          "note": null
        }
      ]
    }
    ```

---

## 6. Notifications

### `GET /api/me/notifications`
*   **Description**: List paginated notifications for the current user account.
*   **Authorization**: Any logged-in user
*   **Query Parameters**:
    *   `page` (Integer, Optional, default 1)
    *   `page_size` (Integer, Optional, default 20)
    *   `is_read` (Boolean, Optional): filter by read status (`true`/`false`)
*   **Response (200 OK)**:
    ```json
    {
      "items": [
        {
          "id": 10,
          "type": "meeting",
          "title": "Meeting invitation",
          "message": "You are invited to meeting: Weekly Sync",
          "is_read": false,
          "data": { "meeting_id": 1 },
          "created_at": "2026-05-26T07:00:00Z",
          "read_at": null
        }
      ],
      "total": 1,
      "page": 1,
      "page_size": 20
    }
    ```

### `GET /api/me/notifications/unread-count`
*   **Description**: Get the count of unread notifications.
*   **Authorization**: Any logged-in user
*   **Response (200 OK)**:
    ```json
    {
      "unread_count": 1
    }
    ```

### `PATCH /api/me/notifications/{notification_id}/read`
*   **Description**: Mark a specific notification as read.
*   **Authorization**: Any logged-in user
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Notification marked as read successfully"
    }
    ```

### `POST /api/me/notifications/read-all`
*   **Description**: Mark all notifications as read.
*   **Authorization**: Any logged-in user
*   **Request Body (JSON)**:
    ```json
    {
      "include_read": false
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "All notifications marked as read successfully"
    }
    ```

---

## 7. Unknown Queue (Unrecognized Face Queue)

### `GET /api/unknown-queue`
*   **Description**: List unrecognized face entries.
*   **Authorization**: `admin`, `reviewer`
*   **Query Parameters**:
    *   `event_id` (Integer, Optional): filter entries by associated event ID
    *   `meeting_id` (Integer, Optional): filter entries by associated meeting ID
    *   `event_scope` (String, Optional): `"default"` (no event/meeting), `"inactive"` (inactive events)
    *   `default_event_only` (Boolean, Optional, default `false`)
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 15,
        "camera_id": 1,
        "event_id": null,
        "event_title": null,
        "meeting_id": null,
        "meeting_title": null,
        "image_path": "logs/unknown/15.jpg",
        "image_url": "http://localhost:8000/media/logs/unknown/15.jpg",
        "attempt_count": 3,
        "first_seen_at": "2026-05-26T06:50:00Z",
        "last_seen_at": "2026-05-26T07:00:00Z",
        "face_quality": 0.85
      }
    ]
    ```

### `POST /api/unknown-queue/{queue_id}/assign`
*   **Description**: Assign an unknown queue item to an existing employee.
*   **Authorization**: `admin`, `reviewer`
*   **Request Body (JSON)**:
    ```json
    {
      "employee_id": 5
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "success": true
    }
    ```

### `POST /api/unknown-queue/{queue_id}/create`
*   **Description**: Create a new employee profile directly from an unknown face queue entry.
*   **Authorization**: `admin`, `reviewer`
*   **Request Type**: `multipart/form-data`
*   **Parameters**:
    *   `full_name` (String, Required)
    *   `employee_code` (String, Required)
    *   `avatar` (File, Optional)
    *   `vector_images` (Array of Files, Optional)
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "employee_id": 12
    }
    ```

### `POST /api/unknown-queue/{queue_id}/reject`
*   **Description**: Discard an unrecognized face from the queue.
*   **Authorization**: `admin`, `reviewer`
*   **Response (200 OK)**:
    ```json
    {
      "success": true
    }
    ```

---

## 8. Employees (Employee Management)

### `GET /api/employees/active-public`
*   **Description**: Retrieve a simplified public directory of active employees.
*   **Authorization**: Public
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 5,
        "full_name": "Nguyen Van A",
        "employee_code": "EMP005",
        "avatar_path": "avatars/5.jpg",
        "avatar_url": "http://localhost:8000/media/avatars/5.jpg",
        "status": "active",
        "vector_count": 3
      }
    ]
    ```

### `GET /api/employees`
*   **Description**: List and search employees.
*   **Authorization**: `admin`, `reviewer`
*   **Query Parameters**:
    *   `status` (String, Optional): Filter by status (`active`, `inactive`).
*   **Response (200 OK)**: Array of employee details (similar structure to active-public).

### `POST /api/employees`
*   **Description**: Create a new employee profile with face vectors.
*   **Authorization**: `admin`
*   **Request Type**: `multipart/form-data`
*   **Parameters**:
    *   `full_name` (String, Required)
    *   `employee_code` (String, Required)
    *   `avatar` (File, Required)
    *   `vector_images` (Array of Files, Optional)
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "employee_id": 13,
      "message": "Employee created successfully"
    }
    ```

### `DELETE /api/employees/{emp_id}`
*   **Description**: Soft-delete/deactivate an employee profile.
*   **Authorization**: `admin`
*   **Response (200 OK)**: `{"success": true}`

### `POST /api/employees/{emp_id}/reactivate`
*   **Description**: Reactivate a soft-deleted/inactive employee.
*   **Authorization**: `admin`
*   **Response (200 OK)**: `{"success": true}`

### `POST /api/employees/{emp_id}/anonymize`
*   **Description**: GDPR compliance route. Erase all personal information, avatar, logs, and hard-delete associated vectors from Qdrant/DB while preserving historical database relational integrity (status becomes `"deleted"`).
*   **Authorization**: `admin`
*   **Response (200 OK)**: `{"success": true}`

### `PATCH /api/employees/{emp_id}/avatar`
*   **Description**: Update employee's avatar image.
*   **Authorization**: `admin`
*   **Request Type**: `multipart/form-data`
*   **Parameters**:
    *   `avatar` (File, Required)
*   **Response (200 OK)**: `{"success": true}`

### `GET /api/employees/{emp_id}/vectors`
*   **Description**: Retrieve the list of registered vector image files for the employee.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 31,
        "source": "manual",
        "source_image_path": "vectors/31.jpg",
        "source_image_url": "http://localhost:8000/media/vectors/31.jpg",
        "quality_score": 0.88,
        "score_at_create": 0.88,
        "created_at": "2026-05-25T08:00:00Z"
      }
    ]
    ```

### `POST /api/employees/{emp_id}/vectors`
*   **Description**: Upload new images to register additional face vectors for the employee.
*   **Authorization**: `admin`
*   **Request Type**: `multipart/form-data`
*   **Parameters**:
    *   `vector_images` (Array of Files, Required)
*   **Response (200 OK)**: `{"success": true}`

### `DELETE /api/employees/{emp_id}/vectors/{vec_id}`
*   **Description**: Delete a face vector and its corresponding Qdrant point.
*   **Authorization**: `admin`
*   **Response (200 OK)**: `{"success": true}`

### `GET /api/employees/{emp_id}/recognition-logs`
*   **Description**: Get historical face recognition logs for a specific employee.
*   **Authorization**: `admin`, `reviewer`
*   **Query Parameters**:
    *   `date_from` (Date, Optional)
    *   `date_to` (Date, Optional)
    *   `limit` (Integer, Optional, default 100)
*   **Response (200 OK)**: Array of recognition log details.

---

## 9. Users / Accounts

### `GET /api/employees/{emp_id}/account`
*   **Description**: Retrieve the login user account linked to the employee.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    {
      "user_id": 3,
      "username": "employee_01",
      "email": "employee@company.com",
      "role": "employee",
      "is_active": true,
      "employee_id": 5,
      "created_at": "2026-05-20T08:00:00Z"
    }
    ```

### `POST /api/employees/{emp_id}/account`
*   **Description**: Register a user login account for the employee.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "username": "reviewer_02",
      "email": "reviewer02@company.com",
      "password": "securepassword123",
      "role": "reviewer"
    }
    ```
*   **Response (200 OK)**: Returns created user account (identical to `GET /api/employees/{emp_id}/account`).

### `PATCH /api/users/{user_id}/password`
*   **Description**: Admin reset user account password.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "password": "newadminsecurepassword123"
    }
    ```
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "message": "Password updated successfully"
    }
    ```

### `PATCH /api/users/{user_id}/status`
*   **Description**: Admin activate/deactivate user login status.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "is_active": false
    }
    ```
*   **Response (200 OK)**: Returns updated account details.

---

## 10. Recognition Logs

### `GET /api/recognition-logs`
*   **Description**: Retrieve and filter system face recognition logs.
*   **Authorization**: `admin`, `reviewer`
*   **Query Parameters**:
    *   `date_from` (Date, Optional, format: `YYYY-MM-DD`)
    *   `date_to` (Date, Optional, format: `YYYY-MM-DD`)
    *   `camera_id` (Integer, Optional)
    *   `event_id` (Integer, Optional)
    *   `meeting_id` (Integer, Optional)
    *   `employee_id` (Integer, Optional)
    *   `result_label` (String, Optional): `"sure"`, `"review"`, `"unknown"`
    *   `final_label` (String, Optional): `"confirmed"`, `"rejected"`
    *   `include_pending` (Boolean, Optional, default `false`)
    *   `limit` (Integer, Optional, default 100)
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 102,
        "camera_id": 1,
        "event_id": 2,
        "event_title": "Morning Check-In",
        "meeting_id": null,
        "meeting_title": null,
        "captured_at": "2026-05-26T08:05:00Z",
        "face_image_path": "logs/102.jpg",
        "face_image_url": "http://localhost:8000/media/logs/102.jpg",
        "result_label": "sure",
        "top_score": 0.89,
        "employee_id": 5,
        "employee_name": "Nguyen Van A",
        "final_label": "confirmed",
        "resolved_at": null
      }
    ]
    ```

### `GET /api/recognition-logs/recent-public`
*   **Description**: Stream of recent recognition logs (public route for status dashboard displays).
*   **Authorization**: Public
*   **Query Parameters**:
    *   `camera_id` (Integer, Optional)
    *   `event_id` (Integer, Optional)
    *   `meeting_id` (Integer, Optional)
    *   `default_event_only` (Boolean, Optional, default `false`)
    *   `limit` (Integer, Optional, default 20)
*   **Response (200 OK)**: Array of recognition log details.

---

## 11. Settings

### `GET /api/settings`
*   **Description**: Retrieve current server settings and face-recognition threshold configurations.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    {
      "sure_threshold": 0.8,
      "review_low": 0.5,
      "gap_min": 0.2,
      "upsert_score_max": 0.95,
      "upsert_min_vecs": 3,
      "dedup_threshold": 0.1,
      "image_retention_days": 30,
      "recognition_log_cooldown_minutes": 15,
      "event_tablet_lookahead_minutes": 60
    }
    ```

### `PATCH /api/settings`
*   **Description**: Update server settings and face-recognition threshold values.
*   **Authorization**: `admin`
*   **Request Body (JSON)**: any subset of settings parameters.
*   **Response (200 OK)**: Returns updated system settings object.

### `POST /api/settings/reset`
*   **Description**: Reset settings back to system defaults loaded from the backend `.env` variables.
*   **Authorization**: `admin`
*   **Response (200 OK)**: Returns settings object.

---

## 12. Cleanup

### `POST /api/cleanup/run`
*   **Description**: Manually trigger system cleanup to remove obsolete images, read notifications, resolved queue entries, and orphan storage files.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    {
      "success": true,
      "deleted_recognition_log_images": 150,
      "deleted_resolved_unknown_queue": 25,
      "deleted_orphan_qdrant_points": 5,
      "deleted_unreferenced_files": 12,
      "auto_rejected_pending_recognition_logs": 8,
      "deleted_rejected_recognition_logs": 30,
      "deleted_read_notifications": 40,
      "deleted_empty_storage_dirs": 3,
      "retention_days": 30
    }
    ```

---

## 13. Dashboard

### `GET /api/dashboard/stats`
*   **Description**: Total employee counts, attendance counts, and unknown status details for widget cards.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    {
      "total_employees": 50,
      "attendance_today": 42,
      "recognition_today": 1230,
      "unknown_faces": 2
    }
    ```

### `GET /api/dashboard/attendance-trend`
*   **Description**: Daily attendance status trends over a date range.
*   **Authorization**: `admin`
*   **Query Parameters**:
    *   `date_from` (Date, **Required**)
    *   `date_to` (Date, **Required**)
*   **Response (200 OK)**:
    ```json
    {
      "date_from": "2026-05-20",
      "date_to": "2026-05-26",
      "items": [
        {
          "date": "2026-05-26",
          "on_time": 37,
          "late": 5,
          "absent": 8,
          "early_leave": 1,
          "half_day": 0
        }
      ]
    }
    ```

### `GET /api/dashboard/recognition-activity`
*   **Description**: Number of successful face recognition actions grouped by date.
*   **Authorization**: `admin`
*   **Query Parameters**:
    *   `date_from` (Date, **Required**), `date_to` (Date, **Required**)
*   **Response (200 OK)**:
    ```json
    {
      "date_from": "2026-05-20",
      "date_to": "2026-05-26",
      "items": [
        {
          "date": "2026-05-26",
          "total": 1230
        }
      ]
    }
    ```

### `GET /api/dashboard/late-arrivals`
*   **Description**: List late employees and arrival delay minutes for a target date.
*   **Authorization**: `admin`
*   **Query Parameters**:
    *   `target_date` (Date, Optional, defaults to today)
*   **Response (200 OK)**:
    ```json
    {
      "date": "2026-05-26",
      "items": [
        {
          "employee_id": 14,
          "employee_name": "Nguyen Van C",
          "check_in_time": "2026-05-26T08:20:00Z",
          "minutes_late": 20
        }
      ]
    }
    ```

### `GET /api/dashboard/camera-status`
*   **Description**: Get status and last-seen heartbeat times of all registered cameras.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    {
      "items": [
        {
          "camera_id": 1,
          "location": "Main Entrance",
          "is_active": true,
          "last_seen_at": "2026-05-26T07:14:20Z"
        }
      ]
    }
    ```

---

## 14. Export

### `POST /api/export/attendance`
*   **Description**: Export daily attendance records as a CSV file.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "date_from": "2026-05-01",
      "date_to": "2026-05-26",
      "employee_id": null,
      "status": null,
      "format": "csv"
    }
    ```
*   **Response (200 OK)**: CSV file stream.

### `POST /api/export/recognition-logs`
*   **Description**: Export face recognition logs as a CSV file.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "date_from": "2026-05-01",
      "date_to": "2026-05-26",
      "employee_id": null,
      "camera_id": null,
      "result_label": null,
      "final_label": null,
      "format": "csv"
    }
    ```
*   **Response (200 OK)**: CSV file stream.

### `POST /api/export/employees`
*   **Description**: Export employees profile list as a CSV file.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "status": "active",
      "format": "csv"
    }
    ```
*   **Response (200 OK)**: CSV file stream.

---

## 15. Cameras

### `GET /api/cameras`
*   **Description**: List registered cameras and locations.
*   **Authorization**: `admin`
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 1,
        "location": "Main Entrance",
        "is_active": true,
        "last_seen_at": "2026-05-26T07:14:20Z"
      }
    ]
    ```

### `POST /api/cameras`
*   **Description**: Add/register a new camera configuration.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "location": "Warehouse Entrance",
      "is_active": true
    }
    ```
*   **Response (200 OK)**: Returns created camera object details.

### `PATCH /api/cameras/{camera_id}`
*   **Description**: Update metadata (location name) for a camera.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "location": "Updated Warehouse Entrance"
    }
    ```
*   **Response (200 OK)**: Returns updated camera object.

### `PATCH /api/cameras/{camera_id}/status`
*   **Description**: Enable or disable a camera.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "is_active": false
    }
    ```
*   **Response (200 OK)**: Returns updated camera object.

---

## 16. Events

### `GET /api/events/active-public`
*   **Description**: Retrieve events that are currently active (running) right now.
*   **Authorization**: Public
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 2,
        "title": "Morning Check-In",
        "starts_at": "2026-06-10T07:00:00Z",
        "ends_at": "2026-06-10T11:00:00Z"
      }
    ]
    ```

### `GET /api/events/upcoming-public`
*   **Description**: Retrieve upcoming events (scheduled to run within `event_tablet_lookahead_minutes` timeframe).
*   **Authorization**: Public
*   **Query Parameters**:
    *   `limit` (Integer, Optional, default 20)
*   **Response (200 OK)**: Array of upcoming event details.

### `GET /api/events`
*   **Description**: Retrieve and filter events list.
*   **Authorization**: `admin`, `reviewer`
*   **Query Parameters**:
    *   `date_from` (Date, Optional, format: `YYYY-MM-DD`)
    *   `date_to` (Date, Optional, format: `YYYY-MM-DD`)
    *   `status` (String, Optional): Filter by status (`active`, `inactive`, `running`, `upcoming`, `ended`, `all`)
    *   `limit` (Integer, Optional, max 500)
    *   `offset` (Integer, Optional, default 0)
*   **Response (200 OK)**:
    ```json
    [
      {
        "id": 2,
        "title": "Morning Check-In",
        "description": "Daily morning attendance tracking",
        "starts_at": "2026-06-10T07:00:00Z",
        "ends_at": "2026-06-10T11:00:00Z",
        "is_active": true,
        "created_by": 1,
        "created_at": "2026-06-09T12:00:00Z",
        "updated_at": "2026-06-09T12:00:00Z"
      }
    ]
    ```

### `POST /api/events`
*   **Description**: Create a new event schedule configuration.
*   **Authorization**: `admin`
*   **Request Body (JSON)**:
    ```json
    {
      "title": "Evening Check-Out",
      "description": "Daily evening sign-out",
      "starts_at": "2026-06-10T17:00:00Z",
      "ends_at": "2026-06-10T20:00:00Z"
    }
    ```
*   **Response (200 OK)**: Returns created event structure.

### `GET /api/events/{event_id}`
*   **Description**: Retrieve details for a specific event.
*   **Authorization**: `admin`, `reviewer`
*   **Response (200 OK)**: Returns event details response.

### `GET /api/events/{event_id}/attendance`
*   **Description**: Retrieve event attendance/view detail from recognition logs attached to the event.
*   **Authorization**: `admin`, `reviewer`
*   **Response (200 OK)**:
    ```json
    {
      "event_id": 2,
      "title": "Morning Check-In",
      "description": "Daily event",
      "starts_at": "2026-06-16T10:00:00Z",
      "ends_at": "2026-06-16T12:00:00Z",
      "is_active": true,
      "total_logs": 3,
      "total_recognized_employees": 2,
      "present_count": 2,
      "pending_count": 0,
      "unknown_count": 1,
      "rejected_count": 0,
      "attendees": [
        {
          "id": 345,
          "employee_id": 5,
          "employee_name": "Nguyen Van A",
          "employee_code": "EMP005",
          "check_in_time": "2026-06-16T10:05:12Z",
          "status": "present",
          "result_label": "sure",
          "final_label": "confirmed",
          "top_score": 0.91,
          "face_image_path": "recognition_logs/2026/06/16/image.jpg",
          "face_image_url": "/static/recognition_logs/2026/06/16/image.jpg"
        }
      ]
    }
    ```
*   **Status mapping**: `confirmed` logs are `present`; unresolved review logs are `pending`; unknown faces are `unknown`; rejected logs are `rejected`.

### `PATCH /api/events/{event_id}`
*   **Description**: Update event schedule properties or status.
*   **Authorization**: `admin`
*   **Request Body (JSON)**: any subset of event properties.
*   **Response (200 OK)**: Returns updated event structure.

### `DELETE /api/events/{event_id}`
*   **Description**: Deactivate an event (sets `is_active = false`).
*   **Authorization**: `admin`
*   **Response (200 OK)**: Returns deactivated event.

---

## 📋 Complete Route Index

```text
GET    /health
POST   /api/auth/login
POST   /api/auth/refresh
GET    /api/cameras
POST   /api/cameras
PATCH  /api/cameras/{camera_id}
PATCH  /api/cameras/{camera_id}/status
POST   /api/recognition
POST   /api/recognition/confirm
GET    /api/me/profile
PATCH  /api/me/profile
PATCH  /api/me/password
GET    /api/me/recognition-logs/today
GET    /api/me/attendance
POST   /api/me/attendance/absence-request
POST   /api/me/meetings/{meeting_id}/checkin
POST   /api/me/meetings/{meeting_id}/absence-request
POST   /api/me/meetings/{meeting_id}/checkout
GET    /api/me/notifications
GET    /api/me/notifications/unread-count
PATCH  /api/me/notifications/{notification_id}/read
POST   /api/me/notifications/read-all
GET    /api/attendance
GET    /api/attendance/today
GET    /api/attendance/report
POST   /api/attendance/export
PATCH  /api/attendance/{record_id}
GET    /api/dashboard/stats
GET    /api/dashboard/attendance-trend
GET    /api/dashboard/recognition-activity
GET    /api/dashboard/late-arrivals
GET    /api/dashboard/camera-status
POST   /api/export/attendance
POST   /api/export/recognition-logs
POST   /api/export/employees
GET    /api/events/active-public
GET    /api/events/upcoming-public
GET    /api/events
POST   /api/events
GET    /api/events/{event_id}
GET    /api/events/{event_id}/attendance
PATCH  /api/events/{event_id}
DELETE /api/events/{event_id}
POST   /api/meetings
GET    /api/meetings
GET    /api/meetings/list-public
GET    /api/meetings/{meeting_id}
PATCH  /api/meetings/{meeting_id}
DELETE /api/meetings/{meeting_id}
POST   /api/meetings/{meeting_id}/complete
POST   /api/meetings/{meeting_id}/participants
DELETE /api/meetings/{meeting_id}/participants/{emp_id}
GET    /api/meetings/{meeting_id}/attendance
GET    /api/unknown-queue
POST   /api/unknown-queue/{queue_id}/assign
POST   /api/unknown-queue/{queue_id}/create
POST   /api/unknown-queue/{queue_id}/reject
GET    /api/employees
POST   /api/employees
DELETE /api/employees/{emp_id}
POST   /api/employees/{emp_id}/reactivate
POST   /api/employees/{emp_id}/anonymize
PATCH  /api/employees/{emp_id}/avatar
GET    /api/employees/{emp_id}/vectors
POST   /api/employees/{emp_id}/vectors
DELETE /api/employees/{emp_id}/vectors/{vec_id}
GET    /api/employees/{emp_id}/recognition-logs
GET    /api/employees/{emp_id}/account
POST   /api/employees/{emp_id}/account
PATCH  /api/users/{user_id}/password
PATCH  /api/users/{user_id}/status
GET    /api/recognition-logs
GET    /api/recognition-logs/recent-public
GET    /api/settings
PATCH  /api/settings
POST   /api/settings/reset
POST   /api/cleanup/run
```
