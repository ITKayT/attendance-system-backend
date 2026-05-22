# Skill: Tạo API Mới

## Mục đích
Quy trình chuẩn để tạo bất kỳ API nào, không phụ thuộc vào việc đã có model hay chưa.
Giúp agent tự rà soát lỗi trước khi bàn giao cho người dùng test.

## Khi nào dùng
- Thêm API mới (có hoặc chưa có model dữ liệu)
- Thêm endpoint vào module đã tồn tại

---

## Quy trình

### 1. Đọc quy tắc code
Đọc `.agent/rules/code_rule.md` trước khi code để nắm quy tắc chung: cách viết code, cách comment, không hardcode.

### 2. Đọc cấu trúc dự án
Đọc file cấu trúc (thường là `docs/STRUCTURE.md`) để biết:
- Code đặt ở đâu, module mới tạo ở đâu
- File nào đăng ký route trung tâm
- Nơi đặt model dữ liệu, nơi đặt xử lý nghiệp vụ

### 3. Đọc code hiện có
Đọc ít nhất một module đã hoàn chỉnh để nắm pattern: cách chia file, cách import, cách gọi giữa các tầng.

Nếu chưa có model → tạo model trước. Nếu đã có model → dùng lại.

### 4. Lên plan và code
Trình bày plan (làm gì, file nào). Sau khi user duyệt thì code theo thứ tự **từ trong ra ngoài**:
- Tầng truy cập dữ liệu → Tầng nghiệp vụ → Tầng API → Đăng ký route

### 5. Làm tài liệu và bàn giao
Tạo hoặc cập nhật tài liệu 'docs/api_doc.md' chứa tất cả api của server và chỉ cần ghi các thông tin cần thiết. Đảm bảo đúng để frontend có thể làm tính năng.
Thực hiện lần lượt các mục dưới đây. Không bỏ qua bước nào.

---

## Checklist trước bàn giao

Khi code xong, phải tự kiểm các mục sau trước khi báo user test:

- [ ] **Import không lỗi** — chạy thử lệnh import app, đảm bảo không có lỗi thiếu module, thiếu model, thiếu quan hệ.
- [ ] **Route xuất hiện đầy đủ** — liệt kê tất cả route đã đăng ký, xác nhận route mới có mặt, đúng method, đúng path.
- [ ] **Quan hệ dữ liệu hoạt động** — nếu model có khóa ngoại, đã import đầy đủ model liên quan; nếu cần truy xuất ngược, đã thêm quan hệ.
- [ ] **Khóa ngoại nullable đúng chỗ** — trường nào có thể để trống lúc tạo ban đầu thì phải cho nullable, tránh lỗi ràng buộc.
- [ ] **Payload hướng dẫn là dữ liệu thật** — không đưa placeholder từ doc tự sinh cho user test.
- [ ] **Có hướng dẫn thứ tự test** — ghi rõ API nào gọi trước, API nào gọi sau, phụ thuộc dữ liệu ra sao.
- [ ] **Có danh sách endpoint kèm mô tả ngắn** — để user biết API làm gì mà không cần đọc code.
- [ ] **Không hardcode** — không có giá trị tĩnh đáng lẽ phải lấy từ cấu hình.

---

## Quy tắc

- Route mỏng, logic nằm trong service, truy vấn nằm trong repository.
- Plan với user cho tới khi người dùng xác nhận triển khai thì mới code.
