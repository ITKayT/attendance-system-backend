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

## Quyết định quan trọng
- Trạng thái điểm danh suy luận từ `recognition_logs.final_label = confirmed`.
- Nếu không có lịch làm việc mặc định thì trạng thái mặc định là `on_time` khi có check-in.
- **Meeting check-in là self-service**: mọi user có tài khoản gắn employee đều tự check-in/check-out, không cần admin.
- **Meeting check-in tự chuyển trạng thái cuộc họp từ `scheduled` → `in_progress`** (kèm ghi `actual_start`) khi có check-in đầu tiên.
- **Check-out chỉ cho phép khi cuộc họp ở trạng thái `in_progress` hoặc `completed`**, và nhân viên đã check-in trước đó.
- Body request là optional (chỉ chứa `note`), employee_id lấy từ token của user đang đăng nhập.

## Vấn đề tồn đọng
- Chưa có job nền tổng hợp điểm danh hằng ngày (cần scheduler riêng).
- Chưa có UI/seed dữ liệu cho `work_schedules` (cần tạo lịch mặc định để phân loại đi trễ/ra sớm chính xác).
- Chưa tích hợp face recognition vào luồng meeting check-in (hiện check-in manual qua API, có thể mở rộng gắn `check_in_log_id`/`check_out_log_id` từ recognition flow sau).

## Bước tiếp theo
- Kết nối các sự kiện thực tế để tạo notifications (unknown face, đi trễ, meeting reminder).
- Hoàn thiện script test performance AI.
- Tích hợp face recognition vào luồng meeting check-in/check-out (tự động điểm danh qua camera).
