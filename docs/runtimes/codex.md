# Ghi chú runtime Codex

Đây là tài liệu tùy chọn cho người dùng Codex, không phải chỉ dẫn core và không được bootstrap nạp mặc định. AGIS vẫn giữ vai trò, quy trình, nguyên tắc và state độc lập với runtime này.

## Điểm vào hiện có

Codex có cơ chế nạp `AGENTS.md`. Skill native nằm tại `.agents/skills/chief-of-staff/SKILL.md`; file đó chỉ dẫn về bootstrap chung. Có thể dùng `$chief-of-staff` khi skill được khám phá. Các quy trình chính ở `skills/` được agent đọc qua mục lục, không giả định Codex tự quét thư mục đó.

`rules/operating.md` là hướng dẫn hành vi. Nó không phải `.rules` cấp quyền chạy lệnh, không thay system prompt và không nới sandbox. Không có `.codex/config.toml`, model pin, MCP server hoặc custom subagent nào do AGIS cài đặt.

Nguồn đối chiếu: [AGENTS.md](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [skills](https://learn.chatgpt.com/docs/build-skills), [command rules](https://learn.chatgpt.com/docs/agent-configuration/rules) và [subagents](https://learn.chatgpt.com/docs/agent-configuration/subagents). Native subagent không đồng nghĩa bot chức năng trong AGIS; chưa có bot invocation thật được cấu hình hoặc kiểm thử.

## Mở bằng CLI

Từ gốc AGIS, dùng `codex -C .` với phiên bản tương thích tài khoản. CLI toàn cục 0.134.0 tại máy kiểm thử từng bị model từ chối. Lần chạy hành vi cũ dùng 0.172.0 qua cache tạm:

```powershell
$cosNpmCache = Join-Path $env:TEMP 'chief-of-staff-npm-cache'
npx --yes --cache $cosNpmCache --package @openai/codex@0.172.0 codex -C .
```

Đây là phiên bản của bằng chứng lịch sử, không phải dependency của AGIS hoặc cam kết rằng bản đó luôn là phiên bản phù hợp. Không chạy lệnh để tải hoặc gọi agent khi công việc hiện tại chỉ yêu cầu sửa file workspace.

## Lặp lại kiểm thử khi được yêu cầu

Các input và artifact cũ nằm trong [kết quả lịch sử](../verification-results.md). Trên bản sao thử riêng, lượt ghi từng dùng `codex exec --skip-git-repo-check --ephemeral --sandbox workspace-write --ignore-user-config -c windows.sandbox=elevated`; lượt chỉ đọc dùng `--sandbox read-only`.

Lựa chọn `windows.sandbox=elevated` là cấu hình đã có trên máy lúc kiểm thử, không phải yêu cầu chung. `--ignore-user-config` không loại bỏ mọi chính sách quản trị hoặc chỉ dẫn toàn cục. Trong đợt refactor hiện tại không chạy lại các phiên CLI này.
