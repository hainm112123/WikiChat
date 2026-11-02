# Second brain vault cho Claude Code

Một vault theo phương pháp LLM Wiki (Karpathy): Claude Code đọc tài liệu và tự duy trì wiki
Markdown có liên kết và trích dẫn. Mở được bằng Obsidian.

## Cấu trúc
```
second-brain-vault/
├── CLAUDE.md            quy tắc (schema): grounding, trích dẫn bắt buộc, định dạng trang
├── .claude/skills/      4 thao tác: capture, sync, lint, digest
├── sources/             tài liệu gốc, không bao giờ sửa
├── wiki/                các trang do Claude viết
├── index.md             mục lục các trang
└── log.md               nhật ký các phiên làm việc
```

## Cách dùng
1. Copy cả thư mục này về máy (giữ nguyên thư mục ẩn `.claude`).
2. Mở terminal trong thư mục và chạy `claude`.
3. Dùng các lệnh:

| Lệnh | Việc làm |
|---|---|
| `/capture <url hoặc đường dẫn file>` | Lưu 1 tài liệu vào `sources/`, viết và cập nhật các trang wiki, fact-check, ghi log |
| `/sync` | Xử lý các file bạn tự thả vào `sources/` |
| `/lint` | Kiểm tra sức khỏe wiki, ghi `wiki/lint-report.md` |
| `/digest` | Viết tổng kết tuần `wiki/YYYY-wWW-recap.md` |

Hỏi bình thường (không cần lệnh): Claude trả lời từ wiki và trích dẫn trang và nguồn.

## Mẹo
- Mở thư mục bằng Obsidian để xem wiki và đồ thị liên kết.
- Nên `git init` để mỗi phiên có thể quay lại nếu cần.
- Không tự sửa `wiki/`: nếu một trang sai, hãy capture một nguồn đúng hơn rồi chạy `/sync`.
- Chạy `/lint` sau mỗi đợt capture lớn.
