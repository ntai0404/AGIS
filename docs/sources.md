# Nguồn và phạm vi xác minh

Ngày đối chiếu: 2026-11-29, múi giờ Asia/Saigon.

## Nguồn của kiến trúc

Người dùng cung cấp [video của Peter Yang với Peng Zheng và Lauren Tan](https://www.youtube.com/watch?v=xZ5TEaleUdg&t=1166s), mốc 19:26, và xác nhận cấu trúc bốn thành phần là blueprint cộng đồng. Không có đường dẫn repository blueprint cụ thể được cung cấp. Vì vậy, nội dung file trong workspace này được viết mới để hiện thực hóa blueprint đã chấp nhận, không phải bản sao có đối chiếu từng dòng.

Đã mở trang YouTube nhưng công cụ chỉ trả vỏ trang, không trả nội dung nghe nhìn. Không tuyên bố đã xem trực tiếp đoạn video hoặc xác minh prompt trên màn hình.

[Bài của chính Peter Yang](https://creatoreconomy.so/p/grok-bot-team-14-best-bots-peng-zheng-lauren-tan) xác nhận buổi phỏng vấn, tên khách mời và hệ thống eng lead của Lauren: lead chia việc cho các eng bot, còn các bot khởi chạy coding agent trên cloud. Phần công khai cũng liệt kê các mục kiểm chứng công việc, thiết kế bot và xây dựng niềm tin qua skill. Đây là bằng chứng sơ cấp về phân vai, không phải đặc tả file hoặc API.

[Bản chép lời bên thứ ba](https://www.usetranscribe.io/yt/xZ5TEaleUdg/grokbot-best-bots) có đoạn 18:48–20:01 nhắc Chief of Staff, trợ lý cá nhân và eng lead; đoạn 25:13–26:01 mô tả chuỗi giao việc. Bản chép có lỗi nhận dạng tên và từ ngữ. Chỉ dùng để định vị đoạn cần xem, không dùng làm đặc tả kỹ thuật đã xác minh.

## Ma trận đối chiếu

| Nhận định | Mức xác minh | Ảnh hưởng tới workspace |
| --- | --- | --- |
| Lauren có hệ thống phân vai, eng lead chia việc cho bot chuyên trách | Đã xác minh mô tả công khai từ người phỏng vấn | Giữ phân biệt điều phối với thực thi chuyên trách |
| Chi tiết lời nói tại 19:26 | Người dùng chỉ mốc; có transcript bên thứ ba; chưa xem nghe trực tiếp | Không trích nguyên văn hoặc coi là prompt gốc |
| Bốn thành phần `prompt.md`, `skills/`, `rules/`, `bots/` | Blueprint cộng đồng được người dùng chấp nhận | Giữ tên và trách nhiệm, không nhận là cấu trúc nội bộ của Lauren |
| Tên các skill trong workspace, trạng thái task, cách ghi brief | Quyết định chuyển thể cho bản này | Tài liệu hóa để dùng được; không gán nguồn cho Lauren |
| `state.md`, điểm vào native và script kiểm tra | Bổ sung cục bộ | Giữ phiên liên tục, nạp chỉ dẫn và phát hiện cấu trúc hỏng |
| Bot tương lai, connector, lịch chạy, group chat | Chưa tích hợp, chưa kiểm thử | Chỉ mô tả điểm tiếp nhận; không báo sẵn sàng thực thi |

Không sử dụng các gói Chief of Staff của tác giả khác làm mẫu thay thế. Không cài pstack hay một framework điều phối.

## Ranh giới giữa core và runtime

Các cơ chế và nguồn riêng của Codex được tách sang [ghi chú runtime](runtimes/codex.md). Lần kiểm chứng Codex cũ là bằng chứng của bản trước refactor, không chứng minh mọi runtime có thể dùng cấu hình đó.

Trong bước audit đã đọc tài liệu chính thức về [CLAUDE.md](https://code.claude.com/docs/en/memory), [Claude Code skills](https://code.claude.com/docs/en/skills), [Antigravity rules](https://antigravity.google/docs/rules/) và [Antigravity skills](https://antigravity.google/docs/skills/). Tài liệu cho thấy đường dẫn discovery và cách import có khác nhau. Điều đó không đủ để tuyên bố các bản cài tại máy này tương thích.

Theo phạm vi người dùng chốt lại, không gọi AI agent của runtime khác và không tạo adapter mới trong đợt này. Core chỉ yêu cầu đọc file và làm theo bootstrap. Cách auto-load, quyền thực thi và bot invocation phải được xác minh riêng khi có yêu cầu tích hợp runtime cụ thể.
