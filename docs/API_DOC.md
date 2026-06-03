# API Documentation

This file is aligned with the current FastAPI runtime routes exposed by the server.

Base URL:

```text
http://localhost:8000/api
```

Health endpoint:

```text
http://localhost:8000/health
```

Media URL:

```text
http://localhost:8000/media/<path>
```

Auth header for protected routes:

```http
Authorization: Bearer <token>
```

Public routes:
- `GET /health`
- `POST /api/auth/login`
- `POST /api/auth/refresh`
- `POST /api/recognition`
- `POST /api/recognition/confirm`
- `GET /api/recognition-logs/recent-public`

Deleted employees: `employees.status = "deleted"` is treated as removed. List, export, account, attendance, and meeting APIs exclude deleted employees. `POST /api/employees/{emp_id}/anonymize` is the only operation allowed to see an already deleted employee, so repeated calls are idempotent.

## System

### `GET /health`
- Public.
- Returns:
```json
{
  "status": "ok"
}
```

## Auth

### `POST /api/auth/login`
- Public.
- Body:
```json
{
  "username": "admin",
  "password": "admin123"
}
```
- Response:
```json
{
  "access_token": "jwt_token",
  "refresh_token": "refresh_jwt_token",
  "token_type": "bearer"
}
```
- Users linked to deleted employees cannot login.

### `POST /api/auth/refresh`
- Public.
- Body:
```json
{
  "refresh_token": "refresh_jwt_token"
}
```
- Response:
```json
{
  "access_token": "new_jwt_token",
  "refresh_token": "new_refresh_jwt_token",
  "token_type": "bearer"
}
```
- Refresh token must be sent in the request body. Protected APIs still require `Authorization: Bearer <access_token>`.

## Recognition

### `POST /api/recognition`
- **Access**: Public
- **Content type**: `multipart/form-data`
- **Fields**:
  - `image`: required file containing the camera frame to recognize.
  - `camera_id`: optional integer camera ID.
- **Recognition behavior (response labels and auto-actions)**:
  - Returned labels include `sure` (high-confidence match), `review` (needs review), `unknown` (unmatched face), and `no_face` (no face detected).
  - **For `sure` labels**: the backend auto-confirms the recognition log immediately by saving `final_label = "confirmed"`. It also runs these auto-actions:
    - `auto_attendance`: returns `true` when the daily attendance record is created or updated. The first check-in of the day is recorded.
    - `auto_meeting_checkins`: returns the meeting IDs (`[meeting_id, ...]`) where the employee was auto checked in when the supplied camera is linked to matching meetings.
- **Response Example (`sure` label)**:
  ```json
  {
    "label": "sure",
    "recognition_log_id": 105,
    "employee": {
      "id": 2,
      "full_name": "Nguyen Van A"
    },
    "score": 0.85,
    "candidates": null,
    "auto_attendance": true,
    "auto_meeting_checkins": [1, 3],
    "log_saved": true
  }
  ```
- Response includes `log_saved`; when the same employee has already been logged by the same camera within `recognition_log_cooldown_minutes`, no new log row is created and `recognition_log_id` is `null`.
- For `unknown`, a recognition log is created only when a new `unknown_queue` item is created; repeated matches update the queue item instead of creating more log rows.
- Response fields:
  - `label`: one of `sure`, `review`, `unknown`, `no_face`.
  - `recognition_log_id`: created log ID, or `null` when no log is saved (`no_face` or recognition cooldown).
  - `employee`: basic employee data when a matched employee is available.
  - `score`: best match score when available.
  - `candidates`: candidate list for review flows.
  - `auto_attendance`: `true` when the backend runs daily auto-attendance for a `sure` result; otherwise `null`.
  - `auto_meeting_checkins`: meeting IDs auto check-in updated through the supplied `camera_id`; `null` when no meeting matches.
  - `log_saved`: `true` when a new `recognition_logs` row is created, `false` when skipped by cooldown/no-face/repeated unknown queue match, otherwise `null`.
- Cooldown example (`sure` result but no new log row):
  ```json
  {
    "label": "sure",
    "recognition_log_id": null,
    "employee": {
      "id": 2,
      "full_name": "Nguyen Van A"
    },
    "score": 0.85,
    "candidates": null,
    "auto_attendance": true,
    "auto_meeting_checkins": null,
    "log_saved": false
  }
  ```
- `no_face` example:
  ```json
  {
    "label": "no_face",
    "recognition_log_id": null,
    "employee": null,
    "score": null,
    "candidates": null,
    "auto_attendance": null,
    "auto_meeting_checkins": null,
    "log_saved": false
  }
  ```
- `camera_id` must be an integer if provided, and the camera must exist and be active.
- If `camera_id` is omitted, daily attendance can still run for `sure` results, but meeting auto check-in is skipped and the log will not appear in camera-specific tablet recent logs.
- **Common errors**:
  - `400`: invalid image file, invalid camera, inactive camera, or rejected AI-service request.
  - `502`: AI service is unavailable or returned an error.

### `POST /api/recognition/confirm`
- Public.
- Body:
```json
{
  "recognition_log_id": 105,
  "action": "review_choose",
  "employee_id": 2
}
```
- Valid actions by original recognition label:
  - `sure`: `sure_ok`, `sure_wrong_choose`, `sure_wrong_no_match`. **Note:** `sure` results are now auto-confirmed, so confirm will return `{"success": true, "message": "log da duoc xu ly"}`.
  - `review`: `review_correct`, `review_choose`, `review_no_match`.
  - `unknown`: `review_no_match`.
- `employee_id` is required for `sure_wrong_choose` and `review_choose`.
- When an action confirms an employee (`sure_ok`, `sure_wrong_choose`, `review_correct`, `review_choose`), the backend also syncs daily attendance and meeting check-in for the log's `camera_id`/`captured_at`.
- `review_no_match` and `sure_wrong_no_match` reject the log and can create an unknown queue item when the temporary vector is still available.
- Common errors:
  - `400`: invalid action, action does not match log label, or missing required `employee_id`.
  - `404`: `recognition_log_id` not found.

## Me

All routes in this section require any authenticated active user.

### `GET /api/me/profile`
- Roles: `admin`, `reviewer`, `employee`.

### `PATCH /api/me/profile`
- Roles: `admin`, `reviewer`, `employee`.
- Content type: `multipart/form-data`.
- Optional fields:
  - `full_name`
  - `email`
  - `avatar`

### `PATCH /api/me/password`
- Roles: `admin`, `reviewer`, `employee`.
- Body:
```json
{
  "current_password": "old_password",
  "new_password": "new_password"
}
```
- `new_password` must be at least 6 characters.

### `GET /api/me/recognition-logs/today`
- Roles: `admin`, `reviewer`, `employee`.
- Query:
  - `limit`: default `100`, min `1`, max `500`.

### `GET /api/me/attendance`
- **Roles**: `admin`, `reviewer`, `employee`
- **Description**: The current employee views their own attendance history.
- **Query Parameters**:
  - `date_from` (optional date, YYYY-MM-DD): filter from this date.
  - `date_to` (optional date, YYYY-MM-DD): filter through this date.
  - `status` (optional string): filter by status (`on_time`, `late`, `absent`, `half_day`, `early_leave`).
- **Response**: Array of `AttendanceListItemResponse`
  ```json
  [
    {
      "id": 1,
      "employee_id": 2,
      "employee_name": "Nguyen Van A",
      "date": "2026-06-01",
      "check_in_time": "2026-06-01T08:05:00+07:00",
      "check_out_time": null,
      "status": "on_time",
      "work_hours": 7.08,
      "note": null
    }
  ]
  ```
- **Notes**:
  - The signed-in account must be linked to an employee (`users.employee_id` must not be empty).
  - Before returning data, the backend automatically syncs that employee's attendance records for the requested date range.

### `POST /api/me/meetings/{meeting_id}/checkin`
- **Roles**: `admin`, `reviewer`, `employee`
- **Description**: The current employee self check-ins to a meeting.
- **Request Body** (optional JSON):
  ```json
  {
    "note": "Di muon do ket xe"
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "message": "Check-in thanh cong"
  }
  ```
- **Notes and automatic flow**:
  - **Automatic meeting state transition**: when the first meeting check-in is recorded, the meeting changes from `scheduled` to `in_progress` and `actual_start` is set to the current time.
  - **Check-in requirements**: the meeting must allow check-in (`scheduled` or `in_progress`). The current employee must be in the participant list and must not have checked in before.

### `POST /api/me/meetings/{meeting_id}/absence-request`
- **Roles**: `admin`, `reviewer`, `employee`
- **Description**: Self-service request to be absent from a meeting. The participant status becomes `excused`.
- **Request Body** (optional JSON):
  ```json
  {
    "note": "Cannot attend"
  }
  ```
- **Rules**:
  - The account must be linked to an employee.
  - The employee must be in the meeting participant list.
  - The request must be submitted at least 30 minutes before `scheduled_start`.
  - The employee must not have checked in before.

### `POST /api/me/meetings/{meeting_id}/checkout`
- **Roles**: `admin`, `reviewer`, `employee`
- **Description**: The current employee self check-outs from a meeting.
- **Request Body** (optional JSON):
  ```json
  {
    "note": "Ve som 5 phut do co viec ca nhan"
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "message": "Check-out thanh cong"
  }
  ```
- **Notes and check-out requirements**:
  - Check-out is allowed only when the meeting is `in_progress` or `completed`.
  - The employee must have checked in before and must not have checked out for this meeting yet.
  - **Difference from daily attendance**: meeting attendance supports both check-in and check-out in `meeting_participants`, while daily attendance is check-in only.

## Attendance

Attendance records are created/updated in real-time when a `sure` recognition occurs (auto-attendance). They are also derived from confirmed recognition logs and re-synced when attendance query APIs are requested.

### Daily Attendance Key Notes

> [!IMPORTANT]
> **1. Check-in-only model**
> - Daily attendance records only store the check-in time. The first `sure` recognition or first confirmed recognition log of the day is used as `check_in_time`.
> - Daily attendance does not record check-out. `check_out_time` is always `null`.
> - Later recognitions for the same employee on the same day are ignored for daily attendance updates.
>
> **2. Dynamic work-hours calculation**
> - `work_hours` is not stored as a fixed database value for daily attendance. It is calculated dynamically when query APIs run:
>   - **Today**: from `check_in_time` to the current API call time.
>   - **Past dates**: from `check_in_time` to 18:00, the default end-of-day time.
>   - **Absent records**: when there is no check-in, `work_hours` is `null`.
>   - The value is a float rounded to 2 decimal places.
>
> **3. Auto-sync / ensure records**
> - Every attendance query API (list, report, personal history, and CSV export) runs `_ensure_attendance_records` before returning data:
>   - The backend creates missing attendance records for active employees in the requested date range with default status `absent`.
>   - If an employee has confirmed recognition logs, the backend updates `check_in_time` and derives the attendance status.
>
> **4. Attendance statuses**
> - Supported statuses: `on_time`, `late`, `absent`, `half_day`, and `early_leave`.
> - Current automatic derivation (`_derive_status`):
>   - No check-in: `absent`.
>   - Check-in after the configured `WorkSchedule.start_time` plus `late_threshold_minutes`: `late`.
>   - Check-in on time, or no default work schedule configured: `on_time`.
>   - `half_day` and `early_leave` are not automatically generated because daily attendance is check-in only.

### `GET /api/attendance`
- **Role**: `admin`
- **Description**: Lists detailed attendance records for all employees using filters. The backend auto-syncs records before returning data.
- **Query Parameters**:
  - `date_from` (optional date, YYYY-MM-DD): filter from this date.
  - `date_to` (optional date, YYYY-MM-DD): filter through this date.
  - `employee_id` (optional integer): filter by employee ID.
  - `status` (optional string): filter by attendance status (`on_time`, `late`, `absent`, `half_day`, `early_leave`).
- **Response**: Array of `AttendanceListItemResponse`
  ```json
  [
    {
      "id": 1,
      "employee_id": 2,
      "employee_name": "Nguyen Van A",
      "date": "2026-06-01",
      "check_in_time": "2026-06-01T08:05:00+07:00",
      "check_out_time": null,
      "status": "on_time",
      "work_hours": 7.08,
      "note": null
    }
  ]
  ```

### `GET /api/attendance/today`
- **Role**: `admin`
- **Description**: Returns today's attendance summary counts by status.
- **Response**: `AttendanceTodaySummaryResponse`
  ```json
  {
    "date": "2026-06-01",
    "stats": {
      "total_employees": 10,
      "present_count": 8,
      "late_count": 2,
      "absent_count": 2,
      "on_time_count": 6,
      "early_leave_count": 0,
      "half_day_count": 0
    }
  }
  ```

### `GET /api/attendance/report`
- **Role**: `admin`
- **Description**: Returns a detailed attendance report and status counts for a date range.
- **Query Parameters**:
  - `date_from` (required date, YYYY-MM-DD): start date.
  - `date_to` (required date, YYYY-MM-DD): end date.
  - `employee_id` (optional integer): filter by employee ID.
  - `status` (optional string): filter by status.
- **Response**: `AttendanceReportResponse`
  ```json
  {
    "date_from": "2026-06-01",
    "date_to": "2026-06-01",
    "stats": {
      "total_employees": 10,
      "present_count": 8,
      "late_count": 2,
      "absent_count": 2,
      "on_time_count": 6,
      "early_leave_count": 0,
      "half_day_count": 0
    },
    "records": [
      {
        "id": 1,
        "employee_id": 2,
        "employee_name": "Nguyen Van A",
        "date": "2026-06-01",
        "check_in_time": "2026-06-01T08:05:00+07:00",
        "check_out_time": null,
        "status": "on_time",
        "work_hours": 7.08,
        "note": null
      }
    ]
  }
  ```
- **Common Errors**:
  - `400`: `date_from` is after `date_to`, or the `status` filter is invalid.

### `POST /api/attendance/export`
- **Role**: `admin`
- **Description**: Exports attendance as CSV using the configured filters. The equivalent route `POST /api/export/attendance` is also supported.
- **Body**: `AttendanceExportRequest`
  ```json
  {
    "date_from": "2026-05-01",
    "date_to": "2026-05-26",
    "employee_id": 1,
    "status": "on_time",
    "format": "csv"
  }
  ```
- **Response**: Downloads a `text/csv` file.
- **Note**: Only `csv` export is supported.

## Notifications

All routes in this section require any authenticated active user.

### `GET /api/me/notifications`
- Roles: `admin`, `reviewer`, `employee`.
- Query:
  - `page`: default `1`, min `1`.
  - `page_size`: default `20`, min `1`, max `200`.
  - `is_read`: optional boolean.

### `GET /api/me/notifications/unread-count`
- Roles: `admin`, `reviewer`, `employee`.

### `PATCH /api/me/notifications/{notification_id}/read`
- Roles: `admin`, `reviewer`, `employee`.

### `POST /api/me/notifications/read-all`
- Roles: `admin`, `reviewer`, `employee`.
- Body:
```json
{
  "include_read": false
}
```

## Dashboard

### `GET /api/dashboard/stats`
- Role: `admin`.

### `GET /api/dashboard/attendance-trend`
- Role: `admin`.
- Query:
  - `date_from`: required date.
  - `date_to`: required date.

### `GET /api/dashboard/recognition-activity`
- Role: `admin`.
- Query:
  - `date_from`: required date.
  - `date_to`: required date.

### `GET /api/dashboard/late-arrivals`
- Role: `admin`.
- Query:
  - `target_date`: optional date. Defaults to server current date.

### `GET /api/dashboard/camera-status`
- Role: `admin`.

## Cameras

### `GET /api/cameras`
- Role: `admin`.
- Lists cameras with `last_seen_at`.

### `POST /api/cameras`
- Role: `admin`.
- Body:
```json
{
  "location": "Lobby tablet",
  "is_active": true
}
```

### `PATCH /api/cameras/{camera_id}`
- Role: `admin`.
- Body:
```json
{
  "location": "Main entrance"
}
```

### `PATCH /api/cameras/{camera_id}/status`
- Role: `admin`.
- Body:
```json
{
  "is_active": false
}
```

## Export

These routes are CSV export aliases/services. `POST /api/attendance/export` also exports attendance CSV.

### `POST /api/export/attendance`
- Role: `admin`.
- Body:
```json
{
  "date_from": "2026-05-01",
  "date_to": "2026-05-26",
  "employee_id": 1,
  "status": "on_time",
  "format": "csv"
}
```
- `format`: only `csv` is supported.
- Response: CSV file.

### `POST /api/export/recognition-logs`
- Role: `admin`.
- Body:
```json
{
  "date_from": "2026-05-01",
  "date_to": "2026-05-26",
  "employee_id": 1,
  "camera_id": 2,
  "result_label": "sure",
  "final_label": "confirmed",
  "format": "csv"
}
```
- `format`: only `csv` is supported.
- Response: CSV file.

### `POST /api/export/employees`
- Role: `admin`.
- Body:
```json
{
  "status": "active",
  "format": "csv"
}
```
- `status` is optional.
- Deleted employees are always excluded.
- `format`: only `csv` is supported.
- Response: CSV file.

## Meetings

Admin meeting APIs manage meeting metadata and participant lists. User self-service check-in/check-out is under `/api/me/meetings/{meeting_id}/...`.

Workflow alignment:
- `POST /api/meetings` can create the meeting and initial participant list in one request via `employee_ids`.
- Meeting invitation creates in-app notifications for linked employee users and sends email when SMTP is enabled (`EMAIL_ENABLED=true`, `SMTP_HOST`, `SMTP_FROM_EMAIL` or `SMTP_USERNAME`).
- Meeting attendance status is derived from check-in/capture time: within 30 minutes before `scheduled_start` => `present`, between `scheduled_start` and `scheduled_end` => `late`, after `scheduled_end` => `absent`.
- `POST /api/me/meetings/{meeting_id}/absence-request` marks the participant `excused` only when requested at least 30 minutes before `scheduled_start`.
- `POST /api/meetings/{meeting_id}/complete` marks unchecked `invited` participants as `absent` after the meeting end.
- Recognition from the meeting camera still updates unchecked participants after the meeting is `completed`; when the capture time is after `scheduled_end`, backend saves `check_in_time` and keeps/sets `status=absent`.
- Assigning an item from unknown queue to an existing employee re-applies meeting attendance using the queue `first_seen_at` and `camera_id` when the employee is in the meeting list.

### Meeting Attendance Key Notes

> [!IMPORTANT]
> **1. Check-in and check-out support**
> - Unlike daily attendance, which is check-in only, meeting attendance supports both check-in and check-out. Timestamps and related recognition logs are stored directly in `meeting_participants`.
>
> **2. Meeting state transitions**
> - Meetings use these statuses: `scheduled`, `in_progress`, `completed`, and `cancelled`.
> - **Automatic flow**: when the first participant checks in successfully, either manually through the API or automatically through a camera, a `scheduled` meeting changes to `in_progress` and `actual_start` is set to that check-in time.
>
> **3. Auto meeting check-in through camera**
> - A meeting can be linked to a camera through `camera_id`.
> - When the system recognizes an employee with a `sure` label, it searches meetings linked to that camera within the supported attendance window.
> - If the employee is in the participant list and has not checked in yet, the backend automatically checks the employee into the meeting.
> - Later recognitions through the camera do not auto check-out. Meeting check-out is currently manual through the self-service `/checkout` API.

### `POST /api/meetings`
- **Role**: `admin`
- **Description**: Creates a new meeting.
- **Body**: `MeetingCreateRequest`
  ```json
  {
    "title": "Weekly sync",
    "description": "Weekly updates",
    "scheduled_start": "2026-05-26T09:00:00Z",
    "scheduled_end": "2026-05-26T10:00:00Z",
    "location": "Room A",
    "camera_id": 1,
    "employee_ids": [1, 2, 3]
  }
  ```
- **Response**: `MeetingDetailResponse`

### `GET /api/meetings`
- **Role**: `admin`
- **Description**: Lists meetings using filters.
- **Query Parameters**:
  - `date_from` (optional date): filter from this start date.
  - `date_to` (optional date): filter through this end date.
  - `status` (optional string): filter by meeting status.
- **Response**: Array of `MeetingListItemResponse`

### `GET /api/meetings/{meeting_id}`
- **Role**: `admin`
- **Description**: Returns meeting details with the participant list.
- **Response**: `MeetingDetailResponse`

### `PATCH /api/meetings/{meeting_id}`
- **Role**: `admin`
- **Description**: Updates meeting information.
- **Body**: `MeetingUpdateRequest` (all fields are optional)
  ```json
  {
    "title": "Weekly sync",
    "description": "Weekly updates",
    "scheduled_start": "2026-05-26T09:00:00Z",
    "scheduled_end": "2026-05-26T10:00:00Z",
    "actual_start": "2026-05-26T09:05:00Z",
    "actual_end": "2026-05-26T10:02:00Z",
    "location": "Room A",
    "camera_id": 1,
    "status": "in_progress"
  }
  ```
- **Response**: `MeetingDetailResponse`

### `DELETE /api/meetings/{meeting_id}`
- **Role**: `admin`
- **Description**: Cancels the meeting. The backend does not physically delete the record; it changes the meeting status to `cancelled`.
- **Response**: `MeetingActionResponse`

### `POST /api/meetings/{meeting_id}/complete`
- **Role**: `admin`
- **Description**: Completes the meeting. After `scheduled_end`, the backend changes the meeting to `completed`, sets `actual_end`, and marks unchecked `invited` participants as `absent`.
- **Response**: `MeetingActionResponse`

### `POST /api/meetings/{meeting_id}/participants`
- **Role**: `admin`
- **Description**: Adds employees to the meeting participant list.
- **Body**:
  ```json
  {
    "employee_ids": [1, 2, 3]
  }
  ```
- **Note**: Deleted employees are rejected. Employees already in the list are skipped and are not duplicated.
- **Response**: `MeetingActionResponse`

### `DELETE /api/meetings/{meeting_id}/participants/{emp_id}`
- **Role**: `admin`
- **Description**: Removes an employee from the meeting participant list.
- **Response**: `MeetingActionResponse`

### `GET /api/meetings/{meeting_id}/attendance`
- **Role**: `admin`
- **Description**: Returns attendance counts and check-in/check-out details for all meeting participants.
- **Response**: `MeetingAttendanceResponse`
  ```json
  {
    "meeting_id": 1,
    "total_participants": 3,
    "present_count": 2,
    "late_count": 0,
    "absent_count": 0,
    "excused_count": 0,
    "invited_count": 1,
    "participants": [
      {
        "id": 5,
        "employee_id": 1,
        "employee_name": "Nguyen Van A",
        "status": "present",
        "check_in_time": "2026-06-01T09:02:00+07:00",
        "check_in_log_id": 102,
        "check_out_time": "2026-06-01T10:01:00+07:00",
        "check_out_log_id": null,
        "note": "Checked out manually"
      },
      {
        "id": 6,
        "employee_id": 2,
        "employee_name": "Nguyen Van B",
        "status": "invited",
        "check_in_time": null,
        "check_in_log_id": null,
        "check_out_time": null,
        "check_out_log_id": null,
        "note": null
      }
    ]
  }
  ```

## Unknown Queue

### `GET /api/unknown-queue`
- Roles: `admin`, `reviewer`.
- Response items include `camera_id` when the unknown face came from a camera.

### `POST /api/unknown-queue/{queue_id}/assign`
- Roles: `admin`, `reviewer`.
- Body:
```json
{
  "employee_id": 1
}
```
- Deleted employees are rejected.
- After assignment, if the employee is in a meeting linked to the queue `camera_id` and `first_seen_at` is within the supported meeting attendance window, meeting attendance is updated using that first seen time.

### `POST /api/unknown-queue/{queue_id}/create`
- Roles: `admin`, `reviewer`.
- Content type: `multipart/form-data`.
- Fields:
  - `full_name`: required.
  - `employee_code`: required.
  - `avatar`: optional file.
  - `vector_images`: optional multiple files.

### `POST /api/unknown-queue/{queue_id}/reject`
- Roles: `admin`, `reviewer`.

## Employees

### `GET /api/employees`
- Role: `admin`.
- Query:
  - `status`: optional. Supported visible statuses: `active`, `inactive`.
- Deleted employees are always excluded, including when `status=deleted`.

### `POST /api/employees`
- Role: `admin`.
- Content type: `multipart/form-data`.
- Fields:
  - `full_name`: required.
  - `employee_code`: required.
  - `avatar`: required file.
  - `vector_images`: optional multiple files.

### `DELETE /api/employees/{emp_id}`
- Role: `admin`.
- Deactivates employee: `status = "inactive"`, linked user inactive, vectors inactive in DB/Qdrant.
- Can be restored with reactivate.

### `POST /api/employees/{emp_id}/reactivate`
- Role: `admin`.
- Restores inactive employee, linked user, and vectors.
- Deleted employees return `404`.

### `POST /api/employees/{emp_id}/anonymize`
- Role: `admin`.
- Keeps employee/user IDs for FK/history.
- Overwrites PII, disables linked account, deletes avatar, deletes employee recognition-log images.
- Hard-deletes all employee face vector DB rows, source images, and Qdrant points.
- Sets `employees.status = "deleted"`.
- Cannot be reactivated.

### `PATCH /api/employees/{emp_id}/avatar`
- Role: `admin`.
- Content type: `multipart/form-data`.
- Field:
  - `avatar`: required file.

### `GET /api/employees/{emp_id}/vectors`
- Role: `admin`.

### `POST /api/employees/{emp_id}/vectors`
- Role: `admin`.
- Content type: `multipart/form-data`.
- Field:
  - `vector_images`: optional multiple files.

### `DELETE /api/employees/{emp_id}/vectors/{vec_id}`
- Role: `admin`.
- Hard-deletes vector DB row, source image, and Qdrant point.

### `GET /api/employees/{emp_id}/recognition-logs`
- Roles: `admin`, `reviewer`.
- Query:
  - `date_from`: optional date.
  - `date_to`: optional date.
  - `limit`: default `100`, min `1`, max `500`.

## Users / Accounts

### `GET /api/employees/{emp_id}/account`
- Role: `admin`.
- Deleted employees return `404`.

### `POST /api/employees/{emp_id}/account`
- Role: `admin`.
- Body:
```json
{
  "username": "reviewer_01",
  "email": "reviewer@gmail.com",
  "password": "reviewer123",
  "role": "reviewer"
}
```
- `password` must be at least 6 characters.
- `role`: `admin`, `reviewer`, `employee`.

### `PATCH /api/users/{user_id}/password`
- Role: `admin`.
- Body:
```json
{
  "password": "new_password"
}
```
- `password` must be at least 6 characters.

### `PATCH /api/users/{user_id}/status`
- Role: `admin`.
- Body:
```json
{
  "is_active": false
}
```

## Recognition Logs

### `GET /api/recognition-logs`
- Roles: `admin`, `reviewer`.
- Query:
  - `date_from`: optional date. Filters logs from this day.
  - `date_to`: optional date. Filters logs through this day.
  - `camera_id`: optional integer.
  - `employee_id`: optional integer.
  - `result_label`: optional, e.g. `sure`, `review`, `unknown`.
  - `final_label`: optional, e.g. `confirmed`, `rejected`.
  - `limit`: default `100`, min `1`, max `500`.
- Logs linked to deleted employees are excluded from list/export APIs.

### `GET /api/recognition-logs/recent-public`
- Public.
- Intended for tablet recent-log display.
- Query:
  - `camera_id`: required integer. Only logs from this camera are returned.
  - `limit`: default `20`, min `1`, max `100`.
- Camera must exist and be active.

## Settings

### `GET /api/settings`
- Role: `admin`.

### `PATCH /api/settings`
- Role: `admin`.
- Body: any subset of:
```json
{
  "sure_threshold": 0.5,
  "review_low": 0.25,
  "gap_min": 0.2,
  "upsert_score_max": 0.6,
  "upsert_min_vecs": 5,
  "dedup_threshold": 0.4,
  "image_retention_days": 7,
  "recognition_log_cooldown_minutes": 15
}
```
- Numeric threshold fields are validated by Pydantic.

### `POST /api/settings/reset`
- Role: `admin`.
- Resets runtime settings to default values.

## Cleanup

### `POST /api/cleanup/run`
- Role: `admin`.
- Cleans safe orphan/expired data only:
  - Deletes old recognition-log image files and sets `recognition_logs.face_image_path = null`.
  - Deletes resolved `unknown_queue` rows older than `image_retention_days` and their image files.
  - Deletes Qdrant points that no longer have a matching `face_vectors.qdrant_point_id`.
  - Deletes old unreferenced image files.
- Does not delete employees, users, recognition log rows, attendance rows, meetings, or FK history.
- Runs image cleanup manually.

## Roles Summary

- `admin`: all authenticated APIs.
- `reviewer`: unknown queue, recognition logs, employee recognition history, and self-service APIs.
- `employee`: self-service APIs.
- Self-service for all roles: profile, password, recognition logs today, attendance history, notifications, and meeting check-in/check-out.

## Current Route Index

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
GET    /api/dashboard/stats
GET    /api/dashboard/attendance-trend
GET    /api/dashboard/recognition-activity
GET    /api/dashboard/late-arrivals
GET    /api/dashboard/camera-status
POST   /api/export/attendance
POST   /api/export/recognition-logs
POST   /api/export/employees
POST   /api/meetings
GET    /api/meetings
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
