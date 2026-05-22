# Skill: Test API Backend

## Mục đích
Hướng dẫn quy trình test API backend và tự kiểm tra các lỗi phổ biến trước khi hỏi thêm. Dùng khi cần test nhanh endpoint và phân biệt lỗi validate, lỗi DB, lỗi quan hệ ORM.

## Khi nào dùng
- Cần test API bằng Postman/Swagger UI và muốn tự check lỗi nhanh.
- Gặp lỗi 422/500 khi gọi API và cần phân loại nguyên nhân.

## Các bước

### Bước 1 — Chuẩn bị môi trường và kết nối DB
Xác nhận server chạy được, biến môi trường DB đủ, và kết nối DB thành công. Nếu endpoint cần DB, đảm bảo schema đã có và dữ liệu tối thiểu đã được seed.

### Bước 2 — Kiểm tra metadata và quan hệ ORM
Nếu gặp lỗi khóa ngoại hoặc bảng không tồn tại, kiểm tra xem lớp mô tả dữ liệu đã được load khi ứng dụng chạy chưa. Nếu code truy cập quan hệ (ví dụ đối tượng cha/con), đảm bảo quan hệ đã khai báo.

### Bước 3 — Dùng payload đúng kiểu và giá trị hợp lệ
Chuyển mẫu từ Swagger thành giá trị thật: định danh phải đúng định dạng, giá trị phải nằm trong tập cho phép, field tùy chọn có thể để null. Nếu có khóa ngoại, giá trị tham chiếu phải tồn tại.

### Bước 4 — Test theo thứ tự logic nghiệp vụ
Tạo dữ liệu gốc trước (ví dụ event và employee), sau đó mới gọi endpoint phụ thuộc (ví dụ check-in). Lưu ý các ràng buộc với dữ liệu đã tạo.

### Bước 5 — Phân loại lỗi qua response và log
- 422: lỗi validate/format sai.
- 500: lỗi DB, FK, hoặc logic bên trong; cần đọc log stack trace.
Ghi lại request/response để đối chiếu nhanh.

## Quy tắc
- Không tin 100% vào sample từ Swagger; luôn thay bằng giá trị hợp lệ.
- Nếu dùng FK, phải có bản ghi thật trong bảng tham chiếu.
- Nếu code dùng quan hệ dữ liệu, phải khai báo quan hệ tương ứng.

## Không bao gồm
- Các bước seed dữ liệu chi tiết theo từng dự án.
- Lệnh CLI cụ thể, đường dẫn, hoặc tên bảng cố định.
