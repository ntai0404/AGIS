# Audit agent-agnostic của AGIS

Ngày: 2026-11-29 (Asia/Saigon). Baseline: `da481f7d99e3ff34937a52eefe98943e2eb123f4`.

## Phạm vi và quyết định

Rà soát toàn bộ 29 file được Git theo dõi tại baseline: bootstrap, prompt, skills, rules, bot roster, state, script kiểm tra, tài liệu, evidence và thiết lập Git. Người dùng làm rõ mục tiêu là gỡ ràng buộc Codex và mở rộng cấu trúc; không gọi AI agent khác. Không tạo adapter Claude Code/Antigravity, framework điều phối hoặc bot mới. Không commit/push trong đợt này.

Blueprint `prompt.md`, `skills/`, `rules/`, `bots/` do cộng đồng tái dựng và được người dùng chấp nhận, không phải source chính thức của Lauren Tan. [Nguồn](sources.md) giữ phân biệt này.

## Phát hiện và thay đổi

| Phạm vi | Vấn đề ở baseline | Điều chỉnh |
| --- | --- | --- |
| AGENTS.md, prompt.md | Vai trò và bootstrap được mô tả như bản chuyển thể cho Codex | Bootstrap chung, đọc file trực tiếp khi không có native discovery; không giả định Markdown tự import |
| rules/operating.md | Diễn đạt quyền theo Codex | Quyền do runtime đang dùng cung cấp; mở workspace không cấp quyền gọi AI khác |
| skills/README.md, native entry | Mục lục gắn với Codex; điểm vào lặp cách chọn workflow | Mục lục core là nguồn chuẩn; native entry chỉ dẫn về AGENTS.md |
| Ba SKILL.md canonical | Quy trình đã độc lập runtime | Giữ nguyên byte, kiểm tra với hash lịch sử |
| bots/README.md | Chưa phân biệt đủ bot chức năng và native subagent | Hồ sơ chức năng độc lập provider, kết nối thật và quyền là điều kiện giao việc; Webex/Zalo/MIS không phải tổng AI riêng |
| state.md, context | Không có context store riêng; state cần phản ánh phạm vi mới | Thêm quyết định; bootstrap nạp tối thiểu, phân biệt state lưu với quan sát mới |
| scripts/check_workspace.py | Bắt buộc native entry dù chỉ kiểm tra core | Bỏ yêu cầu mặc định; kiểm tra thêm bằng `--adapter native-skill` |
| README, architecture, operations, verification | Khởi động, sơ đồ và lệnh chạy mặc định theo Codex | Luồng trung lập, hướng dẫn runtime chuyển sang docs/runtimes/codex.md |
| sources, verification-results, evidence | Có bằng chứng Codex trước refactor | Giữ nguồn và log; đánh dấu kết quả cũ không xác minh revision mới |
| .gitignore, .gitattributes | Không phụ thuộc runtime; giữ byte artifact | Giữ nguyên |

Không có source ứng dụng, daemon, model pin, cấu hình MCP, `.codex/config.toml` hoặc dispatcher cần di chuyển. Không có bot tích hợp. `.agents/skills/` không tự nó là độc quyền Codex: vấn đề là coi điểm vào đó bắt buộc và diễn đạt core theo một runtime. Giữ điểm vào đang có dưới dạng tùy chọn tránh phá đường sử dụng cũ.

## Kiểm chứng hiện tại

Chỉ chạy Python tiêu chuẩn và kiểm tra Git cục bộ. Không gửi tác vụ tới Codex CLI, Claude Code, Antigravity hoặc AI runtime khác trong lượt refactor này.

| Hạng mục | Trạng thái | Bằng chứng / giới hạn |
| --- | --- | --- |
| Core, local links, skill metadata, roster rỗng | VERIFIED | Hai lệnh check_workspace.py đều PASS, exit 0 |
| Điểm vào native tùy chọn | VERIFIED | Core vẫn PASS khi bỏ entry; yêu cầu native-skill khi thiếu entry phát hiện lỗi |
| Trường hợp thiếu core, hỏng link, thêm bot hoặc roster | VERIFIED | Các test âm phát hiện đúng lỗi trên bản sao tạm |
| Ba workflow và chín artifact lịch sử giữ nguyên | VERIFIED | Tất cả SHA-256 khớp run-record.json; Git không có diff ở workflow và docs/evidence |
| Hành vi sau refactor trên runtime | NOT_TESTED | Không mở phiên AI kiểm thử |
| Gọi AI runtime khác để xác minh | BLOCKED | Người dùng cấm; không thực hiện |
| Bot invocation, connector, concurrency | NOT_TESTED | Roster rỗng; chưa xây dựng |

VERIFIED chỉ áp dụng cho quan sát thực tế và phạm vi ghi trong bảng. BLOCKED là bước không thể thực hiện với ràng buộc hiện tại; NOT_TESTED là chưa chạy. Lỗi quan sát được phải ghi FAIL, không đổi thành BLOCKED.

Trước khi người dùng thu hẹp phạm vi, chỉ đọc version/help và trạng thái đăng nhập cục bộ của runtime khác, không gửi workload. Đó là inventory, không xác minh bootstrap, skill discovery, context loading hoặc invocation. Tài liệu nhà cung cấp được đối chiếu tại [sources](sources.md), không được coi là chứng minh runtime đã cài vận hành đúng.

[Kết quả cũ](verification-results.md) và `docs/evidence/run-record.json` gắn với baseline trước refactor. Các operational hash của file đã sửa sẽ khác; không sửa record để biến kết quả cũ thành kết quả mới.

## Điều kiện mở rộng sau này

Khi có yêu cầu tích hợp cụ thể: kiểm tra cơ chế native của đúng phiên bản, thêm cấu hình tối thiểu tham chiếu core, chạy tác vụ nhỏ được phép và ghi bằng chứng. Không sao chép prompt/skill/rule cho từng runtime. Bot mới tuân theo [tiêu chuẩn tiếp nhận](../bots/README.md). Không dùng một bot chức năng làm lý do tạo thêm hệ thống AI cấp tổng.
Lệnh đã chạy: hai biến thể `check_workspace.py` nêu trong [hướng dẫn kiểm chứng](verification.md); `python -B -m unittest discover -s tests -v` đạt 8/8 test; `git diff --check` không phát hiện lỗi whitespace. Đây là kết quả kiểm tra file, không phải kiểm thử hành vi AI.
