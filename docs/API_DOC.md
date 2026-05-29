# API Documentation

Base URL: `http://172.16.75.43:8000/api`

Media URL: `http://172.16.75.43:8000/media/<path>`

Auth: use `Authorization: Bearer <token>` for every route except `/health`, `/api/auth/login`, `/api/recognition`, and `/api/recognition/confirm`.

Deleted employees: `employees.status = "deleted"` is treated as removed. List/detail/export/account/attendance/meeting APIs exclude deleted employees. `POST /api/employees/{emp_id}/anonymize` is the only operation allowed to see an already deleted employee, so repeated calls are idempotent.

## System

### `GET /health`
- Public.
- Returns server liveness.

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
- `multipart/form-data`
- Fields:
  - `image`: required file.
  - `camera_id`: optional integer.
- Response labels:
  - `sure`: includes `recognition_log_id`, `employee`, `score`.
  - `review`: includes `recognition_log_id`, `employee`, `score`, `candidates`.
  - `unknown`: includes `recognition_log_id`.
  - `no_face`: no face detected.
- Error notes:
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
  - `sure`: `sure_ok`, `sure_wrong_choose`, `sure_wrong_no_match`
  - `review`: `review_correct`, `review_choose`, `review_no_match`
  - `unknown`: `review_no_match`
- `employee_id` is required for `sure_wrong_choose` and `review_choose`.
- Common errors:
  - `400`: invalid action, action does not match log label, or missing required `employee_id`.
  - `404`: `recognition_log_id` not found.

## Me

### `GET /api/me/profile`
- Roles: `admin`, `reviewer`, `employee`.

### `PATCH /api/me/profile`
- Roles: `admin`, `reviewer`, `employee`.
- `multipart/form-data`
- Optional fields: `full_name`, `email`, `avatar`.

### `PATCH /api/me/password`
- Roles: `admin`, `reviewer`, `employee`.
- Body:
```json
{
  "current_password": "old_password",
  "new_password": "new_password"
}
```

### `GET /api/me/recognition-logs/today`
- Roles: `admin`, `reviewer`, `employee`.
- Query: `limit`.

### `GET /api/me/attendance`
- Roles: `admin`, `reviewer`, `employee`.
- Query: `date_from`, `date_to`, `status`.

## Attendance

### `GET /api/attendance`
- Role: `admin`.
- Query: `date_from`, `date_to`, `employee_id`, `status`.

### `GET /api/attendance/today`
- Role: `admin`.

### `GET /api/attendance/report`
- Role: `admin`.
- Query: `date_from`, `date_to`, `employee_id`, `status`.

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
- Response: CSV file.

## Notifications

### `GET /api/me/notifications`
- Query: `page`, `page_size`, `is_read`.

### `GET /api/me/notifications/unread-count`

### `PATCH /api/me/notifications/{notification_id}/read`

### `POST /api/me/notifications/read-all`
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
- Query: `date_from`, `date_to`.

### `GET /api/dashboard/recognition-activity`
- Role: `admin`.
- Query: `date_from`, `date_to`.

### `GET /api/dashboard/late-arrivals`
- Role: `admin`.
- Query: `target_date`.

### `GET /api/dashboard/camera-status`
- Role: `admin`.

## Export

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
- `status` is optional. Deleted employees are always excluded.
- Response: CSV file.

## Meetings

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
- Query: `date_from`, `date_to`, `status`.

### `GET /api/meetings/{meeting_id}`
- Role: `admin`.

### `PATCH /api/meetings/{meeting_id}`
- Role: `admin`.
- Body: all fields optional.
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

### `DELETE /api/meetings/{meeting_id}`
- Role: `admin`.

### `POST /api/meetings/{meeting_id}/participants`
- Role: `admin`.
- Body:
```json
{
  "employee_ids": [1, 2, 3]
}
```
- Deleted employees are rejected.

### `DELETE /api/meetings/{meeting_id}/participants/{emp_id}`
- Role: `admin`.

### `GET /api/meetings/{meeting_id}/attendance`
- Role: `admin`.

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
- `multipart/form-data`
- Fields:
  - `full_name`: required.
  - `employee_code`: required.
  - `avatar`: optional.
  - `vector_images`: optional multiple files.

### `POST /api/unknown-queue/{queue_id}/reject`
- Roles: `admin`, `reviewer`.

## Employees

### `GET /api/employees`
- Role: `admin`.
- Query: `status`.
- Supported visible statuses: `active`, `inactive`.
- Deleted employees are always excluded, including when `status=deleted`.

### `POST /api/employees`
- Role: `admin`.
- `multipart/form-data`
- Fields:
  - `full_name`: required.
  - `employee_code`: required.
  - `avatar`: required.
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
- `multipart/form-data`
- Field: `avatar`.

### `GET /api/employees/{emp_id}/vectors`
- Role: `admin`.

### `POST /api/employees/{emp_id}/vectors`
- Role: `admin`.
- `multipart/form-data`
- Field: `vector_images`, multiple files.

### `DELETE /api/employees/{emp_id}/vectors/{vec_id}`
- Role: `admin`.
- Hard-deletes vector DB row, source image, and Qdrant point.

### `GET /api/employees/{emp_id}/recognition-logs`
- Roles: `admin`, `reviewer`.
- Query: `date_from`, `date_to`, `limit`.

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
- `role`: `admin`, `reviewer`, `employee`.

### `PATCH /api/users/{user_id}/password`
- Role: `admin`.
- Body:
```json
{
  "password": "new_password"
}
```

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
- Query: `date`, `date_from`, `date_to`, `camera_id`, `employee_id`, `result_label`, `final_label`, `limit`.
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

### `POST /api/settings/reset`
- Role: `admin`.

## Cleanup

### `POST /api/cleanup/run`
- Role: `admin`.

## Roles Summary

- `admin`: all authenticated APIs.
- `reviewer`: unknown queue, recognition logs, employee recognition history, self-service.
- `employee`: self-service.
