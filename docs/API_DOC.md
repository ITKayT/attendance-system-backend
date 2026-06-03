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
  - `image`: required file (Dữ liệu ảnh camera chụp được).
  - `camera_id`: optional integer (ID của camera ghi nhận).
- **Mô tả hành vi nhận diện (Response Labels & Auto-actions)**:
  - Nhãn trả về gồm: `sure` (nhận diện chắc chắn), `review` (cần xem xét lại), `unknown` (khuôn mặt lạ), `no_face` (không phát hiện khuôn mặt).
  - **Với nhãn `sure`**: Hệ thống sẽ tự động xác nhận log nhận diện (`final_label` lưu là `confirmed` ngay lập tức). Đi kèm các hành vi tự động (auto-actions):
    - `auto_attendance`: Trả về `true` nếu bản ghi điểm danh hàng ngày được tạo hoặc cập nhật (giờ check-in được ghi nhận nếu là lần đầu tiên trong ngày).
    - `auto_meeting_checkins`: Trả về mảng danh sách ID cuộc họp (`[meeting_id, ...]`) mà nhân viên được tự động check-in (nếu camera có liên kết với cuộc họp đang hoạt động).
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
    "auto_meeting_checkins": [1, 3]
  }
  ```
- Response includes `log_saved`; when the same employee has already been logged by the same camera within `recognition_log_cooldown_minutes`, no new log row is created and `recognition_log_id` is `null`.
- For `unknown`, a recognition log is created only when a new `unknown_queue` item is created; repeated matches update the queue item instead of creating more log rows.
- **Common errors**:
  - `400`: File ảnh không hợp lệ hoặc bị từ chối bởi AI service.
  - `502`: AI service không hoạt động hoặc phản hồi lỗi từ server AI.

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
- **Roles**: `admin`, `reviewer`, `employee`
- **Description**: Nhân viên tự xem lịch sử điểm danh của bản thân.
- **Query Parameters**:
  - `date_from` (optional date, YYYY-MM-DD): Lọc từ ngày.
  - `date_to` (optional date, YYYY-MM-DD): Lọc đến ngày.
  - `status` (optional string): Lọc theo trạng thái (`on_time`, `late`, `absent`, `half_day`, `early_leave`).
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
- **Lưu ý**:
  - API yêu cầu tài khoản người dùng đăng nhập phải được liên kết với một nhân viên trong hệ thống (trường `employee_id` của tài khoản không được rỗng).
  - Trước khi truy xuất dữ liệu, hệ thống tự động đồng bộ hóa các bản ghi điểm danh cá nhân của nhân viên đó trong khoảng thời gian yêu cầu.

### `POST /api/me/meetings/{meeting_id}/checkin`
- **Roles**: `admin`, `reviewer`, `employee`
- **Description**: Nhân viên thực hiện tự check-in (self-service) vào cuộc họp.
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
- **Lưu ý & Quy trình tự động**:
  - **Tự chuyển trạng thái cuộc họp**: Khi lượt check-in đầu tiên của cuộc họp được ghi nhận thành công, trạng thái cuộc họp sẽ tự động chuyển từ `scheduled` sang `in_progress` và cập nhật thời gian bắt đầu thực tế `actual_start` thành thời gian hiện tại.
  - **Điều kiện check-in**: Cuộc họp phải ở trạng thái cho phép check-in (`scheduled` hoặc `in_progress`). Nhân viên phải nằm trong danh sách người tham gia cuộc họp đó và chưa từng check-in trước đó.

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
- **Description**: Nhân viên thực hiện tự check-out (self-service) ra khỏi cuộc họp.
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
- **Lưu ý & Điều kiện check-out**:
  - Chỉ cho phép check-out khi cuộc họp đang ở trạng thái `in_progress` hoặc `completed`.
  - Nhân viên phải đã check-in thành công trước đó và chưa thực hiện check-out lần nào cho cuộc họp này.
  - **Khác biệt với điểm danh hàng ngày**: Điểm danh cuộc họp vẫn hỗ trợ đầy đủ cả check-in và check-out (lưu trữ trong `meeting_participants`), trong khi điểm danh hàng ngày là check-in-only.

## Attendance

Attendance records are created/updated in real-time when a `sure` recognition occurs (auto-attendance). They are also derived from confirmed recognition logs and re-synced when attendance query APIs are requested.

### Hướng dẫn & Lưu ý quan trọng về Điểm danh Hàng ngày (Daily Attendance Key Notes)

> [!IMPORTANT]
> **1. Cơ chế Chỉ Check-in (Check-in-only Model)**
> - Hệ thống hoạt động theo mô hình **chỉ ghi nhận giờ check-in**. Lần nhận diện chắc chắn (`sure`) hoặc lần xác nhận log đầu tiên trong ngày sẽ được dùng làm thời gian `check_in_time`.
> - Hệ thống **không ghi nhận check-out** cho điểm danh hàng ngày. Cột `check_out_time` của các bản ghi điểm danh hàng ngày luôn bằng `null`.
> - Các lần nhận diện tiếp theo của nhân viên đó trong ngày sẽ được hệ thống bỏ qua và không cập nhật vào bản ghi điểm danh hàng ngày.
>
> **2. Cơ chế Tính giờ làm việc Động (Dynamic Work Hours Calculation)**
> - Số giờ làm việc (`work_hours`) **không được lưu trữ tĩnh cố định** trong cơ sở dữ liệu khi điểm danh hàng ngày mà được tính toán động (dynamic) ngay tại thời điểm truy vấn API:
>   - **Đối với ngày hôm nay (Today)**: Tính từ thời gian check-in (`check_in_time`) cho đến **thời điểm hiện tại** (thời gian gọi API). Số giờ làm việc này sẽ tăng dần theo thời gian trong ngày.
>   - **Đối với các ngày trong quá khứ**: Tính từ thời gian check-in (`check_in_time`) cho đến **18:00** (giờ kết thúc ca làm việc mặc định).
>   - **Trường hợp vắng mặt (absent)**: Không có giờ check-in thì `work_hours` trả về `null`.
>   - Giá trị trả về là kiểu Float và được làm tròn đến 2 chữ số thập phân.
>
> **3. Tự động đồng bộ hóa dữ liệu (Auto-Sync / Ensure Records)**
> - Để đảm bảo tính chính xác và không bị thiếu sót dữ liệu, bất kỳ khi nào các API truy vấn điểm danh được gọi (bao gồm: lấy danh sách, lấy báo cáo, xem lịch sử cá nhân, hoặc xuất file CSV), hệ thống sẽ tự động thực hiện tiến trình đồng bộ (`_ensure_attendance_records`):
>   - Hệ thống tự động quét và tạo sẵn các bản ghi điểm danh (mặc định trạng thái là `absent`) cho tất cả nhân viên đang hoạt động (active) trong khoảng ngày được truy vấn nếu chưa tồn tại bản ghi.
>   - Nếu nhân viên có các log nhận diện đã được xác nhận (`confirmed`), hệ thống sẽ tự động cập nhật lại thời gian `check_in_time` và tự động cập nhật trạng thái điểm danh tương ứng.
>
> **4. Phân loại Trạng thái Điểm danh (Attendance Statuses)**
> - Hiện tại hệ thống hỗ trợ các trạng thái: `on_time` (đúng giờ), `late` (đi trễ), `absent` (vắng mặt), `half_day` (nửa ngày), `early_leave` (về sớm).
> - Trong logic tự động suy luận trạng thái hiện tại (`_derive_status`):
>   - Nếu không có check-in: Trạng thái là `absent`.
>   - Nếu có check-in và trễ hơn giờ quy định trong lịch làm việc (`WorkSchedule`) cộng với ngưỡng cho phép (`late_threshold_minutes`): Trạng thái là `late`.
>   - Nếu có check-in đúng giờ hoặc không có lịch làm việc mặc định được cấu hình trong hệ thống: Trạng thái mặc định là `on_time`.
>   - Các trạng thái `half_day` và `early_leave` hiện không được sinh tự động do hệ thống áp dụng mô hình check-in-only.

### `GET /api/attendance`
- **Role**: `admin`
- **Description**: Lấy danh sách chi tiết các bản ghi điểm danh của toàn bộ nhân viên theo bộ lọc. Hệ thống tự động chạy đồng bộ hóa trước khi trả dữ liệu.
- **Query Parameters**:
  - `date_from` (optional date, YYYY-MM-DD): Lọc từ ngày.
  - `date_to` (optional date, YYYY-MM-DD): Lọc đến ngày.
  - `employee_id` (optional integer): Lọc theo ID nhân viên.
  - `status` (optional string): Lọc theo trạng thái điểm danh (`on_time`, `late`, `absent`, `half_day`, `early_leave`).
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
- **Description**: Tổng hợp số lượng điểm danh trong ngày hôm nay theo từng trạng thái.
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
- **Description**: Lấy báo cáo điểm danh chi tiết kèm thống kê số lượng theo khoảng ngày.
- **Query Parameters**:
  - `date_from` (required date, YYYY-MM-DD): Ngày bắt đầu.
  - `date_to` (required date, YYYY-MM-DD): Ngày kết thúc.
  - `employee_id` (optional integer): Lọc theo ID nhân viên.
  - `status` (optional string): Lọc theo trạng thái.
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
  - `400`: `date_from` sau `date_to` hoặc trạng thái `status` lọc không hợp lệ.

### `POST /api/attendance/export`
- **Role**: `admin`
- **Description**: Xuất file báo cáo điểm danh dưới dạng CSV theo bộ lọc cấu hình. (Đồng thời có thể dùng route tương đương là `POST /api/export/attendance`).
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
- **Response**: Tải xuống tệp tin dạng file text/csv.
- **Lưu ý**: Chỉ hỗ trợ xuất định dạng `csv`.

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

### Hướng dẫn & Lưu ý quan trọng về Điểm danh Cuộc họp (Meeting Attendance Key Notes)

> [!IMPORTANT]
> **1. Hỗ trợ cả Check-in và Check-out**
> - Không giống như điểm danh hàng ngày chỉ ghi nhận check-in (check-in-only), điểm danh cuộc họp hỗ trợ đầy đủ cả check-in và check-out. Các mốc thời gian và log nhận diện liên quan được lưu trữ trực tiếp trong bảng `meeting_participants`.
>
> **2. Tự động chuyển đổi trạng thái Cuộc họp (Meeting State Transitions)**
> - Cuộc họp có các trạng thái: `scheduled` (được lên lịch), `in_progress` (đang diễn ra), `completed` (đã kết thúc), `cancelled` (đã hủy).
> - **Luồng tự động**: Khi có thành viên đầu tiên check-in thành công (thủ công qua API hoặc tự động qua camera), nếu cuộc họp đang ở trạng thái `scheduled`, hệ thống sẽ tự động chuyển trạng thái cuộc họp sang `in_progress` và gán thời gian bắt đầu thực tế `actual_start` bằng thời điểm check-in đó.
>
> **3. Tự động điểm danh qua Camera (Auto Meeting Check-in)**
> - Mỗi cuộc họp có thể được liên kết với một camera thông qua `camera_id`.
> - Khi hệ thống nhận diện thành công khuôn mặt của nhân viên với nhãn chắc chắn (`sure`), hệ thống sẽ tìm kiếm các cuộc họp đang hoạt động (trạng thái `scheduled` hoặc `in_progress`) được liên kết với camera tương ứng.
> - Nếu nhân viên đó nằm trong danh sách người tham gia cuộc họp và chưa thực hiện check-in, hệ thống sẽ **tự động check-in** cho nhân viên vào cuộc họp đó.
> - Các lượt nhận diện sau đó qua camera sẽ không tự động check-out (check-out cuộc họp hiện chỉ hỗ trợ thủ công qua API self-service `/checkout`).

### `POST /api/meetings`
- **Role**: `admin`
- **Description**: Tạo cuộc họp mới.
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
- **Description**: Lấy danh sách các cuộc họp theo bộ lọc.
- **Query Parameters**:
  - `date_from` (optional date): Lọc theo ngày bắt đầu.
  - `date_to` (optional date): Lọc theo ngày kết thúc.
  - `status` (optional string): Lọc theo trạng thái cuộc họp.
- **Response**: Array of `MeetingListItemResponse`

### `GET /api/meetings/{meeting_id}`
- **Role**: `admin`
- **Description**: Lấy thông tin chi tiết của cuộc họp kèm danh sách người tham gia.
- **Response**: `MeetingDetailResponse`

### `PATCH /api/meetings/{meeting_id}`
- **Role**: `admin`
- **Description**: Cập nhật thông tin cuộc họp.
- **Body**: `MeetingUpdateRequest` (các trường đều là optional)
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
- **Description**: Hủy cuộc họp. Hệ thống không xóa vật lý bản ghi mà chuyển trạng thái cuộc họp sang `cancelled`.
- **Response**: `MeetingActionResponse`

### `POST /api/meetings/{meeting_id}/complete`
- **Role**: `admin`
- **Description**: Kết thúc cuộc họp. Nếu đã qua `scheduled_end`, hệ thống chuyển meeting sang `completed`, gán `actual_end`, và đánh dấu các participant chưa check-in (`invited`) thành `absent`.
- **Response**: `MeetingActionResponse`

### `POST /api/meetings/{meeting_id}/participants`
- **Role**: `admin`
- **Description**: Thêm danh sách nhân viên tham gia cuộc họp.
- **Body**:
  ```json
  {
    "employee_ids": [1, 2, 3]
  }
  ```
- **Lưu ý**: Các nhân viên đã bị xóa (`deleted`) sẽ bị từ chối. Nhân viên đã có trong danh sách sẽ được bỏ qua (không tạo trùng lặp).
- **Response**: `MeetingActionResponse`

### `DELETE /api/meetings/{meeting_id}/participants/{emp_id}`
- **Role**: `admin`
- **Description**: Xóa nhân viên ra khỏi danh sách tham gia cuộc họp.
- **Response**: `MeetingActionResponse`

### `GET /api/meetings/{meeting_id}/attendance`
- **Role**: `admin`
- **Description**: Lấy thống kê số lượng và danh sách chi tiết điểm danh check-in/check-out của toàn bộ người tham gia cuộc họp.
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
