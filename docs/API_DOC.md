# API Documentation

This document reflects the current FastAPI runtime routes exposed by the backend.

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
Authorization: Bearer <access_token>
```

Public routes:

- `GET /health`
- `POST /api/auth/login`
- `POST /api/auth/refresh`
- `POST /api/recognition`
- `POST /api/recognition/confirm`
- `GET /api/events/active-public`
- `GET /api/events/upcoming-public`
- `GET /api/recognition-logs/recent-public`

Deleted employees: `employees.status = "deleted"` is treated as removed. List, export, account, attendance, and meeting APIs exclude deleted employees. `POST /api/employees/{emp_id}/anonymize` is the only operation allowed to see an already deleted employee, so repeated calls are idempotent.

## System

### `GET /health`

- Public.
- Response:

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

- Users linked to deleted employees cannot log in.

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

- The token must be a valid refresh token.
- The user must still exist, be active, and not be linked to a deleted employee.
- Protected APIs still require `Authorization: Bearer <access_token>`.

## Recognition

### `POST /api/recognition`

- Public.
- Content type: `multipart/form-data`.
- Fields:
  - `image`: required file containing the camera frame.
  - `camera_id`: optional integer camera ID.
  - `meeting_id`: optional integer meeting ID selected by the frontend.
  - `event_id`: optional integer event ID selected by the tablet frontend.
- `camera_id` rules:
  - If provided, it must be an integer.
  - Camera management is not required for tablet recognition. The backend does not check whether the camera exists or is active before processing recognition.
  - If omitted, recognition still runs normally.
- `meeting_id` rules:
  - If provided, it must be an integer and the meeting must exist.
  - If the selected meeting has a `camera_id` and the request also sends `camera_id`, both IDs must match.
  - If omitted, meeting check-in is skipped. The recognition API does not scan all meetings by camera.
- `event_id` rules:
  - If provided, it must be an integer and the event must exist.
  - If the event is active and the current time is inside its `[starts_at, ends_at]` window, new recognition and unknown-queue records are saved with `event_id`.
  - If the event has ended, is inactive, or has not started, the recognition request falls back to default mode and saves `event_id = null`.
  - In event mode, the same recognized employee is logged only once for the same event. Later matches for that employee/event return recognition data but do not create another `recognition_logs` row.

Recognition labels:

- `sure`: high-confidence match.
- `review`: lower-confidence match that needs review.
- `unknown`: unmatched face.
- `no_face`: no face detected.

For `sure` labels, the backend automatically confirms the recognition log by saving `final_label = "confirmed"` and runs these auto-actions:

- `auto_attendance`: returns `true` when daily attendance is created or updated. The first check-in of the day is recorded.
- `auto_meeting_checkin`: returns the selected meeting ID when the employee was checked in to that meeting. It is `null` when `meeting_id` is omitted, the employee is not a participant, the participant is already checked in, or no meeting check-in is applied.

Response example for `sure`:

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
  "auto_meeting_checkin": 1,
  "event_id": 4,
  "event": {
    "id": 4,
    "title": "Morning lobby event"
  },
  "log_saved": true
}
```

Response fields:

- `label`: one of `sure`, `review`, `unknown`, `no_face`.
- `recognition_log_id`: created log ID, or `null` when no log is saved.
- `employee`: basic employee data when a matched employee is available.
- `score`: best match score when available.
- `candidates`: candidate list for review flows.
- `auto_attendance`: `true` when daily auto-attendance runs for a `sure` result; otherwise `null`.
- `auto_meeting_checkin`: selected meeting ID updated by recognition check-in; `null` when no selected meeting check-in is applied.
- `event_id`: active event ID used for this recognition, or `null` for normal recognition/default mode.
- `event`: active event metadata when the supplied `event_id` is currently active; otherwise `null`.
- `log_saved`: `true` when a new `recognition_logs` row is created, `false` when skipped by cooldown, `no_face`, or repeated unknown queue match.

Cooldown behavior:

- For `sure` and `review`, if the same employee already has a `final_label = "confirmed"` log from the same camera within `recognition_log_cooldown_minutes`, no new `recognition_logs` row is created.
- Pending `review` logs do not trigger cooldown because they may still be wrong until reviewer confirmation.
- The response still returns employee/score data, but `recognition_log_id = null` and `log_saved = false`.
- Event mode overrides cooldown for recognized employees: one employee can have only one confirmed log per active event, regardless of cooldown duration. Pending `review` logs do not block later logs for that event.

Cooldown response example:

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
  "auto_meeting_checkin": null,
  "event_id": null,
  "event": null,
  "log_saved": false
}
```

Unknown behavior:

- A recognition log is created only when a new `unknown_queue` item is created.
- Repeated unknown matches update the existing queue item (`attempt_count`, `last_seen_at`, and better image/vector when applicable) instead of creating more log rows.
- Unknown queue de-duplication is scoped by `event_id`, so an unknown face can have separate queue entries for default mode and for each event.

`no_face` response example:

```json
{
  "label": "no_face",
  "recognition_log_id": null,
  "employee": null,
  "score": null,
  "candidates": null,
  "auto_attendance": null,
  "auto_meeting_checkin": null,
  "event_id": null,
  "event": null,
  "log_saved": false
}
```

Common errors:

- `400`: invalid image file, invalid `camera_id` format, invalid selected meeting, selected meeting camera mismatch, or rejected AI-service request.
- `404`: supplied `event_id` was not found.
- `502`: AI service is unavailable or returned an error.

### `POST /api/recognition/confirm`

- Public.
- Body:

```json
{
  "recognition_log_id": 105,
  "action": "review_choose",
  "employee_id": 2,
  "meeting_id": 1
}
```

Valid actions by original recognition label:

- `sure`: `sure_ok`, `sure_wrong_choose`, `sure_wrong_no_match`.
- `review`: `review_correct`, `review_choose`, `review_no_match`.
- `unknown`: `review_no_match`.

Notes:

- `sure` results are auto-confirmed by `/api/recognition`, so confirming them usually returns `{"success": true, "message": "log da duoc xu ly"}`.
- `employee_id` is required for `sure_wrong_choose` and `review_choose`.
- `meeting_id` is optional. Send it when a review/confirm action should check the confirmed employee in to one selected meeting.
- When an action confirms an employee (`sure_ok`, `sure_wrong_choose`, `review_correct`, `review_choose`), the backend syncs daily attendance. Meeting check-in runs only for the supplied `meeting_id`; it does not scan all meetings by `camera_id`.
- `review_no_match` and `sure_wrong_no_match` reject the log and can create an unknown queue item when the temporary vector is still available.

Common errors:

- `400`: invalid action, action does not match the recognition label, or required `employee_id` is missing.
- `404`: `recognition_log_id` was not found.

## Me

All routes in this section require an authenticated active user.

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
- Description: returns attendance history for the signed-in employee.
- Query:
  - `date_from`: optional date, `YYYY-MM-DD`.
  - `date_to`: optional date, `YYYY-MM-DD`.
  - `status`: optional attendance status (`on_time`, `late`, `absent`, `half_day`, `early_leave`).
- The signed-in account must be linked to an employee.
- Before returning data, the backend syncs that employee's attendance records for the requested range.

Response example:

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

### `POST /api/me/meetings/{meeting_id}/checkin`

- Roles: `admin`, `reviewer`, `employee`.
- Description: self-service meeting check-in.
- Body is optional:

```json
{
  "note": "Arrived late due to traffic"
}
```

- The account must be linked to an employee.
- The employee must be a meeting participant.
- The participant must not already be checked in.
- The participant must not be excused.
- The meeting must be `scheduled` or `in_progress`.
- When the first participant checks in, a `scheduled` meeting changes to `in_progress` and `actual_start` is set.

### `POST /api/me/meetings/{meeting_id}/absence-request`

- Roles: `admin`, `reviewer`, `employee`.
- Description: self-service request to be absent from a meeting.
- Body is optional:

```json
{
  "note": "Cannot attend"
}
```

Rules:

- The account must be linked to an employee.
- The employee must be a meeting participant.
- The request must be submitted at least 30 minutes before `scheduled_start`.
- The employee must not have checked in before.
- The participant status becomes `excused`.

### `POST /api/me/meetings/{meeting_id}/checkout`

- Roles: `admin`, `reviewer`, `employee`.
- Description: self-service meeting check-out.
- Body is optional:

```json
{
  "note": "Leaving early"
}
```

Rules:

- The meeting must be `in_progress` or `completed`.
- The employee must be a meeting participant.
- The participant must have checked in.
- The participant must not already be checked out.

## Attendance

Daily attendance is check-in only. It is updated in real time for `sure` recognition results and is also re-synced from confirmed recognition logs whenever attendance query APIs run.

### Daily Attendance Rules

- The first `sure` recognition or first confirmed recognition log of the day is used as `check_in_time`.
- Daily attendance does not record check-out. `check_out_time` is always `null`.
- Later recognitions for the same employee on the same day do not update daily attendance.
- `work_hours` is calculated dynamically:
  - Today: from `check_in_time` to the current API call time.
  - Past dates: from `check_in_time` to 18:00.
  - Absent records: `work_hours = null`.
- Supported statuses:
  - `on_time`
  - `late`
  - `absent`
  - `half_day`
  - `early_leave`
- Automatic status derivation currently produces `on_time`, `late`, or `absent`.
- `half_day` and `early_leave` are supported values but are not generated automatically by the check-in-only model.

### `GET /api/attendance`

- Role: `admin`.
- Description: lists attendance records for employees using filters.
- Query:
  - `date_from`: optional date, `YYYY-MM-DD`.
  - `date_to`: optional date, `YYYY-MM-DD`.
  - `employee_id`: optional integer.
  - `status`: optional attendance status.
- The backend syncs attendance records before returning data.

### `GET /api/attendance/today`

- Role: `admin`.
- Description: returns today's attendance summary by status.

Response example:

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

- Role: `admin`.
- Description: returns a detailed attendance report and status counts for a date range.
- Query:
  - `date_from`: required date, `YYYY-MM-DD`.
  - `date_to`: required date, `YYYY-MM-DD`.
  - `employee_id`: optional integer.
  - `status`: optional attendance status.

Common errors:

- `400`: `date_from` is after `date_to`, or `status` is invalid.

### `POST /api/attendance/export`

- Role: `admin`.
- Description: exports attendance as CSV using filters.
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

- Only `csv` is supported.
- `POST /api/export/attendance` is an equivalent export route.

## Notifications

All routes in this section require an authenticated active user.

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
  - `target_date`: optional date. Defaults to the server's current date.

### `GET /api/dashboard/camera-status`

- Role: `admin`.

## Cameras

### `GET /api/cameras`

- Role: `admin`.
- Returns cameras with `last_seen_at`.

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

- `location` can be set to `null`.

### `PATCH /api/cameras/{camera_id}/status`

- Role: `admin`.
- Body:

```json
{
  "is_active": false
}
```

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

- Only `csv` is supported.

### `POST /api/export/recognition-logs`

- Role: `admin`.
- Body:

```json
{
  "date_from": "2026-05-01",
  "date_to": "2026-05-26",
  "employee_id": 1,
  "camera_id": 2,
  "event_id": 4,
  "result_label": "sure",
  "final_label": "confirmed",
  "format": "csv"
}
```

- Only `csv` is supported.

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
- Only `csv` is supported.

## Events

Events are named time windows without participant lists. They are used by tablet recognition to answer: "Which people appeared during Event X?"

### `GET /api/events/active-public`

- Public.
- Intended for tablet event selection.
- Returns only events where `is_active = true` and the current server time is inside `[starts_at, ends_at]`.

### `GET /api/events/upcoming-public`

- Public.
- Intended for tablet event selection.
- Query:
  - `limit`: default `20`, min `1`, max `100`.
- Returns active events that are currently running or will start within `event_tablet_lookahead_minutes`, ordered by `starts_at` ascending.
- Admin can change `event_tablet_lookahead_minutes` through `PATCH /api/settings`. Default comes from `.env`.

### `GET /api/events`

- Roles: `admin`, `reviewer`.
- Query:
  - `date_from`: optional date.
  - `date_to`: optional date.
  - `active_only`: optional boolean. Defaults to `false`.
  - `include_inactive`: optional boolean. Defaults to `false`.
- `is_active = false` events are hidden by default. Use `include_inactive=true` only when an admin/reviewer screen explicitly needs to inspect deactivated events.
- `active_only=true` returns only events currently inside their `[starts_at, ends_at]` window.

### `POST /api/events`

- Role: `admin`.
- Body:

```json
{
  "title": "Morning lobby event",
  "description": "Track people crossing the lobby camera",
  "starts_at": "2026-06-04T09:00:00Z",
  "ends_at": "2026-06-04T11:00:00Z"
}
```

- `ends_at` must be after `starts_at`.

### `GET /api/events/{event_id}`

- Roles: `admin`, `reviewer`.

### `PATCH /api/events/{event_id}`

- Role: `admin`.
- Body fields are optional:

```json
{
  "title": "Morning lobby event",
  "description": "Updated note",
  "starts_at": "2026-06-04T09:00:00Z",
  "ends_at": "2026-06-04T11:00:00Z",
  "is_active": true
}
```

### `DELETE /api/events/{event_id}`

- Role: `admin`.
- Deactivates the event by setting `is_active = false`; it does not physically delete the row.

## Meetings

Admin meeting APIs manage meeting metadata and participant lists. User self-service check-in, absence request, and check-out APIs are under `/api/me/meetings/{meeting_id}/...`.

Meeting behavior:

- `POST /api/meetings` can create a meeting and initial participants in one request through `employee_ids`.
- Meeting invitations create in-app notifications for linked employee users and send email when SMTP is enabled.
- Meeting attendance supports both check-in and check-out.
- Meeting check-in status is derived from check-in/capture time:
  - Before `scheduled_start`: `present`.
  - From `scheduled_start` through `scheduled_end`: `late`.
  - After `scheduled_end`: `absent`.
- Recognition meeting check-in is scoped to the selected `meeting_id`. It can still update unchecked participants after that meeting is `completed` within the supported matching window.
- Recognition meeting check-in does not perform auto checkout. Checkout is manual.

### `POST /api/meetings`

- Role: `admin`.
- Description: creates a meeting.
- Body:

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

- `camera_id` is optional. If provided, the camera must exist.
- Employees with `status = "deleted"` are rejected.

### `GET /api/meetings`

- Role: `admin`.
- Query:
  - `date_from`: optional date.
  - `date_to`: optional date.
  - `status`: optional meeting status.

### `GET /api/meetings/{meeting_id}`

- Role: `admin`.
- Returns meeting details and participants.

### `PATCH /api/meetings/{meeting_id}`

- Role: `admin`.
- Body fields are optional:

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
- Cancels the meeting by setting `status = "cancelled"`. It does not physically delete the row.

### `POST /api/meetings/{meeting_id}/complete`

- Role: `admin`.
- Completes the meeting after `scheduled_end`, sets `actual_end`, and marks unchecked `invited` participants as `absent`.

### `POST /api/meetings/{meeting_id}/participants`

- Role: `admin`.
- Body:

```json
{
  "employee_ids": [1, 2, 3]
}
```

- Deleted employees are rejected.
- Employees already in the participant list are skipped.

### `DELETE /api/meetings/{meeting_id}/participants/{emp_id}`

- Role: `admin`.
- Removes an employee from the participant list.

### `GET /api/meetings/{meeting_id}/attendance`

- Role: `admin`.
- Returns meeting attendance counts and participant check-in/check-out details.

Response example:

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
    }
  ]
}
```

## Unknown Queue

### `GET /api/unknown-queue`

- Roles: `admin`, `reviewer`.
- Query:
  - `event_id`: optional integer. Filters unresolved unknown faces for one event.
  - `event_scope`: optional. Supported values:
    - `default`: unresolved unknown faces from normal/default recognition where `event_id = null`.
    - `inactive`: unresolved unknown faces from all inactive events.
- If no filter is sent, the endpoint returns all unresolved unknown faces across default, active events, and inactive events.
- Do not send `event_id` and `event_scope` together.
- Response items include `camera_id`, `event_id`, and `event_title` when the unknown face is linked to an event.

### `POST /api/unknown-queue/{queue_id}/assign`

- Roles: `admin`, `reviewer`.
- Body:

```json
{
  "employee_id": 1
}
```

- Deleted employees are rejected.
- After assignment, the unknown queue item is resolved and a face vector is added to the selected employee. Event grouping remains available through the queue item's `event_id`.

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

- Roles: `admin`, `reviewer`.
- Query:
  - `status`: optional. Supported visible values are `active` and `inactive`.
- Deleted employees are always excluded.
- On the Recognition Logs screen, use this employee list as the selector/search source when filtering logs by employee name. The selected employee's `id` is then sent as `employee_id` to `GET /api/recognition-logs`.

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
- Deactivates the employee by setting `status = "inactive"`, disabling the linked user, and disabling vectors in DB/Qdrant.
- Can be restored with reactivation.

### `POST /api/employees/{emp_id}/reactivate`

- Role: `admin`.
- Restores an inactive employee, linked user, and vectors.
- Deleted employees return `404`.

### `POST /api/employees/{emp_id}/anonymize`

- Role: `admin`.
- Keeps employee/user IDs for FK/history.
- Overwrites PII.
- Disables the linked account.
- Deletes avatar and employee recognition-log images.
- Hard-deletes face vector DB rows, source images, and Qdrant points.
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
- Hard-deletes the vector DB row, source image, and Qdrant point.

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
- `role`: `admin`, `reviewer`, or `employee`.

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
  - `date_from`: optional date.
  - `date_to`: optional date.
  - `camera_id`: optional integer.
  - `event_id`: optional integer.
  - `employee_id`: optional integer.
  - `result_label`: optional (`sure`, `review`, `unknown`).
  - `final_label`: optional (`confirmed`, `rejected`).
  - `limit`: default `100`, min `1`, max `500`.
- Employee-name filtering is a frontend lookup flow: admin/reviewer first searches/selects the employee by name from the employee list API, then calls this endpoint with that employee's `employee_id`.
- Event filtering is backend-side: call this endpoint with `event_id` to list people recognized during one event.
- Deleted employees are excluded.

### `GET /api/recognition-logs/recent-public`

- Public.
- Intended for tablet recent-log display.
- Query:
  - `camera_id`: optional integer.
  - `event_id`: optional integer. Filters recent logs for one event.
  - `default_event_only`: optional boolean. When `true`, returns only normal/default recognition logs where `event_id = null`.
  - `limit`: default `20`, min `1`, max `100`.
- If no filter is sent, the endpoint returns recent logs across normal and event recognition.
- Response items include `event_id`, which is `null` for normal/default recognition.
- Unknown rows are included when `result_label = "unknown"`. Their `employee_id` and `employee_name` are `null`.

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
  "recognition_log_cooldown_minutes": 15,
  "event_tablet_lookahead_minutes": 60
}
```

- `event_tablet_lookahead_minutes` controls how many minutes before `starts_at` an active event appears in `GET /api/events/upcoming-public`.

### `POST /api/settings/reset`

- Role: `admin`.
- Resets runtime settings to defaults from `.env`.

## Cleanup

### `POST /api/cleanup/run`

- Role: `admin`.
- Deletes old recognition-log image files and sets `recognition_logs.face_image_path = null`.
- Deletes resolved unknown queue rows older than `image_retention_days` and their image files.
- Deletes Qdrant points that no longer match a `face_vectors.qdrant_point_id`.
- Deletes old unreferenced image files.
- Does not delete employees, users, recognition log rows, attendance rows, meetings, or FK history.

## Roles Summary

- `admin`: all authenticated APIs.
- `reviewer`: events, unknown queue, recognition logs, employee recognition history, and self-service APIs.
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
GET    /api/events/active-public
GET    /api/events/upcoming-public
GET    /api/events
POST   /api/events
GET    /api/events/{event_id}
PATCH  /api/events/{event_id}
DELETE /api/events/{event_id}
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
