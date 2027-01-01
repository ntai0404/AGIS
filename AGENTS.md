# AGIS

Khi người dùng yêu cầu giao việc hoặc review spec bằng Kiro, dùng [kiro-spec](engineering/custom/kiro-spec/SKILL.md) từ đúng workspace project. Codex kiểm chứng kết quả trước khi áp dụng.

Khi người dùng yêu cầu rõ giao một việc cho GPT qua Codex, gọi `$codex-worker`, hoặc khi công cụ đa phương tiện của agent chính chạm giới hạn quota (ví dụ `image-generator` báo HTTP 429 cần chuyển sang built-in `image_gen` của Codex), dùng [codex-worker](engineering/custom/codex-worker/SKILL.md) tại đúng workspace (`--check` để dò nhanh, `--prompt-file` + `--run` để chạy không treo stdin). Agent chính bắt buộc kiểm tra lại kết quả (code/test hoặc Vision trên ảnh) sau khi hoàn tất. Không tự gọi worker cho các yêu cầu thông thường mà agent chính xử lý trực tiếp được.

Khi cần chạy tác vụ GPU/CPU từ xa trên Google Colab qua `google-colab-cli` (kể cả chạy song song hoặc xoay nhiều tài khoản Acc 1..N), dùng [colab-gpu](engineering/custom/colab-gpu/SKILL.md). Luôn tắt phiên bằng `colab stop` khi xong.

## Yêu cầu nghiệp vụ đã rõ

Khi yêu cầu xác định được sản phẩm và công việc, vào thẳng workspace tương ứng dưới `projects/`. Dùng thư mục đó làm working directory, đọc `AGENTS.md` native nếu chưa được nạp và theo đúng điểm vào, thứ tự gọi tool, điều kiện fallback và giới hạn thao tác do project quy định. Agent tự tìm điểm vào. Check-in hoặc đồng bộ tin nhắn của sản phẩm đi theo luồng này. Chỉ mở handoff, SPEC hay chạy kiểm tra onboarding khi chính tác vụ cần đến.

## Tiếp quản phiên trước

Với yêu cầu “Tiếp quản phiên trước” hoặc “tiếp tục”, dùng [session-pickup](engineering/pstack/skills/poteto-mode/playbooks/session-pickup.md). Tìm dấu vết công việc của đúng workspace và phiên được yêu cầu. Đọc yêu cầu gần nhất còn mở, quyết định đã chốt và kết quả thực tế. Dùng [recall](engineering/pstack/skills/recall/SKILL.md) nếu cần dựng lại từ nhiều phiên. Chỉ dùng lịch sử mà runtime cho phép truy cập.

`management/CURRENT.md` là con trỏ local tới **công việc được bàn giao**, gồm phạm vi, trạng thái mở hoặc đóng, nguồn bằng chứng và bước tiếp theo. Một mục onboarding đã đóng chỉ xác nhận việc tiếp nhận workspace. Tên project trong mục đó, thời điểm onboarding và Git diff chưa commit tự chúng không xác định công việc cần tiếp tục. Khi con trỏ đóng, thiếu hoặc mâu thuẫn, dùng dấu vết phiên và artifact để xác định việc còn mở. Nếu chỉ xác nhận được công việc đã đóng, báo đã hoàn tất. Nếu không đủ căn cứ chọn việc, hỏi phạm vi trước khi thao tác.

Sau khi xác định phạm vi:

- **AGIS.** Dùng Git và artifact của AGIS để khôi phục việc quản lý workspace, engineering hoặc onboarding. Chỉ tra tài sản project liên quan trực tiếp đến bước còn lại.
- **Project.** Xác nhận repo tại `projects/<project>/`. Đọc `AGENTS.md`, playbook session-pickup nếu có và đúng state, handoff hoặc decision log mà playbook chỉ định. Dùng `management/<project>/` để tra tài sản quản lý liên quan. Context nghiệp vụ và trạng thái chi tiết thuộc project.

Đối chiếu phần đã xong và bước còn lại với artifact thực trước khi tiếp tục. Khi bàn giao việc còn mở, cập nhật `management/CURRENT.md` với phạm vi AGIS hoặc điểm vào tương đối của project, nguồn và bước kế tiếp. Khi đóng việc, đánh dấu đúng tác vụ đã xong. Onboarding một project không ghi đè con trỏ của công việc khác đang mở. Git bỏ qua con trỏ local này.

## Onboarding và phạm vi

Khi onboarding project hoặc check-in commit, dùng [skill đặc tả hệ thống](engineering/custom/project-spec/SKILL.md) cho `management/<project>/SPEC.md`. Khi check-in nghiệp vụ thông thường, chỉ cập nhật SPEC nếu có bằng chứng hành vi sản phẩm đã đổi.

Khi người dùng yêu cầu setup hoặc sync project, lấy nguồn từ link repo Git, đường dẫn thư mục hoặc cả hai. Nếu thiếu cả hai, hỏi nguồn rồi mới thao tác. Chọn luồng tiếp nhận lần đầu, dùng lại hoặc đối chiếu trước khi sync theo [workflow Discovery và Onboarding/Sync](README.md#làm-việc-với-sản-phẩm).

| Quy tắc | Kiểm tra khi onboarding hoặc xác minh lại bản sao workspace |
|---|---|
| AGIS chia sẻ skill, mẫu và công cụ kiểm tra SPEC. Mỗi người giữ `projects/<project>/` và toàn bộ `management/` trên máy riêng. Khi onboarding vẫn phải lập SPEC local. | Chạy `python -B engineering/custom/check_git_boundary.py` để kiểm tra index AGIS. Trong hai thư mục này chỉ `projects/.gitkeep` rỗng được theo dõi. Chỉ dùng `--bind` và `--prepare` khi người dùng chọn repo đích bên ngoài AGIS theo [Phạm vi Git của AGIS](README.md#phạm-vi-git-của-agis). |
| Project trong AGIS là bản sao vật lý có Git, dữ liệu, cấu hình và context native độc lập với workspace nguồn. | Dùng `check_onboarding.py --copy <project> <nguồn>` để tiếp nhận, `check_onboarding.py <project>` để xác minh bản sao, và `check_onboarding.py <project> <nguồn>` để đối chiếu. Kiểm riêng các phụ thuộc runtime và credential của bản AGIS. |

Khi onboarding, **mặc định ưu tiên workspace đang dùng trên thiết bị** nếu source khác bản clone từ Git, kể cả khi clone có commit mới hơn. Đối chiếu remote, HEAD, diff staged/unstaged, file untracked và tài sản local trước khi chọn. Dùng bản Git làm mốc so sánh. Giữ nguyên code, cấu hình và dữ liệu tại nơi đang dùng. Xem [hai workflow onboarding và check-in](README.md#workflow-onboarding-và-check-in).

Khi onboarding, check-in, khảo sát hoặc mô tả sản phẩm, đọc source và hướng dẫn tại workspace sản phẩm đã chọn. Lưu đặc tả tại `management/<project>/SPEC.md` và kiểm tra bằng `python -B engineering/custom/project-spec/check_spec_structure.py management/<project>/SPEC.md`. Trả báo cáo trong chat. Chỉ lưu báo cáo khi người dùng yêu cầu, vào cùng thư mục quản lý. Repo sản phẩm giữ source, cấu hình và dữ liệu vận hành riêng.

Chọn cách kiểm chứng hành vi trước khi sửa, ghi nhận mốc ban đầu và chạy lại cùng phép kiểm sau khi sửa. Dùng công cụ của codebase trước. Với lỗi lặp lại, ưu tiên test, kiểu dữ liệu hoặc kiểm tra tự động ở nơi phát sinh lỗi.

Khi cần một quy trình Engineering, tra [pstack](engineering/pstack/README.md) và chọn phần phù hợp với tác vụ và runtime. Giữ bản upstream nguyên vẹn. Chỉ bổ sung khả năng tương thích vào `engineering/adapters/` hoặc quy trình dùng chung vào `engineering/custom/` khi có nhu cầu đã kiểm chứng.
