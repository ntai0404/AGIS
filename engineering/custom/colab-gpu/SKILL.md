---
name: colab-gpu
description: Vận hành GPU/CPU từ xa trên Google Colab qua `google-colab-cli` (v0.8.1+), hỗ trợ chạy song song và xoay nhiều tài khoản Colab Free (Acc 1 `oauth2`, Acc 2..N `adc` cô lập bằng `CLOUDSDK_CONFIG` + `--config`), kỷ luật dọn session và xử lý lỗi lock sandbox Windows.
---

# Colab GPU Operator

Dùng skill này khi cần chạy tác vụ Python/ML trên Google Colab (`CPU` hoặc `1× Tesla T4 15 GB` VRAM trên tài khoản Free) qua `google-colab-cli` (`uv tool install google-colab-cli`, Python 3.12+), đặc biệt khi cần chạy song song hoặc xoay vòng nhiều tài khoản mà không phải đăng xuất.

## 1. Cấu hình & Xoay nhiều tài khoản song song

Mọi cờ toàn cục (`--auth`, `--config`) **phải đặt trước subcommand** (`colab [GLOBAL OPTIONS] <subcommand> ...`).

| Tài khoản | Cơ chế Auth | Cách gọi trong PowerShell (cùng 1 lệnh/process) |
| --- | --- | --- |
| **Acc 1** (mặc định) | `oauth2` (keyring cục bộ) | `colab <cmd> ...` |
| **Acc 2** (song song) | `adc` + state tách biệt | `$env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-acc2"; $env:GOOGLE_APPLICATION_CREDENTIALS = "$env:CLOUDSDK_CONFIG\application_default_credentials.json"; colab --auth adc --config "$env:USERPROFILE\.config\colab-cli\acc2.json" <cmd> ...` |
| **Acc N** (mở rộng) | `adc` + state tách biệt | `$env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-accN"; $env:GOOGLE_APPLICATION_CREDENTIALS = "$env:CLOUDSDK_CONFIG\application_default_credentials.json"; colab --auth adc --config "$env:USERPROFILE\.config\colab-cli\accN.json" <cmd> ...` |

### Thêm tài khoản mới (`Acc N`) một lần duy nhất

```powershell
$acc = "accN"
$env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-$acc"
gcloud auth application-default login --scopes="openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory"
$env:GOOGLE_APPLICATION_CREDENTIALS = "$env:CLOUDSDK_CONFIG\application_default_credentials.json"
colab --auth adc --config "$env:USERPROFILE\.config\colab-cli\$acc.json" usage
```

- Phải giữ đủ **cả 4 scope** (`openid`, `cloud-platform`, `userinfo.email`, `colaboratory`), nếu thiếu backend Colab sẽ trả `401`/`403`.
- Kiểm tra nhanh trạng thái tài khoản và phiên đang mở bằng `usage` và `sessions` (chỉ đọc, không cấp phát VM). Lưu ý `google-colab-cli v0.8.1` **không có** lệnh `whoami`.
- **Luôn đặt lại `$env:CLOUDSDK_CONFIG` và `$env:GOOGLE_APPLICATION_CREDENTIALS` trong cùng một lệnh/process** mỗi khi mở shell mới (hoặc chạy qua `control_pwsh_process`). Nếu quên, `colab --auth adc` sẽ rơi về ADC mặc định của máy và báo `Unauthorized` dù `gcloud-accN` đã đăng nhập sẵn.
- Không nhầm `colab auth` với đăng nhập CLI: `colab auth` chỉ dùng để bơm credential GCP vào trong VM, không sửa lỗi `401`/`403` của CLI.

## 2. Quy trình vận hành & Kỷ luật GPU

1. **CẤM dùng CPU của Colab (2 vCPU Xeon cực yếu) để chạy suy luận model, render hay hậu kỳ:**
   - **KHÔNG** tạo phiên Colab CPU (`colab new` thiếu `--gpu T4`) để chạy bất kỳ model AI, render hình ảnh/video, tách nền (`BiRefNet`/`ToonOut`), upscale (`Real-ESRGAN`/`Real-CUGAN`) hay tác vụ nặng nào — mọi tác vụ tính toán trên Colab **bắt buộc phải chạy trên `--gpu T4`** (nếu 1 tài khoản tạm hết T4 / báo `503` thì xoay ngay sang tài khoản Colab khác trong danh sách `Acc 1..N`, tuyệt đối không fallback xuống Colab CPU).
   - Các bước kiểm tra nhẹ trước khi mở GPU (kiểm tra cú pháp Python, schema JSON, đóng gói input, hoặc preflight nhẹ) thì **chạy trực tiếp trên máy local**; chỉ mở phiên Colab CPU khi thật sự bắt buộc phải kiểm tra phiên bản gói đặc thù chỉ có trong môi trường Linux của Colab và phải tắt ngay lập tức trong vài chục giây.
2. **Luôn đặt tên phiên (`-s <name>`):** Không bỏ trống `-s` để tránh tên ngẫu nhiên khó theo dõi khi chạy song song nhiều tài khoản.
3. **Chỉ định đúng loại GPU cho tài khoản Free (`--gpu T4`):** Không dùng `--machine-type` (không tồn tại trong `colab new`). Giá trị `--gpu` không hợp lệ sẽ tự fallback sang `A100` và gây lỗi `400` trên tài khoản Free.
4. **Thư mục làm việc chuẩn trên VM là `/content`:**
   - Tạo phiên GPU (đợi tối đa ~60s, **không hủy giữa chừng**): `colab ... new -s <name> --gpu T4`
   - Tải dữ liệu lên (chỉ cần cho file dữ liệu, **không cần upload file `.py` để chạy**): `colab ... upload <local_path> /content/<remote_path>`
   - Chạy script Python **cục bộ trên máy** lên kernel từ xa: `colab ... exec -s <name> --timeout 900 -f <local_script.py>` (`exec` chỉ nhận file cục bộ qua `-f`, **không** có `--code` và **không** trỏ tới `/content/...`; mặc định nếu kernel im lặng quá `30s` sẽ bị ngắt nên luôn truyền `--timeout` đủ lớn cho tác vụ cài đặt/tải model).
   - Tải kết quả về máy: `colab ... download /content/<remote_path> <local_path>`
   - Chỉ dùng `colab ... run --gpu T4 -s <name> <script.py>` cho job ngắn, chạy một lần; **không dùng `run`** cho tác vụ tải model/chạy lâu hoặc khi đã có phiên đang mở (vì `run` luôn tạo VM mới, nếu bị hủy giữa chừng sẽ để lại phiên mồ côi `[?]`).
5. **Kỷ luật kernel & server nền:**
   - **Không chạy vòng lặp `keep_alive` (`while True`) trên kernel:** mỗi phiên chỉ có 1 kernel; giữ kernel bận sẽ làm mọi lệnh `exec` sau bị timeout.
   - Khi cần chạy server nền (ví dụ ComfyUI/API), khởi chạy bằng `subprocess.Popen(...)` trong **cùng 1 script**, chờ port sẵn sàng, gọi API tạo output vào `/content/`, rồi tắt process con trước khi thoát script.
   - Dùng sẵn PyTorch/CUDA đã cài trên Colab, tránh cài đè bản PyTorch cũ.
   - Không cần gọi `colab url` trong luồng tự động.
6. **Cấm gọi lệnh yêu cầu TTY từ agent:** Không chạy `colab repl`, `colab ssh` (thiếu `-- <cmd>`), `colab auth` hoặc `colab drivemount` trực tiếp từ agent vì sẽ treo hoặc tạo VM tính phí ngoài ý muốn.
7. **Luôn tắt VM đúng lúc & đúng tài khoản:**
   - Chỉ tắt khi đã tải xong kết quả hoặc chắc chắn không dùng lại dữ liệu `/content` (nếu kernel bị treo nhưng VM còn sống, dùng `restart-kernel` thay vì `stop` xóa VM).
   - Tắt đúng phiên: `colab ... stop -s <name>` (hoặc `colab ... stop --all` cho tài khoản đó).
   - Xác minh không còn phiên treo: `colab ... sessions`.
   - Khi cần lưu lại bằng chứng/log: `colab ... log -s <name> -o summary.ipynb` (hoặc `.md` / `.txt`).

### Mẫu PowerShell đầy đủ cho một lượt chạy (ví dụ Acc 2)

```powershell
$env:CLOUDSDK_CONFIG = "$env:USERPROFILE\.config\gcloud-acc2"
$env:GOOGLE_APPLICATION_CREDENTIALS = "$env:CLOUDSDK_CONFIG\application_default_credentials.json"
$cfg = "$env:USERPROFILE\.config\colab-cli\acc2.json"
$s = "job-t4"

try {
  colab --auth adc --config $cfg new -s $s --gpu T4
  if ($LASTEXITCODE -ne 0) { throw "Provision failed" }

  colab --auth adc --config $cfg upload .\inputs.zip /content/inputs.zip
  colab --auth adc --config $cfg exec -s $s -f .\worker.py
  if ($LASTEXITCODE -ne 0) { throw "Worker failed" }

  colab --auth adc --config $cfg download /content/outputs.zip .\outputs.zip
} finally {
  colab --auth adc --config $cfg stop -s $s
  colab --auth adc --config $cfg sessions
}
```

## 3. Lỗi thường gặp & An toàn biên

- **Lỗi `Unauthorized` / `401` trên `Acc 2..N`:** Trước khi yêu cầu người dùng chạy lại `gcloud auth application-default login`, kiểm tra xem `$env:USERPROFILE\.config\gcloud-accN\application_default_credentials.json` đã tồn tại chưa và chạy thử `usage` khi đã đặt **cả hai** biến `$env:CLOUDSDK_CONFIG` + `$env:GOOGLE_APPLICATION_CREDENTIALS` ngay trong cùng process (và đặt `--auth adc --config ...` **trước** subcommand). Chỉ yêu cầu đăng nhập lại khi lệnh kiểm tra đó vẫn báo `401`/`403`.
- **Lỗi `Allocation refused` hoặc phiên mồ côi `[?]`:**
  - Chạy `sessions` và `usage` trên **đúng tài khoản** trước khi kết luận hết quota. Nếu thấy phiên đã tạo sẵn (ví dụ `[demo-t4]`), **dùng luôn phiên đó**, không gọi `new` lại.
  - Nếu thấy phiên không tên `[?]` (do hủy `new`/`run` giữa chừng), `colab stop --all` **không** tắt được vì phiên không nằm trong state cục bộ — hãy **xoay sang tài khoản khác** còn trống (`Acc 1` `oauth2` hoặc các `gcloud-accN` đã có `application_default_credentials.json`) thay vì chờ hay gọi `new` lặp lại.
- **Lỗi `PermissionError: [WinError 5] Access is denied` tại `...\.config\colab-cli\settings.json.lock`:** Ở `google-colab-cli v0.8.1`, mọi lệnh đều gọi `auto_update.run_background_check()` và khóa file `settings.json.lock` trong `$env:USERPROFILE\.config\colab-cli\`. Nếu môi trường thực thi nằm trong sandbox chặn quyền ghi thư mục cấu hình người dùng, chạy lệnh `colab` **ngoài sandbox** (host shell có quyền hợp lệ) hoặc nhờ người dùng chạy trực tiếp; không tìm cách lách biên sandbox.
- **Mất phiên (`404`/`401` khi `exec`):** Backend đã thu hồi VM; chạy `colab ... sessions` để dọn state cục bộ rồi tạo lại phiên mới bằng `new`. Nếu kernel bị treo nhưng VM còn sống, dùng `colab ... restart-kernel -s <name>`.
- **An toàn credential & Git:** Tuyệt đối không đưa thư mục `.config\gcloud-acc*`, file `acc*.json`, token OAuth hay email tài khoản vào repo Git hay tài liệu công khai.
