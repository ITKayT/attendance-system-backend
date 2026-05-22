# Skill: Tích Hợp API Client An Toàn

## Mục đích
Đảm bảo khi implement một tính năng hứng dữ liệu từ API, code phía client không bị lỗi runtime do parse sai kiểu dữ liệu, gửi sai giá trị, hoặc xử lý thiếu trường hợp null.
Dùng file `docs/api_doc.md` làm nguồn sự thật duy nhất cho mọi endpoint.

## Khi nào dùng
- Viết mới hoặc sửa một `Model.fromJson()` để parse response từ API
- Viết Repository gọi API và map kết quả sang Model
- Thêm tính năng gửi dữ liệu lên server (POST/PUT/DELETE)
- Sau khi gặp lỗi runtime liên quan đến kiểu dữ liệu hoặc bad request 400

---

## Các bước

### Bước 1 — Đọc tài liệu API trước khi viết code
Mở `docs/api_doc.md` và xác định với endpoint cần làm:
- Kiểu dữ liệu **chính xác** của từng field trong response và request (nếu có)
- Field nào bắt buộc, field nào tùy chọn
- Cấu trúc `data`: là object hay array? Có nested key không?... (ví dụ: `data.posts` thay vì `data`)
- Với POST: `Content-Type` là `application/json` hay `multipart/form-data`?...

### Bước 2 — Viết `fromJson` an toàn

**Quy tắc parse từng kiểu:**

| Kiểu field | Cách parse an toàn |
|---|---|
| `int` (server có thể trả String) | `int.tryParse(json['field'].toString()) ?? 0` |
| `int?` nullable | `json['field'] != null ? int.tryParse(json['field'].toString()) : null` |
| `String` | `json['field'] ?? ''` |
| `String?` nullable | `json['field']` (giữ nguyên null) |
| `bool` | `json['field'] == true` hoặc `json['field'] == 1` |
| `DateTime` | `json['field'] != null ? DateTime.parse(json['field']) : DateTime.now()` |
| `List` nested | Kiểm tra `if (data is Map && data['key'] is List)` trước khi cast |
| URL multi-value (ngăn bởi `\|`) | `(json['field'] as String).split('\|').first` |

**Không dùng:**
- `json['field'] as int` — crash nếu server trả String
- `json['field']!` — crash nếu null
- Gán thẳng giá trị JSON vào `int` / `int?` mà không parse

### Bước 3 — Kiểm tra giá trị gửi lên server
Khi gửi dữ liệu lên server (POST/PUT), đảm bảo:
- Giá trị gửi lên khớp với kiểu dữ liệu và yêu cầu của API (xem `docs/api_doc.md`)


### Bước 4 — Checklist trước khi đánh dấu hoàn thành

- [ ] Không có `as int`, `as String` trực tiếp từ JSON mà không kiểm tra kiểu
- [ ] Mọi field nullable đều được xử lý `?? fallback` hoặc null-check
- [ ] Giá trị gửi lên server khớp với `docs/api_doc.md` (không phải label UI)
- [ ] Field tùy chọn (ảnh, file): không force-unwrap path

---

## Quy tắc

- Luôn đọc `docs/api_doc.md` **trước** khi viết code, không đoán kiểu dữ liệu
  - Khi server có thể trả cả `String` lẫn `int` cho cùng một field → parse qua `int.tryParse(...toString())`
- Field ảnh/URL có thể chứa nhiều giá trị ngăn bởi ký tự đặc biệt — kiểm tra và lấy giá trị đầu tiên
- Không dùng `!` (force-unwrap) với dữ liệu đến từ JSON hoặc user input

