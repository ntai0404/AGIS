# Khảo sát năm bot chức năng cho AGIS

Ngày khảo sát: 2026-11-29, Asia/Saigon. Phạm vi: clone và đọc source. Chưa tích hợp, cài dependencies, khởi chạy bot, gọi AI khác, chạy test hoặc thay đổi source.

## Kết luận để review

Năm repository có thể là nguồn triển khai cho năm bot chức năng trong AGIS. Chúng đã có mã nghiệp vụ và giao diện thực thi; chưa cần viết lại hoặc dựng framework điều phối. Mức đồng nhất cao ở playbook, nguyên tắc bằng chứng và phân tách dữ liệu cục bộ. Mức đồng nhất thấp hơn ở bootstrap, cách gọi, kiểu kết quả và phụ thuộc browser.

Đề xuất giữ từng codebase riêng. AGIS sở hữu brief, trạng thái tổng và nghiệm thu; mỗi bot sở hữu chức năng, kết nối và dữ liệu chuyên môn. Chỉ nạp quy trình cần cho nhiệm vụ, không nạp toàn bộ năm AGENTS.md thành năm bộ chỉ dẫn cấp tổng. Tên repo có hậu tố “agent” không bắt buộc phải triển khai thành năm AI agent độc lập.

Chưa có bot nào được ghi vào roster AGIS. Khả năng tương thích runtime và kết nối tài khoản là **NOT_TESTED** cho cả năm bot. Những nhận định “giữ nguyên” bên dưới là đánh giá kiến trúc từ source, không phải bảo đảm vận hành.

## Checkout và bằng chứng

| Chức năng | Repository | Nhánh | Commit đã clone | GitHub | File tracked |
| --- | --- | --- | --- | --- | ---: |
| Webex | webex-agent | main | `1557011` | Public | 40 |
| Zalo | zalo-agent | main | `70bc6c8` | Private | 108 |
| Messenger | messenger-agent | master | `34ad616` | Private | 41 |
| Notion | notion-agent | main | `5707a3b` | Private | 66 |
| MIS | mis.oanhcuongdo-intergartion | main | `fbc6f80` | Public | 40 |

Tất cả nằm tại `survey/repositories/<repository>/`. Chọn `notion-agent` vì README và mô tả GitHub xác nhận workspace timesheet và gateway; không clone repo khác tên `notion-intergration`.

[Inventory](inventory.json) chứa remote, nhánh, SHA đầy đủ, danh sách skill, context tracked và SHA-256 của từng file. [Cây source](source-tree.md) liệt kê toàn bộ 295 đường dẫn tracked. Các trích dẫn bên dưới trỏ vào đúng commit trên GitHub, không dùng nhánh HEAD có thể thay đổi. Repo private cần tài khoản có quyền xem; bản local đã có sẵn.

AGIS được đối chiếu tại commit `042d19d`: [AGIS/bots/README.md:1–27](https://github.com/ntai0404/AGIS/blob/042d19d0a49c7c804f874bc9e41fb6df4859dacb/bots/README.md#L1-L27) và [AGIS/docs/architecture.md:1–18](https://github.com/ntai0404/AGIS/blob/042d19d0a49c7c804f874bc9e41fb6df4859dacb/docs/architecture.md#L1-L18). Blueprint bốn thành phần là bản cộng đồng được người dùng chấp nhận, không phải source chính thức của Lauren. Không coi Specific Agent Template trong các repo là đặc tả chính thức của Lauren.

## Ma trận kiến trúc

| Bot | Entry thực thi đọc được trong source | Dữ liệu và auth | Đánh giá tích hợp tĩnh |
| --- | --- | --- | --- |
| Webex | FastMCP stdio `webex_web`, 9 tool; CLI dùng cùng hàm | OAuth store, KMS cache, REST/native; CDP dự phòng | Gần với mô hình bot chức năng; cần tách onboarding theo client và chốt quyền gửi |
| Zalo | MCP JSON-RPC stdio `zalo_agent`, 5 tool; CLI dùng cùng dispatcher | Database Zalo Desktop đọc qua thư viện SQLite của app; kho riêng node:sqlite FTS5; key cục bộ | Giữ core DB-direct; cần sửa tài liệu cũ, giới hạn vai trò coordinator và nêu phụ thuộc Windows/Desktop |
| Messenger | FastMCP `messenger_web`, 6 tool; các CLI riêng; FastAPI bridge bổ sung | Chrome CDP + runtime Messenger/GraphQL; SQLite vault và cookie cục bộ | Cần làm rõ quyền sở hữu browser và đường gọi; CLI không đồng nhất với MCP như Webex |
| Notion | FastAPI `app.main:app` và CLI đọc; ghi web bằng browse-open | Notion integration token cho gateway; phiên browser công ty cho ghi | Một bot chức năng có hai đường đọc/ghi; không cần tạo MCP server chỉ để giống các repo khác |
| MIS | MCP JSON-RPC stdio `mis_matrix`, 49 định nghĩa tool; CLI chung registry | Bearer token, REST API; phục hồi auth từ phiên CDP đang mở | Giao diện dễ tiếp nhận; phải bật read-only rõ ràng cho luồng đọc và tách quyền ghi/AI endpoint |

Đây là bản đồ code, không phải kết quả handshake MCP, API test hoặc đăng nhập.

## Webex

**Cơ chế hiện có.** `AGENTS.md` chọn playbook, lazy-load context và hỗ trợ MCP hoặc CLI. Core nằm trong `tools/webex_oauth.py`, `webex_kms.py`, `webex_rest.py`; `mcp/webex_web_mcp.py` là giao diện. Bộ chọn backend ưu tiên REST khi OAuth đã cấu hình, có lựa chọn CDP. CLI đăng ký 9 hàm và gọi trực tiếp hàm tương ứng; không có một bản logic riêng cho mỗi runtime. Bằng chứng: [webex-agent/AGENTS.md:18–33](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/AGENTS.md#L18-L33), [webex-agent/mcp/webex_web_mcp.py:189–200](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/mcp/webex_web_mcp.py#L189-L200), [webex-agent/mcp/webex_web_mcp.py:1716–1821](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/mcp/webex_web_mcp.py#L1716-L1821).

**Giữ nguyên.** Client OAuth/REST/KMS, phân loại freshness, tìm room/thread, tiêu chí phân biệt plaintext đã giải mã với metadata, quy trình soạn tin chỉ trả bản nháp. Các kỹ năng đã chia nghiệp vụ thay vì phụ thuộc tên model. Bằng chứng: [webex-agent/.agents/skills/webex-checkin/SKILL.md:13–41](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/.agents/skills/webex-checkin/SKILL.md#L13-L41), [webex-agent/.agents/skills/webex-support-draft/SKILL.md:13–30](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/.agents/skills/webex-support-draft/SKILL.md#L13-L30).

**Điểm cần điều chỉnh khi được duyệt.**

- Onboarding mặc định tìm/cấu hình `~/.gemini/config/mcp_config.json` và phụ thuộc `browse-open`. Đã có tham số chọn đường dẫn, vì vậy ưu tiên cấu hình đúng client thay vì viết lại transport. Không chạy `setup.py` như bước khảo sát: script có cài packages, lấy auth, ghi cấu hình và smoke test. [webex-agent/tools/webex_onboarding.py:1–14](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/tools/webex_onboarding.py#L1-L14), [webex-agent/tools/webex_onboarding.py:137–169](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/tools/webex_onboarding.py#L137-L169).
- Chỉ dẫn yêu cầu cho phép gửi, nhưng hàm `webex_send_message` nhận text/room rồi gọi transport, không nhận bằng chứng phê duyệt. Khi tích hợp, cần quyền công cụ phía runtime hoặc giới hạn công cụ được cấp cho luồng đọc; docstring không tự bảo vệ thao tác gửi. [webex-agent/mcp/webex_web_mcp.py:1660–1694](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/mcp/webex_web_mcp.py#L1660-L1694), [webex-agent/tools/webex_rest.py:1722–1757](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/tools/webex_rest.py#L1722-L1757).
- `context/`, `records/`, `.local/` không đi cùng clone. Cần xác định context tối thiểu và account/room được phép ở bước onboarding sau này; không tự chép credential hoặc dữ liệu từ workspace cũ. [webex-agent/.gitignore:28–52](https://github.com/ntai0404/webex-agent/blob/1557011109ff42002e6d26c11757eb774434e3d2/.gitignore#L28-L52).

**Phương án.** Hồ sơ bot Webex tham chiếu các workflow và entry hiện có. Gọi MCP nếu client đã cấu hình; CLI là lựa chọn có trong source khi có quyền shell và dependencies phù hợp. Hai đường đều chưa chạy trong khảo sát này.

## Zalo

**Cơ chế hiện có.** MCP/CLI điều phối 5 hàm status, list, get, search và sync. `get_messages(refresh=true)` đi vào DB-direct, không truyền quyền quét memory. Database nguồn được mở bằng `sqlite.OPEN_READONLY` và `PRAGMA query_only=ON`. Dữ liệu đọc được ghi vào kho riêng dưới `records/transcripts/zalo/`. Bằng chứng: [zalo-agent/tools/mcp/zalo-mcp.mjs:444–456](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/tools/mcp/zalo-mcp.mjs#L444-L456), [zalo-agent/tools/mcp/zalo-mcp.mjs:556–596](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/tools/mcp/zalo-mcp.mjs#L556-L596), [zalo-agent/tools/zalo/desktop-database.js:8–45](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/tools/zalo/desktop-database.js#L8-L45), [zalo-agent/tools/zalo/paths.js:6–46](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/tools/zalo/paths.js#L6-L46).

**Giữ nguyên.** Core normalize/store/FTS5/DB-direct, schema message, phân biệt local snapshot và Desktop vừa refresh, không gửi tin. “LIVE_REFRESHED” ở đây không chứng minh đủ lịch sử trên máy chủ. Không cần biến bot Zalo thành dịch vụ AI riêng. [zalo-agent/.agents/skills/zalo-checkin/SKILL.md:13–22](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/.agents/skills/zalo-checkin/SKILL.md#L13-L22), [zalo-agent/AGENTS.md:47–52](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/AGENTS.md#L47-L52).

**Điểm cần điều chỉnh khi được duyệt.**

- `context/domain-overview.md` dòng 7–9 vẫn mô tả CDP và giải mã trong app; README, skill check-in và source đã chuyển sang DB-direct. Đây là lệch tài liệu được xác nhận bằng đối chiếu source. Cần cập nhật context trước khi dùng nó làm đầu vào cho AGIS. [zalo-agent/context/domain-overview.md:5–19](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/context/domain-overview.md#L5-L19), [zalo-agent/README.md:28–40](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/README.md#L28-L40).
- `.agents/agents/coordinator.md` mô tả parent giữ kế hoạch và final reply, còn `AGENTS.md` nêu `define_subagent/invoke_subagent`. Khi là bot chức năng dưới AGIS, không kích hoạt các vai trò này thành tầng tổng thứ hai. Giữ workflow nghiệp vụ; cơ chế phân công agent là tùy chọn cần yêu cầu riêng. [zalo-agent/.agents/agents/coordinator.md:1–14](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/.agents/agents/coordinator.md#L1-L14), [zalo-agent/AGENTS.md:27–33](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/AGENTS.md#L27-L33).
- Core không khóa vào Codex, nhưng gắn với máy có Zalo Desktop và thư viện SQLite trong installation của app. `package.json` chỉ khai báo dotenv là dependency runtime, không thay thế yêu cầu Desktop/native module. Cần ghi rõ môi trường hỗ trợ và quyền đọc DB/key trong hồ sơ bot. [zalo-agent/tools/zalo/desktop-database.js:8–27](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/tools/zalo/desktop-database.js#L8-L27), [zalo-agent/package.json:28–35](https://github.com/ntai0404/zalo-agent/blob/70bc6c86f2797958901c26a8ca7f6830418c19bc/package.json#L28-L35).
- Repo chứa bản sao `browse-open` và `open-visible-chromium` cùng metadata riêng runtime. Không đưa chúng vào core AGIS hoặc nạp mọi skill browser chỉ vì clone repo. Đường DB-direct không cần bootstrap browser.

**Phương án.** Tiếp nhận Zalo như bot tra cứu/đồng bộ cục bộ. Giữ dữ liệu và key tại bot. Tách “đọc upstream” khỏi “ghi kho cục bộ”; quyền quét memory chỉ dành cho onboarding được yêu cầu, không suy ra từ quyền check-in.

## Messenger

**Cơ chế hiện có.** MCP gồm 6 tool. Live sync dùng `ZeroUIMessengerEngine`; agent phải chuẩn bị phiên Chrome trước. `EphemeralBrowserSession` kết nối CDP, đọc runtime Messenger và đóng toàn bộ browser tại endpoint khi kết thúc. Offline read ưu tiên vault nhưng một số nhánh có fallback service nếu cache không có. Bằng chứng: [messenger-agent/mcp/messenger_web_mcp.py:211–258](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/mcp/messenger_web_mcp.py#L211-L258), [messenger-agent/mcp/messenger_web_mcp.py:315–381](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/mcp/messenger_web_mcp.py#L315-L381), [messenger-agent/tools/ephemeral_browser.py:1–7](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/tools/ephemeral_browser.py#L1-L7), [messenger-agent/tools/ephemeral_browser.py:40–104](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/tools/ephemeral_browser.py#L40-L104).

**Giữ nguyên.** Engine LightSpeed/MPS, vault và checkpoint theo thread, schema message/thread, phân biệt dữ liệu cached với live và skill draft-only. Không di chuyển vault vào state tổng hoặc tạo cơ sở dữ liệu chung với Zalo/Webex. [messenger-agent/AGENTS.md:42–56](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/AGENTS.md#L42-L56), [messenger-agent/.agents/skills/messenger-checkin/SKILL.md:13–39](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/.agents/skills/messenger-checkin/SKILL.md#L13-L39).

**Điểm cần điều chỉnh khi được duyệt.**

- Không coi đây là cùng cơ chế CLI với Webex/MIS. Entry MCP chỉ gọi `mcp.run()`; các script CLI có tham số và đường thực thi riêng. Ví dụ CLI get_messages gọi `service.get_messages`, còn MCP có thêm nhánh vault/full_history. Chọn một đường chuẩn cho mỗi nhiệm vụ; chưa cần viết adapter để làm chúng giống nhau. [messenger-agent/mcp/messenger_web_mcp.py:414–415](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/mcp/messenger_web_mcp.py#L414-L415), [messenger-agent/tools/cli/get_messages.py:16–43](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/tools/cli/get_messages.py#L16-L43).
- Browser đóng bằng `Browser.close` có thể ảnh hưởng Webex CDP fallback, Notion hoặc MIS nếu dùng chung endpoint 4444 cùng lúc. Đây là rủi ro suy ra từ code, chưa tái hiện. Cần chốt phiên browser do ai sở hữu; vận hành tuần tự hoặc dùng endpoint/profile tách biệt đã được cho phép. Không xây scheduler/lock mới trong bước hiện tại.
- Hàm gửi có lời nhắc cho phép trong docstring, không có tham số approval và gọi service ngay. Cần giới hạn quyền công cụ cho task chỉ đọc như Webex. [messenger-agent/mcp/messenger_web_mcp.py:384–398](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/mcp/messenger_web_mcp.py#L384-L398).
- `requirements-messenger.txt` không khai báo trực tiếp `python-dotenv` hoặc `websocket-client`, trong khi code có import `dotenv` và `websocket`. Chưa kết luận cài sạch thất bại vì chưa cài và chưa phân tích toàn bộ dependency bắc cầu; cần kiểm tra packaging trước vận hành. [messenger-agent/tools/config.py:1–10](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/tools/config.py#L1-L10), [messenger-agent/tools/ephemeral_browser.py:46–54](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/tools/ephemeral_browser.py#L46-L54), [messenger-agent/requirements-messenger.txt:1–11](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/requirements-messenger.txt#L1-L11).
- `setup.py` chỉ tạo thư mục và kiểm tra CDP/vault, không tương đương quy trình cài/auth/MCP registration của Webex. Context và vault không nằm trong checkout. [messenger-agent/setup.py:17–48](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/setup.py#L17-L48), [messenger-agent/.gitignore:29–44](https://github.com/ntai0404/messenger-agent/blob/34ad616ef3deaac5e0cc2c48929541d830e65831/.gitignore#L29-L44).

**Phương án.** Bot Messenger giữ MCP hiện có và local vault. Workflow live phải công khai cả bước chuẩn bị browser và side effect đóng browser; không khai báo sẵn sàng chỉ vì MCP entrypoint tồn tại.

## Notion

**Cơ chế hiện có.** Code có các lớp transport httpx, service Notion, normalization, domain timesheet và FastAPI routes. Gateway chỉ cung cấp đọc; POST search/query là truy vấn, không phải thao tác ghi dữ liệu. `mcp/` chỉ chứa hướng dẫn chọn công cụ, không chứa MCP server. Ghi Notion qua `browse-open` theo playbook. [notion-agent/docs/WORKSPACE_STRUCTURE.md:1–16](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/docs/WORKSPACE_STRUCTURE.md#L1-L16), [notion-agent/app/main.py:22–38](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/app/main.py#L22-L38), [notion-agent/app/api/routes/notion.py:62–123](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/app/api/routes/notion.py#L62-L123), [notion-agent/mcp/README.md:3–18](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/mcp/README.md#L3-L18).

**Giữ nguyên.** Gateway đọc, phân trang/normalization, adapter timesheet và CLI export. Giữ quy trình xác minh row ID, hai đầu thời gian và kiểm tra đã lưu trước retry. Không thêm endpoint ghi chỉ để làm giống MIS. [notion-agent/app/notion/client.py:25–38](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/app/notion/client.py#L25-L38), [notion-agent/.agents/playbooks/edit-notion.md:1–7](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/.agents/playbooks/edit-notion.md#L1-L7), [notion-agent/.agents/skills/verify-evidence/SKILL.md:1–5](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/.agents/skills/verify-evidence/SKILL.md#L1-L5).

**Điểm cần điều chỉnh khi được duyệt.**

- Hồ sơ bot phải tách quyền đọc qua integration token và quyền ghi qua browser công ty; có quyền một đường không chứng minh quyền đường kia. Nội dung “phiên Gemini”, plugin và đường `.local/browse-open` là ghi chú môi trường, không phải cam kết cho mọi runtime. [notion-agent/mcp/README.md:5–20](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/mcp/README.md#L5-L20).
- Handbook MIS → Notion hiện hướng dẫn tra MIS trực tiếp. Trong AGIS, tầng tổng nên lấy kết quả đã có nguồn từ bot MIS rồi bàn giao cho bot Notion; không để bot Notion tự nắm vai trò điều phối các bot khác. Giữ mapping task/link/ngày/giờ và kiểm tra row. [notion-agent/docs/handbook/notion-timesheet.md:3–8](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/docs/handbook/notion-timesheet.md#L3-L8).
- `context/NOTION.md` và context cá nhân không có trong clone. Các ví dụ ngày, ca làm và dự án trong handbook phải được coi là quy ước lịch sử, không tự áp vào kỳ mới. [notion-agent/AGENTS.md:14–20](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/AGENTS.md#L14-L20), [notion-agent/.gitignore:14–18](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/.gitignore#L14-L18).
- Config gateway nạp `.env` tương đối với working directory, khác các bot tự suy root từ file. Khi cấu hình lệnh phải nêu cwd là repo Notion hoặc cung cấp environment rõ ràng. API key chỉ được yêu cầu khi có `APP_API_KEY`; không tự công khai gateway. [notion-agent/app/core/config.py:7–28](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/app/core/config.py#L7-L28), [notion-agent/app/core/security.py:6–10](https://github.com/ntai0404/notion-agent/blob/5707a3b11658ece841b4e71df5661aef1fe7ec32/app/core/security.py#L6-L10).

**Phương án.** Một bot Notion với hai năng lực đọc và ghi đã phân quyền. Dùng HTTP/CLI hiện có cho đọc; dùng browser workflow cho ghi khi người dùng yêu cầu. Chưa có lý do xây MCP wrapper mới.

## MIS

**Cơ chế hiện có.** MCP stdio và CLI dùng chung `createToolRegistry`. Đếm tĩnh thấy 49 lời gọi định nghĩa tool; tài liệu phân loại 31 read và 18 write. Dispatcher trả `ok/tool/data` hoặc lỗi với `isError`. Auth dùng token trong environment/`.env.mis`, có phục hồi từ phiên Chrome đang mở, không tự mở Chrome trong silent recovery. [mis.oanhcuongdo-intergartion/src/mcp-server.mjs:9–85](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/mcp-server.mjs#L9-L85), [mis.oanhcuongdo-intergartion/src/mcp-server.mjs:135–150](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/mcp-server.mjs#L135-L150), [mis.oanhcuongdo-intergartion/src/auth-manager.mjs:69–80](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/auth-manager.mjs#L69-L80), [mis.oanhcuongdo-intergartion/AGENTS.md:49–53](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/AGENTS.md#L49-L53).

**Giữ nguyên.** Client, auth manager, registry, task/history views và collector tạo snapshot có nguồn. Tách sự kiện thực tế khỏi deadline, trạng thái hiện tại khỏi lịch sử là phù hợp với review của AGIS. [mis.oanhcuongdo-intergartion/src/mcp-server.mjs:34–40](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/mcp-server.mjs#L34-L40), [mis.oanhcuongdo-intergartion/.agents/skills/mis-account-collector/SKILL.md:13–24](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/.agents/skills/mis-account-collector/SKILL.md#L13-L24).

**Điểm cần điều chỉnh khi được duyệt.**

- `MIS_READ_ONLY` chưa được đặt thì `readOnly` là false. Client chỉ chặn non-GET khi cờ bật; metadata `readOnlyHint` không tự là cơ chế cấp quyền. Cấu hình luồng đọc cần bật cờ rõ ràng. [mis.oanhcuongdo-intergartion/src/config.mjs:35–48](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/config.mjs#L35-L48), [mis.oanhcuongdo-intergartion/src/client.mjs:45–51](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/client.mjs#L45-L51), [mis.oanhcuongdo-intergartion/src/tools.mjs:663–672](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/tools.mjs#L663-L672).
- Registry có `mis_raw_api`, thao tác ghi và endpoint AI như `mis_ai_suggest_task`. Không cấp toàn bộ chúng chỉ vì tích hợp bot đọc task. Endpoint AI của dịch vụ MIS cũng cần phạm vi được phép riêng; khảo sát này không gọi chúng. [mis.oanhcuongdo-intergartion/src/tools.mjs:635–660](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/tools.mjs#L635-L660).
- Onboarding tìm/cấu hình `.gemini`, có thể cài browse-open và ghi cấu hình. Tách lựa chọn client ở cấu hình native được duyệt; core nghiệp vụ không cần viết lại. [mis.oanhcuongdo-intergartion/src/onboarding.mjs:63–93](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/onboarding.mjs#L63-L93), [mis.oanhcuongdo-intergartion/src/onboarding.mjs:154–168](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/onboarding.mjs#L154-L168).
- GET-only mô tả truy cập MIS, không có nghĩa không ghi file: collector ghi exports và auth recovery có thể cập nhật token cục bộ. Hồ sơ bot phải khai báo các output/side effect này. Context và exports không được clone. [mis.oanhcuongdo-intergartion/.agents/skills/mis-account-collector/SKILL.md:13–17](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/.agents/skills/mis-account-collector/SKILL.md#L13-L17), [mis.oanhcuongdo-intergartion/src/config.mjs:55–71](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/src/config.mjs#L55-L71), [mis.oanhcuongdo-intergartion/.gitignore:14–23](https://github.com/ntai0404/mis.oanhcuongdo-intergartion/blob/fbc6f80d519e8f30b18331fd3545a06e7deb25f3/.gitignore#L14-L23).

**Phương án.** Bot MIS đọc task/history qua MCP hoặc CLI hiện có, cấu hình read-only cho luồng khảo sát/tổng hợp. Luồng thay đổi task là quyền riêng theo đối tượng và payload. Kết quả đưa về AGIS kèm ngày, nguồn, phạm vi và artifact nếu có.

## Các điểm chung cần chốt trước tích hợp

| Điểm | Bằng chứng | Điều chỉnh tối thiểu đề xuất |
| --- | --- | --- |
| Năm tên skill `verify-evidence` trùng nhau | Inventory thấy một file trong mỗi repo | Không copy/mount tất cả vào cùng namespace; đọc theo đường dẫn bot. Chỉ đổi tên native entry nếu thật sự cần discovery toàn cục |
| Context không đầy đủ trong clone | Bốn repo không có file context tracked; Zalo chỉ có ba file context tracked | Bổ sung context tối thiểu không chứa secret khi onboarding; không lấy source clone làm chứng cứ đã có account/data |
| Quyền và cách nạp chỉ dẫn còn phụ thuộc client | Các AGENTS dùng lazy schema `<appDataDir>`, `read_file`, slash skill; setup Webex/MIS mặc định `.gemini`; Zalo role specs dùng API subagent | Hồ sơ chức năng trung lập; cách auto-load/MCP registration để ở cấu hình runtime, xác minh theo từng môi trường |
| Nhiều “parent coordinator” nếu nạp toàn bộ | Zalo coordinator và routing toàn workspace của các bot | AGIS giữ điều phối tổng; chọn playbook nghiệp vụ từng bot, không thay vai trò tổng bằng bootstrap con |
| Dữ liệu/side effect khác nhau | Zalo/Messenger ghi vault; MIS ghi exports/auth; Notion ghi web; Webex download/cache | Ghi phạm vi đọc ngoài, ghi local, ghi ngoài, browser lifecycle riêng cho từng capability |
| Kết quả không có cùng schema | Webex trả dict/list với freshness; Messenger list/dict; MIS `ok/data/error`; Zalo `status/source`; Notion HTTP | Giữ kết quả native; tầng tổng tổng hợp brief ID, nguồn, thời gian, coverage, artifact, lỗi và phần chưa kiểm tra. Chưa cần một result SDK |
| Browser có thể bị dùng chung | Messenger đóng browser endpoint; Webex/MIS mặc định CDP 4444; Notion chọn profile/endpoint | Chốt ownership và thứ tự sử dụng ở workflow. Không tự dựng orchestration service |

### Ranh giới source khảo sát với core AGIS

`survey/` bị loại khỏi Git AGIS bằng `.git/info/exclude` tại máy. Đây chỉ là bảo vệ version control, không phải ranh giới khám phá file cho agent hoặc script.

Bộ kiểm tra hiện tại của AGIS dùng `root.rglob("*.md")`, chỉ bỏ `.git`, còn test copy toàn root và chỉ bỏ `.git`/`__pycache__`. Vì vậy thêm checkout bên dưới AGIS có thể khiến checker quét nhầm bot, báo trùng skill/link context; test có thể sao chép cả source khảo sát. Đã xác minh logic bằng đọc source, **chưa chạy checker/tests sau clone**, không gán kết quả FAIL như thể đã chạy. Bằng chứng: [AGIS/scripts/check_workspace.py:27–56](https://github.com/ntai0404/AGIS/blob/042d19d0a49c7c804f874bc9e41fb6df4859dacb/scripts/check_workspace.py#L27-L56), [AGIS/tests/test_workspace.py:17–23](https://github.com/ntai0404/AGIS/blob/042d19d0a49c7c804f874bc9e41fb6df4859dacb/tests/test_workspace.py#L17-L23).

Nếu duyệt bước tiếp theo, cần giới hạn discovery/validation ở file core hoặc loại checkout ngoài core một cách rõ ràng. Không sửa checker trong đợt này vì phạm vi cấm sửa source. Cũng chưa có submodule, vendor vào core, registry bot hay cấu hình MCP mới.

## Phương án tích hợp để người dùng quyết định

Giữ năm repo riêng với revision rõ ràng. Trong giai đoạn sau, tạo hồ sơ chức năng trong `bots/` theo tiêu chuẩn AGIS, tham chiếu repo, workflow, giao diện gọi, cwd, cấu hình cần thiết, phạm vi quyền và cách kiểm chứng. Không chép source/core policy vào năm bản khác nhau.

AGIS tiếp nhận yêu cầu, chọn bot chức năng và gọi công cụ được cấp. Bot trả dữ liệu/kết quả; AGIS review và cập nhật state tổng. Với MIS → Notion, AGIS bàn giao dữ liệu MIS có nguồn cho Notion thay vì để bot Notion tự điều phối một hệ thống con.

Đề xuất thứ tự sau khi được duyệt: hoàn chỉnh hồ sơ và giới hạn read-only của MIS/Webex; sửa lệch tài liệu và chốt máy vận hành Zalo; chốt browser lifecycle cho Messenger và Notion trước khi thử luồng dùng chung. Thứ tự này dựa trên độ rõ của interface source, không phải kết quả đánh giá runtime.

Các quyết định cần review là chấp nhận ranh giới bot chức năng nói trên; chọn các capability đầu tiên cần tích hợp; và cho phép riêng một đợt thiết lập/kiểm thử runtime sau này. Chưa thực hiện các bước đó.

## Trạng thái kiểm chứng

| Hạng mục | Trạng thái | Phạm vi |
| --- | --- | --- |
| Clone đúng năm repo, ghi commit và cây source | VERIFIED | Git metadata và inventory 295 file |
| Đường bootstrap, skill/context, call path và auth được dẫn trong báo cáo | VERIFIED | Đọc tĩnh tại revision đã ghi |
| Giữ nguyên source checkout | VERIFIED | Git diff/status và hash đối chiếu sau khảo sát |
| Tính đồng nhất và phương án tích hợp | ĐỀ XUẤT | Suy luận kiến trúc có dẫn nguồn; chưa triển khai |
| Dependencies, server startup, MCP handshake, CLI behavior | NOT_TESTED | Không cài, import module hoặc chạy entrypoint |
| Đăng nhập, nội dung dữ liệu, gửi/ghi thật, browser concurrency | NOT_TESTED | Không kết nối dịch vụ/bot |
| Kiểm thử các runtime AI | NOT_TESTED | Không gọi AI khác |
| Tích hợp vào AGIS | NOT_TESTED | Roster vẫn rỗng |

Không có lỗi runtime nào được quan sát để gán FAIL hoặc BLOCKED. Các điều kiện thiếu trong clone là điều kiện cần chuẩn bị, không phải lỗi kết nối đã kiểm thử. Các tuyên bố PASS, “đã verified”, số bản ghi hoặc phiên bản trong tài liệu repo là bằng chứng lịch sử do repo ghi, không được tái xác minh ở đây.

Trong bước khảo sát chỉ tạo `survey/` và thêm quy tắc ignore cục bộ. Theo yêu cầu xuất bản tiếp theo của người dùng, báo cáo, cây source và inventory được chuyển sang `docs/bot-survey/` để commit lên AGIS. Các bản clone vẫn ở `survey/repositories/`, bị loại khỏi Git AGIS và không được xuất bản. Source bot, dependencies, cấu hình runtime, state và roster AGIS giữ nguyên.
