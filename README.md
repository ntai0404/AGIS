# AGIS

AGIS là workspace tổng, vận hành theo vai trò Chief of Staff. Các thành phần nằm trực tiếp ở gốc AGIS, không có thư mục bao ngoài `chief-of-staff`.

Workspace độc lập với runtime, dựng theo blueprint cộng đồng gồm `prompt.md`, `skills/`, `rules/`, `bots/`. Người dùng đã chấp nhận blueprint này dựa trên hệ thống Lauren Tan giới thiệu. Đây không phải repository hay prompt chính thức của Lauren.

Tầng tổng tiếp nhận yêu cầu, lập brief, theo dõi việc mở và đánh giá bằng chứng. Danh mục bot hiện rỗng. Chưa có dịch vụ nền, lịch chạy, connector hoặc bot chuyên trách được tích hợp.

## Bắt đầu

Mở chính thư mục `AGIS` bằng agent được người dùng chọn và cấp quyền đọc workspace. Yêu cầu agent đọc [AGENTS.md](AGENTS.md), rồi thực hiện bootstrap trong đó. Nếu runtime đã tự nạp file này thì không cần nạp lại. Đây là đường vào dùng chung, không giả định mọi runtime có cùng cơ chế auto-discovery.

Ví dụ yêu cầu đầu tiên:

```text
Đọc AGENTS.md và làm theo bootstrap của AGIS. Kiểm tra trạng thái workspace,
cho biết việc tầng tổng làm được ngay và có bot nào sẵn sàng nhận việc chưa.
Không gọi AI agent khác hoặc tạo bot.
```

Core không phụ thuộc lệnh slash, model, connector hoặc skill cài toàn cục. Điểm vào native hiện có chỉ là một file dẫn về core. Hướng dẫn riêng và lịch sử kiểm thử Codex nằm tại [ghi chú runtime](docs/runtimes/codex.md). Claude Code, Antigravity và agent khác là hướng mở rộng, chưa được tuyên bố tương thích bằng kiểm thử hành vi. Không gọi chúng trong đợt refactor này.

## Tài liệu

- [Kiến trúc và trách nhiệm](docs/architecture.md).
- [Khảo sát năm bot chức năng](docs/bot-survey/report.md).
- [Nguồn đã đối chiếu và phần chuyển thể](docs/sources.md).
- [Cách vận hành và tiếp tục qua phiên](docs/operations.md).
- [Kịch bản kiểm chứng](docs/verification.md).
- [Audit và kiểm chứng refactor hiện tại](docs/agent-agnostic-audit.md).
- [Bằng chứng hành vi trước refactor](docs/verification-results.md).

## Kiểm tra cấu trúc

Cần Python 3.9 trở lên, không có thư viện bên ngoài:

```powershell
python scripts/check_workspace.py --empty-roster
```

Lệnh kiểm tra core, liên kết nội bộ, metadata skill và việc chưa tích hợp bot; không yêu cầu cài AI runtime. Thêm `--adapter native-skill` để kiểm tra điểm vào native tùy chọn. Kiểm tra cấu trúc không chứng minh runtime thực thi đúng hoặc kết nối với bot tương lai đã hoạt động.
