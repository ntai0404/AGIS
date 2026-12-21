---
name: kiro-spec
description: Khi người dùng yêu cầu giao việc cho Kiro, dùng Kiro CLI headless Spec Mode để phân tích, soạn hoặc review spec của project AGIS, tiếp tục đúng phiên và kiểm chứng kết quả. Việc onboarding và cập nhật management SPEC theo commit dùng project-spec.
---

# Kiro Spec

Chạy trong repo `projects/<project>`, đọc hướng dẫn native và xác định đúng feature, pha và file được phép đọc. Kiểm tra Git status và hash từng file liên quan, kể cả untracked. Giữ nguyên thay đổi có sẵn. Chỉ gửi nội dung được phép cho Kiro. Tránh secrets, dữ liệu vận hành và context ngoài phạm vi.

## Giao việc bằng PowerShell

Dùng `kiro-cli` V3 từ 3.5.0 hỗ trợ headless Spec Mode. Đã thử Windows 3.11.1. `kiro` có thể là launcher IDE. Chạy đoạn sau trong cùng phiên PowerShell, thay prompt theo yêu cầu. Để trống session khi giao việc mới.

```powershell
$cli = (Get-Command kiro-cli.exe -ErrorAction SilentlyContinue).Source
if (!$cli) { $cli = "$env:LOCALAPPDATA\Kiro-Cli\kiro-cli.exe" }
if (!(Test-Path $cli)) { $cli = "$env:ProgramFiles\Kiro-Cli\kiro-cli.exe" }
if (!(Test-Path $cli)) { throw 'Kiro CLI missing' }
& $cli --version
& $cli whoami *> $null
if ($LASTEXITCODE -ne 0 -and !$env:KIRO_API_KEY) { throw 'Kiro login required' }
$session = ''
$prompt = 'Read only .kiro/specs/genai-video/requirements.md. Return heading count and exact R9.5 size constraint. No writes, shell or workflow changes.'
$flags = @('chat','--v3','--no-interactive','--mode','spec','--workspace-trust=untrusted','--trust-tools=read_file','--output-format','stream-json')
if ($session) { $flags += @('--resume-id',$session) }
$prior = [Console]::OutputEncoding
try {
  [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
  $lines = & $cli @flags $prompt
  $rc = $LASTEXITCODE
} finally { [Console]::OutputEncoding = $prior }
$events = @($lines | ForEach-Object { $_ | ConvertFrom-Json -ErrorAction Stop })
$last = $events[-1]
if ($rc -ne 0 -or $last.type -ne 'runFinished' -or $last.data.status -ne 'success') {
  throw "Kiro exit=$rc event=$($last.type) stage=$($last.data.stage)"
}
$modes = @($events.data.update.configOptions | Where-Object id -eq mode)
$result = $last.data
if ($modes[-1].currentValue -ne 'spec' -or !$result.sessionId -or
    ($session -and $result.sessionId -ne $session) -or
    $result.finalTextTruncated -or !$result.finalText) { throw 'Check mode, session or incomplete reply' }
$result | Format-List sessionId,stopReason,finalText
```

Nếu thiếu auth, dùng `kiro-cli login` với nhà cung cấp người dùng chọn và để họ tự xác thực. Không lấy token IDE, in khóa hoặc tự logout. Giữ stderr riêng. Khi gặp `runError`, xem stage và thông báo đã che dữ liệu nhạy cảm. Không tự chuyển sang chat thường. Nếu thiếu cờ, đối chiếu `chat --help` và [hướng dẫn headless](https://kiro.dev/docs/cli/headless/).

Để tiếp tục, đặt `$session` bằng `sessionId` vừa xác minh, thay prompt rồi chạy lại từ dòng `$flags` trong cùng project. Giữ ID theo project và feature trong phiên làm việc. Không chọn phiên gần nhất khi có nhiều công việc. Không tự gửi lại khi mất stdout hoặc timeout, kiểm tra trạng thái và file trước.

## Phân quyền và kiểm chứng

- Mặc định Kiro đọc và trả đề xuất qua stdout. Với yêu cầu soạn hoặc sửa, yêu cầu nội dung hoặc diff cho đúng file, Codex kiểm tra rồi áp dụng trong phạm vi được phép. Không tự chuyển pha hoặc cấp quyền ghi, shell, MCP hay trust-all. Workspace untrusted tắt cấu hình project, danh sách trust chỉ tự duyệt công cụ, không cô lập hệ thống file. Xem tool calls thực tế và kiểm tra thay đổi sau mỗi lượt.
- Kiểm tra `stopReason`, nội dung và phạm vi. Nếu Kiro cần quyết định, chỉ trả lời từ yêu cầu đã chốt. Exit 0 xác nhận lượt chạy, chưa chứng minh spec đúng.
- Tự đọc lại file đích, đếm ID requirement và đối chiếu từng kết luận với acceptance criteria, design, tasks và source hoặc CLI liên quan. Thử phản ví dụ ở biên, phân biệt điều kiện từ chối với điều kiện hợp lệ. Khi sửa, kiểm tra diff và chạy lại phép kiểm ban đầu. Với review chỉ đọc, đối chiếu hash và trạng thái cả file untracked.
- Báo riêng kết quả CLI và kết quả kiểm chứng của Codex, chỉ rõ sai lệch, bằng chứng theo file/dòng và phần chưa thử. Không lưu stream, thông tin tài khoản hoặc session vào Git.
