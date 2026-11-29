# Kiến trúc tầng tổng

Workspace giữ bốn thành phần của blueprint người dùng đã chấp nhận. Codex cung cấp phiên chạy và công cụ; workspace cung cấp chỉ dẫn và trạng thái. Không có engine điều phối mới.

## Trách nhiệm và cách nạp

| Thành phần | Trách nhiệm | Cách vận hành trong bản này |
| --- | --- | --- |
| [prompt.md](../prompt.md) | Vai trò, phạm vi của Chief of Staff và vòng làm việc | AGENTS.md yêu cầu đọc khi bắt đầu phiên |
| [skills/](../skills/README.md) | Các quy trình có điều kiện sử dụng, đầu vào và đầu ra | Đọc mục lục, rồi mở đúng SKILL.md khi yêu cầu phù hợp |
| [rules/](../rules/operating.md) | Nguyên tắc về phạm vi, quyền, bằng chứng và trạng thái | Đọc mỗi phiên; áp dụng xuyên suốt các quy trình |
| [bots/](../bots/README.md) | Danh mục bot đã tiếp nhận và hướng dẫn tiếp nhận sau này | Đối chiếu trước khi giao việc; hiện không có bot |
| [AGENTS.md](../AGENTS.md) | Điểm nạp chỉ dẫn dự án của Codex | Codex nạp theo cơ chế khám phá chỉ dẫn; file này chỉ dẫn đọc bốn thành phần |
| [.agents/skills/chief-of-staff](../.agents/skills/chief-of-staff/SKILL.md) | Điểm vào skill native của Codex | Một adapter ngắn dẫn về cùng nội dung chính, không sao chép quy trình |
| [state.md](../state.md) | Công việc và quyết định cần giữ qua phiên | Chief of Staff đọc trước khi làm, cập nhật khi trạng thái thay đổi |

## Luồng xử lý

```mermaid
flowchart TD
    U[Yêu cầu người dùng] --> C[Codex nạp AGENTS.md]
    C --> P[Đọc prompt, rules, danh mục bot và trạng thái]
    P --> S[Chọn quy trình phù hợp]
    S --> T{Việc tầng tổng?}
    T -->|Có| D[Thực hiện trong phiên]
    T -->|Không| B{Có bot, kết nối và quyền phù hợp?}
    B -->|Chưa có| W[Hoàn thành brief và ghi phần thực thi BLOCKED]
    B -->|Có trong tương lai| H[Giao qua công cụ thật, lưu xác nhận]
    H --> R[Kiểm tra kết quả và bằng chứng]
    D --> R
    R --> F[Cập nhật trạng thái và báo người dùng]
    W --> F
```

Nhánh giao bot là điểm mở rộng được mô tả, chưa có tích hợp hoạt động. Khi danh mục rỗng, tầng tổng vẫn chạy các công việc lập brief, tổng hợp và kiểm tra artifact được cung cấp. Nó không thể hoàn thành thay một phần thực thi chưa có chủ sở hữu.

## Những khác biệt với hệ thống được trình diễn

Nguồn công khai mô tả bot có vai trò và cơ chế phối hợp trong Grok Bot. Bản này không tái tạo tài khoản bot, group chat, máy tính riêng, bộ nhớ dịch vụ hay lịch chạy của Grok Bot. [Tài liệu nguồn](sources.md) phân biệt bằng chứng công khai với các lựa chọn triển khai.

`prompt.md` không tự trở thành system prompt của Codex. `rules/*.md` không phải `.rules` cấp quyền chạy lệnh. `bots/` không tự tạo tiến trình hoặc subagent. `skills/` ở gốc không được coi là thư mục native auto-discovery; adapter trong `.agents/skills/` đưa Codex về các quy trình này.

## Giới hạn độc lập

Mọi tham chiếu nội bộ đều dùng đường dẫn tương đối. Workspace không phụ thuộc dự án AGIS, skill cá nhân, pstack cài sẵn hoặc dịch vụ ngoài. Có thể sao chép nguyên thư mục và mở ở vị trí khác.

Codex vẫn cần được cài đặt, xác thực và có công cụ đọc ghi phù hợp. Hướng dẫn toàn cục và chính sách quản trị của máy vẫn có hiệu lực. Độc lập về nội dung không có nghĩa cách ly khỏi chính sách của Codex.

Trạng thái là một file Markdown do một phiên ghi tại một thời điểm. Chưa hỗ trợ nhiều phiên ghi đồng thời, hàng đợi bền vững hoặc retry tự động. Chỉ bổ sung cơ chế đó khi có nhu cầu thực tế và yêu cầu riêng.
