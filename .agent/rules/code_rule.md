# Code Rule — Quy tắc viết code

## 1. Viết code đơn giản, dễ đọc, clean code

- Ưu tiên code ngắn gọn và rõ ràng hơn code dài
- Dùng thuật toán và cú pháp đơn giản mà người mới cũng hiểu được
- Không dùng trick phức tạp hoặc viết tắt khó đọc

## 2. Comment ngắn gọn các hàm bằng tiếng việt có dấu
- Không comment những đoạn code mà chỉ comment các hàm
- Mỗi hàm phải có comment giải thích ngắn gọn:
  - Hàm làm gì
  - Đầu vào là gì
  - Trả về gì

## 3. Không hardcode

Đọc `docs/STRUCTURE.md`trước khi code để hiểu cấu trúc dự án. Không hardcode các giá trị như đường dẫn, URL, thông tin đăng nhập, hoặc ID.
Những giá trị này phải lấy từ biến môi trường hoặc file cấu hình.

Nếu code có thay đổi api, phải cập nhật 'docs/api_doc.md' để đảm bảo tài liệu luôn chính xác và đồng bộ với code.

