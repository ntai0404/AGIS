# genai-video · AS-IS V0.2.1

## Tổng quan sản phẩm

**[V0.2.1](https://github.com/ntai0404/genai-video/releases/tag/v0.2.1) vận hành theo yêu cầu.** Agent tiếp nhận mô tả bằng ngôn ngữ tự nhiên, lập kế hoạch, tìm nguồn, sản xuất và kiểm master nội bộ. V0.1 còn hoạt động riêng cho motion graphics GiveMotion. Không có tiến trình nền nhận prompt hay tự công bố video.

Đối chiếu [mốc V0.2](https://github.com/ntai0404/genai-video/tree/b75f61e), bản sửa ban đầu 3bb3d86 và [mã V0.2.1](https://github.com/ntai0404/genai-video/tree/4259174f7f104a1f9873237661cc2e1d843b3ee4). Điểm vào là [AGENTS.md](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/AGENTS.md) và [README](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/README.md) của sản phẩm. [Nghiệm thu](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/FIX-0.2.1.md) ghi chín nhóm đối chứng, nguồn tư liệu, giới hạn và master R2. Bản sửa giữ nguyên các gói V0.2 lịch sử và SPEC phát triển.

## Kiến trúc, công nghệ và cấu trúc source code

```text
Người dùng → agent đọc AGENTS.md, lập brief và chọn công cụ
              ├─ V0.2.1 → 8 skill, AI native hoặc nguồn thực tế và công cụ local
              │          ├─ truy xuất → kiểm danh tính, nguồn và phép biến đổi
              │          ├─ take.py tùy chọn, score.py và sound.py → mix, cue, SRT
              │          └─ studio.py + contracts.py → preview → approve
              │                 → scene.py → frame RGB → FFmpeg → master
              │                 → qa và grounding.compare() → xem nghe → review
              │                 → gate → deliver → gói nội bộ
              └─ V0.1 → CLI hoặc Author → pipeline → GiveMotion, Chrome,
                         FFmpeg, ffprobe → runs/<job>/revision-*/output.mp4
```

```text
AGENTS.md, README.md     chọn phiên bản, thao tác và điểm dừng
v2/skills/               8 tài liệu thao tác, đọc tại chỗ
v2/contracts.py          hợp đồng, biên thời gian, xác minh nguồn và quản lý sửa đổi
v2/studio.py             đường dựng local, kiểm chứng và đóng gói
v2/grounding.py          nhập và so tư liệu với master
v2/evidence-0.2.1/       kết quả kiểm thử và hash đã công khai
v2/take.py, sound.py     lấy giọng tùy chọn, mix và đo âm thanh
v2/example/              mẫu tài liệu để kiểm hợp đồng
v2/jobs/                 gói có nguồn, công cụ, media và duyệt riêng
v2/*check.py, test_*.py  đối chiếu nghiệm thu và kiểm thử
runs/                    trạng thái ghi local, model, job và scratch
src/, test/, examples/   TypeScript, test và tác giả mẫu V0.1
survey/, integrated/, studies/, artifacts/   mẫu và bằng chứng lịch sử
.kiro/specs/             hồ sơ yêu cầu, thiết kế và task từng phiên bản
```

Chủ dựng quản lý brief và hợp nhất shot. Mỗi biến thể có một thư mục đang làm. Hợp đồng tệp cho phép chuyển giữa công cụ. Đường Python đóng gói sẵn có yêu cầu riêng về frame và encoder. Agent chịu trách nhiệm tích hợp nguồn ngoài và kiểm kết quả. AGIS giữ tài liệu quản lý riêng. Mã thực thi và media nằm tại workspace sản phẩm.

## Chức năng và luồng nghiệp vụ

### GENAI-01 — Định vị workspace trong AGIS

- **Điểm vào và đầu vào.** Tên genai-video tại AGIS hoặc mở trực tiếp repo sản phẩm.
- **Xử lý và quy tắc.** Vào `projects/genai-video/`, kiểm Git riêng và hướng dẫn native. Mặc định V0.2.1. V0.1 theo yêu cầu hoặc khi đã chọn đủ profile cũ. Tiếp quản đơn thuần chỉ kiểm môi trường và gói.
- **Đầu ra và tác động.** Xác định workspace, phiên bản và tài liệu thực thi. Không tự tạo demo, thay SPEC phát triển hay đăng sản phẩm.
- **Nguồn.** [AGIS](../../AGENTS.md), README.md và AGENTS.md của sản phẩm.

### GENAI-02 — Phân tích yêu cầu và chọn đường dựng

- **Điểm vào và đầu vào.** Prompt nguyên văn, đối tượng, kênh, nguồn được phép, ngân sách, tiêu chí cần và cấm. Skill 01-discover, 02-brief.
- **Xử lý và quy tắc.** Agent xét chất lượng, quyền, phí và mẫu có thật, ưu tiên năng lực native phù hợp. Quota ẩn ghi UNKNOWN. Helper `route` ưu tiên native đã VERIFIED PASS, bỏ đường ngoài quyền, trả phí, hết quota và yêu cầu mở rộng. Không có đường thì báo BLOCKED. CLI không tự gọi helper chọn đường. Agent dừng khi cần đổi điều kiện bắt buộc. V0.2.1 phân biệt authentic, supplied, citation, creative theo từng lần dùng. Agent tự tìm nguồn hợp lệ và xác minh bản chuẩn. Lệnh grounding.py nhận loại, đường dẫn hoặc HTTPS công khai trực tiếp, đích mới và hash tùy chọn. Cách khác có thể nhập tệp đã lấy hợp lệ. Sai hash, HTML giả media hoặc giải mã hỏng thì dừng. Không sinh thay thế. Tải được vẫn chưa cấp quyền.
- **Đầu ra và tác động.** Agent soạn settings.json và nguồn riêng, ghi lựa chọn, lý do và các thử nghiệm. Không tự động gọi model qua CLI. Bước preview vật hóa brief và nhật ký. grounding.py có thể lưu tệp truy xuất và trả hash, thời điểm, kết quả đọc hoặc giải mã, clearance NOT_TESTED.
- **Nguồn.** `v2/skills/01-discover/SKILL.md`, `02-brief/SKILL.md`, `v2/contracts.py` route, permitted, `v2/studio.py` config_docs, attempt. V0.2.1 dùng [grounding.py](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/grounding.py) acquire và inspect_source.

### GENAI-03 — Phân cảnh, tài nguyên và duyệt nháp

- **Điểm vào và đầu vào.** Skill 03-board, 04-shot. Từ thư mục biến thể gọi `studio.py preview` với settings.json, storyboard.md, scene.py và asset đã kiểm. Mặc định revision r1, variant main, job theo tên thư mục.
- **Xử lý và quy tắc.** Tính N bằng tick từ thời lượng và FPS hữu tỉ, làm tròn nửa lên. Mặc định một shot [0,N), có thể thêm cuts, lớp và cue. Người dựng khai nguồn bắt buộc theo từng tệp trong rights. Agent kiểm đúng đối tượng, phiên bản, SHA-256, quan hệ cha và phép biến đổi, ánh xạ required vào grounding và shotAssets. Thiếu nguồn hoặc chưa xác minh danh tính thì dừng. Giấy phép chưa rõ ghi UNKNOWN và tiếp tục thử nội bộ. Probe encoder, nạp module đã duyệt, gọi frame ở các biên, giữa và inspect. Phiếu preview-review.json gắn snapshot, mặc định BLOCKED. Agent xem và nghe nháp, điền quyết định rồi gọi approve. Không suy PASS từ câu chữ.
- **Đầu ra và tác động.** Ghi brief, asset-manifest, timeline, capability-log, shot, probe.mp4, preview.jpg và preview.json. Chạy lại preview đòi hỏi duyệt lại. Dừng nếu chưa được duyệt. Có thể còn tệp trung gian nếu lỗi.
- **Nguồn.** `v2/studio.py` assets, preview, probe, production, frame, samples, snapshot, approve, check_preview. `v2/contracts.py` local, tick, validate. V0.2.1 thêm [permitted, grounding](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/contracts.py) và [decision](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/studio.py).

### GENAI-04 — Tạo thoại, trộn tiếng và đặt phụ đề

- **Điểm vào và đầu vào.** Skill 05-audio, take được phép hoặc `v2/take.py` với lines.json. Đường có thoại đầy đủ dùng score.py do tác giả từng job viết.
- **Xử lý và quy tắc.** Piper kiểm hash ONNX và cấu hình, tổng hợp local, cắt khoảng lặng biên và đổi tốc độ theo take. Không ghi đè WAV có sẵn. Agent nghe từng câu. V0.2.1 yêu cầu xác minh bản thu bắt buộc riêng, bỏ tự gán nguồn Piper khi mix, giữ metadata đã khai báo và chỉ nhập voice.json khi có. Hàm mix dùng PCM mono 48 kHz, đặt lời theo sample, kiểm chồng tiếng, giảm nhạc dưới giọng. Scene chủ động gọi typeset. Không tự bật TTS khi phim im lặng. Nhạc đơn, phụ đề riêng và nguồn khác cần cấu hình phù hợp thay vì dùng nguyên mix mẫu.
- **Đầu ra và tác động.** WAV từng take, voice.json, speech.wav, bgm.wav, sfx.wav, mix.wav, vi.srt, font.json và cập nhật settings.json tùy luồng. WAV đã ghim phát lại không cần tải model.
- **Nguồn.** `v2/take.py` lệnh cấp module, `v2/sound.py` pcm, write, mix, typeset, subtitles. [Phim có thoại](https://github.com/ntai0404/genai-video/tree/adce80b/v2/jobs/moon/revisions/r2/variants/main) gồm lines.json, score.py và scene.py.

### GENAI-05 — Render và quản lý chỉnh sửa

- **Điểm vào và đầu vào.** Skill 06-revision. `studio.py render` sau duyệt nháp. Đối số tùy chọn là thư mục làm việc cũ còn visual.mp4 và revision.json.
- **Xử lý và quy tắc.** Kiểm snapshot, hợp đồng, phiên bản công cụ và fingerprint. Mặc định gọi scene.frame cho từng frame rồi mã hóa. Khi chỉ định tái dùng, so khóa hình và hash luồng cũ, sai thì dừng. Ghép mix.wav khi profile có tiếng. Chặn nếu đầu vào đổi. Agent quản lý revision mới, ngân sách và cập nhật quan hệ cue ngoài CLI.
- **Đầu ra và tác động.** visual.mp4, candidate.mp4 rồi master.mp4 và revision.json ở REVIEW. Có manifest thì render bị chặn. V0.2.1 chặn lệnh ghi của CLI trong gói đã có manifest, ghim cả phiếu nháp và công cụ so nguồn. Luôn sửa ở thư mục mới.
- **Nguồn.** `v2/studio.py` inputs, fingerprint, visual_key, match_tools, encoder, render. `v2/contracts.py` revision. `v2/revision-A.json` lưu ví dụ thay cue.

### GENAI-06 — Kiểm kỹ thuật và duyệt nghệ thuật

- **Điểm vào và đầu vào.** Skill 07-qa. `studio.py qa` trên master hiện tại, sau đó agent xem nghe và gọi `review` với observations.json điền theo review-form.json, kể cả khi từ chối.
- **Xử lý và quy tắc.** So fingerprint và hash, giải mã bằng FFmpeg, đo stream, FPS, kích thước, thời lượng và bitrate. OpenCV đọc frame, tìm đen và đứng theo khai báo. Khi áp dụng, đo âm lượng, đỉnh thật, lệch bằng tương quan, đối chiếu cue, phụ đề, font và pixel miệng. Người duyệt phải ghi nhận xét từng shot theo thứ tự, gồm cả lớp, thêm nhận xét nghe nếu có tiếng. V0.2.1 so vùng trên từng frame đã khai với ảnh gốc, glyph chữ hoặc clip cùng FPS. Đo tương quan với bản ghi gốc theo cửa sổ có tiếng 200 ms và cue 48 kHz. Agent kiểm riêng nhận diện, ý nghĩa và các điều kiện trong lời, chữ, hình.
- **Đầu ra và tác động.** technical.json, frames.jpg tách khỏi artistic.md và approval.json. Trong qa, thiếu tệp hoặc import lúc đo ghi NOT_TESTED và BLOCKED, lỗi khác ghi VERIFIED và FAIL rồi ném lỗi. review yêu cầu quyết định PASS, FAIL hoặc BLOCKED và evidenceLevel riêng cho từng mục, gồm brief, shot, required, tiêu chí thêm, tiếng và phụ đề khi có. Mặc định chặn, thiếu nhận xét hoặc mẫu x không hợp lệ. Chỉ đủ VERIFIED PASS mới ghi approval PASS. Phiếu gắn mốc, hash nguồn khi áp dụng, hash master, revision, báo cáo kỹ thuật và bản ghi render.
- **Nguồn.** `v2/studio.py` current, qa, measure, decoded, judge, gate. `v2/sound.py` inspect, lag, check_mouth. V0.2.1 thêm `v2/grounding.py` compare, visual, audio và `v2/studio.py` form, decision, artistic, technical.

### GENAI-07 — Giao gói, xác minh và mở lại

- **Điểm vào và đầu vào.** Skill 08-deliver. `studio.py deliver` với tên đích mới và các thư mục biến thể còn lại nếu có. `verify` chạy trong từng gói.
- **Xử lý và quy tắc.** Kiểm công cụ, nguồn, phê duyệt, job, revision, đủ biến thể và không trùng ID. review và gate đo lại toàn bộ master, tạo lại bảng hình trong bộ nhớ và so đúng các số đo, hash, phiếu, mốc cùng nguồn đã ghim. Kể cả khi có hash mới, thiếu hoặc đổi số đo vẫn bị chặn. deliver kiểm gate trước và sau chép sang đích tạm, kiểm kê SHA-256 rồi mới đổi tên. Lỗi có thể để lại .pending. verify kiểm file và hợp đồng, không thay gate. Gói schema 1 chỉ đọc, không được duyệt lại bằng gate mới.
- **Đầu ra và tác động.** Theo mặc định, `v2/jobs/<gói>/revisions/<revision>/variants/<variant>/` gồm manifest.json và master.mp4. Trả đường dẫn cho người dùng. Chưa tự push, gửi đi hoặc cấp quyền phân phối. Tái dựng trong thư mục khác, không sửa gói gốc. Có thể chép nguyên tools đã kiểm vào runs và dùng deliver từ đó để gói nằm ngoài vùng Git.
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
- **Xử lý và quy tắc.** Kiểm schema 2, ID, hash, nguồn, đường dẫn, timeline và tham chiếu. Schema 1 có nhánh kiểm kê lịch sử. Đối chiếu nghiệm thu kiểm pin, prompt, nguồn, master và duyệt từng phim. regress.py xuất commit cũ vào vùng riêng, kiểm diff rồi cài, build, test và render lặp theo npm nếu đủ điều kiện.
- **Đầu ra và tác động.** In số frame hoặc bằng chứng, dừng khi sai. Hồi quy tạo dữ liệu riêng trong runs và ghi log. Không cần render lặp để tiếp quản thông thường.
- **Nguồn.** `v2/contracts.py` load, validate, `v2/acceptance_check.py`, `v2/regress.py`, `v2/test_contracts.py`, `v2/test_gate.py`, `v2/test_rights.py`, `v2/negative.py`, `v2/test_variants.py`, `test/repeat.mjs`. V0.2.1 có [test_grounding.py](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/test_grounding.py), audit_r1.py, media_check.py, test_media_sources.py và bộ đối chứng trong evidence-0.2.1.

## Kiến trúc dữ liệu và tích hợp

- **Trạng thái V0.2.1.** settings.json là cấu hình soạn nguồn của đường Python. brief.json, timeline.json, asset-manifest.json và capability-log.json là hợp đồng sau preview. Khóa chung jobId, revision, variantId. Shot dùng khoảng frame [in,out), cue ghi start/end theo sample tại rate tương ứng. Primary phủ toàn thời lượng trừ khoảng nghỉ khai báo. Hợp đồng kiểm liên kết, không tự giải nghĩa nội dung.
- **Nguồn và schema 2.** [Hợp đồng](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/README.md#sources) tách kênh nhận, nguồn hình thành, định danh, edition, SHA-256, thời điểm, nguồn trích, publisher, ghi công, quyền và thao tác được phép. Bản dẫn xuất ghi cha và hash cha. Từng lần sử dụng bắt buộc có ID và shot. Tư liệu có frames, vùng hình hoặc cue, offset và đặc điểm cần giữ. Tìm kiếm do agent thực hiện, không gắn dịch vụ cụ thể.
- **Tính toàn vẹn.** Fingerprint dựa trên vai trò, tên tương đối và SHA-256 byte của đầu vào đã liệt kê. Phê duyệt gắn master và hai báo cáo. Manifest kiểm kê tệp trừ chính nó. Hash xác minh đúng bản đã duyệt, không bảo đảm tái sinh cùng byte trên máy khác. Mọi gói schema 2 do studio tạo có scope internal và publication NOT_ASSESSED.
- **Phạm vi sử dụng.** contracts.permitted kiểm verdict VERIFIED PASS của danh tính, nguồn gốc, kênh nhận, định danh và thời điểm truy xuất. Không yêu cầu giấy phép, hạn, credit, bundle hoặc xác nhận phân phối cho render, QA hay gói nội bộ. Khi có thông tin thì lưu trong manifest. Kiểm phân phối ngoài nội bộ là nhánh helper riêng với scope đích, license, rightsEvidence, bundle, distributionVerified và expires nếu có. Không có hành động tự đăng. Chỉ xuất bản mã và chứng cứ phù hợp, giữ media thử nghiệm tại máy.
- **Tích hợp.** Người dựng hoặc agent gọi công cụ AI nếu khả dụng. Python, Pillow và OpenCV dựng hình local, FFmpeg/ffprobe mã hóa và giải mã, SciPy xử lý PCM. Cấu hình Piper dưới runs/vo không có trong Git. Cần kiểm lại sau khi đổi máy. V0.1 dùng TypeScript, Node.js 20+, GiveMotion 0.1.9 và Chrome. Trạng thái hai luồng độc lập. Không tự rơi về V0.1 khi thiếu công cụ V0.2.

## Vận hành và bằng chứng xác minh

- **VERIFIED, máy Windows.** Đã kiểm Git riêng, 8 skill V0.2, đường CLI và các thư viện. GiveMotion doctor nhận Node 24.3.0, Chrome và FFmpeg 8.0.1, báo chưa cài skill GiveMotion riêng. CLI V0.1 dùng package local. Không cần cài skill này để đọc 8 skill của project.
- **V0.2 lịch sử, kiểm tiếp quản trên cùng máy.** Clone local độc lập với môi trường Python 3.11.9 mới, NumPy 1.26.4, Pillow 12.2.0, OpenCV 4.6.0, SciPy 1.15.3. Kiểm hợp đồng được 24 frame, ba test hợp đồng và hai test quyền đạt. Cả 8 gói qua verify và gate bằng công cụ đi kèm. Phiên agent không kế thừa hội thoại tự tra đúng V0.2 và giải mã trọn hai master chính. Phiên nhận ra thiếu phụ thuộc cho giọng mới. Sau khi cài riêng Piper 1.9.2 và onnxruntime 1.23.2, dùng lại model và config đã kiểm SHA-256, nạp Arial Bold và tổng hợp thành công một câu có sẵn trong RAM. Không tạo phim mới trong bàn giao.
- **VERIFIED, dữ liệu nghiệm thu có sẵn.** [M6](https://github.com/ntai0404/genai-video/blob/adce80b/v2/ACCEPTANCE.md) ghi Miếng vá trên trăng R2 dài 18 giây, 1280×720, 24 fps và AAC 48 kHz. Khe hẹp dài 15 giây, 720×1280, 30 fps và không tiếng. Xem trực tiếp hình theo mốc, nghe trọn tiếng, giải mã toàn bộ. [Hồi quy tại mốc nghiệm thu](https://github.com/ntai0404/genai-video/blob/adce80b/v2/M6-regression.txt) ghi V0.1 đạt 18 test và hai lượt cùng 24 giây, 1920×1080, 30 fps. Đây là kết quả tại thời điểm bàn giao V0.2.
- **Lịch sử V0.2, khác biệt môi trường.** acceptance_check.py đạt trong workspace gốc. Clone sạch chặn ở pin .gitattributes. Có 21 tệp ngoài gói khác byte với pin sau khi thử đối chiếu blob Git. So sánh trực tiếp với bản gốc cho thấy khớp khi chuẩn hóa CRLF về LF. Giữ nguyên pin. Kiểm toàn vẹn gói độc lập không thay cho phép đối chiếu lịch sử này.

- **V0.2.1 VERIFIED ngày 18/12/2026.** [Chín nhóm RCA](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/FIX-0.2.1.md) cho kết quả như kỳ vọng, gồm [từ chối R1](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/evidence-0.2.1/incident.json). [Bản bốn nguồn](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/evidence-0.2.1/technical.json) 100 frame, 4 giây, −24,15 LUFS, lệch 0 mẫu, kiểm hình theo mốc, nghe đủ tiếng và giao nội bộ. [Agent mới](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/evidence-0.2.1/independent.json) bắt đúng một khung lật ở frame 37 và kiểm lại sau sửa lỗi mẫu x. [Regression](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/evidence-0.2.1/tests.json) gồm kiểm thử hiện hành, bộ negative dùng công cụ lịch sử đã ghim và acceptance_check khôi phục xuống dòng theo mốc Windows. [V0.1](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/evidence-0.2.1/baseline.txt) đạt 18 test, hai render 24 giây. Bài hồi quy chỉ loại thêm hai tài liệu bàn giao khi kiểm diff baseline.
- **VERIFIED, R2 nội bộ.** [Hồ sơ R2](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/evidence-0.2.1/r2.json) đối chiếu hai bản in đầy đủ trên MP4 18 giây, 1920×1080, 24 fps, 432 frame và nghe toàn bộ AAC. Không hoạt họa nhân vật. Hai ảnh có license UNKNOWN, không công bố media. R1 vẫn bị chặn do sai tài nguyên. Đã tái hiện và sửa trường hợp mất số đo kỹ thuật dù cập nhật hash. [Agent độc lập](https://github.com/ntai0404/genai-video/blob/4259174f7f104a1f9873237661cc2e1d843b3ee4/v2/evidence-0.2.1/release-check.json) kiểm lại nhánh nội bộ và sai lệch QA. Mỗi lần kiểm lại cần giải mã master và so khớp từng frame trong các vùng đã khai.

## Giới hạn hệ thống

- Tự do lựa chọn công cụ ở cấp quy trình. studio.py đang dùng H.264 4:2:0 kích thước chẵn, một luồng hình và tối đa một luồng tiếng. Mẫu trộn yêu cầu cả ba stem khác câm và font Arial Bold trên Windows. Từng take khai nguồn độc lập. Cấu hình chỉ lời và phụ đề cần người dựng soạn phần trộn riêng, chưa có preset được nghiệm thu cho yêu cầu đó.
- Agent tự đánh giá chất lượng, tự kiểm nguồn và ghi nhận thông tin quyền khi có. Không tự gán quyền tác giả hay suy phê duyệt phân phối. Helper chọn đường và kiểm ngân sách không chạy tự động cho mọi lệnh. Mã nguồn shot chạy trực tiếp, không có sandbox nội bộ. Không dùng đầu vào chưa tin cậy.
- **INFERRED** về khả năng chuyển môi trường tùy ý. **NOT_TESTED** cho sinh video native, hoạt hình 3D, lip-sync âm vị và chuyển động chân thực nâng cao. Đo miệng chỉ kiểm một vùng ảnh theo năng lượng stem. Không suy ra quyền thương mại, khả năng AI ở môi trường khác hay quota từ mẫu đã chạy.
- V0.2.1 chỉ đo vùng xác định, ảnh đục giữ tỉ lệ, chữ Latin theo phép vẽ mẫu, clip cùng FPS và âm thanh có tín hiệu đối chiếu được. Agent phải tự kiểm tính đúng của brief, nội dung và phạm vi bao phủ. Đánh giá danh tính nguồn độc lập với tình trạng giấy phép. Mã không chứng minh người duyệt thực sự xem nghe. Thiếu phép kiểm thì chặn.
