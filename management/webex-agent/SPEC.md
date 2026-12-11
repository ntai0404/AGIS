# Webex Agent

## Tổng quan sản phẩm

Webex Agent giúp người dùng đọc cập nhật, tra cứu hội thoại, kiểm tra lịch họp, tải tệp và gửi tin khi được yêu cầu. AGIS khảo sát workspace vận hành tại `dbf840e3f3e7b3223a118b66df1c013041b9be3a`. Nhánh `main` theo dõi ref cục bộ `webex-agent/main` và cây làm việc sạch khi khảo sát. [Workspace](https://github.com/ntai0404/webex-agent/tree/dbf840e3f3e7b3223a118b66df1c013041b9be3a) · [Hướng dẫn agent](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/AGENTS.md)

## Kiến trúc, công nghệ và cấu trúc source code

Agent gọi MCP stdio hoặc CLI Python → `mcp/webex_web_mcp.py` chọn backend → REST đọc Webex và các dịch vụ hội thoại/lịch → tool định dạng kết quả cùng nguồn và độ phủ. OAuth và KMS là các mô-đun riêng. Headless Playwright và CDP hỗ trợ các đường cần runtime Webex Web. Thư mục `tools/cli/` có các script REST riêng, với đầu vào và giới hạn theo từng script. [Router](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py) · [REST](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/webex_rest.py) · [Headless](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/webex_headless.py) · [Dependencies](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/requirements-webex.txt)

```mermaid
flowchart LR
  User["Agent / CLI"] --> Router["MCP / CLI router"]
  Router --> Rest["REST client"]
  Rest --> Cloud["Webex APIs"]
  Rest --> Local["OAuth / KMS local"]
  Router --> CDP["Webex Web qua Chrome CDP"]
  Router --> Headless["Runtime headless cho nhánh bổ sung"]
  CDP --> Cloud
  Headless --> Cloud
  Router --> Files["Tệp tải local"]
```

```text
setup.py                    # Điểm vào setup
mcp/webex_web_mcp.py         # Registry, parsing CLI, chọn backend, chuẩn hóa trả về
tools/
  webex_onboarding.py       # Chuẩn bị môi trường, OAuth, đăng ký MCP
  webex_rest.py             # REST, truy vấn conversation và calendar
  webex_oauth.py            # Vòng đời token và lưu cấu hình local
  webex_kms.py              # Khóa mã hóa và xử lý payload E2EE
  webex_headless.py         # Runtime trình duyệt bổ sung
  cli/                     # Script REST chạy độc lập với router
.agents/playbooks/          # Quy trình check-in, onboarding và tiếp quản
```

`_select_backend` tôn trọng `WEBEX_MCP_BACKEND=rest|cdp`. Chế độ tự động ưu tiên REST khi OAuth đã cấu hình, xét CDP khả dụng tiếp theo và trở về REST nếu không thấy CDP. Các handler vẫn chịu trách nhiệm về nguồn dữ liệu thực sự trả về. Kiểm tình trạng kết nối và kiểm độ phủ tin nhắn là hai thao tác khác nhau. [Chọn backend](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L189)

## Chức năng và luồng nghiệp vụ

Chín tool dưới đây được đăng ký cho MCP và CLI chung. Các ID mô tả hiện trạng.

### WBX-001 — Kiểm tra tình trạng

- **Điểm vào và đầu vào.** Gọi `webex_status` qua MCP hoặc CLI. CDP URL tùy chọn.
- **Xử lý và quy tắc.** Kiểm tra các backend và báo tình trạng từng nguồn. CDP chỉ là một tín hiệu nếu đang dùng REST. Nguồn chưa sẵn sàng thể hiện trong trường trạng thái.
- **Đầu ra và tác động.** Trạng thái OAuth/REST, danh tính, headless và CDP.
- **Nguồn.** [`webex_status`](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L393)

### WBX-002 — Liệt kê room và DM

- **Điểm vào và đầu vào.** Gọi `webex_list_spaces` qua MCP hoặc CLI. search, limit mặc định 50, refresh.
- **Xử lý và quy tắc.** Đọc nguồn space, chuẩn hóa thời gian, lọc và giới hạn. Sắp theo hoạt động, hiển thị +07:00. Từ khóa không khớp có thể cho danh sách rỗng.
- **Đầu ra và tác động.** Danh sách space/DM và thời điểm hoạt động.
- **Nguồn.** [`webex_list_spaces`](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L452)

### WBX-003 — Xem lịch họp và cuộc gọi

- **Điểm vào và đầu vào.** Gọi `webex_check_meetings` qua MCP hoặc CLI. include_calls và include_calendar mặc định true.
- **Xử lý và quy tắc.** Backend CDP đọc trực tiếp store và trả `freshness.source=redux_cache` trước mọi lời gọi REST. Với backend REST, tắt cả hai cờ cho kết quả `official_rest_api`. Nếu CDP khả dụng và có yêu cầu dữ liệu bổ sung, ghép REST với CDP store. Nếu thiếu CDP và yêu cầu lịch với OAuth native, thử lịch native. Lịch native thành công khi tắt cuộc gọi trả `official_rest+native_calendar` ngay. Các trường hợp cần bổ sung còn lại đi qua headless. Khi headless lỗi, trả phần REST hoặc lịch native có sẵn và trạng thái `PARTIAL`.
- **Đầu ra và tác động.** Meeting, sự kiện và lịch sử cuộc gọi theo dữ liệu khả dụng.
- **Nguồn.** [`webex_check_meetings`](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L633)

### WBX-004 — Quét cập nhật

- **Điểm vào và đầu vào.** Gọi `webex_recent_updates` qua MCP hoặc CLI. Ngày +07:00, room filter, max_rooms=15, limit_per_room=20, include_reactions.
- **Xử lý và quy tắc.** Tìm room hoạt động, quét từng room và tổng hợp trạng thái. Giới hạn số room và số tin theo tham số. Room partial/blocked cần được báo cùng kết quả đã đọc.
- **Đầu ra và tác động.** Room có cập nhật và thống kê độ phủ.
- **Nguồn.** [`webex_recent_updates`](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L1019)

### WBX-005 — Tìm tin và tên tệp

- **Điểm vào và đầu vào.** Gọi `webex_search_messages` qua MCP hoặc CLI. query, tên hoặc ID room, max_rooms=8, limit_per_room=40, max_pages=3.
- **Xử lý và quy tắc.** Chọn room, đọc trang, đối chiếu nội dung, người gửi và tên tệp. Kết quả phụ thuộc phạm vi room và trang đã đọc. Room partial không đủ căn cứ để kết luận không có tin.
- **Đầu ra và tác động.** Tin khớp và trạng thái phạm vi tìm kiếm.
- **Nguồn.** [`webex_search_messages`](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L1220)

### WBX-006 — Đọc tin trong room

- **Điểm vào và đầu vào.** Gọi `webex_get_messages` qua MCP hoặc CLI. Tên hoặc ID room, limit=30, max_pages=5, ngày đầu/cuối và tùy chọn reaction.
- **Xử lý và quy tắc.** Xác định room, lấy các trang và áp bộ lọc, định dạng kết quả. Mốc ngày theo +07:00. Giữ thông tin độ phủ của các trang. Tin chưa giải mã và nguồn không đầy đủ ảnh hưởng kết luận.
- **Đầu ra và tác động.** Tin, metadata tệp và trạng thái freshness.
- **Nguồn.** [`webex_get_messages`](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L1325)

### WBX-007 — Đọc thread

- **Điểm vào và đầu vào.** Gọi `webex_get_thread` qua MCP hoặc CLI. parent_id, tên hoặc ID room tùy đường đọc, tùy chọn reaction.
- **Xử lý và quy tắc.** Giải ID, đọc và kiểm sự tồn tại của parent trước khi kết luận rỗng. Hỗ trợ Hydra ID hoặc UUID. Parent chưa được xác minh không đủ căn cứ để báo VERIFIED_EMPTY_THREAD.
- **Đầu ra và tác động.** Tin gốc/reply hoặc trạng thái xác minh.
- **Nguồn.** [`webex_get_thread`](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L1383)

### WBX-008 — Tải tệp đính kèm

- **Điểm vào và đầu vào.** Gọi `webex_download_attachment` qua MCP hoặc CLI. activity_id, tên hoặc ID room, file_index=0, thư mục đích và max_pages=8.
- **Xử lý và quy tắc.** Tìm activity và attachment, tải qua backend thích hợp rồi ghi tệp. Tên tệp được xử lý trước khi ghi. Hỗ trợ nhánh E2EE. Activity hoặc chỉ số tệp không hợp lệ có thể chặn tải.
- **Đầu ra và tác động.** Tệp local, metadata và SHA-256.
- **Nguồn.** [`webex_download_attachment`](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L1562)

### WBX-009 — Gửi tin và trả lời thread

- **Điểm vào và đầu vào.** Gọi `webex_send_message` qua MCP hoặc CLI. Nội dung, tên hoặc ID room, parent_id khi trả lời.
- **Xử lý và quy tắc.** Agent tra đúng space bằng `webex_list_spaces` trước khi gửi. Người dùng cần chỉ định rõ đích và nội dung. Tool định tuyến yêu cầu sang backend gửi. REST CLI riêng hỗ trợ room ID/tên và markdown.
- **Đầu ra và tác động.** Tool trả phản hồi gửi hoặc lỗi. Quy trình native gọi `webex_get_messages` đọc lại room ngay sau khi gửi để xác nhận tin xuất hiện ở đích.
- **Nguồn.** [`webex_send_message`](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L1660) · [Quy trình gửi và đọc lại](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/AGENTS.md#L22)

### WBX-010 — Chuẩn bị môi trường và đăng ký MCP

- **Điểm vào và đầu vào.** Chạy `python setup.py` theo playbook onboarding. Setup nhận tùy chọn bỏ qua cài đặt, đăng nhập hoặc smoke test, cùng đường dẫn cấu hình.
- **Xử lý và quy tắc.** Kiểm tra dependencies và browse-open, chuẩn bị workspace, thực hiện OAuth nếu cần, cấu hình client và chạy smoke đọc. Setup có thể cập nhật file cấu hình local. Setup báo `MISSING_DEPENDENCY` khi thiếu browse-open.
- **Đầu ra và tác động.** Cấu trúc workspace, trạng thái xác thực, cấu hình MCP và kết quả smoke trong phạm vi các bước đã chọn.
- **Nguồn.** [Setup](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/setup.py) · [Triển khai](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/webex_onboarding.py) · [Playbook](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/.agents/playbooks/onboarding.md)

### WBX-011 — Dùng các script REST vận hành độc lập

- **Điểm vào và đầu vào.** Gọi trực tiếp các script Python trong `tools/cli/` với cấu hình xác thực của workspace.
- **Xử lý và quy tắc.** Mỗi script gọi Webex REST và áp ngưỡng, bộ lọc, giới hạn hoặc xử lý lỗi riêng.
- **Đầu ra và tác động.** Đầu ra tùy script gồm danh sách tìm được, báo cáo Markdown, tệp tải hoặc phản hồi gửi. Các điểm vào và tác động tương ứng được liệt kê bên dưới.
- **Nguồn.** [Danh mục script REST](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/README.md)

| ID | Điểm vào và đầu ra |
| --- | --- |
| WBX-011a | [audit_webex_today.py](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/cli/audit_webex_today.py), kiểm tin trong ngày qua REST |
| WBX-011b | [check_all_rooms_new.py](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/cli/check_all_rooms_new.py), quét tin từ danh sách room |
| WBX-011c | [find_new_rooms.py](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/cli/find_new_rooms.py), tìm room hoạt động và xem tin gần đây |
| WBX-011d | [check_meetings.py](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/cli/check_meetings.py), xem meeting và recording theo khoảng ngày |
| WBX-011e | [find_tags.py](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/cli/find_tags.py), lọc tin tag theo ngày và tham số script |
| WBX-011f | [find_support_requests.py](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/cli/find_support_requests.py), tìm yêu cầu hỗ trợ và ghi Markdown |
| WBX-011g | [get_webex_messages.py](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/cli/get_webex_messages.py), lấy room và tin qua REST |
| WBX-011h | [search_webex_attachments.py](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/cli/search_webex_attachments.py), tìm và tải tệp |
| WBX-011i | [send_webex_message.py](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/cli/send_webex_message.py), gửi markdown qua REST |

### WBX-012 — Soạn nháp hỗ trợ

- **Điểm vào và đầu vào.** Yêu cầu soạn nội dung hỗ trợ, phản hồi hoặc escalation qua skill `webex-support-draft`.
- **Xử lý và quy tắc.** Đọc tin hoặc thread liên quan qua `webex_get_messages` hoặc `webex_get_thread`, dùng mốc và dữ kiện đã quan sát để soạn.
- **Đầu ra và tác động.** Trả bản nháp trong chat để người dùng duyệt. Tác động gửi tin thuộc WBX-009.
- **Nguồn.** [Skill soạn nháp](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/.agents/skills/webex-support-draft/SKILL.md)

## Kiến trúc dữ liệu và tích hợp

Space/DM chứa activity. Activity có ID, người gửi, thời gian, nội dung và metadata tệp. Thread được đọc theo parent ID. Router chuyển các nguồn sang payload chung, có trạng thái độ phủ và timestamp Việt Nam. Webex là nguồn trạng thái từ xa. OAuth, KMS và profile runtime lưu local, còn tệp tải thuộc thư mục đích trên máy. [Định dạng và router](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py) · [OAuth](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/webex_oauth.py) · [KMS](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/webex_kms.py)

Hai lớp tín hiệu nằm trong kết quả đọc. Transport cho biết dữ liệu đến từ REST hoặc nhánh trình duyệt. Trạng thái xác minh cho biết nội dung đã đọc đến đâu. Chẳng hạn, dữ liệu activity chỉ có metadata được gắn `ACTIVITY_METADATA_ONLY`, còn kết quả CDP có nội dung chưa giải mã đi vào `PARTIAL`. Quét cập nhật và tìm kiếm tổng hợp trạng thái của từng room để người đọc đánh giá những khoảng chưa quan sát. [Nhánh đọc activity](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L940) · [Tổng hợp tìm kiếm](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/mcp/webex_web_mcp.py#L1287)

## Vận hành và bằng chứng xác minh

Dùng Python và dependencies của repo. Chạy CLI chung từ workspace sản phẩm bằng `python mcp/webex_web_mcp.py --help`. Dùng `webex_status` để xác định transport sẵn sàng khi bắt đầu kiểm live. Playbook check-in đưa ra lệnh theo ngày và yêu cầu báo độ phủ. Khi đổi phạm vi hoặc bàn giao, làm theo rule decision log native. [Check-in](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/.agents/playbooks/checkin.md) · [Quy tắc agent](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/AGENTS.md)

Lượt nghiệm thu chạy `python -m pytest -p no:cacheprovider -q projects/webex-agent/tests/test_webex_web_mcp.py` từ AGIS. **14/14 PASS** trên test offline. Ca thành công gồm chuẩn hóa timestamp và lấy dữ liệu qua mock. Ca biên gồm room partial/blocked và xác minh parent trước khi báo thread rỗng. Khi check-in commit `dbf840e`, diff chỉ đổi `AGENTS.md`. Mục vận hành ghi nhận ảnh hưởng đến quy tắc decision log. Các ID tool giữ nguyên vì commit không đổi handler.

Ở lần onboarding đã nghiệm thu, AGIS dùng bản sao vật lý tại `projects/webex-agent/` với Git và tài sản local riêng. SHA-256, HEAD, refs và Git diff của bản nhận khi đó khớp nguồn. Router Python nạp được từ bản AGIS trong phép kiểm chặn truy cập workspace nguồn. Bộ test router chạy từ AGIS đạt **14/14**. OAuth, KMS và trình duyệt thật cần xác minh ở ranh giới dịch vụ Webex.

## Giới hạn hệ thống

Quota room, trang và giới hạn REST có thể thu hẹp kết quả. Metadata hoặc nội dung chưa giải mã không xác nhận một room rỗng. Phép thử offline chưa chứng minh OAuth thực, dữ liệu lịch và cuộc gọi thật, tải E2EE hoặc gửi tin thật. Các script lưu trữ đã được tách khỏi đường vận hành hiện hành. [Manifest legacy](https://github.com/ntai0404/webex-agent/blob/dbf840e3f3e7b3223a118b66df1c013041b9be3a/tools/legacy/MANIFEST.md)
