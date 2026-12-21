---
name: codex-worker
description: Giao việc cho GPT qua Codex CLI cục bộ khi người dùng yêu cầu rõ. Chạy trực tiếp `codex exec` ở chế độ `workspace-write` trong thư mục làm việc đích với đầy đủ cấu hình, công cụ và MCP của Codex trên máy.
---

# Codex Worker

Chỉ dùng khi người dùng yêu cầu rõ giao việc cho Codex/GPT hoặc gọi `$codex-worker`.

## Cách gọi

Chạy [run_worker.py](scripts/run_worker.py) bằng Python 3.11+ với Codex CLI đã đăng nhập trên máy.

- Trên Windows, helper tự tìm `codex.exe` theo thứ tự: `CODEX_CLI_PATH` (nếu đặt), `PATH`, ứng dụng Codex Desktop (`OpenAI.Codex` đúng publisher và kiến trúc CPU), extension ChatGPT/Codex trong VS Code, rồi mới tới bản npm.
- Mặc định chạy `codex --ask-for-approval never exec --sandbox workspace-write --skip-git-repo-check --json -` tại thư mục hiện tại (hoặc `--cwd <đường-dẫn>`), không giới hạn timeout, giữ nguyên cấu hình, công cụ, web search và MCP đã cài cho Codex.
- Nhận đầu vào UTF-8 qua stdin: có thể là văn bản prompt thuần hoặc JSON `{"task": "...", "input": ...}`.
- Thêm `--run` để thực thi; bỏ `--run` để kiểm tra cấu hình/model tại máy (`status: "ready"`).
- Dùng `--model <tên-model>` nếu muốn chỉ định model cụ thể; nếu không, dùng model mặc định trong `~/.codex/config.toml`.
- Dùng `--effort <mức>` (ví dụ `low`, `medium`, `high`, `xhigh`) để kiểm soát mức thinking cho từng lượt (truyền `-c model_reasoning_effort="..."`); nếu bỏ trống, dùng mức mặc định trong `~/.codex/config.toml`.
- Dùng `--sandbox read-only|workspace-write|danger-full-access` nếu cần đổi mức sandbox.

Ví dụ PowerShell từ gốc AGIS (hoặc truyền `--cwd` tới thư mục project):

```powershell
$worker = (Resolve-Path -LiteralPath 'engineering/custom/codex-worker/scripts/run_worker.py').Path
$prompt = 'Kiểm tra và xử lý yêu cầu trong workspace này.'
$priorIn = $OutputEncoding
$priorOut = [Console]::OutputEncoding
try {
  $OutputEncoding = [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
  $reply = $prompt | python -B $worker --cwd 'projects/<project>' --run
  if ($LASTEXITCODE -ne 0) { throw 'Worker failed' }
  $result = $reply | ConvertFrom-Json -ErrorAction Stop
  $result.result
} finally {
  $OutputEncoding = $priorIn
  [Console]::OutputEncoding = $priorOut
}
```

## Kiểm tra kết quả

Agent chính kiểm tra lại kết quả trả về (`result`), diff hoặc test trong repo đích trước khi báo hoàn tất cho người dùng.

Khi sửa helper, chạy kiểm thử ngoại tuyến từ gốc AGIS bằng `python -B engineering/custom/codex-worker/scripts/test_worker.py`.
