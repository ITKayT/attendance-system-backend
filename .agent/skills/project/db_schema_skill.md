# Skill: Tạo / Cập Nhật DB_SCHEMA.md

## Mục đích
Tạo hoặc sửa file `docs/DB_SCHEMA.md` chứa schema thuần của database: bảng, cột, kiểu dữ liệu, ràng buộc, quan hệ, enum.
Mục tiêu: ngắn gọn nhất có thể, chỉ ghi những gì Agent không thể tự suy luận từ tên bảng hoặc tên cột.

## Khi nào dùng
- Tạo DB_SCHEMA.md lần đầu cho dự án
- Thêm bảng mới hoặc sửa cột, enum, quan hệ của bảng cũ

---

## Các bước

### Bước 1 — Tìm folder chứa model
Đọc `STRUCTURE.md` để xác định folder chứa các file định nghĩa bảng.
Nếu không có STRUCTURE.md, dùng file search để tìm folder có file định nghĩa bảng (có primary key, foreign key).

### Bước 2 — Đọc file model và enum
Đọc toàn bộ file trong folder model. Với mỗi file trích xuất:
- Tên class và tên bảng
- Từng cột: tên, kiểu, ràng buộc (PK, FK, unique, nullable, default)
- Relationship nếu có

Đọc thêm file định nghĩa enum riêng nếu có.

### Bước 3 — Hỏi nếu cần
Nếu có điều gì không rõ hỏi tất cả trong một lần.

### Bước 4 — Hỏi user duyệt trước khi lưu
Trình bày bản nháp và hỏi: "Có bảng nào bị thiếu hoặc cần chú thích thêm không?"
Chờ xác nhận rồi mới lưu vào `docs/DB_SCHEMA.md`.

---

## Ngôn ngữ output
- Tiêu đề section, mô tả, ghi chú: tiếng Việt
- Tên bảng, tên cột, tên class, kiểu dữ liệu, giá trị enum: giữ nguyên tiếng Anh (đây là tên kỹ thuật trong code)

---

## Format output

```markdown
# Schema Database

> [Loại database] — vị trí folder chứa model.

## Enum

| Tên | Giá trị |
|---|---|
| `EnumName` | `val1`, `val2` |

## Bảng

### `tablename` — ClassName
| Cột | Kiểu | Ghi chú |
|---|---|---|
| `id` | UUID PK | |
| `name` | String(100) | unique |
| `parent_id` | UUID FK | → `other_table.id` |
| → `relation` | N-1 | `OtherClass.field` |

## Quan hệ

\`\`\`
table1 1──N table2
\`\`\`
```

---

## Quy tắc

- Mỗi cột một dòng — gộp kiểu và ràng buộc vào cột Kiểu (ví dụ: `UUID FK`, `String(50) unique`)
- FK ghi trong Ghi chú: `→ bảng.cột`
- Relationship là dòng cuối của bảng: `→ tên | số lượng | Class.field`
- **Không ghi** session pattern, hướng dẫn tạo model, code mẫu
- **Không lặp** bảng trùng tên nếu có nhiều file model cùng định nghĩa
