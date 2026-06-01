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
- `POST /api/recognition`
- `POST /api/recognition/confirm`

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
  "token_type": "bearer"
}
```
- Users linked to deleted employees cannot login.

## Recognition

### `POST /api/recognition`
- Public.
- Content type: `multipart/form-data`.
- Fields:
  - `image`: required file.
  - `camera_id`: optional integer form field.
- Response labels:
  - `sure`: includes `recognition_log_id`, `employee`, `score`. Auto-confirmed: `final_label` is set to `confirmed` immediately. Also includes:
    - `auto_attendance`: `true` if daily attendance record was created/updated.
    - `auto_meeting_checkins`: list of `meeting_id` auto-checked-in (if camera is linked to active meetings and employee is a participant).
  - `review`: includes `recognition_log_id`, `employee`, `score`, `candidates`.
  - `unknown`: includes `recognition_log_id`.
  - `no_face`: no face detected.
- Common errors:
  - `400`: invalid image rejected by AI service.
  - `502`: AI service unavailable or invalid AI response.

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
- Roles: `admin`, `reviewer`, `employee`.
- Query:
  - `date_from`: optional date.
  - `date_to`: optional date.
  - `status`: optional, one of `on_time`, `late`, `absent`, `half_day`, `early_leave`.

### `POST /api/me/meetings/{meeting_id}/checkin`
- Roles: `admin`, `reviewer`, `employee`.
- Self-service meeting check-in. The `employee_id` is taken from the authenticated user's token/account link.
- Body is optional:
```json
{
  "note": "Optional note"
}
```
- Response:
```json
{
  "success": true,
  "message": "Check-in thanh cong"
}
```
- Side effect: if the meeting status is `scheduled`, it is changed to `in_progress` and `actual_start` is set.
- Common errors:
  - `400`: account is not linked to an employee, meeting is completed/cancelled, or participant already checked in.
  - `404`: meeting not found or employee is not in the meeting participant list.

### `POST /api/me/meetings/{meeting_id}/checkout`
- Roles: `admin`, `reviewer`, `employee`.
- Self-service meeting check-out. The `employee_id` is taken from the authenticated user's token/account link.
- Body is optional:
```json
{
  "note": "Optional note"
}
```
- Response:
```json
{
  "success": true,
  "message": "Check-out thanh cong"
}
```
- Common errors:
  - `400`: account is not linked to an employee, meeting has not started/cancelled, participant has not checked in, or participant already checked out.
  - `404`: meeting not found or employee is not in the meeting participant list.

## Attendance

Attendance records are created/updated in real-time when a `sure` recognition occurs (auto-attendance). They are also derived from confirmed recognition logs and re-synced when attendance query APIs are requested.

### `GET /api/attendance`
- Role: `admin`.
- Query:
  - `date_from`: optional date.
  - `date_to`: optional date.
  - `employee_id`: optional integer.
  - `status`: optional, one of `on_time`, `late`, `absent`, `half_day`, `early_leave`.

### `GET /api/attendance/today`
- Role: `admin`.

### `GET /api/attendance/report`
- Role: `admin`.
- Query:
  - `date_from`: required date.
  - `date_to`: required date.
  - `employee_id`: optional integer.
  - `status`: optional, one of `on_time`, `late`, `absent`, `half_day`, `early_leave`.

### `POST /api/attendance/export`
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

### `POST /api/meetings`
- Role: `admin`.
- Body:
```json
{
  "title": "Weekly sync",
  "description": "Weekly updates",
  "scheduled_start": "2026-05-26T09:00:00Z",
  "scheduled_end": "2026-05-26T10:00:00Z",
  "location": "Room A",
  "camera_id": 1
}
```

### `GET /api/meetings`
- Role: `admin`.
- Query:
  - `date_from`: optional date.
  - `date_to`: optional date.
  - `status`: optional status.

### `GET /api/meetings/{meeting_id}`
- Role: `admin`.

### `PATCH /api/meetings/{meeting_id}`
- Role: `admin`.
- Body: all fields are optional.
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
- Supported statuses: `scheduled`, `in_progress`, `completed`, `cancelled`.

### `DELETE /api/meetings/{meeting_id}`
- Role: `admin`.
- Cancels the meeting by setting status to `cancelled`.

### `POST /api/meetings/{meeting_id}/participants`
- Role: `admin`.
- Body:
```json
{
  "employee_ids": [1, 2, 3]
}
```
- Deleted employees are rejected.
- Existing participants are skipped.

### `DELETE /api/meetings/{meeting_id}/participants/{emp_id}`
- Role: `admin`.

### `GET /api/meetings/{meeting_id}/attendance`
- Role: `admin`.
- Returns total participant counts and participant check-in/check-out details.

## Unknown Queue

### `GET /api/unknown-queue`
- Roles: `admin`, `reviewer`.

### `POST /api/unknown-queue/{queue_id}/assign`
- Roles: `admin`, `reviewer`.
- Body:
```json
{
  "employee_id": 1
}
```
- Deleted employees are rejected.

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
  - `date`: optional date. Filters logs for one day.
  - `camera_id`: optional integer.
  - `employee_id`: optional integer.
  - `result_label`: optional, e.g. `sure`, `review`, `unknown`.
  - `final_label`: optional, e.g. `confirmed`, `rejected`.
  - `limit`: default `100`, min `1`, max `500`.
- This endpoint does not currently accept `date_from` or `date_to`; use `GET /api/employees/{emp_id}/recognition-logs` for employee history by date range.
- Logs linked to deleted employees are excluded from list/export APIs.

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
  "image_retention_days": 7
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
POST   /api/recognition
POST   /api/recognition/confirm
GET    /api/me/profile
PATCH  /api/me/profile
PATCH  /api/me/password
GET    /api/me/recognition-logs/today
GET    /api/me/attendance
POST   /api/me/meetings/{meeting_id}/checkin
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
GET    /api/settings
PATCH  /api/settings
POST   /api/settings/reset
POST   /api/cleanup/run
```
