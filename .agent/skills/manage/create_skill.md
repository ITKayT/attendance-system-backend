# Skill: Tạo Skill Mới

## Mục đích
Dùng sau khi hoàn thành một task để lưu lại thành skill tái sử dụng được.

## Khi nào dùng
User nói: "tạo skill cho task vừa rồi", "lưu lại thành skill", "create skill"

---

## Các bước

### Bước 1 — Phân tích lịch sử chat
Đọc lại toàn bộ cuộc trò chuyện và xác định:
- Task này giải quyết vấn đề gì
- Cách tiếp cận và quyết định quan trọng nào đã được đưa ra
- Những gì đã làm đúng và những gì gặp khó khăn

### Bước 2 — Plan với người dùng trước khi viết
- Dựa trên phân tích ở bước 1, trình bày kế hoạch viết skill
- Nếu còn điều gì chưa rõ ảnh hưởng đến nội dung skill, hỏi tất cả trong một lần.
- Plan với người dùng đến khi nào người dùng xác nhận rằng đã hiểu và đồng ý với kế hoạch.

### Bước 3 — Viết skill
Lưu skill vào folder: `.agent/skills/new/`

Viết file theo format bên dưới.

---

## Format output

```markdown
# Skill: [Tên skill]

## Mục đích
2-3 câu mô tả skill giải quyết vấn đề gì và khi nào dùng.

## Khi nào dùng
- Tình huống 1
- Tình huống 2

## Các bước

### Bước 1 — [Tên bước]
Mô tả rõ ràng cần làm gì.

### Bước 2 — [Tên bước]
...

## Quy tắc
- Điều quan trọng cần tuân theo
- Điều không được làm

## Không bao gồm
- Những gì KHÔNG nên có trong output của skill
```

---

## Quy tắc viết skill

- **Ngắn gọn** — chỉ viết những gì Agent không thể tự suy luận
- **Không phụ thuộc dự án** — không hardcode đường dẫn, ngôn ngữ, framework cụ thể, có thể sử dụng ở các dự án tương tự
- **Dùng tiếng Việt** — toàn bộ nội dung skill viết bằng tiếng Việt
- **Dựa trên thực tế** — viết từ những gì thực sự xảy ra trong chat, không viết chung chung
- **Tự rà soát skill** — rà lại bản nháp để đảm bảo tuân thủ đầy đủ các quy tắc của create_skill.md
