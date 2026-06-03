# PROGRESS

## Đang làm / vừa xong
- Hoàn thành module Attendance (models, migration, repository/service/routes, export CSV).
- Cập nhật API docs và DB schema cho Attendance.
- Thêm module Notifications, Dashboard và Export (routes/service/schemas/repository).
- Bổ sung migration và ORM cho bảng notifications.
- **Thêm API meeting check-in/check-out dạng self-service** (`POST /api/me/meetings/{id}/checkin`, `POST /api/me/meetings/{id}/checkout`).
  - Nhân viên tự điểm danh bằng Bearer token, không cần admin duyệt.
  - Thêm cột `check_out_time`, `check_out_log_id` vào `meeting_participants`.
  - Migration: `20260529_a1b2c3d4e5f6_add_checkout_to_meeting_participants.py`.
  - Endpoint nằm trong `modules/me/routes.py`, gọi business logic từ `modules/meetings/service.py`.
- **Tích hợp auto-attendance vào recognition flow** (hoàn thành):
  - `sure_handler.py`: kết quả "sure" tự động set `final_label="confirmed"` và `resolved_at`, không cần confirm manual.
  - `recognition/service.py`: sau khi "sure", tự động (1) upsert vector, (2) ghi nhận điểm danh hàng ngày, (3) auto check-in meeting nếu camera gắn với cuộc họp.
  - `attendance/service.py`: thêm `record_auto_attendance()` — tạo/cập nhật `attendance_records` ngay lập tức.
  - `meetings/service.py`: thêm `auto_checkin_by_camera()` — tự động check-in nhân viên vào cuộc họp đang hoạt động theo camera.
  - `meetings/repository.py`: thêm `list_active_meetings_by_camera()`.
  - `recognition/schemas.py`: thêm `auto_attendance` và `auto_meeting_checkins` vào `RecognizeResponse`.
  - API docs và PROGRESS đã cập nhật.
- **Cập nhật workflow meeting theo sơ đồ mới** (hoàn thành):
  - `POST /api/meetings` nhận thêm `employee_ids` để tạo meeting kèm participant list.
  - Tạo/thêm participant sinh in-app notification cho user có `employee_id` tương ứng.
  - Thêm `POST /api/me/meetings/{id}/absence-request`: chỉ cho xin vắng trước `scheduled_start` ít nhất 30 phút, status `excused`.
  - Meeting check-in/camera recognition tự suy luận status: trong 30 phút trước start là `present`, từ start đến end là `late`, sau end là `absent`.
  - Thêm `POST /api/meetings/{id}/complete`: chuyển meeting sang `completed`, ghi `actual_end`, mark participant còn `invited` thành `absent`.
  - Unknown queue lưu thêm `camera_id`; khi assign vào employee có sẵn sẽ dùng `first_seen_at` + `camera_id` để cập nhật meeting attendance nếu employee nằm trong meeting list.
  - Migration mới: `20260602_b7c8d9e0f1a2_add_camera_id_to_unknown_queue.py`.

## Quyết định quan trọng
- Trạng thái điểm danh suy luận từ `recognition_logs.final_label = confirmed`.
- Nếu không có lịch làm việc mặc định thì trạng thái mặc định là `on_time` khi có check-in.
- **Meeting check-in là self-service**: mọi user có tài khoản gắn employee đều tự check-in/check-out, không cần admin.
- **Meeting check-in tự chuyển trạng thái cuộc họp từ `scheduled` → `in_progress`** (kèm ghi `actual_start`) khi có check-in đầu tiên.
- **Check-out chỉ cho phép khi cuộc họp ở trạng thái `in_progress` hoặc `completed`**, và nhân viên đã check-in trước đó.
- Body request là optional (chỉ chứa `note`), employee_id lấy từ token của user đang đăng nhập.
- **Auto-attendance cho "sure" recognition**: khi AI nhận diện chắc chắn (label=sure), hệ thống tự động:
  - Confirm recognition log (final_label=confirmed, resolved_at=now)
  - Upsert vector để cải thiện nhận diện
  - Tạo/cập nhật attendance record (chỉ ghi nhận check-in lần đầu tiên trong ngày, bỏ qua các lần nhận diện sau do áp dụng mô hình check-in-only)
  - Check-in vào meeting nếu camera liên kết với cuộc họp đang diễn ra
  - Không cần manual confirm — confirm endpoint sẽ trả "log da duoc xu ly"
- **Auto-actions dùng try/except best-effort**: nếu auto-upsert/attendance/meeting check-in lỗi, recognition vẫn trả kết quả bình thường, chỉ log warning.
- **Viết lại tài liệu API điểm danh**: Cập nhật lại toàn bộ API liên quan đến điểm danh hàng ngày, điểm danh cuộc họp, tích hợp nhận diện tự động và bổ sung các lưu ý quan trọng về cách tính toán giờ làm việc động và cơ chế tự động đồng bộ hóa.
- **Meeting workflow hiện chỉ gửi in-app notification**: chưa implement email thật vì project chưa có SMTP/email service.

## Vấn đề tồn đọng
- Chưa có job nền tổng hợp điểm danh hằng ngày (cần scheduler riêng).
- Chưa có UI/seed dữ liệu cho `work_schedules` (cần tạo lịch mặc định để phân loại đi trễ/ra sớm chính xác).
- Auto meeting check-in chỉ xử lý check-in; check-out meeting qua camera chưa được tích hợp (hiện chỉ có manual check-out qua API).

## Bước tiếp theo
- Kết nối các sự kiện thực tế để tạo notifications (unknown face, đi trễ, meeting reminder).
- Hoàn thiện script test performance AI.
- Tích hợp auto meeting check-out qua camera (khi nhận diện lại sau khi đã check-in).
