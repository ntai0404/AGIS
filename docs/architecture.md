# Kiến trúc AGIS

AGIS là workspace độc lập theo blueprint cộng đồng được người dùng chấp nhận. Workspace lưu chỉ dẫn và trạng thái; runtime do người dùng chọn cung cấp phiên làm việc, công cụ và quyền. Không có engine điều phối riêng.

## Trách nhiệm và nguồn chuẩn

| Thành phần | Trách nhiệm | Cách nạp |
| --- | --- | --- |
| [AGENTS.md](../AGENTS.md) | Bootstrap dùng chung | Tự khám phá nếu runtime hỗ trợ, hoặc người dùng yêu cầu đọc trực tiếp |
| [prompt.md](../prompt.md) | Vai trò và phạm vi tầng tổng | Đọc khi bootstrap; không tự trở thành system prompt |
| [rules/](../rules/operating.md) | Quyền, bằng chứng và vòng đời công việc | Đọc mỗi phiên; không phải cấu hình sandbox |
| [skills/](../skills/README.md) | Quy trình intake, review, status | Đọc mục lục rồi nạp đúng SKILL.md; không giả định native discovery |
| [bots/](../bots/README.md) | Danh mục và tiêu chuẩn tiếp nhận bot chức năng | Đối chiếu trước khi giao việc; hiện rỗng |
| [state.md](../state.md) | Công việc và quyết định qua phiên | Đọc khi bootstrap; một phiên ghi tại một thời điểm |

Đó là single source of truth. Điểm vào tùy chọn `.agents/skills/chief-of-staff/SKILL.md` chỉ dẫn về bootstrap, không giữ bản sao quy trình. Core vẫn hợp lệ khi bỏ điểm vào này. Không suy ra khả năng tương thích từ tên thư mục.

Thông tin riêng runtime nằm trong `docs/runtimes/`, hiện chỉ có [ghi chú Codex](runtimes/codex.md). Đây là tài liệu, không phải adapter thực thi. Chưa có cấu hình model, connector hoặc MCP trong core. Khi có nhu cầu thực tế, cấu hình runtime đặt tại vị trí native đã xác minh và tham chiếu core; không thêm lớp orchestration.

## Cây thư mục

```text
AGIS/
  AGENTS.md
  prompt.md
  README.md
  rules/operating.md
  skills/
    README.md
    intake/SKILL.md
    review/SKILL.md
    status/SKILL.md
  bots/README.md
  state.md
  .agents/skills/chief-of-staff/SKILL.md  # điểm vào tùy chọn
  scripts/check_workspace.py
  tests/test_workspace.py
  docs/
    architecture.md
    operations.md
    sources.md
    verification.md
    verification-results.md            # kết quả lịch sử
    agent-agnostic-audit.md
    runtimes/codex.md
    evidence/                          # bằng chứng cũ giữ nguyên
```

## Luồng vận hành

```mermaid
flowchart TD
    U[Yêu cầu người dùng] --> A[Đọc bootstrap AGIS]
    A --> C[Đọc vai trò, rules, bots, state và mục lục skills]
    C --> S[Nạp quy trình phù hợp]
    S --> T{Việc tầng tổng?}
    T -->|Có| D[Thực hiện bằng công cụ được cấp]
    T -->|Không| B{Có bot, kết nối thật và quyền?}
    B -->|Chưa có| W[Lập brief, ghi phần thực thi BLOCKED]
    B -->|Có trong tương lai| H[Giao việc, lưu xác nhận]
    H --> R[Kiểm tra artifact và bằng chứng]
    D --> R
    R --> F[Cập nhật state và báo kết quả]
    W --> F
```

Webex, Zalo, MIS là ví dụ bot chức năng nhỏ, mỗi bot có nhiệm vụ và đầu ra cụ thể. Chúng không phải các workspace AI cấp tổng. Bot có thể dùng tool, connector, script hoặc API; nếu cần agent thì cơ chế đó phải được cho phép và kiểm chứng riêng. `bots/` không tự tạo tiến trình, subagent hoặc kết nối. Hiện chưa tích hợp bot nào.

## Context và mở rộng

Không có context store ẩn. Bootstrap đọc core và state; chỉ nạp skill, hồ sơ bot, artifact cần cho tác vụ hiện tại. Tài liệu nghiên cứu và log kiểm thử không được nạp mặc định. State lưu lịch sử, không chứng minh kết nối bên ngoài đang hoạt động.

Runtime khác có thể đọc cùng các file nếu có công cụ truy cập workspace. Auto-discovery, quyền, đăng nhập và invocation phải được kiểm chứng riêng khi được yêu cầu. Không gọi AI khác để tự kiểm tra tương thích. Đợt này không tạo adapter Claude Code hoặc Antigravity.

AGIS không cung cấp lịch chạy, queue, retry tự động, daemon hoặc đồng bộ nhiều writer. Khi chuyển phiên, đọc state trước để tránh giao việc trùng. Chính sách runtime và quyền người dùng vẫn có hiệu lực. [Nguồn thiết kế](sources.md) phân biệt blueprint được chấp nhận với hệ thống Lauren trình diễn; [audit](agent-agnostic-audit.md) ghi phạm vi kiểm chứng.