# Skill: Tạo / Cập Nhật STRUCTURE.md

## Mục đích
Tạo hoặc sửa file `docs/STRUCTURE.md` ngắn gọn để Agent và developer hiểu nhanh cấu trúc dự án mà không tốn nhiều token.

## Khi nào dùng
- Dự án mới chưa có `docs/STRUCTURE.md`
- Cấu trúc dự án thay đổi cần cập nhật lại

---

## Quy tắc nội dung

**Chỉ ghi nếu ít nhất một trong các điều sau là đúng:**
- Tên file hoặc folder không tự nói lên được nhiệm vụ
- File có trách nhiệm không rõ ràng, ảnh hưởng đến file khác
- Đây là nơi đúng để thêm một loại tính năng hoặc logic cụ thể
- Có dependency quan trọng không hiển nhiên từ code

**Không ghi:**
- File hiển nhiên: `README.md`, `package.json`, `.gitignore`, `__init__.py`
- Config chuẩn của mọi dự án: `.env.example`, `tsconfig.json`
- Folder theo convention phổ biến: `node_modules/`, `dist/`

**Ngôn ngữ:** Comment và mô tả viết bằng tiếng Việt. Tên file, folder, key kỹ thuật giữ nguyên tiếng Anh.

---

## Format output

Giữ dưới 50 dòng. Dùng cấu trúc sau:

```markdown
# Cấu trúc dự án

## Tổng quan
Một hoặc hai câu mô tả dự án làm gì.

## Sơ đồ thư mục
\`\`\`
src/
├── module_a/       # Nhiệm vụ của module này
│   └── file_1.py  # Chỉ ghi nếu không hiển nhiên
└── main.py        # Entry point
\`\`\`

## Quan hệ giữa các file
- file_a.py → dùng file_b.py để làm X
- Chỉ liệt kê dependency không hiển nhiên từ import

## Thêm tính năng mới vào đâu
- Endpoint mới → src/routes/
- Model mới → src/models/
```

---

## Các bước

### Bước 1 — Đọc dự án
Scan toàn bộ file và folder. Hiểu nhiệm vụ từ code thực tế, không chỉ từ tên.

### Bước 2 — Viết bản nháp
Áp dụng quy tắc trên. Khi không chắc có nên ghi không → bỏ qua.

### Bước 3 — Hỏi user
Trình bày bản nháp và hỏi: "Có phần nào muốn thêm hoặc bỏ không?"
Chờ xác nhận trước khi lưu.

### Bước 4 — Lưu file
Lưu vào `docs/STRUCTURE.md`.
