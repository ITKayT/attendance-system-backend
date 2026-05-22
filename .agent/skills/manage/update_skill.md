# Skill: Cập Nhật Skill Cũ

## Mục đích
Dùng sau khi hoàn thành task để nâng cấp một skill đã có, không viết lại từ đầu.

## Khi nào dùng
User nói: "update skill X", "cập nhật skill vừa dùng", "skill này cần thêm phần..."

---

## Các bước

### Bước 1 — Đọc skill hiện tại
Đọc file skill cũ trong `.agent/skills/`. Hiểu rõ nó đang làm gì trước khi chỉnh bất cứ thứ gì.

### Bước 2 — Phân tích lịch sử chat
So sánh những gì skill mô tả với những gì thực sự xảy ra trong task vừa rồi:
- Skill đã xử lý đúng những gì?
- Skill thiếu hoặc sai ở đâu?
- Skill có gây ra hành động sai không?

### Bước 3 — Tóm tắt thay đổi để user duyệt
Trình bày rõ:
1. **Giữ nguyên** — những phần nền tảng không thay đổi
2. **Thêm hoặc chỉnh** — nội dung mới và lý do cụ thể
3. **Khác biệt** — skill mới so với skill cũ có gì khác

Chờ user xác nhận trước khi viết.

### Bước 4 — Cập nhật file skill
Viết lại file, giữ nguyên những gì đã hoạt động tốt, chỉ thêm hoặc chỉnh những gì thực sự cần thiết.

---

## Quy tắc

- Skill mới phải xây trên nền skill cũ, không thay thế hoàn toàn
- Không xóa bước nào trừ khi nó rõ ràng là sai
- Nếu thay đổi quá lớn đến mức như một skill hoàn toàn khác → đề xuất tạo skill mới thay vì update
- **Không phụ thuộc dự án** — không hardcode đường dẫn, ngôn ngữ, framework cụ thể
- **Dùng tiếng Việt** — toàn bộ nội dung skill viết bằng tiếng Việt
- **Tự rà soát skill** — kiểm tra lại toàn bộ skill update trước khi lưu
