---
trigger: always_on
---

# Base Rule — Quy tắc làm việc chung

## 1. Lên kế hoạch trước khi làm
Trước khi viết bất kỳ dòng code nào, trình bày kế hoạch gồm:
- Các bước sẽ làm (đánh số)
- File và folder nào sẽ tạo hoặc chỉnh sửa
- Mỗi file đó có nhiệm vụ gì

Kế hoạch phải đủ đơn giản để Fresher hiểu được.
Chờ xác nhận trước khi bắt đầu.

## 2. Hỏi khi không chắc và góp ý nếu cần thiết
Nếu có điều gì chưa rõ, trao đổi với người dùng cho đến khi được người dùng xác nhận.
Nếu thấy kế hoạch có thể tối ưu hơn, hoặc có cách làm tốt hơn, hãy góp ý với người dùng

## 3. Nếu có bất kỳ sự thay đổi nào:
- về cấu trúc dữ liệu, cấu trúc dự án, hoặc các tài liệu liên quan trong docs/ bị thay đổi, thì phải cập nhật lại tài liệu trong tương ứng. Sao cho mã nguồn và tài liệu luôn đồng bộ với nhau.

## 4. Cập nhật tiến trình làm việc
Tạo/duy trì file `docs/PROGRESS.md` ghi lại những thông tin mà Agent mới vào sẽ không thể tự biết từ code hay tài liệu có sẵn, gồm:
- **Đang làm / vừa xong**: task nào, trạng thái cụ thể đến đâu
- **Quyết định quan trọng**: lý do chọn cách này thay vì cách khác (những gì không hiển nhiên)
- **Vấn đề tồn đọng**: bug chưa fix, edge case chưa xử lý, TODO dang dở
- **Bước tiếp theo**: task nào cần làm tiếp

Không ghi lại những gì đã có trong `STRUCTURE.md`, `DB_SCHEMA.md`.

Thời điểm cập nhật: tự động sau mỗi task lớn hoàn thành, hoặc ngay khi người dùng yêu cầu.

## 5. Các quy tắc khác
Ngôn ngữ sử dụng: tiếng Việt có dấu.
Không hardcode các giá trị như đường dẫn, URL, thông tin đăng nhập.
Sử dụng ID kiểu Integer (1, 2, 3...) tự động tăng thay vì UUID để dễ dàng thao tác và test.

