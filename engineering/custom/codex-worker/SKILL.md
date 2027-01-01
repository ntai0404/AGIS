---
name: codex-worker
description: Giao việc cho GPT qua Codex CLI cục bộ khi người dùng yêu cầu rõ, hoặc dùng làm worker dự phòng khi công cụ của agent chính chạm giới hạn quota (ví dụ HTTP 429 `image-generator` → chuyển sang built-in `image_gen` + `view_image` của Codex). Hỗ trợ `--check`, `--prompt-file`, `--prompt` không treo stdin.
---

# Codex Worker

Dùng skill này trong 2 trường hợp:
1. Người dùng yêu cầu rõ giao một việc cho GPT qua Codex hoặc gọi `$codex-worker`.
2. **Phối hợp / Dự phòng quota đa phương tiện:** Khi công cụ của agent chính chạm trần quota dài hạn (ví dụ `image-generator` báo `HTTP 429 RESOURCE_EXHAUSTED`), được phép gọi `codex-worker` để tận dụng các công cụ built-in sẵn có của Codex trên máy (như `image_gen` + `view_image` trong `~/.codex/skills/.system/imagegen/SKILL.md`, không cần `OPENAI_API_KEY`). Không tự gọi worker cho các yêu cầu code thông thường mà agent chính đang xử lý bình thường.

## 1. Kiểm tra sẵn sàng (`--check`, 0 treo stdin)

Chạy [run_worker.py](scripts/run_worker.py) bằng Python 3.11+ với cờ `--check` (hoặc bỏ `--run`) để xác minh ngay binary `codex.exe`, `model`, `effort` và năng lực `builtin_imagegen` mà **không bao giờ bị treo chờ `stdin`**:

```powershell
python -B "engineering/custom/codex-worker/scripts/run_worker.py" --cwd "projects/<project>" --check
```

- Trên Windows, helper tự dò `codex.exe` theo thứ tự: `CODEX_CLI_PATH`, `PATH`, ứng dụng Codex Desktop (`OpenAI.Codex` đúng publisher & kiến trúc CPU), extension ChatGPT/Codex trong VS Code, rồi tới bản npm.
- Kết quả trả về JSON `{"status": "ready", "cli": "...", "model": "...", "effort": "...", "capabilities": {"builtin_imagegen": true}}`.

## 2. Giao việc thực thi (`--run` + `--prompt-file` ưu tiên)

Mặc định chạy `codex --ask-for-approval never exec --sandbox workspace-write --skip-git-repo-check --json -` tại `--cwd <đường-dẫn>`, giữ nguyên toàn bộ cấu hình, plugin, skill và MCP của Codex.

- **Ưu tiên truyền prompt dài / tiếng Việt qua `--prompt-file <utf8.txt>`** (hoặc `--prompt "<chuỗi ngắn>"`) để tránh hoàn toàn lỗi treo `stdin` và lỗi vỡ dấu ngoặc/encoding trong PowerShell 5.1. Vẫn hỗ trợ pipe qua `stdin` cho tương thích ngược.
- Các cờ điều khiển:
  - `--model <tên-model>`: ghi đè model (mặc định đọc từ `~/.codex/config.toml`).
  - `--effort <low|medium|high|xhigh>`: ghi đè mức suy luận cho lượt gọi.
  - `--sandbox <read-only|workspace-write|danger-full-access>`: mặc định `workspace-write`. **Lưu ý:** nếu tác vụ yêu cầu Codex đọc/chép file từ ngoài `--cwd` (ví dụ chép ảnh vừa sinh từ `$CODEX_HOME/generated_images/...` sang thư mục workspace), truyền `--sandbox danger-full-access`.

### Mẫu PowerShell chuẩn cho tác vụ code / phân tích

```powershell
$worker = (Resolve-Path -LiteralPath 'engineering/custom/codex-worker/scripts/run_worker.py').Path
$pfile = Join-Path $env:TEMP "codex-task-$([guid]::NewGuid().ToString('N')).txt"
[IO.File]::WriteAllText($pfile, "Kiểm tra và xử lý yêu cầu trong workspace này.", [Text.UTF8Encoding]::new($false))
try {
  $raw = python -B $worker --cwd 'projects/<project>' --prompt-file $pfile --effort medium --run
  if ($LASTEXITCODE -ne 0) { throw "Codex worker failed" }
  ($raw | ConvertFrom-Json -ErrorAction Stop).result
} finally {
  Remove-Item -LiteralPath $pfile -Force -ErrorAction SilentlyContinue
}
```

## 3. Quy trình giao Codex sinh / sửa ảnh (`builtin_imagegen`)

Khi `capabilities.builtin_imagegen == true` (skill `~/.codex/skills/.system/imagegen/SKILL.md`), Codex có sẵn công cụ **`image_gen`** và **`view_image`** (hoạt động trực tiếp bằng phiên đăng nhập Codex, **không cần `OPENAI_API_KEY`**):

1. Truyền `--sandbox danger-full-access` để Codex đọc được các ảnh tham chiếu và chép được file ảnh kết quả từ `$CODEX_HOME/generated_images/...` về đúng thư mục dự án.
2. Trong nội dung `--prompt-file`, chỉ dẫn rõ cho Codex:
   - Dùng built-in `view_image` nạp các file ảnh tham chiếu / Settei cục bộ vào ngữ cảnh hội thoại trước.
   - Dùng built-in `image_gen` (chế độ mặc định, **không** gọi CLI fallback `scripts/image_gen.py` vốn đòi `OPENAI_API_KEY`) để sinh từng ảnh theo đúng mô tả và tỷ lệ.
   - Sao chép file ảnh cuối cùng từ `$CODEX_HOME/generated_images/...` sang đúng đường dẫn tuyệt đối yêu cầu trong project và trả lại danh sách đường dẫn đã lưu.
3. Chia đợt vừa phải (ví dụ 2–4 ảnh mỗi lượt `--run`) để tránh quá tải ngữ cảnh và kiểm soát chất lượng sớm.

## 4. Kiểm chứng kết quả

- **Agent chính bắt buộc kiểm tra lại kết quả thực tế** sau khi `codex-worker` hoàn tất: đọc diff/chạy test với tác vụ code, hoặc tự mở xem trực tiếp bằng Vision của agent chính đối với mọi file ảnh do Codex sinh ra trước khi đưa vào pipeline tiếp theo.
- Khi sửa helper này, chạy kiểm thử ngoại tuyến từ gốc AGIS bằng:
  `python -B engineering/custom/codex-worker/scripts/test_worker.py`
