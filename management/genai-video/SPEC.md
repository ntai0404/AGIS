# genai-video · AS-IS V0.2 và ứng viên V0.2.1

## Tổng quan sản phẩm

**Đang vận hành theo yêu cầu từ 17/12/2026.** Người dùng mô tả video. Agent sản xuất và kiểm tra media tại workspace, có thể phối hợp với người dựng hoặc tác nhân phụ. Cách làm mặc định là V0.2. V0.1 còn hoạt động riêng cho motion graphics GiveMotion. Không có dịch vụ nền nhận prompt. Chỉ phát triển khi có nhu cầu hoặc sự cố thực tế.

Đối chiếu từ mốc đăng ký `ca1a793` đến [source đã nghiệm thu](https://github.com/ntai0404/genai-video/tree/adce80b), sau đó [bàn giao tài liệu](https://github.com/ntai0404/genai-video/tree/b75f61e9f5c2dd0ddad44cc91a2d2cf5f71e261e). Lần bàn giao chỉ đổi README.md và AGENTS.md ở repo sản phẩm. Các đường dẫn mã dưới đây tính từ gốc repo đó. [Quy trình agent](https://github.com/ntai0404/genai-video/blob/b75f61e9f5c2dd0ddad44cc91a2d2cf5f71e261e/AGENTS.md) và [README](https://github.com/ntai0404/genai-video/blob/b75f61e9f5c2dd0ddad44cc91a2d2cf5f71e261e/README.md) là điểm vào vận hành. SPEC này mô tả hành vi hiện có, kể cả khác biệt giữa quy ước thao tác và kiểm tra bằng mã.

**18/12/2026 · V0.2.1 chưa được đưa vào vận hành.** Workspace kiểm thử đang ở nhánh [fix/v0.2.1-source-grounding](https://github.com/ntai0404/genai-video/tree/3bb3d86c06dbdc42ce87545012a6fef7554630a4), tách khỏi main tại b75f61e. [Quy trình ứng viên](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/AGENTS.md) và [nghiệm thu](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/FIX-0.2.1.md) áp dụng cho nhánh này. Bản đang chạy trên main có thể duyệt nội dung sai xuất xứ. Không tái giao phim lỗi bằng phê duyệt cũ. Các đoạn ghi “Ứng viên” bên dưới chỉ mô tả mã đã chạy trên nhánh sửa lỗi.

## Kiến trúc, công nghệ và cấu trúc source code

```text
Người dùng → agent đọc AGENTS.md, brief, quyền và tiêu chí giao
              ├─ nếu có quyền → AI native, người dựng, nguồn media, agent phụ
              │                  └─ ảnh, take, clip, mã theo shot → chủ dựng
              ├─ V0.2 → v2/skills → nguồn và tài nguyên trong runs/v2/
              │          ├─ tùy chọn take.py → Piper local → WAV
              │          ├─ score.py của từng phim → sound.py → mix, cue, SRT
              │          └─ studio.py ↔ contracts.py → preview → duyệt của agent
              │                 → scene.py → frame RGB → FFmpeg → master
              │                 → ffprobe, OpenCV, SciPy và duyệt nghệ thuật
              │                 → gói v2/jobs/ → đường dẫn cho người dùng
              ├─ Ứng viên V0.2.1 → phân loại → nguồn và quyền → kiểm theo shot
              │          → giải mã master → so bản chuẩn → phiếu quyết định → gate
              └─ V0.1 → CLI hoặc Author → pipeline → GiveMotion, Chrome,
                         FFmpeg, ffprobe → runs/<job>/revision-*/output.mp4
```

```text
AGENTS.md, README.md     chọn phiên bản, thao tác và điểm dừng
v2/skills/               8 tài liệu thao tác, đọc tại chỗ
v2/contracts.py          hợp đồng, biên thời gian, helper quyền và sửa
v2/studio.py             đường dựng local, kiểm chứng và đóng gói
v2/grounding.py          ứng viên, nhập và so tư liệu với master
v2/evidence-0.2.1/       ứng viên, kết quả kiểm thử và hash đã công khai
v2/take.py, sound.py     lấy giọng tùy chọn, mix và đo âm thanh
v2/example/              mẫu tài liệu để kiểm hợp đồng
v2/jobs/                 gói có nguồn, công cụ, media và duyệt riêng
v2/*check.py, test_*.py  đối chiếu nghiệm thu và kiểm thử
runs/                    trạng thái ghi local, model, job và scratch
src/, test/, examples/   TypeScript, test và tác giả mẫu V0.1
survey/, integrated/, studies/, artifacts/   mẫu và bằng chứng lịch sử
.kiro/specs/             hồ sơ yêu cầu, thiết kế và task từng phiên bản
```

Chủ dựng quản lý brief và hợp nhất shot. Mỗi biến thể có một thư mục đang làm. Hợp đồng tệp cho phép chuyển giữa công cụ. Đường Python đóng gói sẵn có yêu cầu riêng về frame và encoder. Agent chịu trách nhiệm tích hợp nguồn ngoài và kiểm kết quả. AGIS giữ tài liệu quản lý riêng, không phải tiến trình thực thi hay kho media.

## Chức năng và luồng nghiệp vụ

### GENAI-01 — Định vị workspace trong AGIS

- **Điểm vào và đầu vào.** Tên genai-video tại AGIS hoặc mở trực tiếp repo sản phẩm.
- **Xử lý và quy tắc.** Vào `projects/genai-video/`, kiểm Git riêng và hướng dẫn native. Mặc định V0.2. V0.1 theo yêu cầu hoặc khi đã chọn đủ profile cũ. Tiếp quản đơn thuần chỉ kiểm môi trường và gói. Ứng viên yêu cầu kiểm tra nhánh và chỉ dùng cho nghiệm thu khi còn tiêu chí bị chặn.
- **Đầu ra và tác động.** Xác định workspace, phiên bản và tài liệu thực thi. Không tự tạo demo, thay SPEC phát triển hay đăng sản phẩm.
- **Nguồn.** [AGIS](../../AGENTS.md), README.md và AGENTS.md của sản phẩm.

### GENAI-02 — Phân tích yêu cầu và chọn đường dựng

- **Điểm vào và đầu vào.** Prompt nguyên văn, đối tượng, kênh, nguồn được phép, ngân sách, tiêu chí cần và cấm. Skill 01-discover, 02-brief.
- **Xử lý và quy tắc.** Agent xét chất lượng, quyền, phí và mẫu có thật, ưu tiên năng lực native phù hợp. Quota ẩn ghi UNKNOWN. Helper `route` ưu tiên native đã VERIFIED PASS, bỏ đường ngoài quyền, trả phí, hết quota và yêu cầu mở rộng. Không có đường thì báo BLOCKED. CLI không tự gọi helper chọn đường. Agent dừng khi cần đổi điều kiện bắt buộc. Ứng viên phân biệt authentic, supplied, citation, creative theo từng lần dùng. Agent tự tìm nguồn hợp lệ và xác minh bản chuẩn. Lệnh grounding.py nhận loại, đường dẫn hoặc HTTPS công khai trực tiếp, đích mới và hash tùy chọn. Cách khác có thể nhập tệp đã lấy hợp lệ. Sai hash, HTML giả media hoặc giải mã hỏng thì dừng. Không sinh thay thế. Tải được vẫn chưa cấp quyền.
- **Đầu ra và tác động.** Agent soạn settings.json và nguồn riêng, ghi lựa chọn, lý do và các thử nghiệm. Không tự động gọi model qua CLI. Bước preview vật hóa brief và nhật ký. Ứng viên có thể tạo tệp nguồn và trả hash, thời điểm, kết quả đọc hoặc giải mã, clearance NOT_TESTED.
- **Nguồn.** `v2/skills/01-discover/SKILL.md`, `02-brief/SKILL.md`, `v2/contracts.py` route, permitted, `v2/studio.py` config_docs, attempt. Ứng viên dùng [grounding.py](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/grounding.py) acquire và inspect_source.

### GENAI-03 — Phân cảnh, tài nguyên và duyệt nháp

- **Điểm vào và đầu vào.** Skill 03-board, 04-shot. Từ thư mục biến thể gọi `studio.py preview` với settings.json, storyboard.md, scene.py và asset đã kiểm. Mặc định revision r1, variant main, job theo tên thư mục.
- **Xử lý và quy tắc.** Băm tệp, kiểm quyền internal, tính N bằng tick từ thời lượng và FPS hữu tỉ, làm tròn nửa lên. Mặc định một shot [0,N), có thể thêm cuts, lớp và cue. Probe encoder, nạp module Python do agent duyệt, gọi frame ở các biên, giữa và inspect. Kiểm hợp đồng, sao công cụ và skill. Agent xem hình và nghe nháp nếu có rồi gọi `approve` kèm phát hiện thật. Snapshot sai hoặc nhận xét quá ngắn bị từ chối trên main. Ứng viên cần khai báo từng tệp trong rights, quan hệ cha, phạm vi, phép biến đổi, quyền kèm tệp, ánh xạ required vào grounding và shotAssets. Chặn khi thiếu hoặc chưa xác minh. Phiếu preview-review.json gắn snapshot, mặc định BLOCKED. approve đọc quyết định, mức chứng cứ và quan sát. Không suy PASS từ câu chữ.
- **Đầu ra và tác động.** Ghi brief, asset-manifest, timeline, capability-log, shot, probe.mp4, preview.jpg và preview.json. Chạy lại preview đặt PENDING. Dừng nếu chưa được duyệt. Có thể còn tệp trung gian nếu lỗi.
- **Nguồn.** `v2/studio.py` assets, preview, probe, production, frame, samples, snapshot, approve, check_preview. `v2/contracts.py` local, tick, validate. Ứng viên thêm [permitted, grounding](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/contracts.py) và [decision](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/studio.py).

### GENAI-04 — Tạo thoại, trộn tiếng và đặt phụ đề

- **Điểm vào và đầu vào.** Skill 05-audio, take được phép hoặc `v2/take.py` với lines.json. Đường có thoại đầy đủ dùng score.py do tác giả từng job viết.
- **Xử lý và quy tắc.** Piper kiểm hash ONNX và cấu hình, tổng hợp local, cắt khoảng lặng biên và đổi tốc độ theo take. Không ghi đè WAV có sẵn. Agent nghe từng câu. Ứng viên yêu cầu xác minh bản thu bắt buộc riêng, bỏ tự gán nguồn Piper khi mix, giữ metadata đã khai báo và chỉ nhập voice.json khi có. Hàm mix dùng PCM mono 48 kHz, đặt lời theo sample, kiểm chồng tiếng, giảm nhạc dưới giọng. Scene chủ động gọi typeset. Không tự bật TTS khi phim im lặng. Nhạc đơn, phụ đề riêng và nguồn khác cần cấu hình phù hợp thay vì dùng nguyên mix mẫu.
- **Đầu ra và tác động.** WAV từng take, voice.json, speech.wav, bgm.wav, sfx.wav, mix.wav, vi.srt, font.json và cập nhật settings.json tùy luồng. WAV đã ghim phát lại không cần tải model.
- **Nguồn.** `v2/take.py` lệnh cấp module, `v2/sound.py` pcm, write, mix, typeset, subtitles. [Phim có thoại](https://github.com/ntai0404/genai-video/tree/adce80b/v2/jobs/moon/revisions/r2/variants/main) gồm lines.json, score.py và scene.py.

### GENAI-05 — Render và quản lý chỉnh sửa

- **Điểm vào và đầu vào.** Skill 06-revision. `studio.py render` sau duyệt nháp. Đối số tùy chọn là thư mục làm việc cũ còn visual.mp4 và revision.json.
- **Xử lý và quy tắc.** Kiểm snapshot, hợp đồng, phiên bản công cụ và fingerprint. Mặc định gọi scene.frame cho từng frame rồi mã hóa. Khi chỉ định tái dùng, so khóa hình và hash luồng cũ, sai thì dừng. Ghép mix.wav khi profile có tiếng. Chặn nếu đầu vào đổi. Agent quản lý revision mới, ngân sách và cập nhật quan hệ cue ngoài CLI.
- **Đầu ra và tác động.** visual.mp4, candidate.mp4 rồi master.mp4 và revision.json ở REVIEW. Có manifest thì render bị chặn. Trên main không áp dụng cho mọi lệnh ghi. Ứng viên chặn lệnh ghi của CLI trong gói đã có manifest, ghim cả phiếu nháp và công cụ so nguồn. Luôn sửa ở thư mục mới.
- **Nguồn.** `v2/studio.py` inputs, fingerprint, visual_key, match_tools, encoder, render. `v2/contracts.py` revision. `v2/revision-A.json` lưu ví dụ thay cue.

### GENAI-06 — Kiểm kỹ thuật và duyệt nghệ thuật

- **Điểm vào và đầu vào.** Skill 07-qa. `studio.py qa` trên master hiện tại, sau đó agent xem nghe và gọi `review` với observations.json nếu đạt trên main. Ứng viên dùng review-form.json để điền observations.json và ghi cả quyết định từ chối.
- **Xử lý và quy tắc.** So fingerprint và hash, giải mã bằng FFmpeg, đo stream, FPS, kích thước, thời lượng và bitrate. OpenCV đọc frame, tìm đen và đứng theo khai báo. Khi áp dụng, đo âm lượng, đỉnh thật, lệch bằng tương quan, đối chiếu cue, phụ đề, font và pixel miệng. Người duyệt phải ghi nhận xét từng shot theo thứ tự, gồm cả lớp, thêm nhận xét nghe nếu có tiếng. Ứng viên so vùng trên từng frame đã khai với ảnh gốc, glyph chữ hoặc clip cùng FPS. Đo tương quan với bản ghi gốc theo cửa sổ có tiếng 200 ms và cue 48 kHz. Agent kiểm riêng nhận diện, ý nghĩa và các điều kiện trong lời, chữ, hình.
- **Đầu ra và tác động.** technical.json, frames.jpg tách khỏi artistic.md và approval.json. Trong qa, thiếu tệp hoặc import lúc đo ghi NOT_TESTED và BLOCKED, lỗi khác ghi VERIFIED và FAIL rồi ném lỗi. review tạo bản duyệt PASS khi đủ điều kiện hình thức. Trên main, khi chưa đạt thì ghi lỗi ngoài review. Ứng viên yêu cầu quyết định PASS, FAIL hoặc BLOCKED và evidenceLevel riêng cho từng mục, gồm brief, shot, required, tiêu chí thêm, tiếng và phụ đề khi có. Mặc định chặn, thiếu nhận xét hoặc mẫu x không hợp lệ. Chỉ đủ VERIFIED PASS mới ghi approval PASS. Phiếu gắn mốc, hash nguồn khi áp dụng, hash master, revision, báo cáo kỹ thuật và bản ghi render.
- **Nguồn.** `v2/studio.py` current, qa, measure, decoded, judge, gate. `v2/sound.py` inspect, lag, check_mouth. Ứng viên thêm `v2/grounding.py` compare, visual, audio và `v2/studio.py` form, decision, artistic, technical.

### GENAI-07 — Giao gói, xác minh và mở lại

- **Điểm vào và đầu vào.** Skill 08-deliver. `studio.py deliver` với tên đích mới và các thư mục biến thể còn lại nếu có. `verify` chạy trong từng gói.
- **Xử lý và quy tắc.** So công cụ, phê duyệt, quyền, danh sách biến thể, job và revision, cấm trùng variant. Chép nguồn đã khai báo, công cụ, báo cáo và master vào đích tạm, kiểm kê SHA-256 rồi đổi tên khi đủ bộ. Lỗi có thể để lại .pending. Verify kiểm file và hợp đồng. Gọi riêng gate để kiểm ràng buộc duyệt. Ứng viên có lệnh gate, đối chiếu lại quyền, phép đo nguồn từ master và hash báo cáo, phiếu, khung mẫu và công cụ trên cả thư mục làm việc và bản sao trước đổi tên. Gói schema 1 đọc bằng verify không được phê duyệt bằng gate mới.
- **Đầu ra và tác động.** `v2/jobs/<gói>/revisions/<revision>/variants/<variant>/` gồm manifest.json và master.mp4. Trả đường dẫn cho người dùng. Chưa tự push, gửi đi hoặc cấp quyền phân phối. Tái dựng trong thư mục khác, không sửa gói gốc.
- **Nguồn.** `v2/studio.py` deliver, gate, verify, inventory. `v2/restore.md`, `v2/test_variants.py`.

### GENAI-08 — Tạo và chỉnh sửa bản dựng V0.1

- **Điểm vào và đầu vào.** Lệnh `npm run video --` hoặc `node dist/src/cli.js` chọn start, preview, edit cùng đường dẫn job. Prompt từ 10 đến 500 ký tự. Agent viết draft.json cho 3–10 cảnh, tổng 15–30 giây.
- **Xử lý và quy tắc.** start tạo prompt.txt độc quyền. preview tạo script, storyboard và HTML nội tuyến, kiểm phụ thuộc, Check và Snapshot. edit chỉ từ trạng thái edit, cần lý do và thay đổi có mục tiêu. Thiếu mẫu có thể giữ draft, thêm mốc giữa cảnh và dùng lại Check nếu HTML và hash hợp lệ. Giới hạn Check 5, Snapshot 3, Review 3, tổng 11.
- **Đầu ra và tác động.** Thư mục revision, state.json, edit-log.md, ảnh và mốc duyệt. CLI xuất JSON khi thành công, exit 2 nếu cần sửa và 1 nếu lỗi. Giữ vị trí job vì có đường dẫn tuyệt đối.
- **Nguồn.** `package.json` scripts.video, `src/cli.ts`, `src/pipeline.ts` pipeline, `src/script-generator.ts` validatePrompt, generateScript, `src/storyboard-builder.ts` buildStoryboard, `src/source-generator.ts` generateSource, `src/check-validator.ts` check, `src/snapshot-preview.ts` snapshot và `src/edit-loop.ts` charge.

### GENAI-09 — Duyệt và xuất MP4 V0.1

- **Điểm vào và đầu vào.** review nhận đường dẫn JSON bằng chứng của revision hiện hành. render chỉ từ approved.
- **Xử lý và quy tắc.** Kiểm đúng revision, mốc theo từng cảnh, khái niệm và timing. Cần điểm từ 75, nội dung bắt buộc đạt và mọi nhận xét đạt. Nếu thiếu thì sửa hoặc dừng theo ngân sách. Xác minh dấu duyệt trước render. Không ghi đè output.mp4. Đo metadata H.264 không tiếng, 1920×1080, 30±1 fps, 15–30 giây và sai lệch tối đa 0,5 giây so với storyboard, kích thước lớn hơn 100000 và nhỏ hơn 50000000 byte.
- **Đầu ra và tác động.** review.json, output.mp4, verify.json, trạng thái done khi thành công. Lỗi trong render hoặc verify chuyển halt, tệp có thể đã tồn tại.
- **Nguồn.** `src/pipeline.ts` pipeline, `src/review-qa.ts` review, score, `src/renderer.ts` render, `src/post-verify.ts` verify và measure.

### GENAI-10 — Tích hợp V0.1 qua Author

- **Điểm vào và đầu vào.** Bên tích hợp cung cấp Author.draft và Author.inspect, gọi PipelineController.execute(prompt, outputDir).
- **Xử lý và quy tắc.** Gọi lại pipeline theo phase, tự lấy mẫu bổ sung khi thiếu snapshot. Với lỗi khác gọi tác giả sửa, khi review gọi inspect và ghi bằng chứng rồi kiểm lại. Không có tác giả AI mặc định.
- **Đầu ra và tác động.** Dùng cùng thư mục job V0.1. Trả success kèm outputPath, metrics và số lượt hoặc success false kèm lỗi.
- **Nguồn.** `src/pipeline.ts` Author, PipelineController.execute, `src/process-runner.ts` execute, gm, `src/deps.ts` dependencies.

### GENAI-11 — Kiểm hợp đồng và đối chiếu nghiệm thu

- **Điểm vào và đầu vào.** Người vận hành dùng contracts.py với thư mục tài liệu, acceptance_check.py với lịch sử Git, các bài test offline hoặc hồi quy khi cần.
- **Xử lý và quy tắc.** Kiểm schemaVersion 1, ID, hash, quyền, đường dẫn, timeline và tham chiếu. Đối chiếu nghiệm thu kiểm pin, prompt, nguồn, master và duyệt từng phim. regress.py xuất commit cũ vào vùng riêng, kiểm diff rồi cài, build, test và render lặp theo npm nếu đủ điều kiện.
- **Đầu ra và tác động.** In số frame hoặc bằng chứng, dừng khi sai. Hồi quy tạo dữ liệu riêng trong runs và ghi log. Không cần render lặp để tiếp quản thông thường.
- **Nguồn.** `v2/contracts.py` load, validate, `v2/acceptance_check.py`, `v2/regress.py`, `v2/test_contracts.py`, `v2/test_gate.py`, `v2/test_rights.py`, `v2/negative.py`, `v2/test_variants.py`, `test/repeat.mjs`. Ứng viên có [test_grounding.py](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/test_grounding.py), audit_r1.py, media_check.py, test_media_sources.py và bộ đối chứng trong evidence-0.2.1.

## Kiến trúc dữ liệu và tích hợp

- **Trạng thái V0.2.** settings.json là cấu hình soạn nguồn của đường Python. brief.json, timeline.json, asset-manifest.json và capability-log.json là hợp đồng sau preview. Khóa chung jobId, revision, variantId. Shot dùng khoảng frame [in,out), cue ghi start/end theo sample tại rate tương ứng. Primary phủ toàn thời lượng trừ khoảng nghỉ khai báo. Hợp đồng kiểm liên kết, không tự giải nghĩa nội dung.
- **Ứng viên, schema 2.** [Hợp đồng](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/README.md#sources) tách kênh nhận, nguồn hình thành, định danh, edition, SHA-256, thời điểm, nguồn trích, publisher, ghi công, quyền và thao tác được phép. Bản dẫn xuất ghi cha và hash cha. Từng lần sử dụng bắt buộc có ID và shot. Tư liệu có frames, vùng hình hoặc cue, offset và đặc điểm cần giữ. Tìm kiếm do agent thực hiện, không gắn dịch vụ cụ thể.
- **Tính toàn vẹn.** Fingerprint dựa trên vai trò, tên tương đối và SHA-256 byte của đầu vào đã liệt kê. Phê duyệt gắn master và hai báo cáo. Manifest kiểm kê tệp trừ chính nó. Hash xác minh đúng bản đã duyệt, không bảo đảm tái sinh cùng byte trên máy khác. Phạm vi quyền trong gói là internal.
- **Tích hợp.** Người dựng hoặc agent gọi công cụ AI nếu khả dụng. Python, Pillow và OpenCV dựng hình local, FFmpeg/ffprobe mã hóa và giải mã, SciPy xử lý PCM. Cấu hình Piper dưới runs/vo không có trong Git. Cần kiểm lại sau khi đổi máy. V0.1 dùng TypeScript, Node.js 20+, GiveMotion 0.1.9 và Chrome. Trạng thái hai luồng độc lập. Không tự rơi về V0.1 khi thiếu công cụ V0.2.

## Vận hành và bằng chứng xác minh

- **VERIFIED, workstation Windows.** Đã kiểm Git riêng, 8 skill V0.2, đường CLI và các thư viện. GiveMotion doctor nhận Node 24.3.0, Chrome và FFmpeg 8.0.1, báo chưa cài skill GiveMotion riêng. CLI V0.1 dùng package local. Không cần cài skill này để đọc 8 skill của project.
- **VERIFIED, kiểm tiếp quản trên cùng máy.** Clone local độc lập với môi trường Python 3.11.9 mới, NumPy 1.26.4, Pillow 12.2.0, OpenCV 4.6.0, SciPy 1.15.3. Kiểm hợp đồng được 24 frame, ba test hợp đồng và hai test quyền đạt. Cả 8 gói qua verify và gate bằng công cụ đi kèm. Phiên agent không kế thừa hội thoại tự tra đúng V0.2 và giải mã trọn hai master chính. Phiên nhận ra thiếu phụ thuộc cho giọng mới. Sau khi cài riêng Piper 1.9.2 và onnxruntime 1.23.2, dùng lại model và config đã kiểm SHA-256, nạp Arial Bold và tổng hợp thành công một câu có sẵn trong RAM. Không tạo phim mới trong bàn giao.
- **VERIFIED, dữ liệu nghiệm thu có sẵn.** [M6](https://github.com/ntai0404/genai-video/blob/adce80b/v2/ACCEPTANCE.md) ghi Miếng vá trên trăng R2 dài 18 giây, 1280×720, 24 fps và AAC 48 kHz. Khe hẹp dài 15 giây, 720×1280, 30 fps và không tiếng. Xem trực tiếp hình theo mốc, nghe trọn tiếng, giải mã toàn bộ. [Hồi quy tại mốc nghiệm thu](https://github.com/ntai0404/genai-video/blob/adce80b/v2/M6-regression.txt) ghi V0.1 đạt 18 test và hai lượt cùng 24 giây, 1920×1080, 30 fps. Không chạy lại render khi bàn giao.
- **VERIFIED, khác biệt môi trường.** acceptance_check.py đạt trong workspace gốc. Clone sạch chặn ở pin .gitattributes. Có 21 tệp ngoài gói khác byte với pin sau khi thử đối chiếu blob Git. So sánh trực tiếp với bản gốc cho thấy khớp khi chuẩn hóa CRLF về LF. Giữ nguyên pin. Kiểm toàn vẹn gói độc lập không thay cho phép đối chiếu lịch sử này.

- **Ứng viên VERIFIED ngày 18/12/2026.** [Chín nhóm RCA](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/FIX-0.2.1.md) cho kết quả như kỳ vọng, gồm [từ chối R1](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/evidence-0.2.1/incident.json). [Bản bốn nguồn](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/evidence-0.2.1/technical.json) 100 frame, 4 giây, −24,15 LUFS, lệch 0 mẫu, kiểm hình theo mốc, nghe đủ tiếng và giao nội bộ. [Agent mới](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/evidence-0.2.1/independent.json) bắt đúng một khung lật ở frame 37 và kiểm lại sau sửa lỗi mẫu x. [Regression](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/evidence-0.2.1/tests.json) gồm kiểm thử hiện hành, bộ negative dùng công cụ lịch sử đã ghim và acceptance_check khôi phục xuống dòng theo mốc Windows. [V0.1](https://github.com/ntai0404/genai-video/blob/3bb3d86c06dbdc42ce87545012a6fef7554630a4/v2/evidence-0.2.1/baseline.txt) đạt 18 test, hai render 24 giây. Nhánh ứng viên chỉ loại thêm hai tài liệu bàn giao khi kiểm diff baseline.
- **Ứng viên BLOCKED phát hành.** Đã đối chiếu hai bản in và chuẩn bị lời, phụ đề, mix nháp cho R2. Chưa xác minh được quyền đưa ảnh vào video và kèm tệp nguồn. Chưa dựng hoặc duyệt master R2. Giữ chứng cứ gốc tại workspace.

## Giới hạn hệ thống

- Tự do lựa chọn công cụ ở cấp quy trình. studio.py đang dùng H.264 4:2:0 kích thước chẵn, một luồng hình và tối đa một luồng tiếng. Mẫu trộn yêu cầu cả ba stem khác câm, giả định Piper và font Arial Bold trên Windows. Cấu hình chỉ lời và phụ đề cần người dựng soạn phần trộn riêng, chưa có preset được nghiệm thu cho yêu cầu đó.
- Agent tự đánh giá chất lượng, tự kiểm đầu vào và quyền. Mặc định nguồn mới có thể ghi original project work và nhật ký có sẵn mục native authoring. Cần đối chiếu thực tế từng job. Helper chọn đường và kiểm ngân sách không chạy tự động cho mọi lệnh. Mã nguồn shot chạy trực tiếp, không có sandbox nội bộ. Không dùng đầu vào chưa tin cậy.
- **INFERRED** về khả năng chuyển môi trường tùy ý. **NOT_TESTED** cho sinh video native, hoạt hình 3D, lip-sync âm vị và chuyển động chân thực nâng cao. Đo miệng chỉ kiểm một vùng ảnh theo năng lượng stem. Không suy ra quyền thương mại, khả năng AI ở môi trường khác hay quota từ mẫu đã chạy.
- Ứng viên chỉ đo vùng xác định, ảnh đục giữ tỉ lệ, chữ Latin theo phép vẽ mẫu, clip cùng FPS và âm thanh có tín hiệu đối chiếu được. Agent phải tự kiểm tính đúng của brief, nội dung, chứng cứ quyền và phạm vi bao phủ. Mã không chứng minh người duyệt thực sự xem nghe. Thiếu phép kiểm thì chặn.
- Trên main, regress.py so diff toàn bộ baseline ngoài V0.2, bao gồm tài liệu gốc. Sau thay đổi README và AGENTS, muốn tái hiện hồi quy lịch sử cần checkout riêng của adce80b. Kiểm trực tiếp ở source đang dùng theo README và giữ nguyên tiêu chí.
