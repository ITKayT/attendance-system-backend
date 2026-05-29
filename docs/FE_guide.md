# FE Guide

Contract chi tiết nằm ở [API_DOC.md](./API_DOC.md). File này chỉ ghi hướng dẫn build, UX, và các quy ước FE nên áp dụng.

## Thứ Tự Build

1. Login, auth context, token storage, route guard theo role.
2. Recognition Mode cho tablet/camera.
3. Unknown Queue.
4. Recognition Logs.
5. Employee List.
6. Employee Detail với các tab `Info`, `Vectors`, `History`, `Account`.
7. Settings và Cleanup.
8. Dashboard, Attendance, Export.
9. Self-service.

## Recognition Mode

- Nên là trang riêng, ít thao tác, phù hợp tablet đặt ở cổng.
- Hiển thị camera preview lớn, trạng thái loading rõ, và popup kết quả dễ đọc.
- Nên có cooldown sau mỗi lần nhận diện để tránh gửi request liên tục.
- Nên hỗ trợ full-screen mode.
- Nếu API trả lỗi AI service `502`, hiển thị là lỗi hệ thống/tạm thời, không hiển thị như `no_face`.

## Unknown Queue

- Dùng card list có ảnh lớn, `attempt_count`, thời gian thấy lần đầu/lần cuối.
- Action nhanh: gán vào employee cũ, tạo employee mới, từ chối.
- Nên dùng modal chọn employee và chỉ hiển thị employee chưa bị xóa.
- Nên có sort theo `last_seen_at` hoặc `attempt_count`.

## Employee UX

- Employee deleted không xuất hiện trong danh sách thường. FE không cần filter `deleted` như một trạng thái quản trị thường ngày.
- Badge nên dùng: `active`, `inactive`.
- `anonymize` là thao tác phá hủy dữ liệu cá nhân/sinh trắc, cần confirm dialog rõ ràng.
- `deactivate` có thể phục hồi; `anonymize` không phục hồi.
- Vector delete là xóa thật, nên có confirm dialog riêng.
- Employee detail nên cảnh báo khi nhân viên active nhưng chưa có vector.

## Recognition Logs

- Nên có filter preset: hôm nay, 7 ngày, chưa confirm.
- Bảng nên có preview ảnh nếu `face_image_url` tồn tại.
- Một số log có thể không còn ảnh hoặc employee name do cleanup/anonymize; UI cần hiển thị fallback thay vì crash.

## Settings

- Các threshold là số nhạy cảm; nên validate range ở FE trước khi gửi.
- Nên cảnh báo nếu threshold nhập quá thấp/quá cao so với default.
- `Reset default` và `Cleanup now` nên có confirm dialog.

## Self-Service

- Có thể crop avatar trước upload để tăng chất lượng vector.
- Đổi mật khẩu nên validate độ dài và confirm password ở FE.
- Nếu account bị khóa hoặc employee bị anonymize, backend sẽ chặn login; FE chỉ cần xử lý lỗi auth bình thường.

## Role-Based UI

- `admin`: hiển thị toàn bộ màn hình quản trị.
- `reviewer`: hiển thị Unknown Queue, Recognition Logs, Employee History nếu cần, và self-service.
- `employee`: chỉ self-service.

## Image Rendering

- Ưu tiên dùng các field `*_url` từ API.
- Nếu URL null, hiển thị placeholder.
- Không tự ghép URL từ path trừ khi API chưa cung cấp URL.
